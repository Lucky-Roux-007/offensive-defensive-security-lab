##############################################################################
# UPDATED 22 Dec 2026. The LAN is now 192.168.50.x (Wazuh = 192.168.50.50).
# There are no switches. Skip every step about VirtualBox networks, cables or
# Bridged adapters until Ziad sends the new Wi-Fi connection instructions.
##############################################################################

LAB KIT - secure network project

Keep this folder exactly as it is. Each PDF guide refers to files by these paths.
Copy code from HERE, never from a PDF: copying from a PDF can break spaces and lines.

commands             every command from the guides, one text file per person
0-shared             address script for Kali, agent installer, wiring check, zone tests,
                     stand-ins, report template
1-ziad-network       firewall rules and port matrix as tables
2-yahya-services     web, mail and simulation files
3-youssef-detection  Suricata rules, sample traffic, log analyzer
4-yassine-honeypot   honeypot, service file, test clients
5-mehdi-wazuh        decoders, rules, agent groups, test lines

Everything here is for an isolated lab that you own. Do not point the test
tools at any other machine or network.
