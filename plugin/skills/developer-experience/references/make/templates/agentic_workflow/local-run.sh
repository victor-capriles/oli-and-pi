#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
source agentic_workflow/workflow.sh

case "${1:-}" in
    doctor|up)
        source agentic_workflow/doctor.sh
        load_project_environment
        "$1"
        ;;
    down) down ;;
    trace)
        [[ -r agentic_workflow/trace-reader.sh ]] || fail 'add agentic_workflow/trace-reader.sh to enable make trace'
        source agentic_workflow/doctor.sh
        source agentic_workflow/trace-reader.sh
        load_project_environment
        trace
        ;;
    *) fail 'expected doctor, up, down, or trace' ;;
esac
