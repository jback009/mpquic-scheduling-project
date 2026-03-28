#!/usr/bin/env bash
set -euo pipefail

RESULTS_DIR="$HOME/quiche/results"
ARCHIVE_DIR="$RESULTS_DIR/archive"
PROJECT_DIR="$HOME/quiche"
CLIENT_DIR="$HOME/quiche"
SERVER_BIN="$HOME/quiche/target/release/quiche-server"
CLIENT_BIN="$HOME/quiche/target/release/quiche-client"

SERVER_LISTEN="10.10.1.1:4433"
CERT="$HOME/quiche/apps/src/bin/cert.crt"
KEY="$HOME/quiche/apps/src/bin/cert.key"
ROOT="$HOME/quiche/root"

CLIENT_ADDR1="10.10.1.2:0"
CLIENT_ADDR2="128.105.144.64:0"

CLIENT_HOST="jback009@c240g5-110211.wisc.cloudlab.us"

SCHEDULERS=(fifo edf srpt)
CCS=(reno cubic bbr)
TRIALS=3

REQUESTS=(
  "https://10.10.1.1:4433/objs/small.bin?d=5"
  "https://10.10.1.1:4433/objs/small.bin?d=10"
  "https://10.10.1.1:4433/objs/small.bin?d=20"
  "https://10.10.1.1:4433/objs/medium.bin?d=120"
  "https://10.10.1.1:4433/objs/medium.bin?d=180"
  "https://10.10.1.1:4433/objs/medium.bin?d=300"
  "https://10.10.1.1:4433/objs/large.bin?d=900"
  "https://10.10.1.1:4433/objs/large.bin?d=1500"
  "https://10.10.1.1:4433/objs/large.bin?d=2500"
)

mkdir -p "$RESULTS_DIR"
mkdir -p "$ARCHIVE_DIR"

run_one() {
    local scheduler="$1"
    local cc="$2"
    local trial="$3"
    local run_name="${scheduler}_${cc}_run${trial}"
    local run_dir="$ARCHIVE_DIR/$run_name"

    echo "======================================"
    echo "Running $run_name"
    echo "======================================"

    pkill -f quiche-server 2>/dev/null || true
    sleep 1

    rm -rf "$run_dir"
    mkdir -p "$run_dir"

    rm -f "$RESULTS_DIR/stream_completion_log.csv"
    rm -f "$RESULTS_DIR/throughput_traces.csv"
    rm -f "$RESULTS_DIR/stream_throughput_traces.csv"
    rm -f "$RESULTS_DIR/throughput_timeseries.csv"
    rm -f "$RESULTS_DIR/stream_throughput_timeseries.csv"

    (
      cd "$PROJECT_DIR"
      "$SERVER_BIN" \
        --listen "$SERVER_LISTEN" \
        --cert "$CERT" \
        --key "$KEY" \
        --root "$ROOT" \
        --scheduler "$scheduler" \
        --cc-algorithm "$cc"
    ) > "$run_dir/${run_name}.server.log" 2>&1 &
    SERVER_PID=$!

    sleep 2

    if ! kill -0 "$SERVER_PID" 2>/dev/null; then
        echo "Server failed to start for $run_name"
        tail -n 40 "$run_dir/${run_name}.server.log" || true
        exit 1
    fi

    ssh -o BatchMode=yes -o StrictHostKeyChecking=no "$CLIENT_HOST" "
      cd $CLIENT_DIR && \
      $CLIENT_BIN \
        --no-verify \
        --initial-max-path-id 1 \
        -A $CLIENT_ADDR1 \
        -A $CLIENT_ADDR2 \
        '${REQUESTS[0]}' \
        '${REQUESTS[1]}' \
        '${REQUESTS[2]}' \
        '${REQUESTS[3]}' \
        '${REQUESTS[4]}' \
        '${REQUESTS[5]}' \
        '${REQUESTS[6]}' \
        '${REQUESTS[7]}' \
        '${REQUESTS[8]}' \
        > /dev/null
    "

    sleep 3

    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true

    if [ -f "$RESULTS_DIR/stream_completion_log.csv" ]; then
        cp "$RESULTS_DIR/stream_completion_log.csv" \
           "$run_dir/${run_name}.completion.csv"
    else
        echo "WARNING: missing stream_completion_log.csv for $run_name"
        tail -n 60 "$run_dir/${run_name}.server.log" || true
    fi

    if [ -f "$RESULTS_DIR/throughput_traces.csv" ]; then
        cp "$RESULTS_DIR/throughput_traces.csv" \
           "$run_dir/${run_name}.throughput_traces.csv"
    fi

    if [ -f "$RESULTS_DIR/stream_throughput_traces.csv" ]; then
        cp "$RESULTS_DIR/stream_throughput_traces.csv" \
           "$run_dir/${run_name}.stream_throughput_traces.csv"
    fi
}

for scheduler in "${SCHEDULERS[@]}"; do
    for cc in "${CCS[@]}"; do
        for trial in $(seq 1 "$TRIALS"); do
            run_one "$scheduler" "$cc" "$trial"
        done
    done
done

echo "Done."
echo "Saved runs under: $ARCHIVE_DIR"