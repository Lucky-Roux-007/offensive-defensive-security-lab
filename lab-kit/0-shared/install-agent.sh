#!/bin/bash
# install-agent.sh - install the Wazuh agent on Ubuntu and point it to the lab server.
# Run with: sudo bash install-agent.sh     (needs Internet, so do it before integration)
set -e
MANAGER=192.168.50.50
VERSION=4.14.12-1        # must never be newer than the Wazuh server
[ "$(id -u)" = 0 ] || { echo "Run it with sudo."; exit 1; }
apt-get update
apt-get install -y gnupg apt-transport-https curl
curl -fsS https://packages.wazuh.com/key/GPG-KEY-WAZUH \
  | gpg --no-default-keyring --keyring gnupg-ring:/usr/share/keyrings/wazuh.gpg --import
chmod 644 /usr/share/keyrings/wazuh.gpg
echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" \
  > /etc/apt/sources.list.d/wazuh.list
apt-get update
WAZUH_MANAGER="$MANAGER" apt-get install -y "wazuh-agent=$VERSION"
echo "wazuh-agent hold" | dpkg --set-selections      # no accidental upgrade
systemctl daemon-reload
systemctl enable --now wazuh-agent
echo "--- the agent will report to:"
grep "<address>" /var/ossec/etc/ossec.conf
