# Offensive and Defensive Security: Designing a Secure Network Infrastructure and Simulating Controlled Incidents

![pfSense](https://img.shields.io/badge/firewall-pfSense_CE-212121)
![WireGuard](https://img.shields.io/badge/VPN-WireGuard-88171A?logo=wireguard&logoColor=white)
![Suricata](https://img.shields.io/badge/IDS-Suricata-EF3B2D)
![Wazuh](https://img.shields.io/badge/SIEM-Wazuh_4.14.12-005571)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![Ubuntu](https://img.shields.io/badge/Ubuntu-servers-E95420?logo=ubuntu&logoColor=white)

An academic cybersecurity and network programming project. A five-person team built a small segmented network with a WAN, a DMZ and a LAN, protected and monitored it, then ran a harmless, controlled incident and followed its traces.

> [!IMPORTANT]
> Everything here is meant for an isolated lab that you own. Do not point any script or test command at another system or network.

## Objectives

- Separate untrusted, public-facing and internal machines, and enforce the separation with a firewall.
- Publish only the services each zone needs: web, mail and a honeypot.
- Detect activity with a network IDS, host logs and file integrity monitoring, collected in one SIEM.
- Practise TCP socket programming and concurrency by writing a multithreaded honeypot.
- Run a controlled phishing-style scenario and check what was blocked and what was noticed.

## Network architecture

```mermaid
flowchart TB
    KALI["Kali, test attacker<br/>10.0.0.5"]
    PF["pfSense firewall and Suricata IDS<br/>WAN 10.0.0.2 / DMZ 172.16.0.1 / LAN 192.168.50.1"]

    subgraph DMZ["DMZ 172.16.0.0/24"]
        WEB["Web server<br/>172.16.0.10"]
        HP["Honeypot<br/>172.16.0.11"]
        MAIL["Mail server<br/>172.16.0.12"]
    end

    subgraph LAN["LAN 192.168.50.0/24"]
        ADM["Admin VM<br/>192.168.50.10"]
        WIN["Windows workstation<br/>192.168.50.20"]
        UBU["Ubuntu workstation<br/>192.168.50.30"]
        WAZ["Wazuh server<br/>192.168.50.50"]
    end

    KALI ---|"WAN segment"| PF
    PF ---|"WireGuard, UDP 51820"| DMZ
    PF ---|"WireGuard, UDP 51821"| LAN
```

The machines ran on five laptops with no switches, so each VM in the DMZ and LAN joined its zone through a WireGuard tunnel ending on pfSense. Details are in [Network topology](docs/network-topology.md).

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

## Components

| Component | Purpose | Documentation |
|---|---|---|
| pfSense | Segmentation and stateful filtering | [Firewall](docs/firewall.md) |
| WireGuard | Tunnels from each VM to the firewall | [WireGuard](docs/wireguard.md) |
| Apache, Postfix, Dovecot | Published web and mail services | [Web and mail](docs/web-and-mail.md) |
| Suricata | Network intrusion detection | [Suricata](docs/suricata.md) |
| Python honeypot | Fake FTP, SSH, HTTP and HTTPS services | [Honeypot](docs/honeypot.md) |
| Python log analyzer | Statistics from honeypot logs | [Log analyzer](docs/log-analyzer.md) |
| Wazuh | Central logs, alerts, file integrity monitoring | [Wazuh](docs/wazuh.md) |

## Repository structure

```text
.
├── README.md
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

The third command should report 5, 3, 1 and 1 alerts for rules 9000001, 9000002, 9000003 and 9000005. For the full lab, follow [Installation](docs/installation.md).

## Documentation

| Topic | Page |
|---|---|
| Design, monitoring architecture, planned and implemented | [Architecture](docs/architecture.md) |
| Addressing, routing and traffic flow | [Network topology](docs/network-topology.md) |
| Building the lab | [Installation](docs/installation.md) |
| Components | [Firewall](docs/firewall.md), [WireGuard](docs/wireguard.md), [Web and mail](docs/web-and-mail.md), [Suricata](docs/suricata.md), [Honeypot](docs/honeypot.md), [Log analyzer](docs/log-analyzer.md), [Wazuh](docs/wazuh.md) |
| The controlled incident | [Incident simulation](docs/incident-simulation.md) |
| Evidence | [Testing and results](docs/testing-and-results.md) |
| Problems met | [Troubleshooting](docs/troubleshooting.md) |
| What is missing or unproven | [Limitations](docs/limitations.md) |

## Controlled incident simulation

A fake "IT Support" e-mail is sent from Kali to the test mailbox `alice`. Alice opens the link, which leads to an awareness page with no form. A script then sends five fixed, fictional events to the web server, and Kali probes the honeypot. Each step carries the marker `SIM-TEST-001` or targets the honeypot, so it can be traced in the logs. No malware, credential capture or external target is involved. See [Incident simulation](docs/incident-simulation.md).

## Results summary

| Result | Status |
|---|---|
| LAN zone test: 8 of 8 checks passed | Verified, screenshot |
| E-mail, awareness page and marker events raised Wazuh rules 100130 to 100132 | Verified, screenshot |
| Honeypot connections from Kali raised Wazuh rule 100101 | Verified, screenshot |
| Four custom Suricata rules fired in a live check on `ubuntu-ws` | Verified, screenshot |
| Threaded honeypot unaffected by a silent client (12.8 ms median for 50 clients) | Recorded console output |
| Custom Suricata alerts from pfSense arriving in Wazuh, port-scan rule, blocking mode | Verified |

The full table, with what each status means, is in [Testing and results](docs/testing-and-results.md).

## Team

| Member | Responsibilities |
|---|---|
| Yassine AQASBI | Python honeypot, sockets, multithreading |
| Ziad ZOUHRI | Network infrastructure, pfSense, WireGuard, integration |
| Yahya KHALDOUN | Web and mail services, incident simulation |
| Youssef OUCHAKHE | Suricata, log analyzer, workstations |
| Mehdi IDLMALK | Wazuh, SIEM, centralized monitoring, file integrity monitoring |

## Ethical and legal considerations

- All tests ran on the team's own machines, in an isolated lab, with invented mailboxes and data.
- Scanning, sending forged mail or running a honeypot against or on systems without permission can be illegal. Get written authorization first.
- The awareness exercise collects nothing from the person who clicks.
- Credentials, private keys and real logs are deliberately not included. See [SECURITY.md](SECURITY.md).

## License

No license has been chosen. Until the project owners add one, all rights are reserved and reuse needs their permission.
