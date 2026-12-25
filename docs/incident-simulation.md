# Controlled incident simulation

> [!CAUTION]
> Run this only in your own isolated lab. It uses invented mailboxes and data, a page that collects nothing, and a script that reads nothing from the machine.

## Objective

Follow one harmless incident across the lab and answer two questions at each step: was it blocked where it should be, and was it noticed?

## Participants

| Machine | Part played |
|---|---|
| Kali `10.0.0.5` | Outside attacker |
| Mail `172.16.0.12` | Receives the e-mail |
| `ubuntu-ws` `192.168.50.30` | The user, Alice |
| Web `172.16.0.10` | Hosts the awareness page and receives markers |
| Honeypot `172.16.0.11` | Attracts probing |
| pfSense, Suricata, Wazuh | Observe |

## Safety controls

- The sender, recipient and server are fixed in `send_awareness.sh`. It sends one message.
- The awareness page has no form, script or cookie.
- `marker.py` has a fixed destination and fixed text, ignores system proxies and asks for `YES` before sending.
- Postfix cannot deliver outside the lab.

## Procedure and expected events

| Step | Where | Action | Suricata | Wazuh |
|---|---|---|---|---|
| 1 | Kali | `bash send_awareness.sh` | 9000003 | 100132, 100112 |
| 2 | `ubuntu-ws` | Read the mail | None: encrypted | |
| 3 | `ubuntu-ws` | Open `http://web.lab.test/awareness/` | 9000005 | 100131, 100112 |
| 4 | `ubuntu-ws` | `python3 marker.py`, then `YES` | 9000001, five times | 100130, 100112 |
| 5 | Kali | `nc -w 3 172.16.0.11 22` | 9000002 | 100101, 100112 |
| 6 | Kali | `nmap -Pn -T4 -p1-100 172.16.0.10` | 9000004 | 100121 or 100122, 100112 |

Use the `http://` address in step 3, or Suricata cannot read the request. The blank form of this timeline is [`event_timeline.csv`](../lab-kit/2-yahya-services/event_timeline.csv).

## Observations, 24 December 2026

Times are from the Wazuh dashboard. VM terminals and mail headers show one hour earlier.

| Time | Observation | Evidence |
|---|---|---|
| 16:18:00 | E-mail from `10.0.0.5` accepted (rule 100132) | Wazuh, mail header |
| 16:23:57 | Alice's workstation opens the awareness page (100131) | Wazuh |
| 16:24:19 to 16:24:27 | Five marker requests (100130) | Wazuh, script output |
| 16:26:03 and 16:35:25 to 16:35:29 | Kali connects to the honeypot (100101). The dashboard histogram shows further connections from about 15:30 | [Wazuh](../assets/screenshots/wazuh/honeypot-rules-100101.jpg) |

![Alice's inbox with the awareness e-mail](../assets/screenshots/web-mail/alice-inbox-awareness-email.jpg)

*Step 1 and 2: the message in Alice's mailbox.*

![marker.py sending five fictional events, each answered with 200](../assets/screenshots/simulation/marker-script-run.jpg)

*Step 4: the marker script.*

![Wazuh alerts for the whole chain](../assets/screenshots/wazuh/simulation-chain-rules-100130-100132.jpg)

*Steps 1, 3 and 4 as seen by Wazuh.*

**Not captured for this run:** the Suricata alerts on pfSense with lab signatures (100112), and the port scan of step 6 with its firewall block alerts.

## Detection and correlation

- The marker `SIM-TEST-001` links the e-mail, the page requests and the alerts across tools.
- Steps 1 to 4 use **allowed** services. The firewall cannot stop them, so detection is what matters.
- Steps 5 and 6 touch a trap and blocked ports. The firewall limits them, and they can still be recorded.
- Sorting by time across the mail, web and honeypot agents rebuilds the sequence.

## Defensive measures

| Weakness shown | Measure |
|---|---|
| Forged internal sender accepted | SPF, DKIM, DMARC; refuse `@lab.test` senders from outside |
| User follows a link under time pressure | Awareness training, a simple way to report messages, link inspection |
| Script sends data over an allowed web port | Egress filtering or a proxy for workstations, host-based monitoring |
| Plain HTTP content is readable and alterable | HTTPS everywhere, with inspection where the IDS needs to see |
| Exposed services can be probed and guessed | Rate limiting, strong credentials, publish only what is needed |
| Alerts with nobody assigned to act | A written response procedure: triage, contain, recover, review |

## Lessons learned

- Segmentation and detection answer different questions; neither replaces the other.
- A detection pipeline is only proven for the parts that were seen to fire. Planned alerts are not results.
- Time must be consistent, or a timeline needs manual correction.
- Capture evidence at each step while the lab is running.
