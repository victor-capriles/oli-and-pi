# Read the shared registry without changing the environment or fetching refs.
config_path=${AGENTIC_CONFIG_PATH:-$HOME/.config/agentic/config.yaml}

read_repo_config() {
    command -v yq >/dev/null || { printf 'install Mike Farah yq v4'; return 1; }
    [[ -r $config_path ]] || { printf 'config file not found at %s' "$config_path"; return 1; }

    if ! yq eval --exit-status '
        ((.repos | tag) == "!!map") and
        ((.repos | to_entries | map(
            select((.value | tag) == "!!map") |
            select((.value.path | tag) == "!!str") |
            select((.value.base_branch | tag) == "!!str") |
            select(.value.path != "" and .value.base_branch != "") |
            select((.value.path | test("[\\r\\n]")) | not) |
            select((.value.base_branch | test("[\\r\\n]")) | not)
        ) | length) == (.repos | length))
    ' "$config_path" >/dev/null 2>&1; then
        printf 'invalid registry in %s. Each repos entry needs path and base_branch strings.' "$config_path"
        return 1
    fi
}

repo_setting() {
    local name=$1 field=$2 value
    value=$(REPO_LOOKUP="$name" REPO_FIELD="$field" yq eval --exit-status --unwrapScalar \
        '.repos[strenv(REPO_LOOKUP)][strenv(REPO_FIELD)]' "$config_path" 2>/dev/null) || return 1
    case "$field:$value" in
        path:'~/'*) value="$HOME/${value:2}" ;;
    esac
    printf '%s\n' "$value"
}

git_read() {
    local repo=$1
    shift
    GIT_OPTIONAL_LOCKS=0 git -C "$repo" "$@" 2>/dev/null
}

report_git() {
    local repo=$1 base=$2 branch status changed behind='' fetch_head updated now age detail level=WARN
    local remote="origin/$base" fetch_detail='never fetched'
    if ! branch=$(git_read "$repo" rev-parse --abbrev-ref HEAD) ||
        ! status=$(git_read "$repo" status --porcelain) ||
        ! fetch_head=$(git_read "$repo" rev-parse --git-path FETCH_HEAD); then
        printf 'WARN git could not read checkout state\n'
        return
    fi
    changed=$(printf '%s\n' "$status" | awk 'NF { count++ } END { print count+0 }')
    if behind=$(git_read "$repo" rev-list --count "HEAD..refs/remotes/$remote" --); then
        detail="$behind behind $remote"
    else
        detail="$remote not found"
    fi
    [[ $fetch_head == /* || $fetch_head == ?:/* ]] || fetch_head="$repo/$fetch_head"
    if updated=$(stat -c %Y -- "$fetch_head" 2>/dev/null || stat -f %m "$fetch_head" 2>/dev/null) &&
        [[ $updated =~ ^[0-9]+$ ]]; then
        now=$(date +%s)
        age=$((now > updated ? now - updated : 0))
        if ((age < 3600)); then
            fetch_detail="last fetch $((age / 60))m ago"
        elif ((age < 86400)); then
            fetch_detail="last fetch $((age / 3600))h ago"
        else
            fetch_detail="last fetch $((age / 86400))d ago"
        fi
        if [[ $branch == "$base" && $changed == 0 && $behind == 0 ]] && ((age < 86400)); then
            level=PASS
        fi
    fi
    printf '%s git %s (base %s), %s uncommitted, %s, %s\n' \
        "$level" "$branch" "$base" "$changed" "$detail" "$fetch_detail"
}
