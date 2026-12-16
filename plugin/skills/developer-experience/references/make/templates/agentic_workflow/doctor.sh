# Readiness checks shared by doctor and service startup.
source agentic_workflow/agentic-config.sh

load_project_environment() {
    # Optional project hook for exporting the same settings the app reads.
    if [[ -r agentic_workflow/environment.sh ]]; then
        # shellcheck source=/dev/null
        source agentic_workflow/environment.sh >/dev/null 2>&1 || fail 'project environment loader failed'
    fi
}

check_environment() {
    if [[ -z ${ENVIRONMENT_CHECK_COMMAND:-} ]]; then
        printf 'WARN environment. Configure ENVIRONMENT_CHECK_COMMAND with the project readiness check.\n'
    elif bash -e -o pipefail -c "$ENVIRONMENT_CHECK_COMMAND" >/dev/null 2>&1; then
        printf 'PASS environment\n'
    else
        printf 'FAIL environment. Run the project readiness check and follow the local setup instructions.\n'
        return 1
    fi
}

check_config() {
    local detail dependency
    local -a required
    if ! detail=$(read_repo_config); then
        printf 'FAIL agentic config %s\n' "$detail"
        return 1
    fi
    registry_available=true
    if [[ -z ${REPO_NAME:-} ]]; then
        printf 'FAIL agentic config. Set REPO_NAME in the Makefile.\n'
        return 1
    fi
    read -r -a required <<< "${REQUIRED_DEPENDENCIES:-}"
    for dependency in "$REPO_NAME" "${required[@]%%=*}"; do
        if ! repo_setting "$dependency" path >/dev/null; then
            printf 'FAIL agentic config has no entry for %s\n' "$dependency"
            return 1
        fi
    done
    printf 'PASS agentic config %s\n' "$config_path"
}

check_dependency() {
    local level=$1 url=$2 repo=${3:-} checkout
    if [[ $url == http://* || $url == https://* ]] && healthy "$url"; then
        printf 'PASS dependency %s\n' "${repo:-$url}"
        return 0
    fi
    if [[ -z $repo ]]; then
        printf '%s dependency %s is unavailable. Follow its documented startup instructions.\n' "$level" "$url"
    elif $registry_available && checkout=$(repo_setting "$repo" path); then
        printf '%s dependency %s is unavailable. See the startup instructions in %s.\n' "$level" "$repo" "$checkout"
    else
        printf '%s dependency %s is unavailable. Check its entry in %s.\n' "$level" "$repo" "$config_path"
    fi
    [[ $level == WARN ]]
}

check_services() {
    local level=$1 dependency status=0
    local -a urls required optional
    read -r -a urls <<< "${REQUIRED_HEALTH_URLS:-}"
    read -r -a required <<< "${REQUIRED_DEPENDENCIES:-}"
    read -r -a optional <<< "${OPTIONAL_DEPENDENCIES:-}"
    for dependency in "${urls[@]}"; do
        check_dependency "$level" "$dependency" || status=1
    done
    for dependency in "${required[@]}"; do
        check_dependency "$level" "${dependency#*=}" "${dependency%%=*}" || status=1
    done
    for dependency in "${optional[@]}"; do
        check_dependency WARN "${dependency#*=}" "${dependency%%=*}"
    done
    return "$status"
}

check_up_dependencies() {
    if [[ -n ${REQUIRED_DEPENDENCIES:-}${OPTIONAL_DEPENDENCIES:-} ]] && read_repo_config >/dev/null; then
        registry_available=true
    fi
    check_services FAIL
}

langfuse_configured() {
    [[ -n ${LANGFUSE_HOST:-}${LANGFUSE_PUBLIC_KEY:-}${LANGFUSE_SECRET_KEY:-} ]]
}

check_langfuse_settings() {
    local setting
    local -a missing=()
    for setting in LANGFUSE_HOST LANGFUSE_PUBLIC_KEY LANGFUSE_SECRET_KEY; do
        [[ -n ${!setting:-} ]] || missing+=("$setting")
    done
    if ((${#missing[@]})); then
        printf 'FAIL langfuse missing %s\n' "${missing[*]}" >&2
        return 1
    fi
    # Reject curl config delimiters and unsafe host syntax before invoking curl.
    if ! [[ $LANGFUSE_HOST =~ ^https?://[^/@?#[:space:]]+(/[^?#[:space:]]*)?$ &&
        $LANGFUSE_PUBLIC_KEY =~ ^[[:alnum:]_-]+$ && $LANGFUSE_SECRET_KEY =~ ^[[:alnum:]_-]+$ ]]; then
        printf 'FAIL langfuse invalid host or credential format\n' >&2
        return 1
    fi
}

langfuse_request() {
    local timeout=$1 endpoint=$2 response
    shift 2
    # Keep keys off curl's command line and suppress ~/.curlrc and response errors.
    response=$(printf 'user = "%s:%s"\n' "$LANGFUSE_PUBLIC_KEY" "$LANGFUSE_SECRET_KEY" |
        curl --disable --config - --silent --globoff --max-time "$timeout" \
            --write-out $'\n%{http_code}' "$@" -- "${LANGFUSE_HOST%/}/api/public/$endpoint" 2>/dev/null) || return 1
    langfuse_status=${response##*$'\n'}
    langfuse_body=${response%$'\n'*}
}

check_langfuse() {
    check_langfuse_settings || return 1
    if ! langfuse_request 5 projects; then
        printf 'FAIL langfuse auth check could not reach the API\n' >&2
        return 1
    fi
    case "$langfuse_status" in
        200) printf 'PASS langfuse auth\n' ;;
        401|403) printf 'FAIL langfuse credentials rejected\n' >&2; return 1 ;;
        *) printf 'FAIL langfuse auth check returned an unexpected response\n' >&2; return 1 ;;
    esac
}

registry_available=false

doctor() {
    local status=0 base
    if (check_setup); then report_service; else status=1; fi
    check_environment || status=1
    if langfuse_configured; then check_langfuse || status=1; fi
    check_config || status=1
    if $registry_available && base=$(repo_setting "${REPO_NAME:-}" base_branch); then
        report_git . "$base"
    else
        printf 'WARN git skipped because the base branch is unavailable\n'
    fi
    check_services WARN
    return "$status"
}
