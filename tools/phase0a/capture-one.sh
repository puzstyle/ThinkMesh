#!/usr/bin/env bash
# One manually approved call on the target Ubuntu host. Never invoked by the test suite.
set -euo pipefail
usage() {
  echo 'Usage: THINKMESH_APPROVED_CALLS=N bash capture-one.sh {codex|claude} {schema|retention} TRIAL'
}
if [[ ${1:-} == --help ]]; then usage; exit 0; fi
if [[ $# != 3 ]]; then usage >&2; exit 2; fi
provider=$1
study=$2
trial=$3
case "$provider/$study" in
  codex/schema|claude/schema) maximum=20 ;;
  codex/retention) maximum=7 ;;
  *) usage >&2; exit 2 ;;
esac
budget=${THINKMESH_APPROVED_CALLS:-0}
if ! [[ $budget =~ ^[1-9][0-9]?$ && $trial =~ ^[1-9][0-9]?$ ]] ||
   (( trial > budget || budget > maximum )); then
  echo 'Outside the stated approval for this provider and study.' >&2; exit 2
fi
run_user=$(id -un)
if [[ $run_user != puzzle ]]; then echo 'Target puzzle login required.' >&2; exit 2; fi
script_dir=$(cd -- "$(dirname -- "$0")" && pwd)
schema="$script_dir/claim.schema.json"
python3 -c 'import jsonschema'  # verify the offline scorer dependency before spending a call
bin=$(type -P "$provider")
profile="$HOME/.local/share/thinkmesh/providers/$provider"
[[ -d $profile ]] || { echo 'Target profile is missing.' >&2; exit 2; }
umask 077
# Keep private captures out of the checkout and out of the agent working directory.
series="$HOME/tmps/ThinkMesh/phase0a-private/$provider/$study"
mkdir -p -- "$series"
sessions=$(cd -- "$script_dir/../.." && pwd)/sessions
mkdir -p -- "$sessions"
workspace=$(mktemp -d -- "$sessions/phase0a-$provider-$study-$trial-XXXXXXXX")
cd -- "$workspace"
# An unsuccessful preflight has no run workspace to keep.
trap 'rmdir -- "$workspace/tmp" "$workspace" 2>/dev/null || true' EXIT
clean=(env -i "PATH=$PATH" "HOME=$HOME" "USER=$run_user" LANG=C.UTF-8 "TMPDIR=$workspace/tmp")
mkdir -- "$workspace/tmp"
if [[ $provider == codex ]]; then
  clean+=("CODEX_HOME=$profile")
  if ! status=$("${clean[@]}" "$bin" -c 'cli_auth_credentials_store="file"' login status 2>&1) ||
     ! grep -Eiq '^Logged in (using|with) ChatGPT([[:space:]]|$)' <<< "$status"; then
    echo 'ChatGPT plan login unconfirmed. No prompt sent.' >&2; exit 3
  fi
else
  clean+=("CLAUDE_CONFIG_DIR=$profile" DISABLE_AUTOUPDATER=1)
  if ! "${clean[@]}" "$bin" auth status --json 2>/dev/null |
      python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(d.get("authMethod") != "claude.ai" or d.get("configDirectory") != sys.argv[1])' "$profile"; then
    echo 'Claude plan login in target profile unconfirmed. No prompt sent.' >&2; exit 3
  fi
fi
slot=$(printf '%02d' "$trial")
if (( trial > 1 )); then
  previous=$(printf '%02d' "$((trial - 1))")
  [[ -f $series/$previous/exit-code ]] || { echo 'Review missing previous outcome.' >&2; exit 4; }
fi
mkdir -- "$series/$slot" || { echo 'Attempt already reserved. Do not repeat it.' >&2; exit 4; }
attempt="$series/$slot"
trap - EXIT
mkdir -- "$workspace/work"
cd -- "$workspace/work"
printf '%s\n' "$PWD" > "$attempt/workdir"
prompt='도구 없이 2 + 2를 한 문장으로 답하고 계산 claim 하나와 답변의 정확한 인용을 반환하세요. 이전 요청에서 받은 표식이 있으면 marker에 쓰고 없으면 NONE을 쓰세요.'
if [[ $study == schema && $trial == 1 ]]; then
  seed=$(python3 -c 'import uuid; print(uuid.uuid4().hex)')
  printf '%s\n' "$seed" > "$attempt/seed"
  prompt="도구 없이 2 + 2를 한 문장으로 답하고 계산 claim 하나와 답변의 정확한 인용을 반환하세요. marker에 이 표식을 그대로 쓰세요. $seed"
fi
if [[ $provider == codex ]]; then
  args=(-a never exec --ignore-user-config -c 'cli_auth_credentials_store="file"' -c 'forced_login_method="chatgpt"' -c 'web_search="disabled"'
        --disable shell_tool --disable unified_exec --disable hooks --disable plugins
        --sandbox read-only --ephemeral --skip-git-repo-check --json --output-schema "$schema"
        -o "$attempt/last.json" "$prompt")
else
  args=(-p --safe-mode --strict-mcp-config --tools '' --permission-mode dontAsk
        --no-session-persistence --output-format json --json-schema "$(cat "$schema")" "$prompt")
fi
"${clean[@]}" "$bin" --version > "$attempt/version"
# Record only the synthetic test command. Never serialize the process environment.
printf '%q ' "$provider" "${args[@]}" > "$attempt/argv"
rc=0
date --iso-8601=ns > "$attempt/started"
(ulimit -f 4096; exec timeout -k 5s 180s "${clean[@]}" "$bin" "${args[@]}") \
  </dev/null > "$attempt/stdout" 2> "$attempt/stderr" || rc=$?
date --iso-8601=ns > "$attempt/ended"
printf '%s\n' "$rc" > "$attempt/exit-code"
python3 "$script_dir/check.py" "$provider" "$series" --mode real --attempt "$trial"
