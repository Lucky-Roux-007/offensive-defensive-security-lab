# Troubleshooting

Problems actually met during the build, and what resolved them.

## Tunnels

| Symptom | Cause | Fix |
|---|---|---|
| `wg-quick@lab` fails with exit 126 on Ubuntu 26.04 | `wg-quick` may not start the guard script (AppArmor) | Use `connect.sh` version 6, which runs the guard from a systemd drop-in |
| No handshake | Different Wi-Fi, pfSense off, address changed, or key not added | Check each; rerun step 2 with the new address |
| Slow or lost replies, random test timeouts | Weak or busy hotspot | Move closer, stop downloads, rerun |
| Cannot SSH from the laptop to a VM | The guard drops connections that bypass the tunnel | Use the VM console |

## Time

| Symptom | Cause | Fix |
|---|---|---|
| `systemd-timesyncd` not found | Ubuntu 26.04 uses `chrony` | See below |
| Dashboard and terminal times differ by one hour | Different time zone settings | Note the offset when building a timeline |

```bash
echo "server 172.16.0.1 iburst prefer" | sudo tee /etc/chrony/sources.d/lab.sources
sudo systemctl restart chrony
chronyc sources        # expect ^* next to the pfSense address
```

Use `192.168.50.1` in the LAN. On the honeypot VM the Ubuntu pool file was also moved out of `sources.d`.

## Wazuh

| Symptom | Cause | Fix |
|---|---|---|
| Agent logs `Unable to connect to enrollment service at '[192.168.50.50]:1515'` | Manager or a tunnel not up yet | The agent retries; check the Wazuh VM's tunnel |
| `message queue is full (1024)` in the agent log | A burst of events | Seen once; watch whether it repeats |
| "Wazuh dashboard server is not ready yet" | Indexer still starting | Wait; a systemd override with `TimeoutStartSec=300` was needed on this VM |
| Nothing from pfSense | Remote logging or listener | `sudo tcpdump -ni any udp port 514` on the server |
| Firewall events arrive, Suricata alerts do not | Log settings | Send alerts to system log at `NOTICE`, and forward System Events |
| Filtering Suricata alerts by server agent returns nothing | They belong to the agent `wazuh` | Filter by `rule.id` |

## Web and mail

| Symptom | Cause | Fix |
|---|---|---|
| Alice can log in but the inbox reads empty (Dovecot 2.4) | Rewritten config pointed at `.INBOX` instead of `~/Maildir` | Correct the inbox path |
| Webmail crashes after installation | Roundcube's `array_first` clashes with PHP 8.5 | Rename the Roundcube function (patch not included) |
| `access.log` looks empty | Daily log rotation | Read `access.log.1` |
| Refused mail shows `554` rather than `550` | The test came from an untrusted address | Both are refusals |

## Suricata

| Symptom | Cause | Fix |
|---|---|---|
| Warnings during the offline test | Running as a normal user | Harmless if the counts are right |
| Counts add up across runs | Old `fast.log` | Empty the output folder first |
| No alerts from live traffic | Wrong interface, or traffic not crossing it | Listen on the tunnel interface and check addresses |
