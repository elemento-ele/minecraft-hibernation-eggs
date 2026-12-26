#!/usr/bin/env python3
"""Bedrock hibernation wrapper for Pterodactyl eggs.

MSH only speaks the Java (TCP) protocol, so Bedrock needs its own wrapper.
While sleeping it speaks just enough of both Bedrock transports to:
  - RakNet (UDP, older clients): answer server-list pings
    ("Hibernating - join to wake"), detect a join attempt
    (Open Connection Request) and start the server.
  - NetherNet (current clients, Bedrock 26.60+): answer the HTTP signaling
    probe `GET /v1/join` on TCP (same port number) with the server-list JSON
    without waking, and treat `POST /v1/join/<networkId>` (the WebRTC SDP
    offer, i.e. a real join) as the wake trigger. The POST connection is
    held while the server boots, then forwarded to the real server's
    signaling endpoint and its SDP answer is relayed back, so the join can
    complete without a manual rejoin if the client waits long enough.
    If boot takes too long the client gets HTTP 503 and must rejoin.
Then it hands the port over to the real server (same allocation port),
watches the player count (NetherNet `GET /v1/join` first, RakNet pong
fallback), stops the server cleanly after it stays empty, and sleeps again.

The allocation needs UDP (RakNet/gameplay) and TCP (NetherNet signaling)
on the same port number.

Env options:
  HIB_IPV6=1            bind dual-stack IPv6+IPv4 while sleeping (default 1,
                        falls back to IPv4 if IPv6 is unavailable)
  WAKE_ALLOWED_IPS      comma-separated IPs allowed to wake the server
                        (empty = anyone). Note: a player-name allowlist
                        cannot be checked before join, the wrapper only
                        sees an IP (RakNet) or an SDP offer (NetherNet);
                        the real server still enforces its own allowlist.
  HIB_MOTD, BEDROCK_PROTOCOL, BEDROCK_VERSION_NAME, MAX_PLAYERS
                        server-list values shown before the first wake;
                        after that the real server's reply is remembered.

Usage:
  python3 bedrock_hibernation.py --port 19132 --timeout 120 -- ./bedrock_server

Console commands typed in the panel are forwarded to the server while it is
awake. While sleeping, typing "start" wakes it manually.
Stdlib only. Python 3.8+.
"""
import argparse
import json
import os
import random
import select
import signal
import socket
import struct
import subprocess
import sys
import threading
import time

MAGIC = bytes.fromhex("00ffff00fefefefefdfdfdfd12345678")
PONG_FILE = ".hibernation-pong.txt"
NETHERNET_FILE = ".hibernation-nethernet.json"

UNCONNECTED_PING = 0x01
UNCONNECTED_PONG = 0x1C
OPEN_CONN_REQ_1 = 0x05
OPEN_CONN_REQ_2 = 0x07

MAX_HTTP_REQUEST = 512 * 1024


def log(msg):
    print(f"[hibernation] {msg}", flush=True)


def build_pong(timestamp, guid, motd_string):
    data = motd_string.encode("utf-8", "replace")
    return (bytes([UNCONNECTED_PONG]) + struct.pack(">q", timestamp)
            + struct.pack(">q", guid) + MAGIC
            + struct.pack(">H", len(data)) + data)


def parse_pong(data):
    """Return the MCPE;... string from an unconnected pong, or None."""
    if len(data) < 35 or data[0] != UNCONNECTED_PONG:
        return None
    if data[17:33] != MAGIC:
        return None
    length = struct.unpack(">H", data[33:35])[0]
    try:
        return data[35:35 + length].decode("utf-8", "replace")
    except Exception:
        return None


def player_count(pong_string):
    parts = pong_string.split(";")
    # MCPE;name;protocol;version;players;max;...
    if len(parts) >= 6 and parts[0] == "MCPE":
        try:
            return int(parts[4])
        except ValueError:
            return None
    return None


def normalize_ip(ip):
    if ip.startswith("::ffff:"):
        return ip[7:]
    return ip


def parse_http_request(raw):
    """Return (method, path, headers dict, body) or (None, ...) if invalid."""
    head, sep, body = raw.partition(b"\r\n\r\n")
    if not sep:
        return None, None, {}, b""
    lines = head.decode("iso-8859-1", "replace").split("\r\n")
    parts = lines[0].split(" ")
    if len(parts) < 2:
        return None, None, {}, b""
    headers = {}
    for line in lines[1:]:
        if ":" in line:
            k, v = line.split(":", 1)
            headers[k.strip().lower()] = v.strip()
    return parts[0].upper(), parts[1], headers, body


def http_response(status, content_type, body):
    if isinstance(body, str):
        body = body.encode()
    reason = {200: "OK", 404: "Not Found", 503: "Service Unavailable"}.get(status, "OK")
    return (f"HTTP/1.1 {status} {reason}\r\n"
            f"Content-Type: {content_type}\r\n"
            f"Content-Length: {len(body)}\r\n"
            "Connection: close\r\n\r\n").encode() + body


class Wrapper:
    def __init__(self, args, command):
        self.port = args.port
        self.timeout = args.timeout
        self.kill_time = args.kill_time
        self.command = command
        self.guid = random.randint(1, 2**62)
        self.motd = os.environ.get("HIB_MOTD", "Bedrock Server")
        self.protocol = os.environ.get("BEDROCK_PROTOCOL", "2259")
        self.version = os.environ.get("BEDROCK_VERSION_NAME", "1.26.71")
        self.max_players = os.environ.get("MAX_PLAYERS", "10")
        self.ipv6 = os.environ.get("HIB_IPV6", "1") not in ("0", "false", "no")
        self.poll_seconds = max(1, int(os.environ.get("HIB_POLL_SECONDS", "10")))
        allowed = os.environ.get("WAKE_ALLOWED_IPS", "")
        self.wake_allowed_ips = {normalize_ip(x.strip()) for x in allowed.split(",") if x.strip()}
        self.child = None
        self.stopping = False
        self.lock = threading.Lock()
        self.pending_post = None  # (conn, raw_request, addr) held during boot
        self.manual_wake = threading.Event()

    def wake_allowed(self, ip):
        return not self.wake_allowed_ips or normalize_ip(ip) in self.wake_allowed_ips

    def config_summary(self):
        """One startup log line. Allowlist IPs themselves are not logged."""
        allow = (f"on ({len(self.wake_allowed_ips)} IPs)"
                 if self.wake_allowed_ips else "off (anyone can wake)")
        return (f"config: port {self.port} (TCP+UDP), hibernate after "
                f"{self.timeout}s empty, kill after {self.kill_time}s, "
                f"IPv6 {'on' if self.ipv6 else 'off'}, wake allowlist {allow}")

    # ---------- socket helpers ----------
    def _bind(self, sock_type):
        """Bind UDP or TCP on the game port, dual-stack if possible."""
        if self.ipv6:
            try:
                s = socket.socket(socket.AF_INET6, sock_type)
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
                s.bind(("::", self.port))
                return s
            except OSError:
                try:
                    s.close()
                except Exception:
                    pass
        s = socket.socket(socket.AF_INET, sock_type)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", self.port))
        return s

    # ---------- sleeping side ----------
    def sleeping_pong_string(self):
        saved = None
        try:
            with open(PONG_FILE) as f:
                saved = f.read().strip()
        except OSError:
            pass
        if saved and saved.startswith("MCPE;"):
            parts = saved.split(";")
            while len(parts) < 12:
                parts.append("")
            parts[4] = "0"  # players online
            parts[7] = "Hibernating - join to wake"
            parts[10] = str(self.port)
            return ";".join(parts)
        return (f"MCPE;{self.motd};{self.protocol};{self.version};0;"
                f"{self.max_players};{self.guid};Hibernating - join to wake;"
                f"Survival;1;{self.port};{self.port + 1};")

    def sleeping_nethernet_json(self):
        info = None
        try:
            with open(NETHERNET_FILE) as f:
                info = json.load(f)
        except (OSError, ValueError):
            info = None
        if not isinstance(info, dict) or "name" not in info:
            info = {"name": self.motd, "protocol": int(self.protocol),
                    "version": self.version, "level": "Hibernating - join to wake",
                    "players": 0, "maxPlayers": int(self.max_players), "gameType": 0}
        info = dict(info)
        info["players"] = 0
        if "Hibernating" not in str(info.get("name", "")):
            info["name"] = f"{info.get('name', self.motd)} (Hibernating - join to wake)"
        return json.dumps(info).encode()

    def _read_http_request(self, conn):
        conn.settimeout(5)
        raw = b""
        try:
            while b"\r\n\r\n" not in raw and len(raw) < MAX_HTTP_REQUEST:
                chunk = conn.recv(65536)
                if not chunk:
                    break
                raw += chunk
            method, path, headers, body = parse_http_request(raw)
            if method is None:
                return None, None, raw
            length = int(headers.get("content-length", "0") or 0)
            while len(body) < length and len(raw) < MAX_HTTP_REQUEST:
                chunk = conn.recv(65536)
                if not chunk:
                    break
                raw += chunk
                body += chunk
            return method, path, raw
        except (OSError, ValueError):
            return None, None, raw

    def _handle_tcp(self, conn, addr):
        """Handle one signaling connection. Return True if it wakes us."""
        method, path, raw = self._read_http_request(conn)
        if method == "GET" and path == "/v1/join":
            # Server-list probe: answer without waking.
            try:
                conn.sendall(http_response(200, "application/json",
                                           self.sleeping_nethernet_json()))
            except OSError:
                pass
            conn.close()
            return False
        if method == "POST" and path and path.startswith("/v1/join/"):
            if not self.wake_allowed(addr[0]):
                log(f"NetherNet join from {normalize_ip(addr[0])} ignored (not in WAKE_ALLOWED_IPS)")
                try:
                    conn.sendall(http_response(503, "text/plain", "wake not allowed"))
                except OSError:
                    pass
                conn.close()
                return False
            log(f"NetherNet join attempt from {normalize_ip(addr[0])}, waking server...")
            # Hold the connection; it is forwarded to the real server
            # once its signaling endpoint answers (see _proxy_pending_post).
            self.pending_post = (conn, raw, addr)
            return True
        try:
            conn.sendall(http_response(404, "text/plain", "Not Found"))
        except OSError:
            pass
        conn.close()
        return False

    def sleep_until_wake(self):
        """Listen on the game port (UDP RakNet + TCP NetherNet signaling).

        Return when a join attempt arrives."""
        udp = self._bind(socket.SOCK_DGRAM)
        try:
            tcp = self._bind(socket.SOCK_STREAM)
            tcp.listen(16)
        except OSError as e:
            # TCP may be missing from the allocation; RakNet wake still works.
            log(f"could not listen on TCP {self.port} ({e}); "
                "NetherNet wake unavailable, RakNet wake still active. "
                "Give the allocation TCP+UDP on the same port.")
            tcp = None
        log(f"server is hibernating, listening for joins on UDP {self.port}"
            + (f" + TCP {self.port} (NetherNet)" if tcp else ""))
        log("listening for new clients")  # panel "done" marker
        try:
            while not self.stopping:
                if self.manual_wake.is_set():
                    self.manual_wake.clear()
                    return
                socks = [udp] + ([tcp] if tcp else [])
                try:
                    ready, _, _ = select.select(socks, [], [], 1.0)
                except (OSError, ValueError):
                    continue
                for s in ready:
                    if tcp is not None and s is tcp:
                        try:
                            conn, addr = tcp.accept()
                        except OSError:
                            continue
                        if self._handle_tcp(conn, addr):
                            return
                    else:
                        try:
                            data, addr = udp.recvfrom(2048)
                        except OSError:
                            continue
                        if not data:
                            continue
                        if data[0] == UNCONNECTED_PING and len(data) >= 33:
                            timestamp = struct.unpack(">q", data[1:9])[0]
                            try:
                                udp.sendto(build_pong(timestamp, self.guid,
                                                      self.sleeping_pong_string()), addr)
                            except OSError:
                                pass
                        elif data[0] in (OPEN_CONN_REQ_1, OPEN_CONN_REQ_2):
                            if not self.wake_allowed(addr[0]):
                                log(f"join attempt from {normalize_ip(addr[0])} ignored "
                                    "(not in WAKE_ALLOWED_IPS)")
                                continue
                            # Do not answer: the client keeps retrying, and
                            # once the real server binds this port its retry
                            # lands there. Slow boots may need one rejoin.
                            log(f"join attempt from {normalize_ip(addr[0])}, waking server...")
                            return
        finally:
            udp.close()
            if tcp:
                tcp.close()

    def _proxy_pending_post(self):
        """Forward a held NetherNet join POST to the real server."""
        if not self.pending_post:
            return
        conn, raw, addr = self.pending_post
        self.pending_post = None

        def worker():
            deadline = time.time() + 120
            response = None
            while time.time() < deadline and not self.stopping:
                if self.child and self.child.poll() is not None:
                    break
                # Is the real signaling endpoint up yet?
                try:
                    probe = socket.create_connection(("127.0.0.1", self.port), timeout=3)
                    probe.sendall(b"GET /v1/join HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                                  b"Connection: close\r\n\r\n")
                    data = probe.recv(65536)
                    probe.close()
                    if data.startswith(b"HTTP/") and b" 200" in data.split(b"\r\n", 1)[0]:
                        break
                except OSError:
                    pass
                time.sleep(1)
            else:
                data = b""
            if data.startswith(b"HTTP/") and b" 200" in data.split(b"\r\n", 1)[0]:
                try:
                    upstream = socket.create_connection(("127.0.0.1", self.port), timeout=10)
                    upstream.sendall(raw)
                    upstream.settimeout(15)
                    chunks = []
                    while True:
                        chunk = upstream.recv(65536)
                        if not chunk:
                            break
                        chunks.append(chunk)
                        if b"\r\n\r\n" in b"".join(chunks):
                            head, _, body = b"".join(chunks).partition(b"\r\n\r\n")
                            m, p, headers, _ = parse_http_request(head + b"\r\n\r\n")
                            length = int(headers.get("content-length", "0") or 0)
                            if len(body) >= length:
                                break
                    response = b"".join(chunks)
                    upstream.close()
                except (OSError, ValueError) as e:
                    log(f"could not forward NetherNet join to server: {e}")
            try:
                if response:
                    conn.sendall(response)
                    log("forwarded held NetherNet join to the server")
                else:
                    conn.sendall(http_response(503, "text/plain",
                                               "server starting, please rejoin"))
                    log("held NetherNet join timed out, client must rejoin")
            except OSError:
                pass
            finally:
                conn.close()

        threading.Thread(target=worker, daemon=True).start()

    # ---------- awake side ----------
    def ping_nethernet(self):
        """GET /v1/join on the running server. Return player count or None."""
        try:
            s = socket.create_connection(("127.0.0.1", self.port), timeout=3)
            s.sendall(b"GET /v1/join HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                      b"Connection: close\r\n\r\n")
            raw = b""
            s.settimeout(3)
            while len(raw) < MAX_HTTP_REQUEST:
                chunk = s.recv(65536)
                if not chunk:
                    break
                raw += chunk
            s.close()
        except OSError:
            return None
        _, _, body = raw.partition(b"\r\n\r\n")
        try:
            info = json.loads(body.decode("utf-8", "replace"))
            count = int(info["players"])
        except (ValueError, KeyError, TypeError):
            return None
        try:
            with open(NETHERNET_FILE, "w") as f:
                json.dump(info, f)
        except OSError:
            pass
        return count

    def ping_raknet(self):
        """Ask the running server for its RakNet pong. Count or None."""
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(3)
        try:
            pkt = (bytes([UNCONNECTED_PING])
                   + struct.pack(">q", int(time.time() * 1000)) + MAGIC
                   + struct.pack(">q", self.guid))
            s.sendto(pkt, ("127.0.0.1", self.port))
            data, _ = s.recvfrom(4096)
            pong = parse_pong(data)
            if pong:
                try:
                    with open(PONG_FILE, "w") as f:
                        f.write(pong)
                except OSError:
                    pass
                return player_count(pong)
        except OSError:
            return None
        finally:
            s.close()
        return None

    def ping_server(self):
        count = self.ping_nethernet()
        if count is not None:
            return count
        return self.ping_raknet()

    def start_server(self):
        log("starting server: " + " ".join(self.command))
        self.child = subprocess.Popen(
            self.command, stdin=subprocess.PIPE,
            stdout=None, stderr=subprocess.STDOUT, text=False)
        return self.child

    def stop_server(self, reason):
        child = self.child
        if not child or child.poll() is not None:
            return
        log(f"stopping server ({reason})...")
        try:
            child.stdin.write(b"stop\n")
            child.stdin.flush()
        except (OSError, ValueError):
            pass
        try:
            child.wait(timeout=self.kill_time)
            log("server stopped cleanly")
        except subprocess.TimeoutExpired:
            log("server did not stop in time, killing it")
            child.kill()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass

    def run_awake(self):
        """Watch the child until it exits or stays empty too long."""
        empty_since = None
        seen_online = False
        boot_deadline = time.time() + 600
        while not self.stopping:
            if self.child.poll() is not None:
                log(f"server exited with code {self.child.returncode}")
                return
            count = self.ping_server()
            now = time.time()
            if count is None:
                if not seen_online and now > boot_deadline:
                    log("server never answered pings, stopping it")
                    self.stop_server("boot timeout")
                    return
            else:
                seen_online = True
                if count > 0:
                    empty_since = None
                else:
                    if empty_since is None:
                        empty_since = now
                        log(f"server is empty, hibernating in {self.timeout}s "
                            "if nobody joins")
                    elif now - empty_since >= self.timeout:
                        self.stop_server(f"empty for {self.timeout}s")
                        return
            time.sleep(self.poll_seconds)

    # ---------- console ----------
    def console_thread(self):
        for line in sys.stdin:
            text = line.strip()
            if not text:
                continue
            with self.lock:
                child = self.child
            if child and child.poll() is None:
                try:
                    child.stdin.write((text + "\n").encode())
                    child.stdin.flush()
                except (OSError, ValueError):
                    pass
            elif text.lower() in ("start", "wake"):
                log("manual wake from console")
                self.manual_wake.set()
            else:
                log("server is hibernating, type 'start' to wake it")

    def run(self):
        log(self.config_summary())
        threading.Thread(target=self.console_thread, daemon=True).start()

        def on_signal(signum, frame):
            self.stopping = True
            log("panel stop received")
            self.stop_server("panel stop")
            sys.exit(0)

        signal.signal(signal.SIGTERM, on_signal)
        signal.signal(signal.SIGINT, on_signal)

        while not self.stopping:
            self.sleep_until_wake()
            if self.stopping:
                break
            # Give the sockets a moment to fully release the port
            time.sleep(0.5)
            with self.lock:
                self.start_server()
            self._proxy_pending_post()
            self.run_awake()
            with self.lock:
                self.child = None
            if not self.stopping:
                log("going back to hibernation")
                time.sleep(2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--timeout", type=int, default=120,
                        help="empty seconds before hibernating")
    parser.add_argument("--kill-time", type=int, default=30)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        parser.error("no server command given after --")
    Wrapper(args, command).run()


if __name__ == "__main__":
    main()
