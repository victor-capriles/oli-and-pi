#!/usr/bin/env bash
set -euo pipefail

templates=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
temp_root=$(cd -- "${TMPDIR:-/tmp}" && pwd -P)
project=$(mktemp -d "$temp_root/oli-make-quality.XXXXXXXX")

cleanup() {
    cd -- "$temp_root"
    if [[ $project == "$temp_root"/oli-make-quality.* && -d $project && ! -L $project ]]; then
        rm -r -- "$project"
    fi
}
trap cleanup EXIT

mkdir -- "$project/agentic_workflow" "$project/bin"
cp -- "$templates/Makefile" "$project/"
cp -- "$templates/agentic_workflow/quality.sh" "$project/agentic_workflow/"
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

expect_make 0 formatted format FORMAT_COMMAND='echo formatted'
expect_make 0 lint-checked lint LINT_COMMAND='echo lint-checked'
expect_make 0 tests-ran test TEST_COMMAND='echo tests-ran'
expect_make 0 $'format-checked\nlint-checked\ntypes-checked\ntests-ran' check \
    CHECK_FORMAT_COMMAND='echo format-checked' LINT_COMMAND='echo lint-checked' \
    TYPECHECK_COMMAND='echo types-checked' TEST_COMMAND='echo tests-ran'
expect_make 0 $'format-checked\nlint-checked\ntests-ran' check \
    CHECK_FORMAT_COMMAND='echo format-checked' LINT_COMMAND='echo lint-checked' \
    TYPECHECK_COMMAND= TEST_COMMAND='echo tests-ran'
expect_make 2 tests-failed check CHECK_FORMAT_COMMAND=true LINT_COMMAND=true \
    TYPECHECK_COMMAND= TEST_COMMAND='echo tests-failed; false'
expect_make 2 lint-failed check CHECK_FORMAT_COMMAND=true \
    LINT_COMMAND='echo lint-failed; false' TYPECHECK_COMMAND='touch unexpected-typecheck' \
    TEST_COMMAND='touch unexpected-test'
if [[ -e unexpected-typecheck || -e unexpected-test ]]; then
    printf 'FAIL check continued after lint failed\n' >&2
    exit 1
fi
expect_make 2 'configure TEST_COMMAND' test TEST_COMMAND=
printf 'PASS quality targets\n'
