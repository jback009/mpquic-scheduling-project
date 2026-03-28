#!/usr/bin/env python3
import csv
import os
from pathlib import Path
from collections import defaultdict

import matplotlib.pyplot as plt

HOME = Path.home()
ARCHIVE_DIR = HOME / "quiche" / "results" / "archive"


def read_csv(path):
    with open(path, "r", newline="") as f:
        return list(csv.DictReader(f))


def safe_float(x, default=0.0):
    try:
        return float(x)
    except Exception:
        return default


def safe_int(x, default=0):
    try:
        return int(float(x))
    except Exception:
        return default


def load_timeseries_by_key(rows, key_field):
    series = defaultdict(lambda: {"x": [], "y": []})
    for row in rows:
        key = row[key_field]
        x = safe_float(row["time_bin_ms"])
        y = safe_float(row["throughput_mbps"])
        series[key]["x"].append(x)
        series[key]["y"].append(y)
    return series


def plot_path_timeseries(run_dir: Path, run_name: str):
    csv_path = run_dir / f"{run_name}.throughput_timeseries.csv"
    if not csv_path.exists():
        print(f"Missing {csv_path}")
        return

    rows = read_csv(csv_path)
    if not rows:
        print(f"No rows in {csv_path}")
        return

    series = load_timeseries_by_key(rows, "to_addr")

    plt.figure(figsize=(10, 6))
    for to_addr, data in sorted(series.items()):
        plt.plot(data["x"], data["y"], marker="o", label=to_addr)

    plt.xlabel("Time since connection start (ms)")
    plt.ylabel("Throughput (Mbps)")
    plt.title(f"{run_name} - Per-path throughput over time")
    plt.legend()
    plt.tight_layout()
    plt.savefig(run_dir / f"{run_name}.throughput_paths.png", dpi=200)
    plt.close()


def plot_stream_timeseries(run_dir: Path, run_name: str):
    csv_path = run_dir / f"{run_name}.stream_throughput_timeseries.csv"
    if not csv_path.exists():
        print(f"Missing {csv_path}")
        return

    rows = read_csv(csv_path)
    if not rows:
        print(f"No rows in {csv_path}")
        return

    series = load_timeseries_by_key(rows, "stream_id")

    plt.figure(figsize=(10, 6))
    for stream_id, data in sorted(series.items(), key=lambda kv: int(kv[0])):
        plt.plot(data["x"], data["y"], marker="o", label=f"stream {stream_id}")

    plt.xlabel("Time since connection start (ms)")
    plt.ylabel("Throughput (Mbps)")
    plt.title(f"{run_name} - Per-stream throughput over time")
    plt.legend()
    plt.tight_layout()
    plt.savefig(run_dir / f"{run_name}.throughput_streams.png", dpi=200)
    plt.close()


def build_completion_summary():
    out_path = ARCHIVE_DIR / "completion_summary.csv"
    fieldnames = [
        "run_name",
        "scheduler",
        "cc_algorithm",
        "stream_id",
        "resource_name",
        "object_class",
        "total_size",
        "arrival_time_ms",
        "finish_time_ms",
        "completion_time_ms",
        "deadline_ms",
        "deadline_miss",
    ]

    all_rows = []

    for run_dir in sorted(ARCHIVE_DIR.iterdir()):
        if not run_dir.is_dir():
            continue

        run_name = run_dir.name
        comp_path = run_dir / f"{run_name}.completion.csv"
        if not comp_path.exists():
            continue

        rows = read_csv(comp_path)
        scheduler, cc = run_name.split("_", 1)
        for row in rows:
            out_row = {
                "run_name": run_name,
                "scheduler": scheduler,
                "cc_algorithm": cc,
            }
            for k in fieldnames[3:]:  # skip run_name, scheduler, cc
                out_row[k] = row.get(k, "")
            all_rows.append(out_row)

    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Wrote {out_path}")


def plot_completion_bar_charts():
    summary_path = ARCHIVE_DIR / "completion_summary.csv"
    if not summary_path.exists():
        print(f"Missing {summary_path}")
        return

    rows = read_csv(summary_path)
    if not rows:
        print(f"No rows in {summary_path}")
        return

    grouped = defaultdict(dict)
    for row in rows:
        run_name = row["run_name"]
        obj = row["object_class"]
        ct = safe_float(row["completion_time_ms"])
        grouped[run_name][obj] = ct

    run_names = sorted(grouped.keys())
    object_classes = ["small", "medium", "large"]

    for obj in object_classes:
        xs = []
        ys = []
        for run_name in run_names:
            if obj in grouped[run_name]:
                xs.append(run_name)
                ys.append(grouped[run_name][obj])

        if not xs:
            continue

        plt.figure(figsize=(12, 6))
        plt.bar(xs, ys)
        plt.xticks(rotation=45, ha="right")
        plt.xlabel("Run")
        plt.ylabel("Completion time (ms)")
        plt.title(f"Completion time by run - {obj}")
        plt.tight_layout()
        plt.savefig(ARCHIVE_DIR / f"completion_{obj}.png", dpi=200)
        plt.close()


def main():
    if not ARCHIVE_DIR.exists():
        raise SystemExit(f"Archive dir not found: {ARCHIVE_DIR}")

    for run_dir in sorted(ARCHIVE_DIR.iterdir()):
        if not run_dir.is_dir():
            continue
        run_name = run_dir.name
        print(f"Plotting {run_name}")
        plot_path_timeseries(run_dir, run_name)
        plot_stream_timeseries(run_dir, run_name)

    build_completion_summary()
    plot_completion_bar_charts()
    print("Done.")


if __name__ == "__main__":
    main()