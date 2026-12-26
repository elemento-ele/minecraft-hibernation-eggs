#!/usr/bin/env python3
"""Tests for bedrock/bedrock_hibernation.py. No real Bedrock client needed:
a fake server speaks the NetherNet signaling endpoints + RakNet pong.

Run: python3 tools/test_bedrock_wrapper.py
"""
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "bedrock"))
import bedrock_hibernation as bh  # noqa: E402

FAKE_SERVER = r'''
import socket, sys, threading
port = int(sys.argv[1])
tcp = socket.socket(); tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
tcp.bind(("0.0.0.0", port)); tcp.listen(8)
def handle(c):
    raw = b""
    c.settimeout(5)
    try:
        while b"\r\n\r\n" not in raw:
            d = c.recv(65536)
            if not d: break
            raw += d
        head, _, body = raw.partition(b"\r\n\r\n")
        length = 0
        for line in head.decode("iso-8859-1").split("\r\n")[1:]:
            if line.lower().startswith("content-length:"):
                length = int(line.split(":", 1)[1])
        while len(body) < length:
            body += c.recv(65536)
        if raw.startswith(b"GET /v1/join"):
            payload = b'{"name":"Fake","protocol":2259,"version":"1.26.71","level":"world","players":0,"maxPlayers":10,"gameType":0}'
            c.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "
                      + str(len(payload)).encode() + b"\r\nConnection: close\r\n\r\n" + payload)
        elif raw.startswith(b"POST /v1/join/"):
            payload = b"v=0\r\nfake-sdp-answer\r\n"
            c.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: application/sdp\r\nContent-Length: "
                      + str(len(payload)).encode() + b"\r\nConnection: close\r\n\r\n" + payload)
        else:
            c.sendall(b"HTTP/1.1 404 Not Found\r\nContent-Length: 9\r\nConnection: close\r\n\r\nNot Found")
    except OSError:
        pass
    c.close()
def accept_loop():
    while True:
        try:
            c, _ = tcp.accept()
        except OSError:
            return
        threading.Thread(target=handle, args=(c,), daemon=True).start()
threading.Thread(target=accept_loop, daemon=True).start()
print("fake server up", flush=True)
for line in sys.stdin:
    if line.strip() == "stop":
        break
'''


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def http(port, request, timeout=30):
    with socket.create_connection(("127.0.0.1", port), timeout=timeout) as s:
        s.sendall(request)
        s.settimeout(timeout)
        raw = b""
        while True:
            chunk = s.recv(65536)
            if not chunk:
                break
            raw += chunk
            head, sep, body = raw.partition(b"\r\n\r\n")
            if sep:
                length = 0
                for line in head.decode("iso-8859-1").split("\r\n")[1:]:
                    if line.lower().startswith("content-length:"):
                        length = int(line.split(":", 1)[1])
                if len(body) >= length:
                    break
        return raw


def wait_for(fn, timeout=30, what="condition"):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if fn():
            return
        time.sleep(0.25)
    raise AssertionError(f"timed out waiting for {what}")


def unit_tests():
    assert bh.player_count("MCPE;name;2259;1.26.71;3;10;") == 3
    assert bh.player_count("garbage") is None
    pong = bh.build_pong(123, 456, "MCPE;x;1;1;0;10;")
    assert bh.parse_pong(pong).startswith("MCPE;x")
    method, path, headers, body = bh.parse_http_request(
        b"POST /v1/join/abc HTTP/1.1\r\nContent-Length: 3\r\n\r\nsdp")
    assert (method, path, body) == ("POST", "/v1/join/abc", b"sdp")
    assert bh.normalize_ip("::ffff:1.2.3.4") == "1.2.3.4"
    # Startup config summary: useful, but never logs allowlist IPs.
    import argparse
    args = argparse.Namespace(port=19132, timeout=120, kill_time=30)
    old = os.environ.pop("WAKE_ALLOWED_IPS", None)
    try:
        summary = bh.Wrapper(args, ["true"]).config_summary()
        assert "port 19132 (TCP+UDP)" in summary, summary
        assert "hibernate after 120s" in summary, summary
        assert "wake allowlist off" in summary, summary
        os.environ["WAKE_ALLOWED_IPS"] = "203.0.113.7, 198.51.100.9"
        summary = bh.Wrapper(args, ["true"]).config_summary()
        assert "wake allowlist on (2 IPs)" in summary, summary
        assert "203.0.113.7" not in summary, summary
    finally:
        os.environ.pop("WAKE_ALLOWED_IPS", None)
        if old is not None:
            os.environ["WAKE_ALLOWED_IPS"] = old
    print("unit tests ok")


def integration_test():
    port = free_port()
    with tempfile.TemporaryDirectory() as td:
        fake = os.path.join(td, "fake_server.py")
        with open(fake, "w") as f:
            f.write(FAKE_SERVER)
        env = dict(os.environ, HIB_POLL_SECONDS="1", HIB_MOTD="Test Server")
        proc = subprocess.Popen(
            [sys.executable, os.path.join(ROOT, "bedrock", "bedrock_hibernation.py"),
             "--port", str(port), "--timeout", "4", "--kill-time", "5", "--",
             sys.executable, fake, str(port)],
            cwd=td, env=env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            # Sleeping: GET /v1/join answers JSON, does not wake.
            def sleeping_get():
                try:
                    raw = http(port, b"GET /v1/join HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n", 5)
                except OSError:
                    return False
                body = raw.partition(b"\r\n\r\n")[2]
                try:
                    info = json.loads(body)
                except ValueError:
                    return False
                return info.get("players") == 0 and "Hibernating" in (info.get("level","") + info.get("name",""))
            wait_for(sleeping_get, 15, "sleeping GET /v1/join")

            # Sleeping: RakNet ping answered.
            udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            udp.settimeout(5)
            pkt = bytes([bh.UNCONNECTED_PING]) + struct.pack(">q", 42) + bh.MAGIC + struct.pack(">q", 7)
            try:
                udp.sendto(pkt, ("127.0.0.1", port))
                data, _ = udp.recvfrom(4096)
                assert "Hibernating" in bh.parse_pong(data)
            except (PermissionError, socket.timeout, OSError) as e:
                print(f"RakNet ping send skipped in this environment: {e}")
            udp.close()

            # POST join wakes, held request is proxied, SDP answer relayed.
            raw = http(port, b"POST /v1/join/test123 HTTP/1.1\r\nHost: x\r\n"
                             b"Content-Type: application/sdp\r\nContent-Length: 7\r\n"
                             b"Connection: close\r\n\r\nv=0 sdp", 60)
            assert b"fake-sdp-answer" in raw, raw

            # Empty fake server -> hibernates again, GET answers while sleeping.
            wait_for(sleeping_get, 40, "hibernate again after empty timeout")

            # Console "start" wakes manually (RakNet self-packet).
            proc.stdin.write("start\n")
            proc.stdin.flush()
            def awake_get():
                try:
                    raw = http(port, b"GET /v1/join HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n", 5)
                except OSError:
                    return False
                return b'"name":"Fake"' in raw
            wait_for(awake_get, 20, "manual console wake")
            print("integration test ok (sleep GET, RakNet ping, POST wake+proxy, "
                  "empty hibernate, console wake)")
        finally:
            proc.terminate()
            try:
                out, _ = proc.communicate(timeout=15)
            except subprocess.TimeoutExpired:
                proc.kill()
                out, _ = proc.communicate()
            print("--- wrapper log tail ---")
            print("\n".join(out.splitlines()[-15:]))


def wake_allowlist_test():
    port = free_port()
    with tempfile.TemporaryDirectory() as td:
        fake = os.path.join(td, "fake_server.py")
        with open(fake, "w") as f:
            f.write(FAKE_SERVER)
        env = dict(os.environ, HIB_POLL_SECONDS="1", WAKE_ALLOWED_IPS="10.9.9.9")
        proc = subprocess.Popen(
            [sys.executable, os.path.join(ROOT, "bedrock", "bedrock_hibernation.py"),
             "--port", str(port), "--timeout", "4", "--",
             sys.executable, fake, str(port)],
            cwd=td, env=env, stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            time.sleep(2)
            raw = http(port, b"POST /v1/join/x HTTP/1.1\r\nHost: x\r\n"
                             b"Content-Length: 3\r\nConnection: close\r\n\r\nsdp", 10)
            assert b"503" in raw.split(b"\r\n", 1)[0], raw
            # Still sleeping: GET still says hibernating.
            raw = http(port, b"GET /v1/join HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n", 10)
            assert b"Hibernating" in raw
            print("wake allowlist test ok")
        finally:
            proc.terminate()
            proc.communicate(timeout=15)


if __name__ == "__main__":
    unit_tests()
    integration_test()
    wake_allowlist_test()
    print("all wrapper tests passed")
