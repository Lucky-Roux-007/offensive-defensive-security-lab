#!/bin/bash
# postfix-setup.sh - configure Postfix for the lab only. Run with: sudo bash postfix-setup.sh
set -e
postconf -e "myhostname = mail.lab.test"
postconf -e "mydomain = lab.test"
postconf -e "myorigin = lab.test"
postconf -e "mydestination = lab.test, mail.lab.test, localhost"
postconf -e "inet_interfaces = all"
postconf -e "inet_protocols = ipv4"
# Only this server and the LAN may use it as a relay. The WAN (Kali) may only
# deliver to lab.test mailboxes.
postconf -e "mynetworks = 127.0.0.0/8 192.168.50.0/24"
postconf -e "smtpd_relay_restrictions = permit_mynetworks, reject_unauth_destination"
postconf -e "relayhost ="
postconf -e "relay_domains ="
# Safety: anything that is not a lab.test mailbox is refused, never sent out.
postconf -e "default_transport = error:5.7.1 External delivery is disabled in this lab"
postconf -e "relay_transport = error:5.7.1 External delivery is disabled in this lab"
postconf -e "home_mailbox = Maildir/"
postconf -e "mailbox_command ="
postconf -e "disable_vrfy_command = yes"
# Write a log line whenever a message carries the lab marker header.
postconf -e "header_checks = regexp:/etc/postfix/header_checks"
cat > /etc/postfix/header_checks <<'H'
/^X-Lab-Test:/  WARN lab awareness exercise
H
postfix check
echo "Postfix configured."
