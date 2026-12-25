# Limitations and open points

## Design limitations

- One pfSense is a single point of failure.
- The whole lab depends on one Wi-Fi hotspot.
- Kali and pfSense run on the same laptop.
- The honeypot shares the DMZ with real servers.
- HTTPS and STARTTLS content is invisible to Suricata.
- The custom signatures detect markers the team planted, not attacks in general.
- There is no written incident response procedure, hardening baseline or MITRE ATT&CK mapping.
- Temporary NAT adapters stay enabled and rely on a host firewall script to prevent bypass.

## Files missing from the project

These were used or described but are not among the provided files, so they are not in this repository.

| Item | Effect |
|---|---|
| pfSense configuration or rule screenshots | Firewall documentation relies on the rule table and test output |
| Dovecot 2.4 configuration and other Ubuntu 26.04 adaptations | The mail setup cannot be reproduced on 26.04 |
| Webmail installer and PHP patch | Webmail cannot be reproduced |
| Status page and redesigned website | Not reproducible; the kit's plain site is included |
| `wan_test.py`, mentioned in the team guide | Use `zone_test.py wan` |
| `rules_demo.sh`, seen in a screenshot | The live rule check cannot be rerun as shown |
| Raw honeypot, Suricata and analyzer logs from the lab | Some results rest on transcribed figures |
| Final report and slides | Not part of this repository. The team guides assign them to Yassine and Mehdi; the [team table](../README.md#team) lists only the technical work |

## Differences between source files

| Difference | Resolution here |
|---|---|
| LAN `192.168.1.0/24` (PDF guides, older kit) against `192.168.50.0/24` (22 December kit, screenshots) | `192.168.50.0/24` |
| `connect.sh` version 5 against version 6 | Version 6 |
| Switches and cables against WireGuard | WireGuard |
| "10 custom rules" against "13" | 13 rules, of which 10 alert |
| 19 firewall rules against 20 | 19 planned, plus 1 for webmail |
| Ubuntu 24.04 against 26.04 | Both noted where it matters |

## Needs manual verification

- [ ] Which pfSense interfaces Suricata listens on now that zones are tunnels, and whether lab signatures fire there.
- [ ] The pfSense rule list matches [Firewall](firewall.md), including the webmail rule and any tunnel rules.
- [ ] `zone_test.py wan` and `dmz`, with saved output.
- [ ] Port scan detection, and rules 100102, 100122, 100112 and 100140, with screenshots.
- [ ] Disabling a tunnel peer removes the VM's Internet access.
- [ ] Time synchronization on every VM. At one point pfSense did not answer the mail VM and the web VM was slightly off.
- [ ] Whether `lab-kit/commands/` still matches what members actually ran.
- [ ] Team names and responsibilities, and whether to add a license.

## Possible improvements

- Export sanitized pfSense rule screenshots.
- Add the missing Ubuntu 26.04 configurations.
- Validate the new per-IP concurrency cap and optional log rotation on the deployed VM.
- Set a Wazuh enrolment password.
- Write response playbooks and map the simulation to MITRE ATT&CK.
