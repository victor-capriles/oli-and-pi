# Read one trace or session from the configured Langfuse project.

trace_json() {
    jq -b "$@" 2>/dev/null || fail 'Langfuse returned unexpected JSON'
}

trace_get() {
    local remaining=$((deadline - SECONDS))
    ((remaining > 0)) || return 2
    if ! langfuse_request "$remaining" "$@"; then
        ((SECONDS < deadline)) || return 2
        fail 'could not reach the Langfuse API'
    fi
    case "$langfuse_status" in
        200) return 0 ;;
        401|403) fail 'Langfuse credentials rejected or missing trace read access' ;;
        404) return 3 ;;
        [0-9][0-9][0-9]) fail "Langfuse read failed (HTTP $langfuse_status)" ;;
        *) fail 'Langfuse returned an unexpected response' ;;
    esac
}

read_observations() {
    local cursor='' next status page
    local fields=core,basic,time,io,metadata,model,usage,prompt,metrics,trace_context
    local -a pages=() query
    while true; do
        query=(--get --data-urlencode "$selector" --data-urlencode "fields=$fields"
            --data-urlencode "fromStartTime=$from" --data-urlencode "toStartTime=$to" --data-urlencode limit=100)
        if [[ -n $cursor ]]; then query+=(--data-urlencode "cursor=$cursor"); fi
        status=0
        trace_get v2/observations "${query[@]}" || status=$?
        case "$status" in
            2) return 2 ;;
            3) fail 'Observations API v2 is unavailable. Check the Langfuse deployment and LANGFUSE_READ_API.' ;;
        esac
        page=$(trace_json -ce '.data | arrays' <<< "$langfuse_body") || return
        pages+=("$page")
        next=$(trace_json -r '.meta.cursor // "" | strings' <<< "$langfuse_body") || return
        [[ -n $next ]] || break
        [[ $next != "$cursor" ]] || fail 'Langfuse returned a repeated observation cursor'
        cursor=$next
    done
    printf '%s\n' "${pages[@]}" | trace_json -cs '
        def instant: sub("(Z|\\+00:00)$"; "");
        add | group_by(.traceId) |
        map(sort_by(.startTime | instant) | {id: .[0].traceId, name: .[0].traceName, timestamp: .[0].startTime,
             environment: .[0].environment, observations: .}) | sort_by(.timestamp | instant)'
}

read_legacy_ids() {
    local page=1 pages ids status
    while true; do
        status=0
        trace_get traces --get --data-urlencode "$selector" --data-urlencode "page=$page" \
            --data-urlencode limit=100 --data-urlencode orderBy=timestamp.asc || status=$?
        case "$status" in
            2) return 2 ;;
            3) fail 'Legacy Traces API is unavailable. Check the Langfuse deployment and LANGFUSE_READ_API.' ;;
        esac
        ids=$(trace_json -r '.data | arrays | .[].id | strings | @uri' <<< "$langfuse_body") || return
        if [[ -n $ids ]]; then printf '%s\n' "$ids"; fi
        pages=$(trace_json -r '.meta.totalPages // 1' <<< "$langfuse_body") || return
        [[ $pages =~ ^[0-9]{1,9}$ ]] || fail 'Langfuse returned an invalid trace page count'
        ((page < pages)) || break
        page=$((page + 1))
    done
}

read_legacy_traces() {
    local ids id status record
    local -a traces=()
    if [[ -n ${TRACE:-} ]]; then
        # shellcheck disable=SC2016 # $id is a jq variable.
        ids=$(trace_json -rn --arg id "$TRACE" '$id | @uri') || return
    else
        ids=$(read_legacy_ids) || return
    fi
    while IFS= read -r id; do
        [[ -n $id ]] || continue
        status=0
        trace_get "traces/$id" || status=$?
        case "$status" in
            2) return 2 ;;
            3) continue ;; # A listed trace may still be arriving.
        esac
        record=$(trace_json -ce 'select(.observations | type == "array")' <<< "$langfuse_body") || return
        traces+=("$record")
    done <<< "$ids"
    printf '%s\n' "${traces[@]}" | trace_json -cs 'sort_by(.timestamp // "" | sub("(Z|\\+00:00)$"; ""))'
}

poll_traces() {
    local reader=$1 result size previous_size='' snapshot='' status remaining
    while ((SECONDS < deadline)); do
        status=0
        result=$("$reader") || status=$?
        case "$status" in
            2) break ;;
            0) ;;
            *) return "$status" ;;
        esac
        size=$(trace_json -r '[length, (map(.observations | length) | add // 0)] | @csv' <<< "$result") || return
        if [[ $size != 0,0 ]]; then
            snapshot=$result
            [[ $size != "$previous_size" ]] || break
        fi
        previous_size=$size
        remaining=$((deadline - SECONDS))
        if ((remaining > 0)); then sleep "$((interval < remaining ? interval : remaining))"; fi
    done
    [[ -n $snapshot ]] || fail 'no matching Langfuse data arrived before the deadline'
    printf '%s\n' "$snapshot"
}

mask_trace_json() {
    trace_json '
        def mask:
            split(env.LANGFUSE_PUBLIC_KEY) | join("***") |
            split(env.LANGFUSE_SECRET_KEY) | join("***") |
            gsub("\\b(?:pk|sk)-lf-[A-Za-z0-9-]+"; "***");
        walk(if type == "object" then with_entries(.key |= mask)
             elif type == "string" then mask else . end)
    '
}

render_trace_map() {
    # shellcheck disable=SC2016 # Expressions in the jq program use jq variables.
    trace_json -r '
        def flagged: .level == "WARNING" or .level == "ERROR";
        def time_value:
            if type == "string" then
                (try (capture("^(?<base>[^.]+?)(?<fraction>\\.[0-9]+)?(?:Z|\\+00:00)$") |
                     ((.base + "Z") | fromdateiso8601) + (("0" + (.fraction // "")) | tonumber)) catch null) // null
            else null end;
        def duration:
            (.startTime | time_value) as $start | (.endTime | time_value) as $end |
            if $end == null or $start == null then "no duration"
            else "\((($end - $start) * 100 | round) / 100)s" end;
        def step_tree($children; $depth; $seen):
            . as $step | select($seen | index($step.id) | not) | ("  " * $depth) as $pad |
            "\($pad)\(.type // "STEP") \(.name // "(unnamed)") \(duration)\(if .model then " model=" + .model else "" end)\(if flagged then " " + .level else "" end)",
            (if flagged and .statusMessage then
                .statusMessage | split("\n")[] | "\($pad)  status: \(.)"
             else empty end),
            ($children[$step.id][]? | step_tree($children; $depth + 1; $seen + [$step.id]));
        .[],
        "Flagged steps: \([.[].observations[] | select(flagged)] | length)"
        | if type == "string" then .
          else
            "trace \(.name // "(unnamed)") id=\(.id) env=\(.environment // "default") \(.timestamp // "")",
            (.observations | sort_by(.startTime | time_value) | map(select(.id | type == "string"))) as $steps |
            ($steps | map(.id)) as $ids |
            ($steps | group_by(.parentObservationId) | map(
                select(.[0].parentObservationId | type == "string") |
                {key: .[0].parentObservationId, value: .}
            ) | from_entries) as $children |
            ($steps[] | .parentObservationId as $parent |
             select(($ids | index($parent)) == null) | step_tree($children; 1; []))
          end
        | gsub("[[:cntrl:]]"; "")
    ' "$1"
}

trace() {
    local selector reader from to deadline interval result private_dir summary
    local wait=${TRACE_WAIT_SECONDS:-60}
    interval=${TRACE_POLL_SECONDS:-5}
    if [[ -n ${TRACE:-} && -z ${SESSION:-} ]]; then
        selector="traceId=$TRACE"
    elif [[ -n ${SESSION:-} && -z ${TRACE:-} ]]; then
        selector="sessionId=$SESSION"
    else
        fail 'provide exactly one of SESSION or TRACE'
    fi
    check_langfuse_settings || return 1
    command -v jq >/dev/null || fail 'install jq to read Langfuse traces'
    [[ $wait =~ ^[1-9][0-9]{0,2}$ && $interval =~ ^[1-9][0-9]?$ ]] || fail 'invalid Langfuse wait or poll interval'
    case "${LANGFUSE_READ_API:-observations}" in
        observations)
            reader=read_observations
            from=${TRACE_FROM:-$(trace_json -nr 'now - 604800 | todateiso8601')}
            # shellcheck disable=SC2016 # $wait is a jq variable.
            to=${TRACE_TO:-$(trace_json -nr --argjson wait "$wait" 'now + $wait | todateiso8601')}
            ;;
        traces) reader=read_legacy_traces ;;
        *) fail 'set LANGFUSE_READ_API to observations or traces' ;;
    esac
    deadline=$((SECONDS + wait))
    result=$(poll_traces "$reader") || return
    umask 077
    private_dir=$(mktemp -d "${TMPDIR:-/tmp}/langfuse-trace.XXXXXXXX") || fail 'could not create trace output directory'
    if ! (mask_trace_json <<< "$result" > "$private_dir/trace.json") ||
        ! summary=$(render_trace_map "$private_dir/trace.json"); then
        rm -f -- "$private_dir/trace.json"
        rmdir -- "$private_dir"
        fail 'could not write or summarize Langfuse data'
    fi
    printf '%s\n' "$summary"
    if [[ $reader == read_observations ]]; then
        printf 'Observation export: %s/trace.json\n' "$private_dir"
    else
        printf 'Full trace export: %s/trace.json\n' "$private_dir"
    fi
}
