#!/usr/bin/env python3
"""zone_test.py - check the lab firewall from ONE zone.

Usage:  python3 zone_test.py wan      (run on Kali, 10.0.0.5)
        python3 zone_test.py lan      (run on a workstation, 192.168.50.x)
        python3 zone_test.py dmz      (run on a DMZ server, 172.16.0.x)

It only opens and closes TCP connections to the lab addresses listed below.
OPEN    = something answered            REFUSED = the machine answered "no service here"
TIMEOUT = no answer at all, which is what a pfSense "Block" rule looks like
"""
import socket
import sys
from datetime import datetime

WEB, HONEYPOT, MAIL = "172.16.0.10", "172.16.0.11", "172.16.0.12"
WAZUH, UBUNTU_WS = "192.168.50.50", "192.168.50.30"

# (target, port, what we expect, why)
TESTS = {
    "wan": [
        (WEB, 80, "OPEN", "published web server, HTTP"),
        (WEB, 443, "OPEN", "published web server, HTTPS"),
        (MAIL, 25, "OPEN", "published mail server, SMTP"),
        (MAIL, 143, "OPEN", "published mail server, IMAP"),
        (HONEYPOT, 22, "OPEN", "published honeypot, fake SSH"),
        (HONEYPOT, 80, "TIMEOUT", "honeypot web port is not published to WAN"),
        (WEB, 22, "TIMEOUT", "web server admin SSH is not published"),
        (WAZUH, 443, "TIMEOUT", "WAN to LAN is blocked (Wazuh dashboard)"),
        (WAZUH, 1514, "TIMEOUT", "WAN to LAN is blocked (Wazuh agent port)"),
    ],
    "lan": [
        (WEB, 80, "OPEN", "LAN may use the web server, HTTP"),
        (WEB, 443, "OPEN", "LAN may use the web server, HTTPS"),
        (MAIL, 25, "OPEN", "LAN may send through the lab mail server"),
        (MAIL, 143, "OPEN", "LAN may read mail"),
        (HONEYPOT, 22, "TIMEOUT", "other LAN to DMZ traffic is blocked"),
        (WEB, 22, "TIMEOUT", "other LAN to DMZ traffic is blocked"),
        ("1.1.1.1", 443, "OPEN", "LAN may reach the Internet"),
        ("1.1.1.1", 25, "TIMEOUT", "direct outbound SMTP is blocked"),
    ],
    "dmz": [
        (WAZUH, 1514, "OPEN", "the one exception: Wazuh agent traffic"),
        (WAZUH, 1515, "OPEN", "the one exception: Wazuh agent enrolment"),
        (WAZUH, 443, "TIMEOUT", "DMZ to LAN is blocked (dashboard)"),
        (WAZUH, 22, "TIMEOUT", "DMZ to LAN is blocked (SSH)"),
        (UBUNTU_WS, 22, "TIMEOUT", "DMZ to LAN is blocked (workstation)"),
        ("172.16.0.1", 443, "TIMEOUT", "DMZ cannot open the pfSense admin page"),
        ("1.1.1.1", 443, "OPEN", "DMZ may fetch updates over HTTPS"),
        ("1.1.1.1", 25, "TIMEOUT", "DMZ cannot send mail to the outside"),
    ],
}


def probe(host, port, timeout=4.0):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return "OPEN"
    except ConnectionRefusedError:
        return "REFUSED"
    except (socket.timeout, TimeoutError):
        return "TIMEOUT"
    except OSError as exc:
        return f"ERROR ({exc.strerror or exc})"


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in TESTS:
        print(__doc__)
        return 2
    zone = sys.argv[1]
    print(f"Zone: {zone.upper()}   machine: {socket.gethostname()}   {datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"{'RESULT':7} {'TARGET':20} {'EXPECTED':9} {'GOT':9} WHY")
    failures = 0
    for host, port, expected, why in TESTS[zone]:
        got = probe(host, port)
        ok = got == expected
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL':7} {host + ':' + str(port):20} {expected:9} {got:9} {why}")
    print(f"\n{len(TESTS[zone]) - failures} of {len(TESTS[zone])} checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
