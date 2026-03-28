BEGIN {
    FS = ","
    OFS = ","
    BIN_MS = 10
}

NR == 1 {
    next
}

{
    trace_id = $1
    time_ms  = $2 + 0
    to_addr  = $4
    bytes    = $5 + 0

    if (!(trace_id in min_time) || time_ms < min_time[trace_id]) {
        min_time[trace_id] = time_ms
    }

    row_count++
    raw_trace[row_count] = trace_id
    raw_time[row_count]  = time_ms
    raw_addr[row_count]  = to_addr
    raw_bytes[row_count] = bytes
}

END {
    for (i = 1; i <= row_count; i++) {
        trace_id = raw_trace[i]
        time_ms  = raw_time[i]
        to_addr  = raw_addr[i]
        bytes    = raw_bytes[i]

        rel_time = time_ms - min_time[trace_id]
        bin_start = int(rel_time / BIN_MS) * BIN_MS

        key = trace_id SUBSEP to_addr SUBSEP bin_start
        sum_bytes[key] += bytes
    }

    print "trace_id,to_addr,time_bin_ms,bytes_sent,throughput_mbps"

    for (key in sum_bytes) {
        split(key, parts, SUBSEP)

        trace_id   = parts[1]
        to_addr    = parts[2]
        bin_start  = parts[3]
        total_bytes = sum_bytes[key]
        mbps = (total_bytes * 8) / (BIN_MS * 1000.0)

        print trace_id, to_addr, bin_start, total_bytes, mbps
    }
}