#!/usr/bin/env bash
set -euo pipefail

templates=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
temp_root=$(cd -- "${TMPDIR:-/tmp}" && pwd -P)
project=$(mktemp -d "$temp_root/oli-make-workflow.XXXXXXXX")
pid_file=.local/make-workflow/service.pid
export SERVICE_PORT=43123 SERVICE_HEALTH_PATH=/health_check
export SERVICE_START_TIMEOUT=5 REQUIRED_HEALTH_URLS=

cleanup() {
    rm -f -- "$project/hold-worker"
    if [[ -f "$project/$pid_file" ]] && ! make -C "$project" down; then
        printf 'FAIL could not clean up the test service in %s\n' "$project" >&2
        exit 1
    fi
    if [[ -f "$project/fixture-worker.pid" ]]; then
        kill -TERM "$(<"$project/fixture-worker.pid")" 2>/dev/null || true
    fi
    cd -- "$temp_root"
    if [[ $project == "$temp_root"/oli-make-workflow.* && -d $project && ! -L $project ]]; then
        rm -r -- "$project"
    fi
}
trap cleanup EXIT

mkdir -- "$project/agentic_workflow" "$project/bin"
cp -- "$templates/Makefile" "$project/"
cp -- "$templates/agentic_workflow/"*.sh "$project/agentic_workflow/"
cd -- "$project"

expect_make() {
    local expected_status=$1 expected_output=$2 output status=0
    shift 2
    output=$(make --no-print-directory "$@" 2>&1) || status=$?
    if [[ $status != "$expected_status" || $output != *"$expected_output"* ]]; then
        printf 'FAIL make %s (expected exit %s and %s, got exit %s)\n%s\n' \
            "$*" "$expected_status" "$expected_output" "$status" "$output" >&2
        return 1
    fi
}

cat > fixture-state.sh <<'EOF'
fixture_alive() {
    local pid state
    [[ -s $1 ]] || return 1
    pid=$(<"$1")
    if [[ -r /proc/$pid/stat ]]; then
        read -r state < "/proc/$pid/stat" && [[ ${state##*) } != Z\ * ]]
    else
        read -r state < <(LC_ALL=C ps -p "$pid" -o stat= 2>/dev/null) && [[ $state != Z* ]]
    fi
}
EOF
# shellcheck source=/dev/null
source fixture-state.sh

# Simulate HTTP responses while exercising real process launch and stop.
cat > bin/curl <<'EOF'
#!/usr/bin/env bash
source fixture-state.sh
case "$*" in
    *'%{remote_ip}'*)
        if [[ -f external-service ]] || fixture_alive fixture-worker.pid; then
            printf '%s' 127.0.0.1
        fi
        ;;
    *)
        if [[ ${!#} == "http://127.0.0.1:$SERVICE_PORT/health_check" ]] &&
            { fixture_alive fixture-worker.pid || fixture_alive fixture.pid; }; then
            printf '200'
        else
            printf '503'
        fi
        ;;
esac
EOF
chmod +x bin/curl
export PATH="$project/bin:$PATH"

cat > agentic_workflow/start-service.sh <<'EOF'
exec bash server.sh
EOF

cat > server.sh <<'EOF'
trap 'exit 0' TERM
printf '%s\n' "$$" > fixture.pid
bash worker.sh &
printf '%s\n' "$!" > fixture-worker.pid
[[ ! -f exit-early ]] || exit 7
wait
EOF

cat > worker.sh <<'EOF'
trap '[[ -f hold-worker ]] || exit 0' TERM
while ((SECONDS < 30)); do sleep .1; done
EOF

expect_stopped() {
    if [[ -e $pid_file ]] || fixture_alive fixture.pid || fixture_alive fixture-worker.pid; then
        printf 'FAIL service process or PID record remains\n' >&2
        return 1
    fi
}

dependency='REQUIRED_HEALTH_URLS=http://127.0.0.1:43124/health_check'

expect_make 2 'FAIL dependency' up "$dependency"
[[ ! -e fixture.pid ]]
expect_stopped

touch external-service
expect_make 2 'already in use' up
expect_make 0 'EXTERNAL SERVICE' down
[[ ! -e fixture.pid ]]
rm -- external-service

expect_make 0 STARTED up
state=$(<"$pid_file")
expect_make 0 'ALREADY RUNNING' up
[[ $(<"$pid_file") == "$state" ]]

# A stale start time must leave even a live group untouched.
printf '%s\n%s\n%s\n' "$(<fixture.pid)" stale "$(<fixture.pid)" > "$pid_file"
expect_make 0 'EXTERNAL SERVICE' down
fixture_alive fixture-worker.pid
printf '%s\n' "$state" > "$pid_file"
expect_make 0 STOPPED down
expect_make 0 'NOT RUNNING' down
expect_stopped

expect_make 2 'did not become healthy' up SERVICE_HEALTH_PATH=/missing SERVICE_START_TIMEOUT=2
expect_stopped
touch exit-early
expect_make 2 'service exited' up SERVICE_HEALTH_PATH=/missing
expect_stopped
rm -- exit-early

# If a worker ignores TERM, keep its identity so down can finish later.
touch hold-worker
expect_make 0 STARTED up
expect_make 2 'did not stop' down
fixture_alive fixture-worker.pid
[[ $(head -n 1 "$pid_file") == "$(<fixture-worker.pid)" ]]
rm -- hold-worker
expect_make 0 STOPPED down
expect_stopped

# Old two-line records still stop their recorded foreground process.
rm -f -- fixture-worker.pid
cat > server.sh <<'EOF'
printf '%s\n' "$$" > fixture.pid
while ((SECONDS < 15)); do sleep .1; done
EOF
expect_make 0 STARTED up
head -n 2 "$pid_file" > legacy.pid
mv -- legacy.pid "$pid_file"
expect_make 0 STOPPED down
expect_make 0 'NOT RUNNING' down
expect_stopped
printf 'PASS local service targets\n'
