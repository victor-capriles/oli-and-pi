#!/usr/bin/env bash
set -euo pipefail

templates=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
project=$(mktemp -d)
trap 'cd -- "$templates"; rm -rf -- "$project"' EXIT
cd -- "$project"
export AGENTIC_CONFIG_PATH="$PWD/config.yaml"
source "$templates/agentic_workflow/agentic-config.sh"

if read_repo_config; then exit 1; fi
cat > config.yaml <<'EOF'
repos:
  app:
    path: "~/App Checkout"
    base_branch: main
    conda_env: "unused"
  other:
    path: C:/Work/Another Checkout
    base_branch: integration
EOF
read_repo_config
[[ $(repo_setting app path) == "$HOME/App Checkout" ]]
[[ $(repo_setting other path) == 'C:/Work/Another Checkout' ]]
[[ $(repo_setting app base_branch) == main ]]
if repo_setting missing path; then exit 1; fi
for bad in 'repos: []' 'repos: {app: {path: true, base_branch: main}}' \
    'repos: {app: {path: "x", base_branch: null}}' 'repos: {app: {path: "", base_branch: main}}' \
    'repos: {app: {path: "x", base_branch: main}, inactive: []}' 'repos: ['; do
    printf '%s\n' "$bad" > config.yaml
    if read_repo_config; then exit 1; fi
done

git init -q -b main checkout
git -C checkout -c user.email=fixture@example.test -c user.name=Fixture commit -qm first --allow-empty
git -C checkout update-ref refs/remotes/origin/main HEAD
touch checkout/.git/FETCH_HEAD
[[ $(report_git checkout main) == 'PASS git main (base main), 0 uncommitted, 0 behind origin/main, last fetch 0m ago' ]]
git -C checkout switch -qc feature
touch checkout/changed
[[ $(report_git checkout main) == 'WARN git feature (base main), 1 uncommitted, 0 behind origin/main, '* ]]
git -C checkout -c user.email=fixture@example.test -c user.name=Fixture commit -qm next --allow-empty
git -C checkout update-ref refs/remotes/origin/main HEAD
git -C checkout reset -q --soft HEAD^
touch -t 200001010000 checkout/.git/FETCH_HEAD
[[ $(report_git checkout main) == *'1 behind origin/main, last fetch '*'d ago' ]]
rm -- checkout/.git/FETCH_HEAD
[[ $(report_git checkout absent) == *'origin/absent not found, never fetched' ]]
[[ $(report_git missing main) == 'WARN git could not read checkout state' ]]
[[ $(git -C checkout status --porcelain) == '?? changed' ]]
printf 'PASS shared agentic config and read-only Git checks\n'
