#!/usr/bin/env python3
"""honeypot.py - low-interaction, multithreaded TCP honeypot (standard library only).

Main thread            starts one listener thread per port, then waits.
Listener thread        socket() -> bind() -> listen() -> accept() in a loop.
Client thread          one per connection: banner, recv(), JSON event, close().

It never runs, opens or interprets anything a client sends. It only stores a
short, cleaned copy of the text.

Practice on your own laptop (no administrator rights needed):
    python3 honeypot.py --dev
Real ports, in the honeypot VM (started by systemd):
    honeypot.py --log /var/log/honeypot/events.json --cert ... --key ...
"""
import argparse
import json
import math
import re
import signal
import socket
import ssl
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

BACKLOG = 50            # connections the kernel may queue before accept()
MAX_CLIENTS = 100       # client threads allowed at the same time
CLIENT_TIMEOUT = 30.0   # seconds before a silent client is disconnected
MAX_RECV = 4096         # bytes read from one client, at most
MAX_LOGGED = 512        # characters of client text kept in the log

REAL_PORTS = {"ftp": 21, "ssh": 22, "http": 80, "https": 443}
DEV_PORTS = {"ftp": 2121, "ssh": 2222, "http": 8080, "https": 8443}

BANNERS = {
    "ftp": b"220 FTP server ready\r\n",
    "ssh": b"SSH-2.0-OpenSSH_8.9p1 Ubuntu-3ubuntu0.10\r\n",
}
HTTP_BODY = b"<html><body><h1>It works!</h1></body></html>\n"
HTTP_REPLY = (
    b"HTTP/1.1 200 OK\r\nServer: Apache\r\nContent-Type: text/html\r\n"
    b"Content-Length: " + str(len(HTTP_BODY)).encode() + b"\r\nConnection: close\r\n\r\n" + HTTP_BODY
)

# Anything that looks like a secret is replaced before it reaches the log.
REDACTIONS = [
    (re.compile(r"(?im)^(PASS\s+).*$"), r"\1[removed]"),
    (re.compile(r"(?im)^((?:proxy-)?authorization:|cookie:).*$"), r"\1 [removed]"),
    (re.compile(r"(?i)((?:password|passwd|pwd|token|secret)=)[^&\s]*"), r"\1[removed]"),
]


class JsonLog:
    """One JSON object per line. The lock stops two threads mixing their lines."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.touch()           # create it now, so other tools can already open it
        self.lock = threading.Lock()

    def write(self, event):
        line = json.dumps(event, ensure_ascii=True) + "\n"
        with self.lock:
            with open(self.path, "a", encoding="utf-8") as handle:
                handle.write(line)


def clean(raw):
    text = raw.decode("utf-8", errors="replace")
    for pattern, replacement in REDACTIONS:
        text = pattern.sub(replacement, text)
    text = text.replace("\r\n", "\n").strip()
    # keep printable characters and line breaks only
    text = "".join(c if c.isprintable() or c == "\n" else "." for c in text)
    return text[:MAX_LOGGED]


def receive(conn, end_marker, deadline):
    """Read until end_marker, MAX_RECV bytes, the client closing, or the deadline."""
    data = b""
    while len(data) < MAX_RECV and end_marker not in data:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise socket.timeout
        conn.settimeout(remaining)
        chunk = conn.recv(min(1024, MAX_RECV - len(data)))
        if not chunk:           # the client closed its side
            break
        data += chunk
    return data


class Honeypot:
    def __init__(self, ports, log, bind="0.0.0.0", tls=None, timeout=CLIENT_TIMEOUT, per_ip=0):
        self.ports, self.log, self.bind = ports, log, bind
        self.tls, self.timeout = tls, timeout
        self.slots = threading.BoundedSemaphore(MAX_CLIENTS)
        self.per_ip = per_ip
        self.active = {}
        self.active_lock = threading.Lock()
        self.stopping = threading.Event()
        self.listeners = []

    def reserve(self, ip):
        with self.active_lock:
            count = self.active.get(ip, 0)
            if self.per_ip and count >= self.per_ip:
                return False
            if not self.slots.acquire(blocking=False):
                return False
            self.active[ip] = count + 1
            return True

    def release(self, ip):
        with self.active_lock:
            self.active[ip] -= 1
            if not self.active[ip]:
                del self.active[ip]
            self.slots.release()

    # ---- one thread per client -------------------------------------------
    def handle(self, conn, address, service, port):
        started = time.monotonic()
        deadline = started + self.timeout
        data, outcome = b"", "ok"
        try:
            conn.settimeout(self.timeout)
            if service == "https" and self.tls:
                # The TLS handshake happens here, so a slow client cannot
                # hold up accept() in the listener thread.
                conn = self.tls.wrap_socket(conn, server_side=True)
            if service in BANNERS:
                conn.sendall(BANNERS[service])
                data = receive(conn, b"\n", deadline)
                if service == "ftp" and data:
                    conn.sendall(b"530 Login incorrect.\r\n")
            else:
                data = receive(conn, b"\r\n\r\n", deadline)
                if data:
                    conn.sendall(HTTP_REPLY)
        except socket.timeout:
            outcome = "timeout"
        except ssl.SSLError:
            outcome = "tls_error"
        except OSError:
            outcome = "connection_error"
        finally:
            try:
                conn.close()
                self.log.write({
                    "timestamp": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                    "remote_ip": address[0],
                    "remote_port": address[1],
                    "local_port": port,
                    "service": service,
                    "data": clean(data),
                    "outcome": outcome,
                    "duration_ms": int((time.monotonic() - started) * 1000),
                    "thread": threading.current_thread().name,
                    "honeypot": "lab-honeypot",
                })
                print(f"[{service}] {address[0]}:{address[1]} -> {port} {outcome}", flush=True)
            except OSError as exc:
                print(f"Client cleanup or logging failed: {exc}", file=sys.stderr)
            finally:
                self.release(address[0])


    # ---- one thread per port ---------------------------------------------
    def listen(self, server, service, port):
        while not self.stopping.is_set():
            try:
                conn, address = server.accept()     # waits here for the next client
            except OSError:
                break                               # the socket was closed: we are stopping
            if not self.reserve(address[0]):
                conn.close()
                continue
            try:
                threading.Thread(
                    target=self.handle, args=(conn, address, service, port),
                    name=f"client-{service}-{address[1]}", daemon=False,
                ).start()
            except RuntimeError as exc:
                self.release(address[0])
                conn.close()
                print(f"Cannot start worker: {exc}", file=sys.stderr)
            # The loop goes straight back to accept() while that thread works.

    def start(self):
        for service, port in self.ports.items():
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)   # IPv4, TCP
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                server.bind((self.bind, port))
            except OSError as exc:
                sys.exit(f"Cannot use port {port} ({service}): {exc.strerror}")
            port = server.getsockname()[1]
            server.listen(BACKLOG)
            self.listeners.append(server)
            threading.Thread(target=self.listen, args=(server, service, port),
                             name=f"listen-{service}", daemon=True).start()
            print(f"Listening on {self.bind}:{port} ({service})", flush=True)

    def stop(self):
        self.stopping.set()
        for server in self.listeners:
            try:
                server.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            server.close()


def parse_args():
    parser = argparse.ArgumentParser(description="Lab TCP honeypot")
    parser.add_argument("--dev", action="store_true", help="use ports 2121, 2222, 8080, 8443")
    parser.add_argument("--bind", help="address to listen on")
    parser.add_argument("--log", default="events.json", help="JSON log file")
    parser.add_argument("--cert", help="certificate file for HTTPS")
    parser.add_argument("--key", help="private key file for HTTPS")
    parser.add_argument("--timeout", type=float, default=CLIENT_TIMEOUT)
    parser.add_argument("--per-ip", type=int, default=0,
                        help="concurrent clients per address across ports (0 disables)")
    args = parser.parse_args()
    if args.per_ip < 0 or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("per-ip must be nonnegative and timeout must be positive and finite")
    if bool(args.cert) != bool(args.key):
        parser.error("provide both --cert and --key")
    return args


def main():
    args = parse_args()
    tls = None
    if args.cert and args.key:
        tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        tls.load_cert_chain(args.cert, args.key)
    ports = DEV_PORTS if args.dev else REAL_PORTS
    bind = args.bind or ("127.0.0.1" if args.dev else "0.0.0.0")
    pot = Honeypot(ports, JsonLog(args.log), bind, tls, args.timeout, args.per_ip)
    finished = threading.Event()
    signal.signal(signal.SIGINT, lambda *_: finished.set())
    signal.signal(signal.SIGTERM, lambda *_: finished.set())
    pot.start()
    print(f"Honeypot ready, writing to {args.log}. Press Ctrl+C to stop.", flush=True)
    while not finished.wait(0.5):
        pass
    pot.stop()
    print("Honeypot stopped.", flush=True)


if __name__ == "__main__":
    main()
