# Installation

The files in [`lab-kit/commands/`](../lab-kit/commands/) hold each member's commands, chapter by chapter. Run one line at a time.

> [!WARNING]
> The command files were written for a cabled lab. Since the move to WireGuard, **skip every step about switches, cables, Bridged adapters and `link_check.py`**, and do not disable the NAT adapter: the tunnel travels over it.

## Versions

| Software | Version in the guides | Notes from integration |
|---|---|---|
| pfSense CE | 2.9.2 | |
| Ubuntu | 24.04 LTS | 26.04 used for web, mail and honeypot |
| Wazuh server and agents | 4.14.12 | Pinned. The guides reject 5.0 because it no longer accepts syslog from pfSense |
| Suricata | pfSense package | |

On Ubuntu 26.04, the mail configuration and time synchronization steps need changes. See [Web and mail](web-and-mail.md) and [Troubleshooting](troubleshooting.md).

## Order of work

### 1. Firewall

Install pfSense with WAN, LAN and DMZ interfaces and enter the rules in [Firewall](firewall.md). Commands: `commands/ziad.txt`, chapters 4 to 6.

### 2. Servers, one at a time

Build each VM with a temporary NAT adapter for Internet access. Install the Wazuh agent **now**, while the VM still has Internet:

```bash
sudo bash lab-kit/0-shared/install-agent.sh
```

| VM | Page | Commands |
|---|---|---|
| web, mail | [Web and mail](web-and-mail.md) | `commands/yahya.txt`, chapters 4 to 7 |
| honeypot | [Honeypot](honeypot.md#installation-and-configuration) | `commands/yassine.txt`, chapters 6 and 7 |
| Wazuh | [Wazuh](wazuh.md#installation-and-configuration) | `commands/mehdi.txt`, chapters 4 to 8 |
| Workstations | [Suricata](suricata.md) | `commands/youssef.txt`, chapters 4, 5 and 9 |

Take a snapshot of each VM once it works on its own.

### 3. Connect the tunnels

On each Ubuntu VM, in the VM's own console rather than over SSH, with the VM's adapter on NAT:

```bash
# Step 1: installs WireGuard, creates the key, prints a line with the public key
sudo bash scripts/connect.sh ROLE

# Step 2: after that public key is added as a peer on pfSense
sudo bash scripts/connect.sh ROLE <PFSENSE_UPLINK_ADDRESS>
```

`ROLE` is `web`, `honeypot`, `mail`, `wazuh`, `ubuntu-ws` or `admin`. Before using the script on another firewall, replace the two public keys inside it. Windows is configured by hand. Both are covered in [WireGuard](wireguard.md).

### 4. Finish monitoring

1. On pfSense, send System and Firewall events to `192.168.50.50:514` in BSD format.
2. Assign each Wazuh agent to its group.
3. Add Suricata to pfSense on the WAN and DMZ interfaces.

### 5. Check

```bash
python3 lab-kit/0-shared/zone_test.py wan   # on Kali
python3 lab-kit/0-shared/zone_test.py lan   # on a LAN workstation
python3 lab-kit/0-shared/zone_test.py dmz   # on a DMZ server
```

`TIMEOUT` is the expected result for blocked connections. Then run the [incident simulation](incident-simulation.md).

## Kali

Kali is not tunnelled. Set its address and check that lab networks are routed through pfSense before testing anything:

```bash
sudo bash lab-kit/0-shared/kali-network.sh wan
```

## Files used only by the cabled design

`netplan-*.yaml` set fixed addresses for the solo build stage; `connect.sh` removes such addresses when it connects. `link_check.py` uses ARP to prove that two physical segments are separate, which is meaningless over routed tunnels.
