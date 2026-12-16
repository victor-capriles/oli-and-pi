#!/usr/bin/env bash
set -euo pipefail

templates=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
project=$(mktemp -d)
trap 'cd -- "$templates"; rm -rf -- "$project"' EXIT
cd -- "$project"
mkdir -- agentic_workflow bin exports
cp -- "$templates/Makefile" .
cp -- "$templates/agentic_workflow/"*.sh agentic_workflow/
export PATH="$PWD/bin:$PATH" TMPDIR="$PWD/exports"
export LANGFUSE_HOST=https://fixture.invalid LANGFUSE_PUBLIC_KEY=fixture-public LANGFUSE_SECRET_KEY=fixture-secret
export TRACE_WAIT_SECONDS=8 TRACE_POLL_SECONDS=1
unset SESSION TRACE LANGFUSE_READ_API

cat > bin/curl <<'EOF'
#!/usr/bin/env bash
set -eu
[[ $1 == --disable ]]
[[ $* != *fixture-public* && $* != *fixture-secret* ]]
IFS= read -r config
[[ $config == 'user = "fixture-public:fixture-secret"' ]]
answer() { printf '%s\n%s' "$1" "${2:-200}"; }
if [[ -n ${API_CODE:-} ]]; then answer 'fixture-public fixture-secret' "$API_CODE"; exit; fi
case "${!#}" in
    */v2/observations)
        [[ $* == *fromStartTime=* && $* == *toStartTime=* ]]
        if [[ $* == *cursor=opaque+next* ]]; then
            answer '{"data":[],"meta":{"cursor":"final"}}'
        elif [[ $* == *cursor=final* ]]; then
            answer '{"data":[{"id":"child","traceId":"one","type":"GENERATION","name":"call","level":"WARNING","model":"fixture","parentObservationId":"root","traceName":"session trace","startTime":"2026-01-01T10:00:00.100Z","endTime":"2026-01-01T10:00:00.350Z","statusMessage":"first line\nfixture-secret"}],"meta":{"cursor":null}}'
        else
            [[ $* == *'sessionId=session + one'* ]]
            answer '{"data":[{"id":"root","traceId":"one","type":"SPAN","name":"root","traceName":"session trace","startTime":"2026-01-01T10:00:00Z","input":"fixture-public","metadata":{"fixture-secret":"sk-lf-other"}}],"meta":{"cursor":"opaque+next"}}'
        fi
        ;;
    */traces)
        [[ $* == *'sessionId=session + one'* && $* == *orderBy=timestamp.asc* ]]
        if [[ $* == *page=1* ]]; then
            answer '{"data":[{"id":"one/id"}],"meta":{"totalPages":2}}'
        else
            answer '{"data":[{"id":"second"}],"meta":{"totalPages":2}}'
        fi
        ;;
    */traces/one%2Fid)
        if [[ ! -e first-read ]]; then
            touch first-read
            answer '{}' 404
        else
            answer '{"id":"one/id","name":"legacy trace","timestamp":"2026-01-01T10:00:00Z","scores":[{"value":1}],"observations":[{"id":"step","type":"SPAN","name":"fixture-public","level":"ERROR","statusMessage":"fixture-secret"}]}'
        fi
        ;;
    */traces/second)
        answer '{"id":"second","timestamp":"2026-01-01T11:00:00Z","observations":[]}'
        ;;
    *) exit 1 ;;
esac
EOF
chmod +x bin/curl

expect_failure() {
    local expected=$1 status=0
    shift
    output=$(make --no-print-directory trace "$@" 2>&1) || status=$?
    [[ $status == 2 && $output == *"$expected"* ]]
    [[ $output != *fixture-public* && $output != *fixture-secret* ]]
}

expect_failure 'exactly one'
expect_failure 'exactly one' SESSION=session TRACE=trace
expect_failure 'credentials rejected' TRACE=one API_CODE=401
expect_failure 'credentials rejected' TRACE=one API_CODE=403
expect_failure 'HTTP 429' TRACE=one API_CODE=429
expect_failure 'unexpected JSON' TRACE=one API_CODE=200
expect_failure 'Observations API v2 is unavailable' TRACE=one API_CODE=404
expect_failure 'before the deadline' TRACE=missing LANGFUSE_READ_API=traces API_CODE=404 TRACE_WAIT_SECONDS=2
[[ -z $(ls -A -- exports) ]]

output=$(make --no-print-directory trace 'SESSION=session + one' 2>&1)
[[ $output == *'trace session trace id=one'* && $output == *'    GENERATION call 0.25s model=fixture WARNING'* ]]
[[ $output == *'status: first line'* && $output == *'status: ***'* && $output == *'Flagged steps: 1'* ]]
[[ $output != *fixture-public* && $output != *fixture-secret* ]]
first=${output##*Observation export: }
jq -e '.[0].observations[0] | .input == "***" and .metadata == {"***":"***"}' "$first" >/dev/null

output=$(make --no-print-directory trace TRACE=one/id LANGFUSE_READ_API=traces 2>&1)
[[ $output == *'legacy trace id=one/id'* && $output == *'SPAN *** no duration ERROR'* ]]
[[ $output != *fixture-public* && $output != *fixture-secret* ]]
second=${output##*Full trace export: }
[[ $first != "$second" ]]
jq -e '.[0] | .scores == [{"value":1}] and .observations[0].statusMessage == "***"' "$second" >/dev/null

output=$(make --no-print-directory trace 'SESSION=session + one' LANGFUSE_READ_API=traces 2>&1)
third=${output##*Full trace export: }
[[ $third != "$second" ]]
jq -e 'map(.id) == ["one/id","second"]' "$third" >/dev/null
if [[ $OSTYPE != msys* ]]; then
    [[ $(ls -ld -- "$(dirname -- "$first")") == drwx------* && $(ls -l -- "$first") == -rw-------* ]]
fi
printf 'PASS trace selection, polling, pagination, status, trees and credential masking\n'
