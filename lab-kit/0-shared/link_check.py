#!/usr/bin/env python3
"""link_check.py - is this VM plugged into the right wire, and only that one?

Run it in each Linux VM after you connect the computers:
    sudo python3 link_check.py dmz       (web, mail, honeypot)
    sudo python3 link_check.py lan       (Ubuntu workstation, Wazuh)

It asks "who has this address?" (ARP) directly on the cable. ARP never crosses a
router, so a machine of the OTHER zone must stay silent. If it answers, the two
zones share a wire and the firewall can be bypassed. It changes nothing.
"""
import fcntl
import os
import socket
import struct
import subprocess
import sys
import time

ZONES = {
    "dmz": {"net": "172.16.0.", "gateway": "172.16.0.1",
            "team": {"web": "172.16.0.10", "honeypot": "172.16.0.11", "mail": "172.16.0.12"}},
    "lan": {"net": "192.168.50.", "gateway": "192.168.50.1",
            "team": {"windows-ws": "192.168.50.20", "ubuntu-ws": "192.168.50.30", "wazuh": "192.168.50.50"}},
}
NTP_EPOCH = 2208988800
results = {"PASS": 0, "FAIL": 0, "NOTE": 0}


def say(kind, text):
    results[kind] += 1
    print(f"{kind}  {text}")


def run(*command):
    return subprocess.run(command, capture_output=True, text=True).stdout


def lab_interface(prefix):
    for line in run("ip", "-4", "-o", "address").splitlines():
        parts = line.split()
        if parts[3].startswith(prefix):
            return parts[1], parts[3].split("/")[0]
    return None, None


def who_has(interface, target, wait=1.5):
    """Send an ARP probe and return the set of hardware addresses that answer."""
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(0x0806)) as sock:
        sock.bind((interface, 0))
        info = fcntl.ioctl(sock.fileno(), 0x8927, struct.pack("256s", interface.encode()[:15]))
        mac = info[18:24]
        # sender address 0.0.0.0 = a probe: machines answer it whatever their network is
        arp = struct.pack("!HHBBH", 1, 0x0800, 6, 4, 1) + mac + bytes(4) + bytes(6) + socket.inet_aton(target)
        frame = (b"\xff" * 6 + mac + b"\x08\x06" + arp).ljust(60, b"\0")
        answers, end = set(), time.monotonic() + wait
        sock.send(frame)
        while (left := end - time.monotonic()) > 0:
            sock.settimeout(left)
            try:
                reply = sock.recv(128)
            except socket.timeout:
                break
            if reply[20:22] == b"\x00\x02" and reply[28:32] == socket.inet_aton(target):
                answers.add(reply[22:28].hex(":"))
        return answers


def clock_offset(server):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(3)
        before = time.time()
        sock.sendto(b"\x23" + 47 * b"\0", (server, 123))
        reply = sock.recv(256)
        after = time.time()
    seconds, fraction = struct.unpack("!II", reply[40:48])
    return seconds - NTP_EPOCH + fraction / 2**32 - (before + after) / 2


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ZONES:
        sys.exit(__doc__)
    if os.geteuid() != 0:
        sys.exit("Run it with sudo.")
    name = sys.argv[1]
    zone, other = ZONES[name], ZONES["lan" if name == "dmz" else "dmz"]
    print(f"Zone {name.upper()}   machine {socket.gethostname()}   {time.strftime('%Y-%m-%d %H:%M:%S')}")

    interface, address = lab_interface(zone["net"])
    if not interface:
        say("FAIL", f"no address starting with {zone['net']} - check the network settings of this VM")
        return 1
    say("PASS", f"lab address {address} on {interface}")

    routes = [line for line in run("ip", "-4", "route", "show", "default").splitlines() if line.strip()]
    if len(routes) == 1 and f"via {zone['gateway']} " in routes[0] + " ":
        say("PASS", f"the only way out is pfSense, {zone['gateway']}")
    else:
        say("FAIL", "wrong or extra way out - is Adapter 2 (NAT) still on?  " + " | ".join(routes or ["no default route"]))

    found = who_has(interface, zone["gateway"])
    if len(found) == 1:
        say("PASS", f"pfSense answers on this wire ({found.pop()})")
    elif found:
        say("FAIL", f"TWO machines claim to be pfSense: {', '.join(sorted(found))} - switch one off")
    else:
        say("FAIL", "pfSense does not answer - cable, switch, Bridged Adapter setting, or pfSense is off")

    for host, target in zone["team"].items():
        if target == address:
            continue
        found = who_has(interface, target)
        if len(found) == 1:
            say("PASS", f"{host} ({target}) answers on this wire")
        elif found:
            say("FAIL", f"two machines use {target}: {', '.join(sorted(found))}")
        else:
            say("NOTE", f"{host} ({target}) is silent - fine if that VM is off")

    # pfSense's address in the other zone is not tested: a router may answer for
    # all of its own addresses, and that would be harmless.
    leaks = [f"{host} {ip}" for host, ip in other["team"].items() if who_has(interface, ip, 0.8)]
    if leaks:
        say("FAIL", "THE ZONES ARE MIXED. On this wire I can also reach: " + ", ".join(leaks))
    else:
        say("PASS", "no machine of the other zone answers here (they must be switched on for this to prove anything)")

    try:
        offset = clock_offset(zone["gateway"])
        say("PASS" if abs(offset) < 2 else "FAIL", f"clock differs from pfSense by {offset:+.2f} s")
    except OSError:
        say("NOTE", "pfSense gave no time answer (Services > NTP)")

    print(f"\n{results['PASS']} passed, {results['FAIL']} failed, {results['NOTE']} notes")
    return 1 if results["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
