# Firewall: pfSense

## Purpose and role

pfSense is the only machine connected to all zones. It routes between them and decides, connection by connection, what may cross.

## How it works

- **Rules belong to the interface where a connection arrives.** Traffic from Kali is judged by the WAN list, traffic from the web server by the DMZ list.
- **The first match wins.** Rules are read from top to bottom. A broad pass rule above a block rule makes the block useless.
- **No match means blocked.**
- **Stateful filtering.** pfSense remembers accepted connections, so replies need no rule of their own.
- **Block, not reject.** A block drops the packet silently, so a scanner sees a timeout. A reject would confirm that something answered.

## Files

| File | Content |
|---|---|
| [`firewall_rules.csv`](../lab-kit/1-ziad-network/firewall_rules.csv) | The 19 planned zone rules, in order |
| [`port_matrix.csv`](../lab-kit/1-ziad-network/port_matrix.csv) | Allowed flows at a glance |
| [`zone_test.py`](../lab-kit/0-shared/zone_test.py) | Connects from one zone and compares with the expected result |
| [`standin.py`](../lab-kit/0-shared/standin.py) | Fake listeners to test rules before the real servers exist |

The pfSense configuration export is not included, because it contains password hashes.

## Rules

Aliases: `WEB_PORTS` = 80, 443. `MAIL_PORTS` = 25, 143. `SMTP_PORTS` = 25, 465, 587. `WAZUH_PORTS` = 1514, 1515.

### WAN

| # | Action | Destination | Ports | Logged |
|---|---|---|---|---|
| 1 | Pass | Web server | `WEB_PORTS` | No |
| 2 | Pass | Mail server | `MAIL_PORTS` | No |
| 3 | Pass | Honeypot | 22 | No |
| 4 | Block | Anything | Any | Yes |

### LAN

| # | Action | Destination | Ports | Logged |
|---|---|---|---|---|
| 1 | Pass | Web server | `WEB_PORTS` | No |
| 2 | Pass | Mail server | `MAIL_PORTS` | No |
| 2b | Pass | Mail server (webmail, added on integration day) | 443 | No |
| 3 | Block | Rest of the DMZ | Any | Yes |
| 4 | Block | Any | `SMTP_PORTS` | Yes |
| 5 | Pass | Any | Any | No |

pfSense also keeps its own anti-lockout rule above these, so the admin page stays reachable from the LAN.

Rule 2b is deliberately separate. Adding 443 to `MAIL_PORTS` would also publish the webmail login page to the WAN.

### DMZ

| # | Action | Destination | Ports | Logged |
|---|---|---|---|---|
| 1 | Pass | Wazuh server | `WAZUH_PORTS` | No |
| 2 | Pass | pfSense | 53 | No |
| 3 | Pass | pfSense | 123 (UDP) | No |
| 4 | Pass | pfSense | ICMP echo | No |
| 5 | Block | LAN | Any | Yes |
| 6 | Block | pfSense itself | Any | Yes |
| 7 | Block | Any | `SMTP_PORTS` | Yes |
| 8 | Pass | Any | `WEB_PORTS` | No |
| 9 | Pass | Any | 53 | No |
| 10 | Block | Anything else | Any | Yes |

Rule 1 must stay above rule 5, or agents could no longer reach Wazuh.

Rules 8 and 9 allow "any destination" after the LAN and pfSense have been excluded. Over WireGuard this also covers other DMZ servers, so the mail server can reach the web server over HTTPS, while web cannot reach mail on 25 or 143.

## Installation and configuration

Follow `lab-kit/commands/ziad.txt` and set the following lab settings, as listed in the team guide:

| Setting | Value | Reason |
|---|---|---|
| Disable reply-to on WAN rules | Ticked | Kali is a neighbour, not behind the WAN gateway |
| Hardware checksum offload | Disabled | Avoids bad checksums in VMs and helps Suricata |
| WAN gateway monitoring | Disabled | Prevents false "gateway down" states |
| Block private and bogon networks on WAN | Unticked | The simulated WAN uses private addresses. **Lab only** |
| NTP service | LAN and DMZ | Common time for log correlation |
| DNS Resolver host overrides | `web`, `mail`, `honeypot`, `wazuh` under `lab.test` | Lab names |

For logging, enable **Remote Logging** to `192.168.50.50:514`, IPv4, **System Events** and **Firewall Events**, keeping the default BSD (RFC 3164) format that the Wazuh decoders expect.

## Protocols and ports

pfSense serves DNS (53), NTP (123) and its web interface (443). It receives WireGuard on UDP 51820 and 51821 and sends syslog on UDP 514.

## Verification

```bash
python3 zone_test.py lan    # also: wan, dmz
```

The script only opens and closes TCP connections to lab addresses. It reports `OPEN`, `REFUSED` or `TIMEOUT` against the expected value.

## Security considerations

- Filtering is by address and port. Anything inside an allowed port, such as a hostile web request, passes. That is why the lab also runs an IDS.
- One firewall is a single point of failure.
- Kali and pfSense share a physical host, which a real network would never allow.
- Keep the configuration export private.

## Results

![Zone test from ubuntu-ws showing 8 of 8 checks passed](../assets/screenshots/network/zone-test-lan-8-of-8.jpg)

*LAN zone test on 24 December 2026: web and mail reachable, honeypot and SSH blocked, Internet allowed, direct outbound SMTP blocked.*

| Zone tested | Evidence |
|---|---|
| LAN | Screenshot above |
| DMZ | 8 of 8 on web and mail, recorded in the owner's notes only |
| WAN | No output provided |
