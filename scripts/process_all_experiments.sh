#!/usr/bin/env bash
set -euo pipefail

RESULTS_DIR="$HOME/quiche/results"
ARCHIVE_DIR="$RESULTS_DIR/archive"
PATH_AWK="$HOME/quiche/scripts/build_throughput_timeseries.awk"
STREAM_AWK="$HOME/quiche/scripts/build_stream_timeseries.awk"

if [ ! -d "$ARCHIVE_DIR" ]; then
    echo "Archive directory not found: $ARCHIVE_DIR"
    exit 1
fi

for run_dir in "$ARCHIVE_DIR"/*; do
    [ -d "$run_dir" ] || continue

    run_name="$(basename "$run_dir")"

    path_trace="$run_dir/${run_name}.throughput_traces.csv"
    stream_trace="$run_dir/${run_name}.stream_throughput_traces.csv"

    path_ts="$run_dir/${run_name}.throughput_timeseries.csv"
    stream_ts="$run_dir/${run_name}.stream_throughput_timeseries.csv"

    echo "======================================"
    echo "Processing $run_name"
    echo "======================================"

    if [ -f "$path_trace" ]; then
        awk -f "$PATH_AWK" "$path_trace" \
        | {
            read header
            echo "$header"
            sort -t, -k1,1 -k2,2 -k3,3n
        } > "$path_ts"
    else
        echo "Missing path trace: $path_trace"
    fi

    if [ -f "$stream_trace" ]; then
        awk -f "$STREAM_AWK" "$stream_trace" \
        | {
            read header
            echo "$header"
            sort -t, -k1,1 -k2,2n -k3,3n
        } > "$stream_ts"
    else
        echo "Missing stream trace: $stream_trace"
    fi
done

echo "Done processing all runs."