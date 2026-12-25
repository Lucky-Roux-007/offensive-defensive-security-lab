# SIM-TEST-001 · Incident review

**24 December 2026 · Controlled awareness exercise · Isolated lab**

Wazuh recorded a message arriving, a workstation opening the awareness page and five synthetic requests reaching the web server. The page had no form. The team started the marker script manually, so the requests do not establish that clicking the link executed code.

## Timeline

Use dashboard time throughout. The team observed a one-hour offset in terminal output and mail headers. Retain both original timestamps and time zones before comparing systems.

| Dashboard time | Observation | What it establishes |
|---|---|---|
| 16:18:00 | [Message accepted](../assets/screenshots/web-mail/alice-inbox-awareness-email.jpg) · 100132 | The test message reached Alice’s mailbox. Delivery alone says nothing about whether she read it. |
| 16:23:57 | [Awareness page](../assets/screenshots/wazuh/simulation-chain-rules-100130-100132.jpg) · 100131 | The workstation requested the page 5 minutes 57 seconds later. |
| 16:24:19–16:24:27 | [Five markers](../assets/screenshots/simulation/marker-script-run.jpg) · 100130 | The script received HTTP responses. The [dashboard](../assets/screenshots/wazuh/simulation-chain-rules-100130-100132.jpg) shows application alerts. |
| 16:26:03 and 16:35:25–29 | [Honeypot connections](../assets/screenshots/wazuh/honeypot-rules-100101.jpg) · 100101 | Kali contacted the decoy independently. The event does not establish activity by Alice. |

## How to review a repeat run

1. Record the exercise window, clock offsets, assigned hosts and marker before starting. Preserve the original zone and time on every export.
2. Match mail and web records using the marker, host and requested path. Compare the five web requests with distinct dashboard events. Record duplicate or missing events separately.
3. Check the honeypot source and destination against the address plan. Keep decoy traffic separate unless an identifier links it to the web activity.
4. If a host or event falls outside the exercise scope, pause the exercise and preserve the relevant logs for the lab owner. Remove private fields from any evidence shared publicly.
5. Record the sensor interface, rule ID and matching dashboard entry before marking a network alert as verified. Record an independent deny result before claiming prevention.

## Remaining evidence gap

The [workstation check](../assets/screenshots/suricata/custom-rules-live-check.jpg) and [pfSense alerts](../assets/screenshots/wazuh/suricata-alerts-from-pfsense.jpg) show different parts of the monitoring path. A matching custom signature on pfSense and Wazuh is still needed to confirm the entire path.

[Exercise notes](incident-simulation.md) · [Validation register](testing-and-results.md) · [Return to README](../README.md)
