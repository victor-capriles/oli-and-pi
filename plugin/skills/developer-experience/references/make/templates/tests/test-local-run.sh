#!/usr/bin/env bash
set -euo pipefail

templates=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
project=$(mktemp -d)
trap 'cd -- "$templates"; rm -rf -- "$project"' EXIT

mkdir -- "$project/agentic_workflow"
cp -- "$templates/Makefile" "$project/"
cp -- "$templates/agentic_workflow/local-run.sh" "$project/agentic_workflow/"
cd -- "$project"

cat > agentic_workflow/workflow.sh <<'EOF'
fail() { printf '%s\n' "$*"; return 1; }
down() { printf 'down in %s\n' "$PWD"; }
EOF
cat > agentic_workflow/doctor.sh <<'EOF'
load_project_environment() { export PROJECT_ENV=loaded; }
doctor() { printf 'doctor %s\n' "$PROJECT_ENV"; }
up() { return 7; }
EOF

[[ $(bash agentic_workflow/local-run.sh down) == "down in $PWD" ]]
[[ $(make --no-print-directory doctor) == *'doctor loaded' ]]
status=0
bash agentic_workflow/local-run.sh up || status=$?
[[ $status == 7 ]]
if bash agentic_workflow/local-run.sh unsupported; then exit 1; fi
if make --no-print-directory trace; then exit 1; fi

cat > agentic_workflow/trace-reader.sh <<'EOF'
trace() { printf 'trace %s %s\n' "$PROJECT_ENV" "$SESSION"; }
EOF
[[ $(make --no-print-directory trace 'SESSION=two words') == *'trace loaded two words' ]]
printf 'PASS local-run dispatch and exit status\n'
