#!/usr/bin/env bash
set -euo pipefail

templates=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
project=$(mktemp -d)
trap 'cd -- "$templates"; rm -rf -- "$project"' EXIT
cd -- "$project"
mkdir -- agentic_workflow bin
cp -- "$templates/Makefile" .
cp -- "$templates/agentic_workflow/"*.sh agentic_workflow/
export PATH="$PWD/bin:$PATH"
export AGENTIC_CONFIG_PATH="$PWD/config.yaml" SERVICE_PORT=43123 REPO_NAME=example
export REQUIRED_HEALTH_URLS=http://fixture/legacy OPTIONAL_DEPENDENCIES=optional=http://fixture/down
export REQUIRED_DEPENDENCIES=required=http://fixture/down
unset LANGFUSE_HOST LANGFUSE_PUBLIC_KEY LANGFUSE_SECRET_KEY
cat > config.yaml <<'EOF'
repos:
  example: {path: ., base_branch: main}
  required: {path: "/fixtures/Required Service", base_branch: main}
EOF
printf 'exit 1\n' > agentic_workflow/start-service.sh
cat > bin/curl <<'EOF'
#!/usr/bin/env bash
case "$*" in
    *'%{remote_ip}'*) exit 0 ;;
    *'/api/public/projects') cat >/dev/null; printf 'body-secret\n%s' "${AUTH_CODE:-200}" ;;
    *'fixture/down') printf '503' ;;
    *) printf '200' ;;
esac
EOF
chmod +x bin/curl

output=$(make --no-print-directory doctor ENVIRONMENT_CHECK_COMMAND=true 2>&1)
[[ $output == *'PASS service configuration'* && $output == *'PASS environment'* ]]
[[ $output == *'PASS agentic config'* && $output == *'WARN git'* ]]
[[ $output == *'PASS dependency http://fixture/legacy'* ]]
[[ $output == *'WARN dependency required is unavailable. See the startup instructions in /fixtures/Required Service.'* ]]
[[ $output == *'WARN dependency optional is unavailable. Check its entry'* ]]
[[ $output != *langfuse* ]]

status=0
output=$(make --no-print-directory up 2>&1) || status=$?
[[ $status == 2 && $output == *'FAIL dependency required'* && $output == *'WARN dependency optional'* ]]
[[ ! -e .local/make-workflow/service.log ]]

status=0
output=$(make --no-print-directory doctor 'ENVIRONMENT_CHECK_COMMAND=echo fixture-sensitive; false' 2>&1) || status=$?
[[ $status == 2 && $output == *'FAIL environment'* && $output != *fixture-sensitive* ]]
status=0
output=$(make --no-print-directory doctor REQUIRED_DEPENDENCIES=missing=http://fixture/down 2>&1) || status=$?
[[ $status == 2 && $output == *'FAIL agentic config has no entry for missing'* ]]

export LANGFUSE_HOST=https://fixture.invalid LANGFUSE_PUBLIC_KEY=fixture-public
status=0
output=$(make --no-print-directory doctor 2>&1) || status=$?
[[ $status == 2 && $output == *'missing LANGFUSE_SECRET_KEY'* && $output != *fixture-public* ]]
export LANGFUSE_SECRET_KEY=body-secret
output=$(make --no-print-directory doctor 2>&1)
[[ $output == *'PASS langfuse auth'* && $output != *body-secret* && $output != *fixture-public* ]]
for code in 401 403; do
    status=0
    output=$(AUTH_CODE=$code make --no-print-directory doctor 2>&1) || status=$?
    [[ $status == 2 && $output == *'credentials rejected'* && $output != *body-secret* && $output != *fixture-public* ]]
done
printf 'PASS doctor status, environment, dependencies and optional Langfuse auth\n'
