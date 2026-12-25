# Lab reference

## Objectives

- Separate untrusted, public-facing and internal machines, and enforce the separation with a firewall.
- Publish only the services each zone needs: web, mail and a honeypot.
- Detect activity with a network IDS, host logs and file integrity monitoring, collected in one SIEM.
- Practise TCP socket programming and concurrency by writing a multithreaded honeypot.
- Run a controlled phishing-style scenario and check what was blocked and what was noticed.

## Zones and addresses

| Zone | Machine | Address | Role |
|---|---|---|---|
| WAN `10.0.0.0/24` | Kali | `10.0.0.5` | Plays the outside attacker |
| | pfSense | `10.0.0.2` | WAN side of the firewall |
| DMZ `172.16.0.0/24` | pfSense | `172.16.0.1` | Gateway, DNS, time |
| | `web.lab.test` | `172.16.0.10` | Apache, HTTP and HTTPS |
| | `honeypot.lab.test` | `172.16.0.11` | Python honeypot |
| | `mail.lab.test` | `172.16.0.12` | Postfix, Dovecot, webmail |
| LAN `192.168.50.0/24` | pfSense | `192.168.50.1` | Gateway, DNS, time |
| | Admin VM | `192.168.50.10` | Firewall administration |
| | `windows-ws` | `192.168.50.20` | Monitored workstation |
| | `ubuntu-ws` | `192.168.50.30` | Simulated user "Alice" |
| | `wazuh.lab.test` | `192.168.50.50` | SIEM manager, indexer, dashboard |

## Repository structure

```text
.
├── README.md
├── Makefile               # Local checks and demos
├── tests/                 # Loopback and sample-data tests
├── .github/workflows/     # Continuous integration
├── SECURITY.md
├── docs/                  # Architecture, components, tests, limitations
├── lab-kit/               # Configuration and code, original team layout
│   ├── 0-shared/          # Agent installer, zone tests, helpers
│   ├── 1-ziad-network/    # Firewall rules and port matrix
│   ├── 2-yahya-services/  # Web, mail and simulation
│   ├── 3-youssef-detection/  # Suricata rules, sample traffic, analyzer
│   ├── 4-yassine-honeypot/   # Honeypot, service unit, test clients
│   ├── 5-mehdi-wazuh/        # Decoders, rules, agent groups
│   └── commands/          # Step-by-step commands per team member
├── scripts/
│   └── connect.sh         # Joins an Ubuntu VM to the lab over WireGuard
└── assets/
    ├── diagrams/          # Charts from the sample data
    └── screenshots/       # Evidence, grouped by component
```

## Prerequisites

- **To try the code only:** a Linux machine with Python 3. The offline rule test also needs Suricata, and charts need `python3-matplotlib`.
- **To rebuild the lab:** virtual machines for pfSense CE, Ubuntu, Kali and Windows, on one or several computers. The team's guides planned VirtualBox; VMware was used on at least two of the laptops. The Wazuh VM was specified with 8 GB of RAM.

## Quick start

Three parts run on a single computer, with no lab network. Each block starts from the repository root.

```bash
# 1. Honeypot in practice mode: loopback only, unprivileged ports
cd lab-kit/4-yassine-honeypot
python3 honeypot.py --dev
# in a second terminal, same folder:
python3 multi_client_test.py 127.0.0.1 2121 --log events.json
```

```bash
# 2. Log analyzer on the sample events
cd lab-kit/3-youssef-detection
python3 log_analyzer.py sample_events.json --out results
```

```bash
# 3. Offline Suricata rule test on the sample capture
cd lab-kit/3-youssef-detection
mkdir -p ~/suricata-test
suricata -r lab-traffic.pcap -S lab-custom.rules -k none -l ~/suricata-test
grep -o '\[1:[0-9]*:1\] [^[]*' ~/suricata-test/fast.log | sort | uniq -c
```

The third command should report 5, 3, 1 and 1 alerts for rules 9000001, 9000002, 9000003 and 9000005. For the full lab, follow [Installation](installation.md).
