# Security

## Scope

This is a student lab, not a product. It has no supported releases and must not be deployed to protect real systems. Some weaknesses are deliberate, so that detection tools have something to observe.

## Reporting a problem

If you find a secret or personal information in this repository, contact the repository owner privately. Do not open a public issue that repeats the value.

## What is deliberately not included

| Not included | Why |
|---|---|
| Passwords, including test mailbox passwords | Shown as `<LAB_PASSWORD>` |
| WireGuard private keys | Generated on each machine, never copied |
| TLS private keys | Created locally during installation |
| pfSense configuration export | Contains password hashes |
| `wazuh-install-files.tar` | Contains all Wazuh passwords |
| Real honeypot, mail, web and firewall logs | May contain addresses and message contents |
| Chat exports and screenshots of chats | Contain credentials, local paths and private messages |

The only packet capture, `lab-kit/3-youssef-detection/lab-traffic.pcap`, holds synthetic lab traffic for the offline rule test.

`scripts/connect.sh` contains two WireGuard **public** keys of the lab firewall. They are not secrets, but they are specific to this lab: replace them for any other deployment.

## Before you reuse this lab

- Choose new, strong passwords for every account. The passwords used during the exercise were for short-lived VMs and must not be reused.
- Keep the lab isolated. Never bridge the lab networks to a school, home or company network.
- Replace the self-signed certificates and generate your own keys.
- Remove the temporary NAT path, or keep the tunnel guard active, before testing segmentation. See [WireGuard](docs/wireguard.md).

## Deliberate and known weaknesses

| Weakness | Reason or effect |
|---|---|
| `/awareness/` and `/marker/` served over plain HTTP | Lets Suricata read the lab marker |
| Mail server accepts a forged `@lab.test` sender | Needed for the exercise; no SPF, DKIM or DMARC |
| pfSense syslog to Wazuh is unencrypted UDP | Stays inside the LAN |
| Wazuh agent enrolment has no password in the kit | A compromised DMZ host could register extra agents |
| Honeypot redaction covers only some formats | See [Honeypot](docs/honeypot.md#sensitive-data-redaction) |
| Private-address blocking disabled on the pfSense WAN | Required because the simulated WAN uses `10.0.0.0/24` |
