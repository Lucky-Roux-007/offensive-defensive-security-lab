#!/usr/bin/env python3
"""log_analyzer.py - turn the honeypot's JSON log into statistics.

    python3 log_analyzer.py events.json
    python3 log_analyzer.py events.json --bucket minute --out results
    python3 log_analyzer.py events.json --ports 2121 2222 8080 8443     (dev log)

Input: one JSON object per line with at least timestamp, remote_ip, local_port, data.
Bad lines are skipped and counted, never silently ignored.

Sophistication score, per source IP, from 0 to 100:
    50 x (different monitored ports tried / monitored ports)
  + 50 x min(different non-empty payloads / 10, 1)
It is a metric made for this project, not a standard measure of severity.
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

REQUIRED = ("timestamp", "remote_ip", "local_port", "data")
FORMATS = {"minute": "%Y-%m-%d %H:%M", "hour": "%Y-%m-%d %H:00", "day": "%Y-%m-%d"}


def load(path):
    """Return (valid events, [(line number, reason), ...])."""
    events, bad = [], []
    with open(path, encoding="utf-8", errors="replace") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
                if not isinstance(raw, dict):
                    raise ValueError("not a JSON object")
                missing = [key for key in REQUIRED if key not in raw]
                if missing:
                    raise ValueError("missing " + ", ".join(missing))
                when = datetime.fromisoformat(str(raw["timestamp"]).replace("Z", "+00:00"))
                if when.tzinfo is None:             # no time zone given: assume UTC
                    when = when.replace(tzinfo=timezone.utc)
                events.append({
                    "time": when.astimezone(timezone.utc),
                    "ip": str(raw["remote_ip"]),
                    "port": int(raw["local_port"]),
                    "data": str(raw["data"] or "").strip(),
                })
            except (ValueError, TypeError) as exc:
                bad.append((number, str(exc)))
    return events, bad


def scores(events, monitored):
    ports, payloads, totals = defaultdict(set), defaultdict(set), Counter()
    for event in events:
        totals[event["ip"]] += 1
        if event["port"] in monitored:
            ports[event["ip"]].add(event["port"])
        if event["data"]:
            payloads[event["ip"]].add(event["data"])
    rows = []
    for ip, total in totals.items():
        score = 50 * len(ports[ip]) / len(monitored) + 50 * min(len(payloads[ip]) / 10, 1)
        rows.append((ip, total, len(ports[ip]), len(payloads[ip]), round(score, 1)))
    return sorted(rows, key=lambda row: (-row[4], -row[1], row[0]))


def table(title, header, rows):
    print(f"\n{title}\n" + "-" * len(title))
    rows = [[str(cell) for cell in row] for row in rows]
    widths = [max(len(row[i]) for row in [header, *rows]) for i in range(len(header))]
    for row in [header, *rows]:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())


def save_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)


def save_charts(folder, top, timeline):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("\nCharts skipped: install them with  sudo apt install python3-matplotlib")
        return
    fig, axis = plt.subplots(figsize=(8, 4.5))
    axis.barh([ip for ip, _ in reversed(top)], [count for _, count in reversed(top)])
    axis.set_xlabel("Events")
    axis.set_title("Most active source addresses")
    fig.tight_layout()
    fig.savefig(folder / "top_ips.png", dpi=150)
    fig, axis = plt.subplots(figsize=(8, 4.5))
    axis.bar([when for when, _ in timeline], [count for _, count in timeline])
    axis.set_ylabel("Events")
    axis.set_title("Events over time (UTC)")
    axis.tick_params(axis="x", rotation=60)
    fig.tight_layout()
    fig.savefig(folder / "timeline.png", dpi=150)


def main():
    parser = argparse.ArgumentParser(description="Analyze the honeypot JSON log")
    parser.add_argument("log")
    parser.add_argument("--bucket", choices=FORMATS, default="hour")
    parser.add_argument("--ports", type=int, nargs="+", default=[21, 22, 80, 443],
                        help="ports the honeypot monitors (used by the score)")
    parser.add_argument("--out", help="folder for CSV files and charts")
    args = parser.parse_args()

    try:
        events, bad = load(args.log)
    except OSError as exc:
        sys.exit(f"Cannot read {args.log}: {exc.strerror}")
    print(f"File: {args.log}\nValid events: {len(events)}\nSkipped lines: {len(bad)}")
    for number, reason in bad[:5]:
        print(f"  line {number}: {reason}")
    if not events:
        sys.exit("No valid event to analyze.")
    times = [event["time"] for event in events]
    print(f"Period (UTC): {min(times):%Y-%m-%d %H:%M:%S} to {max(times):%Y-%m-%d %H:%M:%S}")

    top = Counter(event["ip"] for event in events).most_common(10)
    ports = sorted(Counter(event["port"] for event in events).items())
    timeline = sorted(Counter(event["time"].strftime(FORMATS[args.bucket]) for event in events).items())
    ranking = scores(events, set(args.ports))
    score_header = ["ip", "events", "ports", "payloads", "score"]
    table("Top 10 source addresses", ["ip", "events"], top)
    table("Events per port", ["port", "events"], ports)
    table(f"Events per {args.bucket} (UTC)", [args.bucket, "events"], timeline)
    table("Experimental sophistication score (0-100)", score_header, ranking[:10])

    if args.out:
        folder = Path(args.out)
        folder.mkdir(parents=True, exist_ok=True)
        save_csv(folder / "top_ips.csv", ["ip", "events"], top)
        save_csv(folder / "events_per_port.csv", ["port", "events"], ports)
        save_csv(folder / "timeline.csv", [args.bucket + "_utc", "events"], timeline)
        save_csv(folder / "scores.csv", score_header, ranking)
        save_charts(folder, top, timeline)
        print(f"\nResults saved in {folder}/")


if __name__ == "__main__":
    main()
