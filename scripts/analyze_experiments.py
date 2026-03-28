#!/usr/bin/env python3
import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path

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

def parse_run_name(run_name: str):
    parts = run_name.split("_")
    if len(parts) < 3:
        raise ValueError(f"Unexpected run name format: {run_name}")
    scheduler = parts[0]
    cc = parts[1]
    trial = parts[2]
    return scheduler, cc, trial

def percentile(values, p):
    if not values:
        return 0.0
    values = sorted(values)
    if len(values) == 1:
        return values[0]
    k = (len(values) - 1) * p
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return values[int(k)]
    d0 = values[f] * (c - k)
    d1 = values[c] * (k - f)
    return d0 + d1

def build_completion_summary():
    out_path = ARCHIVE_DIR / "completion_summary.csv"
    fieldnames = [
        "run_name",
        "scheduler",
        "cc_algorithm",
        "trial",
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

        scheduler, cc, trial = parse_run_name(run_name)
        rows = read_csv(comp_path)

        for row in rows:
            out_row = {
                "run_name": run_name,
                "scheduler": scheduler,
                "cc_algorithm": cc,
                "trial": trial,
                "stream_id": row.get("stream_id", ""),
                "resource_name": row.get("resource_name", ""),
                "object_class": row.get("object_class", ""),
                "total_size": row.get("total_size", ""),
                "arrival_time_ms": row.get("arrival_time_ms", ""),
                "finish_time_ms": row.get("finish_time_ms", ""),
                "completion_time_ms": row.get("completion_time_ms", ""),
                "deadline_ms": row.get("deadline_ms", ""),
                "deadline_miss": row.get("deadline_miss", ""),
            }
            all_rows.append(out_row)

    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Wrote {out_path}")
    return all_rows

def write_miss_rate_by_run(rows):
    out_path = ARCHIVE_DIR / "miss_rate_by_run.csv"
    grouped = defaultdict(lambda: {"scheduler": "", "cc": "", "trial": "", "total": 0, "miss": 0})

    for r in rows:
        run_name = r["run_name"]
        g = grouped[run_name]
        g["scheduler"] = r["scheduler"]
        g["cc"] = r["cc_algorithm"]
        g["trial"] = r["trial"]
        g["total"] += 1
        if str(r["deadline_miss"]).lower() == "true":
            g["miss"] += 1

    with open(out_path, "w", newline="") as f:
        fieldnames = ["run_name", "scheduler", "cc_algorithm", "trial", "total_requests", "misses", "miss_rate"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for run_name in sorted(grouped):
            g = grouped[run_name]
            total = g["total"]
            miss = g["miss"]
            writer.writerow({
                "run_name": run_name,
                "scheduler": g["scheduler"],
                "cc_algorithm": g["cc"],
                "trial": g["trial"],
                "total_requests": total,
                "misses": miss,
                "miss_rate": f"{miss / total:.6f}" if total else "0.000000",
            })

    print(f"Wrote {out_path}")

def write_miss_rate_by_sched_cc(rows):
    out_path = ARCHIVE_DIR / "miss_rate_by_sched_cc.csv"
    grouped = defaultdict(list)

    by_run = defaultdict(lambda: {"scheduler": "", "cc": "", "total": 0, "miss": 0})
    for r in rows:
        run_name = r["run_name"]
        g = by_run[run_name]
        g["scheduler"] = r["scheduler"]
        g["cc"] = r["cc_algorithm"]
        g["total"] += 1
        if str(r["deadline_miss"]).lower() == "true":
            g["miss"] += 1

    for run_name, g in by_run.items():
        rate = g["miss"] / g["total"] if g["total"] else 0.0
        grouped[(g["scheduler"], g["cc"])].append(rate)

    with open(out_path, "w", newline="") as f:
        fieldnames = ["scheduler", "cc_algorithm", "trials", "avg_miss_rate", "min_miss_rate", "max_miss_rate"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for (scheduler, cc) in sorted(grouped):
            vals = grouped[(scheduler, cc)]
            writer.writerow({
                "scheduler": scheduler,
                "cc_algorithm": cc,
                "trials": len(vals),
                "avg_miss_rate": f"{statistics.mean(vals):.6f}",
                "min_miss_rate": f"{min(vals):.6f}",
                "max_miss_rate": f"{max(vals):.6f}",
            })

    print(f"Wrote {out_path}")

def write_miss_rate_by_object(rows):
    out_path = ARCHIVE_DIR / "miss_rate_by_object.csv"
    grouped = defaultdict(lambda: {"total": 0, "miss": 0})

    for r in rows:
        key = (r["scheduler"], r["cc_algorithm"], r["object_class"])
        grouped[key]["total"] += 1
        if str(r["deadline_miss"]).lower() == "true":
            grouped[key]["miss"] += 1

    with open(out_path, "w", newline="") as f:
        fieldnames = ["scheduler", "cc_algorithm", "object_class", "total_requests", "misses", "miss_rate"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for key in sorted(grouped):
            scheduler, cc, obj = key
            total = grouped[key]["total"]
            miss = grouped[key]["miss"]
            writer.writerow({
                "scheduler": scheduler,
                "cc_algorithm": cc,
                "object_class": obj,
                "total_requests": total,
                "misses": miss,
                "miss_rate": f"{miss / total:.6f}" if total else "0.000000",
            })

    print(f"Wrote {out_path}")

def write_completion_by_sched_cc_object(rows):
    out_path = ARCHIVE_DIR / "completion_by_sched_cc_object.csv"
    grouped = defaultdict(list)

    for r in rows:
        key = (r["scheduler"], r["cc_algorithm"], r["object_class"])
        grouped[key].append(safe_float(r["completion_time_ms"]))

    with open(out_path, "w", newline="") as f:
        fieldnames = ["scheduler", "cc_algorithm", "object_class", "count", "mean_ms", "median_ms", "p95_ms", "min_ms", "max_ms"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for key in sorted(grouped):
            scheduler, cc, obj = key
            vals = grouped[key]
            writer.writerow({
                "scheduler": scheduler,
                "cc_algorithm": cc,
                "object_class": obj,
                "count": len(vals),
                "mean_ms": f"{statistics.mean(vals):.3f}",
                "median_ms": f"{statistics.median(vals):.3f}",
                "p95_ms": f"{percentile(vals, 0.95):.3f}",
                "min_ms": f"{min(vals):.3f}",
                "max_ms": f"{max(vals):.3f}",
            })

    print(f"Wrote {out_path}")

def main():
    rows = build_completion_summary()
    write_miss_rate_by_run(rows)
    write_miss_rate_by_sched_cc(rows)
    write_miss_rate_by_object(rows)
    write_completion_by_sched_cc_object(rows)
    print("Done.")

if __name__ == "__main__":
    main()