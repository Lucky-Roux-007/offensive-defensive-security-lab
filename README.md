<div align="center">

# Offensive & Defensive Security Lab

[![CI](https://github.com/Lucky-Roux-007/offensive-defensive-security-lab/actions/workflows/checks.yml/badge.svg)](https://github.com/Lucky-Roux-007/offensive-defensive-security-lab/actions/workflows/checks.yml)
[![License](https://img.shields.io/github/license/Lucky-Roux-007/offensive-defensive-security-lab?color=green)](LICENSE)
![Last Commit](https://img.shields.io/github/last-commit/Lucky-Roux-007/offensive-defensive-security-lab)
![Repo Size](https://img.shields.io/github/repo-size/Lucky-Roux-007/offensive-defensive-security-lab)

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![pfSense](https://img.shields.io/badge/pfSense-212121?style=for-the-badge&logo=pfsense&logoColor=white)
![WireGuard](https://img.shields.io/badge/WireGuard-88171A?style=for-the-badge&logo=wireguard&logoColor=white)
![Suricata](https://img.shields.io/badge/Suricata-EF3B2D?style=for-the-badge)
![Wazuh](https://img.shields.io/badge/Wazuh-005571?style=for-the-badge)
![Ubuntu](https://img.shields.io/badge/Ubuntu-E95420?style=for-the-badge&logo=ubuntu&logoColor=white)

Five laptops, three network zones and one question — can we trace a simulated incident from a mailbox to the security dashboard?

**[Quick Start](#quick-start) · [Case Study](docs/case-study.md) · [Test Evidence](docs/testing-and-results.md) · [Build the Lab](docs/installation.md)**

</div>

![Network topology showing the WAN, pfSense and WireGuard connections to the DMZ and LAN](assets/diagrams/network.svg)

With no physical switches between laptops, each DMZ and LAN VM joined its zone through WireGuard. pfSense routed traffic between zones. The team used Suricata for network alerts and Wazuh to collect host events, including connections to a custom Python honeypot.

[Physical laptop layout](docs/network-topology.md) · [Address plan and manual commands](docs/reference.md) · [Design decisions](docs/architecture.md)

## What the lab demonstrated

| Check | Observation | Evidence |
|---|---|---|
| LAN policy | All 8 checks passed from the LAN workstation | [Zone test](assets/screenshots/network/zone-test-lan-8-of-8.jpg) |
| Awareness exercise | Wazuh recorded the message, page visit and five markers | [Rules 100130–100132](assets/screenshots/wazuh/simulation-chain-rules-100130-100132.jpg) |
| Honeypot | A connection from Kali appeared in Wazuh | [Rule 100101](assets/screenshots/wazuh/honeypot-rules-100101.jpg) |
| Network detection | Four custom rules fired on `ubuntu-ws` | [Live check](assets/screenshots/suricata/custom-rules-live-check.jpg) |
| Concurrency | With one silent client, five-client loopback medians were 1.1 ms threaded and 4,502.1 ms sequential | [Recorded benchmarks](docs/honeypot.md#sequential-against-multithreaded) |

**Still unverified** — custom pfSense signatures reaching Wazuh, port scan detection and Suricata blocking. The [validation register](docs/testing-and-results.md) separates observed, reported and pending results.

## Quick start

Use Linux, Python 3.11+ and GNU Make from the repository root. The local checks use the standard library, temporary files and loopback sockets. No VM or administrator access is needed.

```bash
make check
make analyze
```

The sample contains **9 valid events and 2 deliberately invalid lines**. Look in `results/events_per_port.csv` for counts of 2, 4, 2 and 1 on ports 21, 22, 80 and 443. Matplotlib adds optional charts.

To watch the honeypot handle a request, run `make honeypot` in one terminal. In a second terminal at the repository root, run

```bash
curl --noproxy '*' http://127.0.0.1:8080/
tail -n 1 results/events.json
```

Expect an HTML page and a JSON event with service `http` and outcome `ok`. Stop the server with Ctrl+C. The demo binds to loopback and uses plain TCP on 8443 unless a certificate and key are supplied.

> [!IMPORTANT]
> Keep all exercises inside an isolated lab you control. Use fictional data and keep raw logs private.

## Evidence from the exercise

[![Wazuh dashboard showing mail, page and marker alerts](assets/screenshots/wazuh/simulation-chain-rules-100130-100132.jpg)](docs/case-study.md)

The [incident review](docs/case-study.md) follows the dashboard timeline and explains which events can be linked to the simulated user.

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

## Documentation

| Topic | Page |
|---|---|
| Design, monitoring architecture, planned and implemented | [Architecture](docs/architecture.md) |
| Addressing, routing and traffic flow | [Network topology](docs/network-topology.md) |
| Building the lab | [Installation](docs/installation.md) |
| The controlled incident | [Incident simulation](docs/incident-simulation.md) |
| Evidence | [Testing and results](docs/testing-and-results.md) |
| Problems met | [Troubleshooting](docs/troubleshooting.md) |
| What is missing or unproven | [Limitations](docs/limitations.md) |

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

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.
