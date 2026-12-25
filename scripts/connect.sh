#!/bin/bash
# connect.sh - connect this VM to the lab firewall through a private tunnel (WireGuard).
#
#   Version 6, same Wi-Fi as Ziad. Keep the VM's network card on NAT (Bridged also works).
#   STEP 1, at home, needs Internet:   sudo bash connect.sh ROLE
#           It prints one line. Send that line to Ziad.
#   STEP 2, when Ziad gives you his address:
#           sudo bash connect.sh ROLE ADDRESS
#
#   ROLE is one of:  web  honeypot  mail  wazuh  ubuntu-ws  admin
#   Undo everything: sudo bash connect.sh off
#
# Run it in the VM's own window, not over SSH.
set -e
[ "$(id -u)" = 0 ] || { echo "Run it with sudo."; exit 1; }
D=/etc/wireguard; ROLE=$1; EP=$2; PUB=$3
case "$ROLE" in
  web)       IP=172.16.0.10 ;;
  honeypot)  IP=172.16.0.11 ;;
  mail)      IP=172.16.0.12 ;;
  wazuh)     IP=192.168.50.50 ;;
  ubuntu-ws) IP=192.168.50.30 ;;
  admin)     IP=192.168.50.10 ;;
  off) systemctl disable --now wg-quick@lab 2>/dev/null || wg-quick down lab 2>/dev/null || true
       echo "Disconnected from the lab. Normal network is back."; exit 0 ;;
  *) sed -n '2,16p' "$0"; exit 1 ;;
esac
case "$IP" in 172.*) GW=172.16.0.1; PORT=51820; K=JT41DYgVTzqybNjOQCPPmKqpgsmutkmb4YTpfbviNEo= ;; *) GW=192.168.50.1; PORT=51821; K=Z/kmrWsIykx+bxHWBRJP1kzXTpaSEyey+WNm1oXKqjo= ;; esac
# K is the PUBLIC key of Ziad's pfSense for this zone. Public keys are not secret.
[ -n "$LAB_TEST" ] || PUB=$K

# An old fixed lab address on the normal network card would clash with the tunnel.
fix_old() {
OLD=$(ip -4 -o addr show | awk '$2 !~ /^(lo|lab)$/ && $4 ~ /^(10\.0\.0\.|172\.16\.0\.|192\.168\.50\.)/ {print $2}' | sort -u)
if [ -n "$OLD" ]; then
  echo "Removing the old fixed lab address from: $OLD"
  if systemctl is-active --quiet NetworkManager; then
    for i in $OLD; do
      C=$(nmcli -g GENERAL.CONNECTION device show "$i")
      nmcli connection modify "$C" ipv4.method auto ipv4.addresses "" ipv4.gateway "" ipv4.dns "" ipv4.routes ""
      timeout 20 nmcli connection up "$C" >/dev/null 2>&1 || true
    done
  else
    B=/root/netplan-before-lab; mkdir -p $B; mv /etc/netplan/*.yaml $B/
    { echo "network:"; echo "  version: 2"; echo "  ethernets:"
      for i in $(ls /sys/class/net | grep -E '^(en|eth)'); do
        echo "    $i: {dhcp4: true, dhcp6: false, optional: true}"; done; } > /etc/netplan/01-lab-uplink.yaml
    netplan apply; echo "Your old network files are kept in $B"
  fi
  sleep 8
fi
return 0; }

# --- step 1: tools and key -------------------------------------------------
online() { timeout 12 getent ahostsv4 archive.ubuntu.com >/dev/null 2>&1; }
APT="apt-get -o DPkg::Lock::Timeout=1800"
if [ -z "$EP" ] && [ -z "$LAB_TEST" ] && ! online; then
  fix_old; online || { echo "STOP: this VM has no Internet. In the VM settings, keep its card on NAT and tick Connected, then try again."; exit 1; }
fi
if ! command -v wg >/dev/null || ! command -v iptables >/dev/null; then
  $APT update; $APT install -y wireguard-tools iptables curl
fi
umask 077; mkdir -p $D
[ -s $D/lab.key ] || wg genkey > $D/lab.key
MYPUB=$(wg pubkey < $D/lab.key)
if [ -z "$EP" ]; then
  echo; echo "Ready. Send Ziad this line (a public key is safe to share):"; echo
  echo "    $ROLE  $IP  $MYPUB"; echo; exit 0
fi

# --- step 2: checks --------------------------------------------------------
[[ "$EP" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "ADDRESS must look like 192.168.43.20 (got: $EP)"; exit 1; }
[[ "$PUB" =~ ^[A-Za-z0-9+/]{42}[AEIMQUYcgkosw048]=$ ]] || { echo "ZIADKEY is not complete: it has 44 characters and ends with ="; exit 1; }
[ "$PUB" != "$MYPUB" ] || { echo "That is your own key. You need Ziad's."; exit 1; }
[ -z "$LAB_TEST" ] && systemctl stop wg-quick@lab 2>/dev/null || wg-quick down lab >/dev/null 2>&1 || true

fix_old
ip route get "$EP" >/dev/null 2>&1 || { echo "STOP: this VM has no network. Keep its adapter on NAT, with Connected ticked."; exit 1; }

# --- step 2: the tunnel ----------------------------------------------------
cat > $D/lab-guard.sh <<G
#!/bin/bash
# While the tunnel is up, this VM talks to the lab only through pfSense.
for c in "iptables INPUT LABIN" "iptables OUTPUT LABOUT" "ip6tables INPUT LABIN" "ip6tables OUTPUT LABOUT"; do set -- \$c
  \$1 -w -D \$2 -j \$3 2>/dev/null; \$1 -w -F \$3 2>/dev/null; \$1 -w -X \$3 2>/dev/null; done
[ "\$LABGUARD" = off ] && exit 0
command -v resolvectl >/dev/null && { resolvectl dns lab $GW; resolvectl domain lab "~." lab.test; }
for t in iptables ip6tables; do \$t -w -N LABIN 2>/dev/null || continue; \$t -w -N LABOUT
  \$t -w -A LABIN -i lo -j RETURN;  \$t -w -A LABIN -i lab -j RETURN
  \$t -w -A LABOUT -o lo -j RETURN; \$t -w -A LABOUT -o lab -j RETURN
  \$t -w -A LABIN -m conntrack --ctstate ESTABLISHED,RELATED -j RETURN
  \$t -w -A LABOUT -m conntrack --ctstate ESTABLISHED,RELATED -j RETURN
done
iptables -w -A LABIN -p udp --dport 68 -j RETURN; iptables -w -A LABOUT -p udp --dport 67 -j RETURN
iptables -w -A LABOUT -d $EP -p udp --dport $PORT -j RETURN
for t in iptables ip6tables; do \$t -w -A LABIN -j DROP 2>/dev/null; \$t -w -A LABOUT -j DROP 2>/dev/null
  \$t -w -I INPUT -j LABIN 2>/dev/null; \$t -w -I OUTPUT -j LABOUT 2>/dev/null; done
exit 0
G
cat > $D/lab.conf <<C
[Interface]
PrivateKey = $(cat $D/lab.key)
Address = $IP/32
MTU = 1200

[Peer]
PublicKey = $PUB
Endpoint = $EP:$PORT
AllowedIPs = 0.0.0.0/0
PersistentKeepalive = 15
C
if [ -n "$LAB_TEST" ]; then wg-quick up lab >/dev/null 2>&1; bash $D/lab-guard.sh
else
  # The protection runs next to wg-quick, not inside it: Ubuntu 26.04 does not
  # let wg-quick start other programs.
  U=/etc/systemd/system/wg-quick@lab.service.d; mkdir -p $U
  printf '[Service]\nExecStartPost=/bin/bash %s\nExecStopPost=/usr/bin/env LABGUARD=off /bin/bash %s\n' $D/lab-guard.sh $D/lab-guard.sh > $U/guard.conf
  chmod 755 $U; chmod 644 $U/guard.conf; systemctl daemon-reload
  systemctl enable wg-quick@lab >/dev/null 2>&1
  if ! systemctl restart wg-quick@lab; then
    echo "FAIL  the tunnel service did not start. Send Ziad a screenshot of this:"
    journalctl -u wg-quick@lab -n 15 --no-pager -o cat; exit 1
  fi
fi

# --- step 2: did it work? --------------------------------------------------
echo -n "Connecting"; for i in $(seq 15); do
  T=$(wg show lab latest-handshakes | awk '{print $2}'); [ "${T:-0}" != 0 ] && break; echo -n .; sleep 1; done; echo
if [ "${T:-0}" = 0 ]; then
  echo "FAIL  no answer from pfSense. Check, in this order:"
  echo "      1. same Wi-Fi or hotspot as Ziad, and his pfSense is on"
  echo "      2. ADDRESS is $EP: is it still the INTERNET address of his pfSense?"
  echo "      3. Ziad added this key for $IP:  $MYPUB"
  exit 1
fi
echo "PASS  tunnel is up, this VM is $IP"
ping -c 2 -W 2 $GW >/dev/null 2>&1 && echo "PASS  pfSense answers at $GW" || { echo "FAIL  tunnel is up but $GW does not answer. Tell Ziad: check the interface address and Allowed IPs $IP/32"; exit 1; }
echo "Done. It reconnects by itself after a restart."
