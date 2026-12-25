#!/usr/bin/env python3
"""standin.py - pretend to be the machines your teammates have not delivered yet.

Give this VM the addresses first, on a Kali copy:
    sudo bash kali-network.sh standin-dmz
    sudo python3 standin.py dmz

In the LAN: standin-lan, then "lan". It accepts a connection, says hello and closes. Stop it with Ctrl+C.
"""
import socket
import sys
import threading

PORTS = {
    "dmz": {"172.16.0.10": [22, 80, 443], "172.16.0.11": [21, 22, 80, 443], "172.16.0.12": [25, 143]},
    "lan": {"192.168.50.50": [22, 443, 1514, 1515], "192.168.50.30": [22]},
}


def serve(server, name):
    while True:
        conn, address = server.accept()
        print(f"{name}  <-  {address[0]}", flush=True)
        try:
            conn.sendall(f"stand-in for {name}\r\n".encode())
        except OSError:
            pass
        conn.close()


if len(sys.argv) != 2 or sys.argv[1] not in PORTS:
    sys.exit(__doc__)
for host, ports in PORTS[sys.argv[1]].items():
    for port in ports:
        try:
            server = socket.create_server((host, port))
        except OSError as exc:
            sys.exit(f"Cannot open {host}:{port} - {exc.strerror}. Did you add the address and use sudo?")
        threading.Thread(target=serve, args=(server, f"{host}:{port}"), daemon=True).start()
print(f"Stand-in for the {sys.argv[1].upper()} is running. Ctrl+C to stop.", flush=True)
try:
    threading.Event().wait()
except KeyboardInterrupt:
    print("Stopped.")
