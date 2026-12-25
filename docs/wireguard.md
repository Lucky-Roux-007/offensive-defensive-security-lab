# VPN: WireGuard

## Purpose and role

The zones needed separate links between five laptops, and there were no switches. A VM bridged onto Wi-Fi cannot act as, or sit reliably behind, a firewall in this way. WireGuard gives each VM an encrypted point-to-point link to pfSense, which recreates "one cable into the firewall".

## How it works

- There is one tunnel interface per zone on pfSense: **DMZ on UDP 51820**, **LAN on UDP 51821**.
- Every machine has its own key pair. The private key never leaves the machine. pfSense stores only the public key and allows it a single `/32` address.
- Clients use `AllowedIPs = 0.0.0.0/0`, so all their traffic goes to pfSense.
- `PersistentKeepalive = 15` keeps the path open. Ubuntu clients use `MTU = 1200`, leaving room for the tunnel overhead.
- Kali is not tunnelled. It is wired to pfSense on the same laptop.

## Files

[`scripts/connect.sh`](../scripts/connect.sh), version 6. It supports Ubuntu only.

| Role | Address | Zone |
|---|---|---|
| `web` | `172.16.0.10` | DMZ |
| `honeypot` | `172.16.0.11` | DMZ |
| `mail` | `172.16.0.12` | DMZ |
| `admin` | `192.168.50.10` | LAN |
| `ubuntu-ws` | `192.168.50.30` | LAN |
| `wazuh` | `192.168.50.50` | LAN |

## Installation and configuration

```bash
sudo bash connect.sh ROLE                              # step 1: tools and key
sudo bash connect.sh ROLE <PFSENSE_UPLINK_ADDRESS>     # step 2: connect
sudo bash connect.sh off                               # disconnect
```

Keep the VM's adapter on NAT and run the script in the VM console: connecting cuts other sessions.

In step 2 the script:

1. Removes old fixed lab addresses from the normal network card, which would clash with the tunnel.
2. Writes `/etc/wireguard/lab.conf` and a guard script, `lab-guard.sh`.
3. Runs the guard from a systemd drop-in next to `wg-quick@lab`. Ubuntu 26.04 does not let `wg-quick` start other programs, which broke version 5.
4. Enables the service at boot, points DNS at pfSense, and checks for a handshake and a ping.

**The guard** creates `LABIN` and `LABOUT` chains that drop new traffic on any interface except the tunnel and loopback, apart from DHCP and the tunnel's own UDP connection to pfSense. IPv6 gets the same treatment.

The script embeds the public keys of this lab's firewall. For another deployment, replace both `K=` values.

### Windows

Windows uses the official WireGuard application. The configuration used in the lab had this shape:

```ini
[Interface]
PrivateKey = <GENERATED_BY_THE_APPLICATION>
Address = 192.168.50.20/32
DNS = 192.168.50.1
MTU = 1280

[Peer]
PublicKey = <PFSENSE_LAN_TUNNEL_PUBLIC_KEY>
Endpoint = <PFSENSE_UPLINK_ADDRESS>:51821
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 15
```

The old lab network card was then disabled, keeping the NAT card.

## Verification

```bash
sudo wg show                 # expect a recent handshake
sudo iptables -S LABOUT      # expect a final DROP rule
ip route get 172.16.0.1      # expect "dev lab"
```

## Security considerations

- Check the `DROP` line after every restart. A `PASS` from the script proves the tunnel, not the guard.
- If the tunnel service fails to start, the guard does not run either, and the VM keeps its normal Internet access.
- `off` removes the tunnel and guard but does not restore network settings the script changed. Take a snapshot first.
- Public keys are safe to share. Private keys and `lab.conf` are not; never show them on screen.

## Results

- The honeypot VM reported `tunnel is up` for `172.16.0.11` and `pfSense answers at 172.16.0.1` (recorded console output).
- The web and mail VMs reconnected after two restarts with the guard active, and the Wazuh server VM connected as `192.168.50.50`. Both are recorded in the owners' notes, not in screenshots.
- **Not tested:** disabling a peer on pfSense to confirm that the VM loses Internet access.
