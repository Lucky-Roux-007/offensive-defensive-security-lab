# Web and mail services

## Purpose and role

The web and mail servers are the services the lab publishes from the DMZ. They give the firewall something to protect, the IDS something to inspect, and the [simulation](incident-simulation.md) its path.

## How it works

```text
Kali --SMTP 25--> Postfix --> Maildir <-- Dovecot <--IMAP 143 (STARTTLS)-- Alice
Alice --HTTP 80 / HTTPS 443--> Apache
```

- **Apache** serves `/var/www/lab`. Only the home page redirects to HTTPS. `/awareness/` and `/marker/` also answer on plain HTTP so that Suricata can read them.
- **TLS** uses a self-signed certificate: traffic is encrypted, but browsers warn because no trusted authority vouches for the server's identity. TLS 1.2 and 1.3 only.
- **Postfix** (the mail transfer agent) accepts mail over SMTP and writes it to the recipient's `Maildir`.
- **Dovecot** authenticates the user and gives access to that `Maildir` over IMAP. Plaintext login is refused before STARTTLS.

## Files

All in [`lab-kit/2-yahya-services/`](../lab-kit/2-yahya-services/):

| File | Purpose |
|---|---|
| `lab-web.conf` | Apache virtual hosts for ports 80 and 443 |
| `site/` | Home page, awareness page, marker file, IDS test file |
| `postfix-setup.sh` | Lab-only Postfix configuration |
| `99-lab.conf` | Dovecot settings (Dovecot 2.3, Ubuntu 24.04) |
| `send_awareness.sh` | Sends the single awareness e-mail |
| `marker.py` | Sends five fictional events |
| `netplan-web.yaml`, `netplan-mail.yaml` | Fixed addresses for the solo build stage |
| `event_timeline.csv` | Blank timeline with the expected rule for each step |

## Installation and configuration

### Web server

```bash
sudo apt install -y apache2 openssl curl
sudo mkdir -p /var/www/lab /etc/ssl/lab
sudo cp -r lab-kit/2-yahya-services/site/. /var/www/lab/
sudo openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 365 \
  -keyout /etc/ssl/lab/web.key -out /etc/ssl/lab/web.crt \
  -subj "/C=MA/O=Secure Network Lab/CN=web.lab.test" \
  -addext "subjectAltName=DNS:web.lab.test,IP:172.16.0.10"
sudo chmod 600 /etc/ssl/lab/web.key
sudo cp lab-kit/2-yahya-services/lab-web.conf /etc/apache2/sites-available/
sudo a2enmod ssl && sudo a2dissite 000-default && sudo a2ensite lab-web
sudo apache2ctl configtest && sudo systemctl restart apache2
```

### Mail server

```bash
echo "postfix postfix/main_mailer_type select Local only" | sudo debconf-set-selections
echo "postfix postfix/mailname string lab.test" | sudo debconf-set-selections
sudo DEBIAN_FRONTEND=noninteractive apt install -y postfix dovecot-imapd
sudo bash lab-kit/2-yahya-services/postfix-setup.sh
sudo cp lab-kit/2-yahya-services/99-lab.conf /etc/dovecot/conf.d/
sudo systemctl restart postfix dovecot

# Two test mailboxes without shell access
sudo useradd -m -s /usr/sbin/nologin alice
sudo useradd -m -s /usr/sbin/nologin bob
sudo passwd alice && sudo passwd bob
```

> [!IMPORTANT]
> `99-lab.conf` is written for Dovecot 2.3. The integrated mail VM ran Ubuntu 26.04 with Dovecot 2.4, which needed a rewritten configuration. **That file is not among the project files**, so on 26.04 the Dovecot step above will not work as is.

## Preventing external mail delivery

| Control | Effect |
|---|---|
| `smtpd_relay_restrictions = permit_mynetworks, reject_unauth_destination` | Strangers can deliver only to `lab.test` mailboxes |
| `mynetworks = 127.0.0.0/8 192.168.50.0/24` | Only the server and the LAN count as trusted |
| `default_transport` and `relay_transport` set to `error:` | Nothing leaves, even from a trusted source |
| `relayhost` and `relay_domains` empty | No upstream relay |
| pfSense DMZ rule 7 | Blocks outbound TCP 25, 465 and 587 |

A `header_checks` entry also logs a warning for any message carrying `X-Lab-Test:`, which Wazuh rule 100132 picks up.

## Webmail

A webmail page (Roundcube) was added on the mail VM during integration. It is served over HTTPS, allowed only from the LAN by firewall rule 2b and by an Apache address restriction, and uses the same Postfix and Dovecot behind it. Ubuntu 26.04's Roundcube package needed a patch for a function name clash with PHP 8.5.

The installer, the patch and the webmail configuration are **not included** in the project files.

## Protocols and ports

| Service | Port | Reachable from |
|---|---|---|
| HTTP, HTTPS | 80, 443 on web | WAN, LAN |
| SMTP | 25 on mail | WAN, LAN |
| IMAP with STARTTLS | 143 on mail | WAN, LAN |
| Webmail | 443 on mail | LAN |

## Verification

```bash
# Web
curl -sI http://172.16.0.10/ | head -3                 # 302 to HTTPS
curl -sk https://172.16.0.10/ | grep "<h1>"
curl -s  http://172.16.0.10/awareness/ | grep "<h1>"

# Mail
sudo ss -ltnp | grep -E ':(25|143) '
swaks --server 172.16.0.12 --from bob@lab.test --to alice@lab.test       # queued
swaks --server 172.16.0.12 --from bob@lab.test --to someone@example.com  # refused
curl -k --ssl-reqd --user alice "imap://172.16.0.12/INBOX;MAILINDEX=1"   # asks for the password
```

## Security considerations

- Basic SMTP does not verify the sender, so Kali can send as `it-support@lab.test`. SPF, DKIM and DMARC would reduce this; they are left out on purpose.
- SMTP on port 25 is unencrypted here, which lets Suricata read the lab header. STARTTLS and HTTPS traffic is opaque to it.
- IMAP and SMTP are reachable from the simulated WAN. Weak mailbox passwords would be exposed to guessing, and the lab sets no rate limit.

## Results

![curl shows 302 on HTTP, 200 on HTTPS, and a test file written](../assets/screenshots/web-mail/web-redirect-https-and-fim-test-file.jpg)

*From `ubuntu-ws`: HTTP answers 302, HTTPS answers 200. The third command creates the file integrity test file.*

![Alice's mailbox read over IMAP showing the awareness e-mail from 10.0.0.5](../assets/screenshots/web-mail/alice-inbox-awareness-email.jpg)

*Alice's inbox over IMAP with STARTTLS: the awareness e-mail arrived from `10.0.0.5`. A machine name in `Message-Id` is redacted.*

![HTML source of the awareness page](../assets/screenshots/web-mail/awareness-page-source.jpg)

*The awareness page: no form, script or cookie.*
