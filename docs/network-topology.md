# Network topology

## Overall view

```mermaid
flowchart LR
    subgraph L2["Yahya's laptop, hotspot"]
        WEB["web 172.16.0.10"]
        MAIL["mail 172.16.0.12"]
    end
    subgraph L3["Yassine's laptop"]
        HP["honeypot 172.16.0.11"]
    end
    subgraph L1["Ziad's laptop"]
        KALI["Kali 10.0.0.5"]
        PF["pfSense<br/>WAN 10.0.0.2<br/>DMZ 172.16.0.1<br/>LAN 192.168.50.1"]
        ADM["Admin VM 192.168.50.10"]
    end
    subgraph L4["Youssef's laptop"]
        UBU["ubuntu-ws 192.168.50.30"]
        WIN["windows-ws 192.168.50.20"]
    end
    subgraph L5["Mehdi's laptop"]
        WAZ["Wazuh 192.168.50.50"]
    end

    WEB <-->|"DMZ tunnel"| PF
    MAIL <-->|"DMZ tunnel"| PF
    HP <-->|"DMZ tunnel"| PF
    KALI ---|"lab-wan"| PF
    PF ---|"LAN"| ADM
    PF <-->|"LAN tunnel"| UBU
    PF <-->|"LAN tunnel"| WIN
    PF <-->|"LAN tunnel"| WAZ
```

## Addressing

All zones use a `/24` mask. Names end in `.test`, which is reserved and never resolves on the public Internet.

| Machine | Address | Gateway |
|---|---|---|
| pfSense WAN | `10.0.0.2` | |
| Kali | `10.0.0.5` | `10.0.0.2` |
| pfSense DMZ | `172.16.0.1` | |
| web | `172.16.0.10` | `172.16.0.1` |
| honeypot | `172.16.0.11` | `172.16.0.1` |
| mail | `172.16.0.12` | `172.16.0.1` |
| pfSense LAN | `192.168.50.1` | |
| Admin VM | `192.168.50.10` | `192.168.50.1` |
| `windows-ws` | `192.168.50.20` | `192.168.50.1` |
| `ubuntu-ws` | `192.168.50.30` | `192.168.50.1` |
| Wazuh | `192.168.50.50` | `192.168.50.1` |

The team guide also has pfSense reach the Wi-Fi hotspot through a separate uplink, which it calls `INTERNET`. Tunnels connect to that address. It changes with the network, so it appears here as `<PFSENSE_UPLINK_ADDRESS>`.

## Routing and name resolution

- On a tunnelled VM, `AllowedIPs = 0.0.0.0/0` makes pfSense the only route, for lab and Internet traffic alike.
- A host firewall script on each tunnelled Ubuntu VM drops other traffic on its normal network card. See [WireGuard](wireguard.md).
- pfSense's DNS Resolver holds host overrides for `web`, `mail`, `honeypot` and `wazuh` under `lab.test`.
- pfSense is the intended time source for the zones.

## Traffic flow

```mermaid
flowchart LR
    WAN["WAN<br/>Kali"]
    LAN["LAN"]
    DMZ["DMZ"]
    NET["Internet"]
    WAZ["Wazuh 192.168.50.50"]
    FW["pfSense itself"]

    WAN -->|"web 80 443, mail 25 143, honeypot 22"| DMZ
    WAN -. blocked .-x LAN
    LAN -->|"web 80 443, mail 25 143, webmail 443"| DMZ
    LAN -->|"all except 25 465 587"| NET
    DMZ -->|"1514 1515 only"| WAZ
    DMZ -. blocked .-x LAN
    DMZ -->|"80 443 and DNS"| NET
    DMZ -->|"DNS, NTP, ping"| FW
```

Replies to an accepted connection pass automatically, because pfSense is stateful. The exact rules and their order are in [Firewall](firewall.md).

## How two machines talk

A request from `ubuntu-ws` to the web server travels like this:

1. `ubuntu-ws` encrypts the packet into its LAN tunnel, carried over the Wi-Fi.
2. pfSense decrypts it and applies the LAN rules to the inner packet.
3. If allowed, pfSense encrypts it into the DMZ tunnel to the web server.
4. The reply follows the same path back.

Machines never exchange lab traffic directly, so zone rules apply even between two VMs on one laptop or in one zone.
