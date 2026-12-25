#!/usr/bin/env python3
"""marker.py - harmless stand-in for the malware step of the original report.

It sends five FIXED, made-up events to the lab web server so the team can check
that the monitoring tools see them. It reads nothing from this computer: no
keyboard, no files, no accounts, no user names. It never starts by itself.

Run it by hand on the Ubuntu workstation:   python3 marker.py
"""
import sys
import time
import urllib.parse
import urllib.request

SERVER = "172.16.0.10"          # lab web server, the only allowed destination
MARKER = "SIM-TEST-001"
EVENTS = [
    "fictional-start",
    "fictional-host-inventory",
    "fictional-note-1",
    "fictional-note-2",
    "fictional-end",
]


def main():
    print(__doc__)
    if input(f"Send {len(EVENTS)} fictional events to {SERVER}? Type YES: ").strip() != "YES":
        print("Nothing was sent.")
        return 1
    # ProxyHandler({}) = ignore any proxy, so the traffic stays inside the lab
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for number, event in enumerate(EVENTS, 1):
        query = urllib.parse.urlencode({"id": MARKER, "seq": number, "event": event})
        url = f"http://{SERVER}/marker/ok.txt?{query}"
        with opener.open(url, timeout=5) as reply:
            print(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {reply.status}  {url}")
        time.sleep(2)
    print("Done. Now look for", MARKER, "in Apache, Suricata and Wazuh.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
