# Secure network infrastructure and controlled incident simulation

Rules: past tense for what you did, present tense for how things work. Every figure
has a number, a caption and a sentence in the text that refers to it. Every claim
about the lab points to a figure, a log line or a test. No passwords or keys.

## 1. Background and objectives (Yassine)
## 2. Architecture, topology and IP plan (Ziad)
Answer: Why separate the network into WAN, LAN and DMZ?
## 3. Firewall and segmentation (Ziad)
Answer: Why should a public-facing server not have unrestricted access to the LAN?
## 4. HTTPS web and mail services (Yahya)
## 5. Suricata and parallel processing (Youssef)
Answer: How do a traditional firewall, an IDS and an IPS differ? Which interfaces does Suricata monitor in our lab?
## 6. Honeypot and network programming (Yassine)
Answer: How does the honeypot create its sockets and handle a TCP connection? How does it keep accepting connections while a client is handled? What is recorded in the JSON files?
## 7. Log analyzer (Youssef)
Answer: How does the analyzer turn raw events into statistics?
## 8. Wazuh, FIM and concurrency (Mehdi)
Answer: What is the difference between a Wazuh agent and the manager?
## 9. Simulation, traces and mitigations (Yahya)
Answer: Which traces make it possible to identify the scenario? Which rules or measures would reduce the risk?
## 10. Tests and results (Youssef, with each owner's rows)
## 11. Difficulties, limitations, recommendations and conclusion (Mehdi, with input from all)
Answer: What limitations did you encounter, and what would you do differently?
## Appendices: code, configurations, evidence index (each owner; Mehdi indexes)
