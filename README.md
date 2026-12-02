# Deadline-Aware Stream Scheduling in Multipath QUIC

An experiment on whether the order a QUIC server sends its streams in changes how many object deadlines it meets. I added three stream schedulers (FIFO, SRPT, EDF) to the server in Cloudflare's [quiche](https://github.com/cloudflare/quiche) (multipath fork). Then I ran a 3 × 3 × 3 experiment on CloudLab across schedulers, congestion controllers, and trials.

> This repository is a fork of quiche's multipath branch. The original README is in [README-quiche.md](README-quiche.md). My changes are on the `jonathan-mpquic-project` branch.

## What I built

**Stream schedulers in the server** (`apps/src/bin/quiche-server.rs`, `apps/src/common.rs`)
- A new `--scheduler` flag chooses `fifo`, `srpt`, or `edf`.
- On each send round, the server reorders the writable streams before writing:
  - **FIFO:** the order requests arrived.
  - **SRPT (Shortest Remaining Processing Time):** the stream with the fewest bytes left goes first.
  - **EDF (Earliest Deadline First):** the stream with the soonest deadline goes first.
- The client passes deadlines as a query parameter, for example `/objs/small.bin?d=20` for 20 ms.

**Measurement**
- Per-stream logging to CSV: size, arrival, finish, completion time, deadline, and whether the deadline was missed.
- Throughput traces over time, per connection and per stream.

**Experiment harness** (`scripts/`)
- `run_all_experiments.sh` runs every scheduler × congestion control × trial combination between two CloudLab nodes, with the client on two network paths.
- `process_all_experiments.sh`, `analyze_experiments.py`, and `plot_all_experiments.py` aggregate the runs into the summaries in `results/archive/`.

## Experiment setup

| Parameter | Values |
|---|---|
| Schedulers | FIFO, SRPT, EDF |
| Congestion control | Reno, CUBIC, BBR |
| Trials | 3 per combination (27 runs) |
| Workload per run | 9 requests: 3 small (256 KB), 3 medium (10 MB), 3 large (100 MB) |
| Deadlines | small: 5/10/20 ms, medium: 120/180/300 ms, large: 900/1500/2500 ms |
| Testbed | CloudLab (Wisconsin), multipath client with 2 paths |

## Results

![Deadline miss rate by scheduler and congestion control](docs/figures/miss_rate_by_scheduler_cc.png)

| Mean completion time (ms) | Small | Medium | Large |
|---|---|---|---|
| FIFO | 274 | 419 | 1622 |
| SRPT | 276 | 431 | 1691 |
| EDF | 278 | 431 | 1641 |

**Main finding: the scheduler made almost no difference in this setup.** Miss rates ran from 78% to 93% for every combination. Completion times were within a few percent of each other.

**Why:**
- **The small and medium deadlines were impossible to meet.** Even the smallest objects took about 275 ms from request to completion, so a 5–20 ms deadline could never be met. All 3 small and 3 medium objects missed in every run. That puts a floor of 67% under the miss rate no matter which scheduler runs.
- **Only the large objects show any difference.** Their miss rate averaged 53%. That is where scheduling could matter. With 3 trials, though, the differences between schedulers fall inside the run-to-run variation.
- **There may not have been enough competition between streams.** Scheduling only matters when many streams are waiting for the same congestion window at once. With 9 requests on a fast testbed link, the send order may rarely have been the bottleneck.

## What I'd do next

- Base deadlines on measured connection setup time, so every object class can actually meet its deadline.
- Add contention: more concurrent streams, a bandwidth-limited or lossy path (for example with `tc netem`), and asymmetric multipath links.
- Run more trials (10+) and report confidence intervals.
- Schedule across paths as well as across streams. Choosing which path each stream uses is where multipath QUIC should matter most.

## Running it

Build the server and client:

```bash
cargo build --release --bin quiche-server --bin quiche-client
```

Start the server with a scheduler and a congestion controller:

```bash
./target/release/quiche-server --listen 10.10.1.1:4433 \
  --cert apps/src/bin/cert.crt --key apps/src/bin/cert.key \
  --root root --scheduler edf --cc-algorithm bbr
```

To run the full grid, edit the host addresses at the top of `scripts/run_all_experiments.sh` for your testbed, then:

```bash
./scripts/run_all_experiments.sh
./scripts/process_all_experiments.sh
```
