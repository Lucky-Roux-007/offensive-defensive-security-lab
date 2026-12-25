# Network detection: Suricata

## Firewall, IDS and IPS

| | Looks at | Action | In this lab |
|---|---|---|---|
| Firewall | Addresses, ports, connection state | Allows or blocks | pfSense |
| IDS | Also the content of packets and streams | Alerts | Suricata, normal mode |
| IPS | Same as an IDS | Alerts and blocks | Planned only as a short test |

A firewall reads the envelope; an IDS reads the letter, as long as the letter is not encrypted.

## Purpose and how it works

Suricata compares traffic with signatures. It runs as a package **on pfSense**, where all traffic between zones passes, and listens on:

- **WAN**, to see everything that knocks, including what the firewall then drops.
- **DMZ**, to see what actually reaches the servers, including requests from the LAN.

Alerts can therefore appear twice for one WAN-to-DMZ connection. IDS mode is used so that a false positive cannot cut legitimate traffic.

## Files

All in [`lab-kit/3-youssef-detection/`](../lab-kit/3-youssef-detection/):

| File | Purpose |
|---|---|
| `lab-custom.rules` | Five custom signatures |
| `lab-traffic.pcap` | 127 packets of synthetic lab traffic |

## Custom rules

| SID | Detects | Matches on |
|---|---|---|
| 9000001 | `SIM-TEST-` marker in an HTTP request | URI, to the web server |
| 9000002 | Connection attempt to the honeypot | TCP SYN to `172.16.0.11`, any port |
| 9000003 | Awareness e-mail header `X-Lab-Test: SIM-TEST-` | Payload to mail port 25 |
| 9000004 | Possible port scan from the WAN | 20 SYNs from one source in 10 s |
| 9000005 | Awareness page opened | URI starting with `/awareness/` |

Because 9000002 fires on the SYN, it alerts even if the connection is then blocked, and each retransmission alerts again.

## Installation and configuration

On pfSense: **System > Package Manager**, install `suricata`. In **Global Settings**, enable the ETOpen rules and update them. Then add one interface for WAN and one for DMZ:

| Setting | Value |
|---|---|
| Send Alerts to System Log | Enabled, facility `LOCAL1`, priority **NOTICE** |
| EVE JSON log | Enabled, output to file |
| Block Offenders | Disabled (IDS mode) |
| Run mode | AutoFP |
| Categories | `emerging-scan`, `emerging-attack_response`, `emerging-web_server` |
| `custom.rules` | The five lines of `lab-custom.rules` |

The priority must be `NOTICE`: pfSense forwards only notice and above, so `INFO` alerts would silently stay on the firewall.

## Integration with Wazuh

Suricata writes to the pfSense system log, pfSense forwards it by syslog, and Wazuh decodes it with `lab-suricata`. Rule 100111 covers any alert and rule 100112 the lab's own signatures (those starting with `LAB`). See [Wazuh](wazuh.md).

## Protocols

Signatures 9000001 and 9000005 parse HTTP; 9000003 inspects SMTP on port 25; 9000002 and 9000004 look at TCP flags.

## Verification

Offline, with no lab network:

```bash
cd lab-kit/3-youssef-detection
suricata -T -S lab-custom.rules -l /tmp                 # syntax
mkdir -p ~/suricata-test
suricata -r lab-traffic.pcap -S lab-custom.rules -k none -l ~/suricata-test
grep -o '\[1:[0-9]*:1\] [^[]*' ~/suricata-test/fast.log | sort | uniq -c
```

Run while preparing this repository, with Suricata 7.0.3:

```text
5 [1:9000001:1] LAB SIM-TEST marker in HTTP request
3 [1:9000002:1] LAB honeypot connection attempt
1 [1:9000003:1] LAB awareness mail header seen
1 [1:9000005:1] LAB awareness page opened
```

Rule 9000004 stays silent: the capture holds no scan.

## Security considerations

- HTTPS and STARTTLS hide content from signatures.
- Signatures find known patterns. These five look for markers the team planted, so they prove the pipeline works, not that real attacks would be caught.
- Blocking mode acts on a source address. One false positive can cut off a legitimate user.

## Results

![fast.log showing rules 9000001 and 9000005 from 192.168.50.30](../assets/screenshots/suricata/live-alerts-marker-and-awareness.jpg)

*Live capture on the `ubuntu-ws` tunnel interface: the marker and awareness rules fire.*

![Script output showing rules 9000001, 9000002, 9000003 and 9000005 passing](../assets/screenshots/suricata/custom-rules-live-check.jpg)

*Live check on `ubuntu-ws` of four rules. The three 9000002 alerts share one source port and are about a second apart, consistent with retransmissions of a blocked connection. The closing remark that 9000004 "fired on pfSense" is fixed text printed by the script, not evidence.*

![Wazuh showing Suricata alerts for traffic between Kali and the honeypot](../assets/screenshots/wazuh/suricata-alerts-from-pfsense.jpg)

*Alerts from Suricata on pfSense arriving in Wazuh. The visible ones are built-in signatures.*

| Item | Status |
|---|---|
| Custom rules on the sample capture | Reproduced |
| Four custom rules on live traffic, on `ubuntu-ws` | Verified |
| Suricata on pfSense forwarding to Wazuh | Verified |
| Custom rules firing on pfSense | Not verified |
| Port-scan rule 9000004 | Not verified |
| Blocking test, AutoFP against Workers measurement | Planned in the guide, no results provided |
