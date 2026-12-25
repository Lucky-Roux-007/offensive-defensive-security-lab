#!/bin/bash
# kali-network.sh - give a Kali VM its lab address. Run: sudo bash kali-network.sh MODE
#   wan          10.0.0.5      the real test machine
#   admin-lan    192.168.50.10  Ziad's machine with a browser for the pfSense page
#   standin-dmz  172.16.0.10, .11 and .12   pretends to be the three DMZ servers
#   standin-lan  192.168.50.50 and .30       pretends to be Wazuh and the workstation
set -e
[ "$(id -u)" = 0 ] || { echo "Run it with sudo."; exit 1; }
CON=$(nmcli -g NAME,TYPE connection show | awk -F: '$2 ~ /ethernet/ {print $1; exit}')
[ -n "$CON" ] || { echo "No wired connection found."; exit 1; }
case "$1" in
  wan) ADDR="10.0.0.5/24"; GW=10.0.0.2; DNS=""; ROUTES="" ;;  # everything goes to pfSense
  admin-lan) ADDR="192.168.50.10/24"; GW=192.168.50.1; DNS=192.168.50.1; ROUTES="" ;;
  standin-dmz) ADDR="172.16.0.10/24,172.16.0.11/24,172.16.0.12/24"; GW=172.16.0.1; DNS=172.16.0.1; ROUTES="" ;;
  standin-lan) ADDR="192.168.50.50/24,192.168.50.30/24"; GW=192.168.50.1; DNS=192.168.50.1; ROUTES="" ;;
  *) sed -n '2,6p' "$0"; exit 1 ;;
esac
nmcli connection modify "$CON" ipv4.method manual ipv4.addresses "$ADDR" ipv4.gateway "$GW" \
      ipv4.dns "$DNS" ipv4.routes "$ROUTES" ipv6.method disabled
nmcli connection up "$CON" >/dev/null
if [ "$1" = wan ]; then
  sed -i '/lab\.test/d' /etc/hosts
  echo "172.16.0.10 web.lab.test" >> /etc/hosts
  echo "172.16.0.12 mail.lab.test" >> /etc/hosts
  # Safety: lab traffic must go to pfSense, never out to a real network.
  for t in 192.168.50.50 172.16.0.10; do
    ip route get $t | grep -q "via 10.0.0.2" || { echo "STOP: $t is not routed through pfSense. Do not scan anything."; exit 1; }
  done
  echo "Routes checked: lab networks go through pfSense (10.0.0.2)."
fi
ip -4 -brief address
