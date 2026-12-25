# Monitoring: Wazuh

## Purpose and role

Wazuh is the lab's SIEM. It collects events from hosts and from pfSense, decodes them, applies rules and shows alerts in one place. It detects and alerts; it does not block.

| Part | Runs on | Job |
|---|---|---|
| Agent | Each monitored host | Reads logs, watches files, sends events |
| Manager | Wazuh server | Decodes, applies rules, creates alerts |
| Indexer | Wazuh server | Stores and searches alerts |
| Dashboard | Wazuh server | Web interface |

## Event flow

```mermaid
flowchart LR
    E["Event on a host<br/>log line or file change"] --> A["Wazuh agent"]
    P["pfSense event<br/>firewall or Suricata"] -->|"UDP 514"| R
    A -->|"TCP 1514"| R["Manager: receive"]
    R --> D["Decoder<br/>splits into fields"]
    D --> U["Rules<br/>level and description"]
    U -->|"level above 0"| AL["Alert"]
    U -->|"level 0"| G["Grouping only"]
    AL --> I["Indexer"] --> DB["Dashboard"]
```

## Agents and groups

| ID | Host | Group | Collects |
|---|---|---|---|
| 001 | `ubuntu-ws` | `workstation` | File integrity on `/srv/fim-test` |
| 002 | `mail` | `default` | System and mail logs |
| 003 | `web` | `web` | Apache logs, integrity of `/var/www/lab` |
| 004 | `honeypot` | `honeypot` | `/var/log/honeypot/events.json` |
| 005 | `windows-ws` | `workstation` | File integrity on `C:\fim-test` |

IDs and states are taken from the owner's notes, which report all five as active.

## Files

All in [`lab-kit/5-mehdi-wazuh/`](../lab-kit/5-mehdi-wazuh/):

| File | Purpose |
|---|---|
| `local_decoder.xml` | Decoders for pfSense firewall and Suricata lines |
| `local_rules.xml` | 13 custom rules |
| `groups/*/agent.conf` | Per-group collection settings |
| `remote-syslog.xml` | Syslog listener restricted to pfSense |
| `test-lines.txt` | Sample events for `wazuh-logtest` |
| `netplan-wazuh.yaml` | Fixed address for the solo build stage |
| `evidence_index.csv` | Template for indexing screenshots |

## Syslog integration and decoders

pfSense has no agent, so it sends syslog. Its default format carries no host name, which stops the built-in decoders from recognizing the program. The custom decoders read the raw line instead:

- `lab-suricata`: signature, classification, priority, protocol, source and destination.
- `lab-filterlog`: rule, interface, action, direction, protocol, addresses and ports.

The listener accepts syslog only from `192.168.50.1`.

## Custom rules and correlation

| ID | Level | Raised when |
|---|---|---|
| 100100 | 0 | Honeypot event (grouping) |
| 100101 | 5 | A connection reached the honeypot |
| 100102 | 10 | Repeated connections from one address within 60 s (frequency 8) |
| 100110 | 0 | Suricata line (grouping) |
| 100111 | 4 | Any Suricata alert |
| 100112 | 8 | Alert from a lab signature |
| 100120 | 0 | pfSense firewall line (grouping) |
| 100121 | 3 | pfSense blocked a connection |
| 100122 | 8 | Many blocks from one address within 60 s (frequency 15) |
| 100130 | 8 | Web server received the simulation marker |
| 100131 | 5 | Awareness page opened |
| 100132 | 8 | Mail server accepted the simulation e-mail |
| 100140 | 8 | A file under `fim-test` was added, changed or deleted |

Thirteen rules, ten of which alert. **Correlation** happens in 100102 and 100122, which turn many small events into one significant alert.

## File integrity monitoring

The agent records file hashes and attributes and reports differences. Monitoring is real time on `fim-test` folders and on `/var/www/lab`. Rule 100140 raises only `fim-test` changes; changes to the web root raise Wazuh's standard integrity alerts. FIM says that a file changed, not whether the change is malicious.

## Installation and configuration

The server VM was specified with 8 GB RAM, 4 CPUs and a 60 GB disk. Summary of `commands/mehdi.txt`:

```bash
curl -sO https://packages.wazuh.com/4.14/wazuh-install.sh
sudo bash ./wazuh-install.sh -a

# Block accidental upgrades to 5.0
sudo sed -i "s/^deb /#deb /" /etc/apt/sources.list.d/wazuh.list

# Decoders and rules
cd lab-kit/5-mehdi-wazuh
sudo cp local_decoder.xml /var/ossec/etc/decoders/
sudo cp local_rules.xml /var/ossec/etc/rules/
sudo chown wazuh:wazuh /var/ossec/etc/decoders/local_decoder.xml /var/ossec/etc/rules/local_rules.xml
sudo chmod 660 /var/ossec/etc/decoders/local_decoder.xml /var/ossec/etc/rules/local_rules.xml
sudo /var/ossec/bin/wazuh-analysisd -t && echo "configuration OK"
sudo systemctl restart wazuh-manager
```

Then add `remote-syslog.xml` to `ossec.conf`, create the groups and copy their `agent.conf` files. The installer creates `wazuh-install-files.tar`, which holds every password: **never commit it**.

## Protocols and ports

| Port | Use |
|---|---|
| TCP 1514 | Agent events (encrypted) |
| TCP 1515 | Agent enrolment |
| UDP 514 | pfSense syslog (unencrypted) |
| TCP 443 | Dashboard |

## Verification

```bash
sudo /var/ossec/bin/wazuh-logtest        # paste lines from test-lines.txt
sudo /var/ossec/bin/agent_control -l     # agent states
sudo /var/ossec/bin/agent_groups -l      # group membership
```

## Dashboard searches

In **Threat Hunting > Events**, widen the time range if older events are missing.

| Shows | Query |
|---|---|
| Everything from the lab rules | `rule.groups:"lab"` |
| Firewall blocks | `rule.id:100121 or rule.id:100122` |
| Suricata | `rule.id:100111 or rule.id:100112` |
| Honeypot | `rule.id:100101 or rule.id:100102` |
| Simulation | `rule.id:100130 or rule.id:100131 or rule.id:100132` |
| File integrity | `rule.id:100140` |

Alerts from pfSense belong to the agent named `wazuh` (the manager itself), so filtering them by a server's agent name returns nothing.

## Security considerations

- Syslog is unencrypted and is lost while the manager is down.
- The kit sets no enrolment password, and DMZ hosts can reach port 1515.
- The dashboard certificate is self-signed.

## Results

![Seven alerts covering the e-mail, awareness page and five marker events](../assets/screenshots/wazuh/simulation-chain-rules-100130-100132.jpg)

*The simulation chain: rule 100132 on mail, then 100131 and five times 100130 on web.*

![Honeypot agent events including rule 100101](../assets/screenshots/wazuh/honeypot-agent-events.jpg)

*Events from the honeypot agent, including connections from Kali.*

![Authentication failures from the web agent](../assets/screenshots/wazuh/auth-failures-web-agent.jpg)

*Built-in rules on the web agent: operating system authentication failures.*

![Authentication failures from the honeypot agent](../assets/screenshots/wazuh/auth-failures-honeypot-agent.jpg)

*The same on the honeypot agent.*
