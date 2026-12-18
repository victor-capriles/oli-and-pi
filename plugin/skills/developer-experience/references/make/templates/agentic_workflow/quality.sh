#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

run_task() {
    local setting=$1 command=$2
    if [[ -z $command ]]; then
        printf 'FAIL configure %s in the Makefile\n' "$setting" >&2
        return 1
    fi
    bash -e -o pipefail -c "$command"
}

case "${1:-}" in
    format) run_task FORMAT_COMMAND "${FORMAT_COMMAND:-}" ;;
    lint) run_task LINT_COMMAND "${LINT_COMMAND:-}" ;;
    check)
        run_task CHECK_FORMAT_COMMAND "${CHECK_FORMAT_COMMAND:-}"
        run_task LINT_COMMAND "${LINT_COMMAND:-}"
        if [[ -n ${TYPECHECK_COMMAND:-} ]]; then
            run_task TYPECHECK_COMMAND "$TYPECHECK_COMMAND"
        fi
        run_task TEST_COMMAND "${TEST_COMMAND:-}"
        ;;
    test) run_task TEST_COMMAND "${TEST_COMMAND:-}" ;;
    *)
        printf 'FAIL expected format, lint, check, or test\n' >&2
        exit 1
        ;;
esac
