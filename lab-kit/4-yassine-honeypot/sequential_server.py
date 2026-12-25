#!/usr/bin/env python3
"""sequential_server.py - the WRONG way, kept for comparison.

Same fake FTP banner as the honeypot, but with no threads: the server cannot
return to accept() until the current client has finished.
Run:  python3 sequential_server.py        (listens on 127.0.0.1:2199)
"""
import socket

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("127.0.0.1", 2199))
server.listen(50)
print("Sequential server on 127.0.0.1:2199. Press Ctrl+C to stop.", flush=True)
try:
    while True:
        conn, address = server.accept()
        with conn:
            conn.settimeout(30)
            try:
                conn.sendall(b"220 FTP server ready\r\n")
                conn.recv(1024)         # everybody else waits while this client is silent
            except OSError:
                pass
        print("finished with", address, flush=True)
except KeyboardInterrupt:
    server.close()
