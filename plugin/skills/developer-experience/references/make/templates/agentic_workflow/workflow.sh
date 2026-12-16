# Shell helpers for one managed service per checkout.
state_dir=.local/make-workflow
pid_file=$state_dir/service.pid
log_file=$state_dir/service.log
launcher=./agentic_workflow/start-service.sh
port=${SERVICE_PORT:-}
health_path=${SERVICE_HEALTH_PATH:-/health_check}
startup_timeout=${SERVICE_START_TIMEOUT:-15}
health_url="http://127.0.0.1:$port$health_path"
pid=
stamp=
group=
starting=false

fail() {
    printf 'FAIL %s\n' "$*" >&2
    exit 1
}

valid_port() {
    [[ $port =~ ^[1-9][0-9]{0,4}$ ]] && ((port <= 65535))
}

healthy() {
    local status
    status=$(curl --disable --silent --max-time 1 --output /dev/null --write-out '%{http_code}' -- "$1") && [[ $status == 200 ]]
}

port_open() {
    local peer
    command -v curl >/dev/null || return 1
    # A connection still counts if the other process cannot serve this health endpoint.
    peer=$(curl --disable --silent --noproxy '*' --max-time 1 --output /dev/null --write-out '%{remote_ip}' -- "$health_url" || true)
    [[ -n $peer ]]
}

process_identity() {
    local stat state process_group started
    local -a fields
    if [[ -r /proc/$1/stat ]]; then
        read -r stat < "/proc/$1/stat" || return 1
        # The command name can contain spaces. Fields after its last parenthesis start at state.
        read -r -a fields <<< "${stat##*) }"
        [[ ${fields[0]:-Z} != Z && -n ${fields[2]:-} && -n ${fields[19]:-} ]] || return 1
        printf '%s %s\n' "${fields[2]}" "${fields[19]}"
    else
        read -r state process_group started < <(LC_ALL=C ps -p "$1" -o stat= -o pgid= -o lstart= 2>/dev/null) || return 1
        [[ $state != Z* && -n $process_group && -n $started ]] || return 1
        printf '%s %s\n' "$process_group" "$started"
    fi
}

owns_process() {
    local identity
    [[ $pid =~ ^[1-9][0-9]*$ && -n $stamp ]] || return 1
    identity=$(process_identity "$pid") || return 1
    [[ ${identity#* } == "$stamp" && ( -z $group || ${identity%% *} == "$group" ) ]]
}

load_process() {
    [[ -f $pid_file ]] || return 1
    {
        IFS= read -r pid && IFS= read -r stamp || return 1
        IFS= read -r group || group=
    } < "$pid_file"
    owns_process
}

save_process() {
    local record=$state_dir/lock/service.pid
    printf '%s\n%s\n%s\n' "$pid" "$stamp" "$group" > "$record" &&
        mv -f -- "$record" "$pid_file"
}

group_members() {
    local table candidates member identity
    if [[ -r /proc/$$/pgid ]]; then
        # MSYS ps has fixed columns: PID, PPID, PGID.
        table=$(LC_ALL=C ps -e) || return 1
        candidates=$(awk -v group="$group" '$3 == group { print $1 }' <<< "$table")
    else
        table=$(LC_ALL=C ps -ax -o pid= -o pgid=) || return 1
        candidates=$(awk -v group="$group" '$2 == group { print $1 }' <<< "$table")
    fi
    while read -r member; do
        if [[ -n $member ]] && identity=$(process_identity "$member") && [[ ${identity%% *} == "$group" ]]; then
            printf '%s %s\n' "$member" "${identity#* }"
        fi
    done <<< "$candidates"
}

stop_group() {
    local own_identity members survivors member started attempt
    own_identity=$(process_identity "$$") || return 1
    [[ $group =~ ^[1-9][0-9]*$ && $group != "${own_identity%% *}" ]] || return 1
    members=$(group_members) || return 1
    [[ -n $members ]] || return 0
    owns_process || return 1
    # The group may exit before the signal. Its remaining members determine success.
    kill -TERM -- "-$group" 2>/dev/null || true
    for ((attempt = 0; attempt < 20; attempt++)); do
        survivors=$(group_members) || return 1
        [[ -n $survivors ]] || return 0
        sleep .25
    done

    # A worker may outlive the leader. Keep a verified member as the owner for a later retry.
    while read -r member started; do
        if [[ $'\n'$members$'\n' == *$'\n'"$member $started"$'\n'* ]]; then
            pid=$member
            stamp=$started
            if owns_process; then
                save_process || return 1
                break
            fi
        fi
    done <<< "$survivors"
    return 1
}

stop_process() {
    local attempt
    if [[ -n $group ]]; then
        stop_group
        return
    fi
    # Older records describe one process without establishing ownership of its group.
    if ! owns_process; then return 0; fi
    kill -TERM "$pid" 2>/dev/null || ! owns_process || return 1
    for ((attempt = 0; attempt < 20; attempt++)); do
        if ! owns_process; then return 0; fi
        sleep .25
    done
    return 1
}

stop_start_attempt() {
    local members
    [[ -n $group ]] || return 0
    members=$(group_members) || return 1
    [[ -n $members ]] || return 0
    # This invocation created the group, even if the foreground process already exited.
    read -r pid stamp <<< "$members"
    stop_group
}

cleanup() {
    if $starting; then
        if stop_start_attempt; then
            rm -f -- "$pid_file"
        else
            printf 'FAIL service group %s is still running. See %s.\n' "$group" "$log_file" >&2
        fi
    fi
    rm -f -- "$state_dir/lock/service.pid"
    rmdir -- "$state_dir/lock"
}

lock_workflow() {
    [[ ! -L .local && ! -L $state_dir ]] || fail 'the local state directory is a symbolic link'
    mkdir -p -- "$state_dir"
    mkdir -- "$state_dir/lock" 2>/dev/null ||
        fail "a workflow operation holds $state_dir/lock. Check whether another invocation is active."
    trap cleanup EXIT
    trap 'exit 1' HUP INT TERM
}

check_setup() {
    valid_port || fail 'set SERVICE_PORT to the documented port in the Makefile'
    [[ $health_path == /* ]] || fail 'set SERVICE_HEALTH_PATH to a path beginning with /'
    [[ $startup_timeout =~ ^[1-9][0-9]{0,2}$ ]] || fail 'set SERVICE_START_TIMEOUT to 1 through 999 seconds'
    [[ -r $launcher ]] || fail "add $launcher with the project's foreground start command"
    command -v curl >/dev/null || fail 'install curl to probe service health'
    command -v nohup >/dev/null || fail 'install nohup to run the service in the background'
    process_identity "$$" >/dev/null || fail 'process start information is unavailable'
}

report_service() {
    printf 'PASS service configuration for %s\n' "$health_url"
    if load_process; then
        if healthy "$health_url"; then
            printf 'PASS managed service is healthy at %s\n' "$health_url"
        else
            printf 'WARN managed service is unhealthy. See %s.\n' "$log_file"
        fi
    elif port_open; then
        printf 'WARN port %s is occupied by a process outside this workflow.\n' "$port"
    fi
}

up() {
    local deadline identity
    check_setup
    lock_workflow
    check_up_dependencies || exit 1
    if load_process; then
        healthy "$health_url" || fail "managed service is unhealthy. See $log_file and run make down."
        printf 'ALREADY RUNNING %s (PID %s)\n' "$health_url" "$pid"
        return
    fi
    port_open && fail "port $port is already in use. Find the process using the documented port."
    starting=true
    # Monitor mode gives the service a group separate from the caller.
    set -m
    nohup bash "$launcher" </dev/null > "$log_file" 2>&1 &
    pid=$!
    group=$pid
    set +m
    deadline=$((SECONDS + startup_timeout))
    sleep .25
    while ((SECONDS < deadline)); do
        process_identity "$pid" >/dev/null || fail "the service exited or could not be tracked. See $log_file."
        if healthy "$health_url" && identity=$(process_identity "$pid"); then
            [[ ${identity%% *} == "$group" ]] || fail 'could not establish ownership of the service group'
            stamp=${identity#* }
            save_process || fail 'could not record the managed service'
            starting=false
            printf 'STARTED %s (PID %s, log %s)\n' "$health_url" "$pid" "$log_file"
            return
        fi
        sleep .5
    done
    fail "the service did not become healthy. See $log_file."
}

down() {
    lock_workflow
    if load_process; then
        stop_process || fail "managed PID $pid did not stop. See $log_file."
        rm -f -- "$pid_file"
        printf 'STOPPED PID %s\n' "$pid"
    else
        rm -f -- "$pid_file"
        if valid_port && port_open; then
            printf 'EXTERNAL SERVICE on port %s. Stop it where it was started.\n' "$port"
        else
            printf 'NOT RUNNING\n'
        fi
    fi
}
