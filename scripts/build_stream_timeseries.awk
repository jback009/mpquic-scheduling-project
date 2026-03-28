BEGIN {
    FS = ","
    OFS = ","
    BIN_MS = 10
}

NR == 1 { next }

{
    trace_id  = $1
    time_ms   = $2 + 0
    stream_id = $3
    bytes     = $4 + 0

    if (!(trace_id in min_time) || time_ms < min_time[trace_id]) {
        min_time[trace_id] = time_ms
    }

    row_count++
    raw_trace[row_count]  = trace_id
    raw_time[row_count]   = time_ms
    raw_stream[row_count] = stream_id
    raw_bytes[row_count]  = bytes
}

END {
    print "trace_id,stream_id,time_bin_ms,bytes_sent,throughput_mbps"

    for (i = 1; i <= row_count; i++) {
        trace_id  = raw_trace[i]
        time_ms   = raw_time[i]
        stream_id = raw_stream[i]
        bytes     = raw_bytes[i]

        rel_time = time_ms - min_time[trace_id]
        bin_start = int(rel_time / BIN_MS) * BIN_MS

        key = trace_id SUBSEP stream_id SUBSEP bin_start
        sum_bytes[key] += bytes
    }

    for (key in sum_bytes) {
        split(key, parts, SUBSEP)
        trace_id   = parts[1]
        stream_id  = parts[2]
        bin_start  = parts[3]
        total_bytes = sum_bytes[key]
        mbps = (total_bytes * 8) / (BIN_MS * 1000.0)

        print trace_id, stream_id, bin_start, total_bytes, mbps
    }
}
