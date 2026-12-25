# Python log analyzer

## Purpose and role

[`log_analyzer.py`](../lab-kit/3-youssef-detection/log_analyzer.py) turns the [honeypot's](honeypot.md) JSON Lines log into statistics: who connected, to which ports, when, and how varied the attempts were. It is run by hand and does not read Suricata output.

## How it works

1. **Parsing.** One JSON object per line. `timestamp`, `remote_ip`, `local_port` and `data` are required. Empty lines are ignored.
2. **Malformed lines.** Invalid JSON, missing fields or bad values are skipped and counted; the first five are listed with their reason.
3. **Time.** Timestamps are converted to UTC. A timestamp without a zone is assumed to be UTC.
4. **Aggregation.** Events per source address (top 10), per port, and per minute, hour or day.
5. **Score.** A 0 to 100 value per source address:

```text
score = 50 × (monitored ports tried / monitored ports)
      + 50 × min(different non-empty payloads / 10, 1)
```

The score measures variety, not danger. It was invented for this project.

## Usage

```bash
python3 log_analyzer.py events.json
python3 log_analyzer.py events.json --bucket minute --out results
python3 log_analyzer.py events.json --ports 2121 2222 8080 8443   # practice-mode log
```

It needs Python 3; charts also need `python3-matplotlib`. With `--out` it writes `top_ips.csv`, `events_per_port.csv`, `timeline.csv`, `scores.csv`, `top_ips.png` and `timeline.png`. It opens no network ports.

## Verification: sample data

Run on [`sample_events.json`](../lab-kit/3-youssef-detection/sample_events.json) while preparing this repository:

```text
Valid events: 9
Skipped lines: 2
  line 8: Expecting value: line 1 column 1 (char 0)
  line 10: missing local_port
Period (UTC): 2026-01-01 12:00:05 to 2026-01-01 14:30:00

ip          events  ports  payloads  score
192.0.2.10  5       4      3         65.0
192.0.2.20  3       1      2         22.5
192.0.2.30  1       1      1         17.5
```

Worked example for `192.0.2.10`: four of four ports gives 50, three different payloads give 15, so 65.

![Bar chart of events per source address in the sample data](../assets/diagrams/log-analyzer-sample-top-ips.png)

![Bar chart of events per hour in the sample data](../assets/diagrams/log-analyzer-sample-timeline.png)

*Both charts come from the sample file, which uses documentation addresses. They are not lab traffic.*

## Security considerations

- Logs contain text chosen by strangers. Open the CSV files with care: a spreadsheet may treat a value as a formula.
- All events are held in memory, so very large logs need another approach.
- Keep real logs out of version control.

## Results

The analyzer's behaviour is confirmed on sample data only. No output from a run on the lab's own honeypot log is among the project files.
