#!/usr/bin/env python3
"""multi_client_test.py - prove that one silent client does not block the others.

    python3 multi_client_test.py 127.0.0.1 2121              (honeypot, --dev)
    python3 multi_client_test.py 127.0.0.1 2199              (sequential server)
    python3 multi_client_test.py 127.0.0.1 2121 --clients 50 --log events.json

Client 0 connects and stays silent for a few seconds. The others connect right
after it. We measure how long each one waits for its banner.
Use it on an FTP or SSH port: those send a banner first.
"""
import argparse
import json
import os
import socket
import statistics
import sys
import threading
import time

parser = argparse.ArgumentParser()
parser.add_argument("host")
parser.add_argument("port", type=int)
parser.add_argument("--clients", type=int, default=5)
parser.add_argument("--silent", type=float, default=5.0, help="seconds client 0 stays silent")
parser.add_argument("--log", help="honeypot log, to check one valid event per connection")
args = parser.parse_args()

waits, errors, lock = {}, [], threading.Lock()


def client(number, silent=0.0):
    try:
        start = time.monotonic()
        with socket.create_connection((args.host, args.port), timeout=40) as conn:
            banner = conn.recv(1024)
            waited = time.monotonic() - start
            if not banner:
                raise OSError("no banner")
            with lock:
                waits[number] = waited
            time.sleep(silent)
            conn.sendall(f"USER test-client-{number}\r\n".encode())
            conn.settimeout(5)
            conn.recv(1024)
    except OSError as exc:
        with lock:
            errors.append(f"client {number}: {exc}")


def count_events():
    if not os.path.exists(args.log):
        return 0
    with open(args.log, encoding="utf-8") as handle:
        return sum(1 for line in handle if json.loads(line)["local_port"] == args.port)


before = count_events() if args.log else 0
threads = [threading.Thread(target=client, args=(0, args.silent))]
threads[0].start()
time.sleep(0.5)                             # make sure client 0 is in first
for n in range(1, args.clients):
    threads.append(threading.Thread(target=client, args=(n,)))
    threads[-1].start()
for thread in threads:
    thread.join()

for number in sorted(waits)[:10]:
    note = "  (stays silent)" if number == 0 else ""
    print(f"client {number:3}: banner after {waits[number] * 1000:8.1f} ms{note}")
if len(waits) > 10:
    print(f"... and {len(waits) - 10} more")
others = [w for n, w in waits.items() if n]
ok = not errors and len(waits) == args.clients
if others:
    print(f"\nOther clients: median {statistics.median(others) * 1000:.1f} ms, slowest {max(others) * 1000:.1f} ms")
    if max(others) < 1:
        print("RESULT: concurrent. Nobody waited for the silent client.")
    else:
        print("RESULT: sequential. The others waited for the silent client.")
for line in errors:
    print("ERROR", line)
if args.log:
    time.sleep(1)
    added = count_events() - before
    print(f"Events added to the log: {added} for {args.clients} connections")
    ok = ok and added == args.clients
sys.exit(0 if ok else 1)
