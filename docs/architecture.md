# Architecture

## Design

The lab follows the usual perimeter design: a firewall with one leg in each zone, so that traffic between zones has a single, filtered path.

| Zone | Trust | Contents |
|---|---|---|
| WAN | Untrusted | The Kali test machine |
| DMZ | Exposed | Web, mail and honeypot servers |
| LAN | Internal | Workstations, admin VM, Wazuh server |

Public servers are the machines most likely to be attacked. Putting them in a DMZ means that taking one over does not give direct access to the LAN. The one intended exception lets DMZ servers send logs to Wazuh on TCP 1514 and 1515.

Four layers then look at the same activity:

1. **pfSense** decides which connections may exist.
2. **Suricata** inspects traffic content and raises alerts.
3. **The honeypot** turns any visit into a signal, because it has no legitimate users.
4. **Wazuh** collects events from hosts and from pfSense and applies rules to them.

Addressing and traffic flow are described in [Network topology](network-topology.md).

## Virtualization and physical layout

| Laptop | Virtual machines |
|---|---|
| Ziad | pfSense, Kali, admin VM |
| Yahya | web, mail (also hosted the Wi-Fi hotspot) |
| Yassine | honeypot |
| Youssef | `ubuntu-ws`, `windows-ws` |
| Mehdi | Wazuh server |

Kali and pfSense share a laptop and are joined by a VMware LAN segment named `lab-wan`, which is the simulated WAN.

## Centralized security monitoring

```mermaid
flowchart LR
    subgraph Hosts["Monitored hosts with a Wazuh agent"]
        WEB["web<br/>Apache logs, file integrity"]
        MAIL["mail<br/>mail logs"]
        HP["honeypot<br/>events.json"]
        UBU["ubuntu-ws<br/>file integrity"]
        WIN["windows-ws<br/>file integrity"]
    end

    PF["pfSense<br/>firewall log and Suricata alerts"]

    subgraph WAZ["Wazuh server 192.168.50.50"]
        MAN["Manager<br/>decoders and rules"]
        IDX["Indexer"]
        DASH["Dashboard"]
    end

    WEB & MAIL & HP & UBU & WIN -->|"TCP 1514, enrolment on 1515"| MAN
    PF -->|"syslog, UDP 514"| MAN
    MAN --> IDX --> DASH
    ADM["Admin or analyst browser"] -->|"HTTPS 443"| DASH
```

| Source | Data | Transport |
|---|---|---|
| web | Apache access and error logs, `/var/www/lab` integrity | Agent |
| mail | System and mail logs (default agent group) | Agent |
| honeypot | `/var/log/honeypot/events.json` | Agent |
| `ubuntu-ws`, `windows-ws` | Integrity of the `fim-test` folder, system events | Agent |
| pfSense | System events (which carry Suricata alerts) and firewall events | Syslog |

## Planned and implemented

The team's guides were written for cables and switches. The integrated lab differs.

| Topic | Planned | Implemented |
|---|---|---|
| Links between computers | Two physical switches | WireGuard tunnels over one Wi-Fi hotspot |
| LAN subnet | `192.168.1.0/24` | `192.168.50.0/24` |
| Zone interfaces on pfSense | Ethernet cards | One tunnel per zone |
| DMZ to DMZ traffic | Direct, unfiltered | Passes through pfSense |
| Hypervisor | VirtualBox | VMware on at least two laptops |
| Server OS | Ubuntu 24.04 | Ubuntu 26.04 on the web, mail and honeypot VMs |
| Time synchronization | `systemd-timesyncd` | `chrony` on Ubuntu 26.04 |
| Admin machine | Kali (`kali-lan`) | An Ubuntu VM |
| Mail access | IMAP client | IMAP client, plus webmail added on integration day |
| Firewall zone rules | 19 | 20, with one added for webmail |
| Extra pages | None | A live status page and a redesigned site (not included here) |

This repository documents the implemented version. Files that still describe the cabled design are identified in [Limitations](limitations.md).
