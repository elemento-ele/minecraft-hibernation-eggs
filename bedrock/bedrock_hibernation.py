#!/usr/bin/env python3
"""Bedrock hibernation wrapper for Pterodactyl eggs.

MSH only speaks the Java (TCP) protocol, so Bedrock needs its own wrapper.
This one speaks just enough RakNet (UDP) to:
  - answer server-list pings while sleeping ("Hibernating - join to wake")
  - detect a real join attempt (Open Connection Request) and start the server
  - hand the port over to the real server (same allocation port)
  - watch the player count in the server's own pong replies
  - stop the server cleanly after it stays empty, then sleep again

Usage:
  python3 bedrock_hibernation.py --port 19132 --timeout 120 -- ./bedrock_server

Console commands typed in the panel are forwarded to the server while it is
awake. While sleeping, typing "start" wakes it manually.
Stdlib only. Python 3.8+.
"""
import argparse
import os
import random
import signal
import socket
import struct
import subprocess
import sys
import threading
import time

MAGIC = bytes.fromhex("00ffff00fefefefefdfdfdfd12345678")
PONG_FILE = ".hibernation-pong.txt"

UNCONNECTED_PING = 0x01
UNCONNECTED_PONG = 0x1C
OPEN_CONN_REQ_1 = 0x05
OPEN_CONN_REQ_2 = 0x07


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
        self.child = None
        self.stopping = False
        self.lock = threading.Lock()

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

    def sleep_until_wake(self):
        """Listen on the game port. Return when a join attempt arrives."""
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("0.0.0.0", self.port))
        sock.settimeout(1.0)
        log(f"server is hibernating, listening for joins on UDP {self.port}")
        log("listening for new clients")  # panel "done" marker
        try:
            while not self.stopping:
                try:
                    data, addr = sock.recvfrom(2048)
                except socket.timeout:
                    continue
                except OSError:
                    continue
                if not data:
                    continue
                if data[0] == UNCONNECTED_PING and len(data) >= 33:
                    timestamp = struct.unpack(">q", data[1:9])[0]
                    try:
                        sock.sendto(build_pong(timestamp, self.guid,
                                               self.sleeping_pong_string()), addr)
                    except OSError:
                        pass
                elif data[0] in (OPEN_CONN_REQ_1, OPEN_CONN_REQ_2):
                    # Real join attempt. Do not answer: the client keeps
                    # retrying, and once the real server binds this port its
                    # retry lands there. Slow boots may need one rejoin.
                    log(f"join attempt from {addr[0]}, waking server...")
                    return
        finally:
            sock.close()

    # ---------- awake side ----------
    def ping_server(self):
        """Ask the running server for its pong. Return player count or None."""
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
            time.sleep(10)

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
                # Wake by sending ourselves a join packet
                try:
                    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    s.sendto(bytes([OPEN_CONN_REQ_1]) + MAGIC + b"\x0b",
                             ("127.0.0.1", self.port))
                    s.close()
                except OSError:
                    pass
            else:
                log("server is hibernating, type 'start' to wake it")

    def run(self):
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
            # Give the socket a moment to fully release the port
            time.sleep(0.5)
            with self.lock:
                self.start_server()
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
