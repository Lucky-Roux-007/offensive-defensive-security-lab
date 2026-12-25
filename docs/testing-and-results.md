# Testing and results

## Status values

| Status | Meaning |
|---|---|
| **Verified** | A screenshot in this repository, or console output recorded from the lab, shows the result |
| **Reproduced** | Run again, offline, while preparing this repository |
| **Reported** | Written in a team member's notes, with no screenshot |
| **Partial** | Only part of the expected result is shown |
| **Not verified** | No evidence either way |

## The team's 14 validation checks

The checks come from [`test_register.csv`](../lab-kit/3-youssef-detection/test_register.csv), which was not filled in. Results below were assembled from the other evidence.

| # | Test | Expected result | Observed result | Status | Evidence |
|---|---|---|---|---|---|
| 1 | Planned addresses | Each machine has its address | Addresses seen in settings, alerts and tool output | Verified | [Windows settings](../assets/screenshots/workstations/windows-ws-ip-settings.jpg), [alerts](../assets/screenshots/suricata/custom-rules-live-check.jpg) |
| 2 | Allowed traffic between zones | Permitted services connect | LAN to web and mail open; Kali reached mail and honeypot | Verified | [Zone test](../assets/screenshots/network/zone-test-lan-8-of-8.jpg), [mail from Kali](../assets/screenshots/web-mail/alice-inbox-awareness-email.jpg), [honeypot](../assets/screenshots/wazuh/honeypot-rules-100101.jpg) |
| 3 | WAN to LAN blocked | Timeouts and block logs | pfSense block events described | Reported | None |
| 4 | DMZ to LAN blocked except Wazuh | Only 1514 and 1515 open | 8 of 8 on web and mail | Reported | None |
| 5 | Published ports only from intended zones | Matches the port matrix | LAN side confirmed, WAN side not shown | Partial | [Zone test](../assets/screenshots/network/zone-test-lan-8-of-8.jpg) |
| 6 | HTTPS for an authorized client | 200 over HTTPS | HTTP 302, HTTPS 200 | Verified | [curl](../assets/screenshots/web-mail/web-redirect-https-and-fim-test-file.jpg) |
| 7 | Suricata alerts during tests | Lab rules fire | Four lab rules on `ubuntu-ws`; built-in rules on pfSense | Partial | [Live check](../assets/screenshots/suricata/custom-rules-live-check.jpg), [Wazuh](../assets/screenshots/wazuh/suricata-alerts-from-pfsense.jpg) |
| 8 | Honeypot serves several clients | A silent client delays nobody | 12.8 ms median for 50 clients, against 4,501.8 ms sequential | Verified | [Honeypot](honeypot.md#sequential-against-multithreaded) |
| 9 | One JSON event per connection | Counts match | 5 of 5 and 50 of 50 | Verified | Console output |
| 10 | Analyzer statistics | Counts and scores | Expected scores on sample data; no lab log analyzed | Reproduced | [Log analyzer](log-analyzer.md) |
| 11 | Wazuh agents active | All agents connected | Five of five active | Reported | None; events from three agents appear in screenshots |
| 12 | Host events in the dashboard | Events searchable | Web, mail and honeypot events shown | Verified | [Chain](../assets/screenshots/wazuh/simulation-chain-rules-100130-100132.jpg), [honeypot](../assets/screenshots/wazuh/honeypot-agent-events.jpg) |
| 13 | FIM detects a change | Rule 100140 | Test file written; alert described at 15:54 | Reported | [File write only](../assets/screenshots/web-mail/web-redirect-https-and-fim-test-file.jpg) |
| 14 | Simulation traceable | Each step found in the tools | E-mail, page and markers in Wazuh | Verified | [Chain](../assets/screenshots/wazuh/simulation-chain-rules-100130-100132.jpg) |

## Additional tests

| Test | Expected result | Observed result | Status | Evidence |
|---|---|---|---|---|
| Custom rules on the sample capture | 5, 3, 1, 1 alerts | 5, 3, 1, 1 | Reproduced | [Suricata](suricata.md#verification) |
| Honeypot redaction of `PASS` | Value not logged | `PASS [removed]` | Verified, reproduced | Console output |
| Honeypot service | Active on 21, 22, 80, 443 | Active and enabled | Verified | Console output |
| Honeypot through pfSense from Kali | Others not delayed | Five logged connections took 18 to 36 ms while the silent one took 5,015 ms | Verified | Console output |
| Honeypot events raise Wazuh 100101 | Alert per connection | Alerts from `10.0.0.5` | Verified | [Wazuh](../assets/screenshots/wazuh/honeypot-rules-100101.jpg) |
| Windows workstation on the lab | Agent running, gateway replies | Running, 0% loss, `C:\fim-test` exists | Verified | [Screenshot](../assets/screenshots/workstations/windows-ws-gateway-ping-and-fim-folder.jpg), [service](../assets/screenshots/workstations/windows-ws-wazuh-service.jpg) |
| Tunnels survive a restart | Reconnect with guard | Web and mail reconnected twice | Reported | None |
| No Internet when a tunnel is disabled | Traffic stops | Not run | Not verified | None |
| Lab signatures from pfSense in Wazuh (100112) | Alerts | None shown | Not verified | None |
| Port scan detection (9000004, 100122) | Alerts | None shown | Not verified | None |
| Honeypot many-connections rule (100102) | Level 10 alert | None shown | Not verified | None |
| Suricata blocking mode | Source blocked | No results | Not verified | None |
| AutoFP against Workers | Packets, drops, CPU | No results | Not verified | None |

"Console output" means output pasted by the honeypot owner during setup. It is transcribed as figures in [Honeypot](honeypot.md); the raw files are not stored here.

## Summary

The application layer of the lab is well evidenced: web, mail, the simulation chain, the honeypot and its path into Wazuh. The weakest evidence is on the firewall's WAN side and on detection by pfSense's copy of the custom rules.
