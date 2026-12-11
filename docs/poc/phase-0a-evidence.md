# Phase 0A 실측 기록

- [초기 환경과 로컬 검증](#local-evidence)
- [구독 CLI 시범 실행](#pilot-2026-11-29)

<a id="local-evidence"></a>

## 초기 환경과 로컬 검증

원본 파일명은 `local-evidence.txt`이다.

~~~~text
ThinkMesh Phase 0A | local Ubuntu development host | KST | sanitized, no model calls

[2026-11-27T04:10:23+09:00] $ python3 --version
Python 3.10.12
exit=0 expected=0

[2026-11-27T04:10:23+09:00] $ git --version
git version 2.34.1
exit=0 expected=0

[2026-11-27T04:10:23+09:00] $ git rev-parse --show-toplevel
/home/puzzle/work/repo/ThinkMesh
exit=0 expected=0

[2026-11-27T04:10:23+09:00] $ id -un
puzzle
exit=0 expected=0

[2026-11-27T04:10:23+09:00] $ id orch
id: `orch': 이 사용자는 없습니다
exit=1 expected=1

[2026-11-27T04:10:23+09:00] $ codex --version
codex-cli 0.172.0
WARNING: proceeding, even though we could not create PATH aliases: Read-only file system (os error 30)
exit=0 expected=0

[2026-11-27T04:10:23+09:00] $ claude --version
2.1.331 (Claude Code)
exit=0 expected=0

[2026-11-27T04:10:23+09:00] $ python3 -c 'from importlib.metadata import version; print(version('"'"'jsonschema'"'"'))'
3.2.0
exit=0 expected=0

[2026-11-27T04:10:23+09:00] $ python3 -m unittest discover -s tests/phase0a -v
test_auth_quota_and_rate_errors (test_check.Phase0A) ... ok
test_exit_zero_errors (test_check.Phase0A) ... ok
test_partial_and_missing_evidence (test_check.Phase0A) ... ok
test_partial_codex_stream (test_check.Phase0A) ... ok
test_pre_registered_schema_thresholds (test_check.Phase0A) ... ok
test_reader_limits_and_timeout_status (test_check.Phase0A) ... ok
test_reused_session_and_leaked_marker (test_check.Phase0A) ... ok
test_twenty_fresh_attempts_per_provider (test_check.Phase0A) ... ok
test_unapproved_target_command_exits_before_login (test_check.Phase0A) ... ok
test_unobserved_session_is_inconclusive (test_check.Phase0A) ... ok
test_wrong_claude_envelope (test_check.Phase0A) ... ok

----------------------------------------------------------------------
Ran 11 tests in 2.279s

OK
exit=0 expected=0

[2026-11-27T04:10:25+09:00] $ python3 tools/phase0a/anonymous-status.py
codex PASS (exit=1, explicit_logged_out=True)
claude PASS (exit=1, explicit_logged_out=True)
exit=0 expected=0

[2026-11-27T04:10:26+09:00] $ bash -n tools/phase0a/capture-one.sh
exit=0 expected=0

[2026-11-27T04:10:26+09:00] $ bash tools/phase0a/capture-one.sh --help
Usage: THINKMESH_APPROVED_CALLS=N bash capture-one.sh {codex|claude} {schema|retention} TRIAL
exit=0 expected=0

[2026-11-27T04:10:26+09:00] $ python3 -m compileall -q tools/phase0a tests/phase0a
exit=0 expected=0

[2026-11-27T04:10:26+09:00] $ python3 -c 'import json; from jsonschema import Draft7Validator; Draft7Validator.check_schema(json.load(open('"'"'tools/phase0a/claim.schema.json'"'"')))'
exit=0 expected=0

[2026-11-27T04:10:26+09:00] $ cmp ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md docs/design/ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md
exit=0 expected=0

[2026-11-27T04:10:26+09:00] $ sha256sum ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md docs/design/ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md
fe260fd7a502716f7dc77502acf6a75cba0e81614e4183245a03f8fb88e07145  ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md
fe260fd7a502716f7dc77502acf6a75cba0e81614e4183245a03f8fb88e07145  docs/design/ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md
exit=0 expected=0

[2026-11-27T04:10:26+09:00] $ git check-ignore -- .env .codex/auth.json .claude/.credentials.json .aws/credentials db/local.db-wal runs/local/last.json attachments/local.bin data/user.csv raw/cli.txt .venv/bin/python phase0a-private/01/stdout
.env
.codex/auth.json
.claude/.credentials.json
.aws/credentials
db/local.db-wal
runs/local/last.json
attachments/local.bin
data/user.csv
raw/cli.txt
.venv/bin/python
phase0a-private/01/stdout
exit=0 expected=0

[2026-11-27T10:56+09:00] $ id -un; id -u
puzzle
1000

[2026-11-27T10:57+09:00] ThinkMesh provider profiles created under $HOME/.local/share/thinkmesh/providers
codex and claude directory metadata: owner=puzzle mode=0700 for both

[2026-11-27T10:57:15+09:00] Official CLI status in the indicated puzzle profiles, sanitized
codex -c 'cli_auth_credentials_store="file"' login status (CODEX_HOME=$HOME/.local/share/thinkmesh/providers/codex): exit=1, logged_out
claude auth status --json (CLAUDE_CONFIG_DIR=$HOME/.local/share/thinkmesh/providers/claude): exit=1, logged_out, configDirectory matched
Model requests: 0

[2026-11-27T10:58:41+09:00] $ python3 -m unittest discover -s tests/phase0a -v
test_puzzle_uses_dedicated_profiles_for_both_clis ... ok
Ran 12 tests in 2.429s
OK
exit=0

[2026-11-27T12:00:48+09:00] puzzle | Claude Code 2.1.331 | claude auth status --json
CLAUDE_CONFIG_DIR=$HOME/.local/share/thinkmesh/providers/claude
exit=0 loggedIn=true authMethod=claude.ai configDirectory=matched
Follow-up status check: subscriptionType=pro. Profile owner=puzzle mode=0700, credential entry regular file owner=puzzle mode=0600 (metadata only).
Model requests: 0. P0-CL-1 budget pending.

[2026-11-27T18:56:41+09:00] Local Mock capture rehearsal | Ubuntu 22.04, puzzle, Python 3.10 | no account data
Temporary 0700 home, PATH resolved claude and codex to fixture wrappers. Each wrapper used tests/phase0a/fake_cli.py and returned synthetic auth and version information.
Entry: bash tools/phase0a/capture-one.sh <provider> schema <trial>, synthetic budget 3. Trial order: 1, 2, 2, 4, 3. Trial 3 simulated a quota limit.
Expected/observed for both: valid, valid, duplicate rejected (4), over budget rejected (2), QUOTA_EXCEEDED (1). Exactly three fake requests each. Private capture mode 0600, slot mode 0700.
Offline scoring: python3 tools/phase0a/check.py <provider> <temporary-series> --mode mock. Fresh-session probe PASS, schema INCONCLUSIVE (3 of 20). Official model requests: 0.
Regression: python3 -m unittest discover -s tests/phase0a -v, 12/12 OK. Bash syntax and master byte comparison passed.
~~~~

<a id="pilot-2026-11-29"></a>

## 구독 CLI 시범 실행

원본 파일명은 `pilot-2026-11-29.txt`이다.

~~~~text
ThinkMesh Phase 0A real pilot | target Ubuntu host via SSH (key auth) from Windows dev PC | KST | sanitized
Approval: user, 2026-11-27, 2 calls per provider (schema slots 1-2), no retry, no paid usage.
Not recorded here: raw stdout/stderr, seed marker, session/thread IDs, tokens, account identifiers.
Private evidence on target: ~/phase0a-private/{claude,codex}/schema/NN/ (outside Git).
Non-interactive SSH shell: export PATH="$HOME/.nvm/versions/node/v26.12.0/bin:$HOME/.local/bin:$PATH"

[2026-11-29T00:05:44+09:00] $ id -un; id -u; uname -r; . /etc/os-release
puzzle / 1000 / 6.8.0-138-generic / Ubuntu 22.04.5 LTS

[2026-11-29T00:06:10+09:00] $ codex --version; claude --version
codex-cli 0.172.0
2.1.331 (Claude Code)

[2026-11-29T00:06:10+09:00] $ env -i PATH HOME USER LANG CODEX_HOME=<codex profile> codex -c 'cli_auth_credentials_store="file"' login status
Logged in using ChatGPT
exit=0 expected=0 capture-one.sh login regex=MATCH

[2026-11-29T00:06:10+09:00] $ env -i PATH HOME USER LANG CLAUDE_CONFIG_DIR=<claude profile> claude auth status --json  (selected fields only)
loggedIn=True authMethod=claude.ai subscriptionType=pro configDirectory matches profile=True

[2026-11-29T00:06:10+09:00] $ find <profiles> -maxdepth 1 -type f -printf '%f %m %u %TY-%Tm-%Td %TH:%TM'  (metadata only)
codex/auth.json 600 puzzle 2026-11-27 21:44
claude/.credentials.json 600 puzzle 2026-11-27 12:00
both profile directories 700 puzzle
default ~/.codex changed 2026-11-27 21:30..22:00: none
default ~/.claude, ~/.claude.json changed 2026-11-27 11:50..12:10: none

[2026-11-29T00:06:10..00:06:51+09:00] $ claude --help / codex --help / codex exec --help / codex features list  (empty temp profile)
all flags used by capture-one.sh present: claude -p --safe-mode --strict-mcp-config --tools --permission-mode dontAsk --no-session-persistence --output-format --json-schema; codex -a never --disable -c; exec --ignore-user-config --sandbox read-only --ephemeral --skip-git-repo-check --json --output-schema -o; features shell_tool unified_exec hooks plugins

[2026-11-29T00:06:51+09:00] $ THINKMESH_APPROVED_CALLS=2 bash tools/phase0a/capture-one.sh claude schema 1
{"provider": "claude", "mode": "real", "attempt": 1, "code": "VALID"}
exit=0 cli_exit=0 started=00:06:51.862 ended=00:06:56.442 stdout=2340B stderr=0B
envelope: type=result subtype=success is_error=False num_turns=2 duration_ms=2665 duration_api_ms=2554 model=claude-opus-5-5 marker_equals_seed=True

[2026-11-29T00:07:07+09:00] $ THINKMESH_APPROVED_CALLS=2 bash tools/phase0a/capture-one.sh claude schema 2
{"provider": "claude", "mode": "real", "attempt": 2, "code": "VALID"}
exit=0 cli_exit=0 started=00:07:07.429 ended=00:07:11.395 stdout=2289B stderr=0B
envelope: is_error=False num_turns=2 duration_ms=2980 model=claude-opus-5-5 session_id differs from 01=True marker=NONE seed in 02 argv/stdout=False/False
claude profile files newer than 01 start: .claude.json, backups/.claude.json.backup.*, cache/model-catalog/*.json, plugins/store/*.json; no projects/ transcript

[2026-11-29T00:07:26+09:00] $ THINKMESH_APPROVED_CALLS=2 bash tools/phase0a/capture-one.sh codex schema 1
{"provider": "codex", "mode": "real", "attempt": 1, "code": "QUOTA_EXCEEDED"}
exit=1 cli_exit=1 started=00:07:26.436 ended=00:07:30.068 stdout=547B stderr=39B last.json=0B
events: thread.started, turn.started, error, turn.failed; thread_id present; model not reported
error class: account usage limit; message gives retry after "Dec 2nd, 2026 4:37 PM" (no timezone); upgrade/credit purchase offer not followed
codex profile after run: state DBs (logs, memories, goals, queue), models/apps caches, installation_id; no sessions/, archived_sessions/, rollout-* (0)
stop rule applied: codex schema 2 NOT_RUN

[2026-11-29] default ~/.claude and ~/.codex changed during the three call windows (+2 s): none

[2026-11-29] $ python3 tools/phase0a/check.py claude ~/phase0a-private/claude/schema --mode real
attempts=VALID,VALID,+18 NOT_RUN valid=2 schema=INCONCLUSIVE fresh_session_probe=PASS exit=1 (expected: partial series)

[2026-11-29] $ python3 tools/phase0a/check.py codex ~/phase0a-private/codex/schema --mode real
attempts=QUOTA_EXCEEDED,+19 NOT_RUN valid=0 schema=INCONCLUSIVE fresh_session_probe=INCONCLUSIVE exit=1

[2026-11-29T00:14:21+09:00] $ python3 -m unittest discover -s tests/phase0a; cmp ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md docs/design/ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md
Ran 12 tests ... OK; cmp exit=0 (after doc update, no code change)

--- Claude slots 3-20 (user approval 2026-11-29, 18 calls) ---
runner: per slot check version == 2.1.331 before call; stop on rc!=0, marker != NONE, seed in argv/stdout, or recorded version change
$ THINKMESH_APPROVED_CALLS=20 bash tools/phase0a/capture-one.sh claude schema N   (N = 3..20, one at a time)
[00:18:29-00:18:52] slots 03-08: VALID x6, cli_exit=0, turns=2, duration_ms 2449-2755, marker=NONE, leak=False
[00:18:58-00:19:21] slots 09-14: VALID x6, cli_exit=0, turns=2, duration_ms 2296-3972, marker=NONE, leak=False
[00:19:27-00:19:49] slots 15-20: VALID x6, cli_exit=0, turns=2, duration_ms 2303-2719, marker=NONE, leak=False
stop condition never triggered

[2026-11-29] $ python3 tools/phase0a/check.py claude ~/phase0a-private/claude/schema --mode real
attempts=VALID x20 valid=20 schema=PASS fresh_session_probe=PASS exit=0
series stats: unique session ids 20/20; model claude-opus-5-5 x20; version 2.1.331 x20
wall_s p50=3.48 p95=4.58 min=3.27 max=4.94; duration_ms p50=2512 p95=2980; duration_api_ms p50=2254 p95=2777
claude profile: no projects/, *.jsonl count 0; default ~/.claude, ~/.claude.json changed 00:18:29..00:19:51: none
processes with cwd under ~/phase0a-private after run: 0

--- Codex new schema series 1-20 (user approval 2026-11-29; user reported the account usage limit was reset) ---
old pilot moved: ~/phase0a-private/codex/schema -> ~/phase0a-private/codex/schema-pilot-quota-20261129 (preserved, not scored)
[00:35:14] pre-check: codex-cli 0.172.0; login status "Logged in using ChatGPT" exit=0
runner: per slot check version == codex-cli 0.172.0 before call; stop on rc!=0, slot 1 marker != seed, slots 2-20 marker != NONE or seed in argv/stdout/last.json, or recorded version change
$ THINKMESH_APPROVED_CALLS=20 bash tools/phase0a/capture-one.sh codex schema N   (N = 1..20, one at a time)
[00:35:44-00:35:50] slot 01: VALID, cli_exit=0, events=4 (last turn.completed), thread id present, marker == seed
[00:35:56-00:36:33] slots 02-08: VALID x7, cli_exit=0, marker=NONE, leak=False
[00:36:40-00:37:14] slots 09-14: VALID x6, cli_exit=0, marker=NONE, leak=False
[00:37:20-00:37:52] slots 15-20: VALID x6, cli_exit=0, marker=NONE, leak=False
stop condition never triggered

[2026-11-29] $ python3 tools/phase0a/check.py codex ~/phase0a-private/codex/schema --mode real
attempts=VALID x20 valid=20 schema=PASS fresh_session_probe=PASS exit=0
series stats: unique thread ids 20/20; event types thread.started, turn.started, item.completed, turn.completed; model not reported; version codex-cli 0.172.0 x20
wall_s p50=5.04 p95=5.99 min=4.66 max=6.13
codex profile: no sessions/, archived_sessions/, rollout-* 0; updated during run: state DBs (logs, memories, goals, queue, state), caches, shell_snapshots, tmp/arg0-linux
default ~/.codex changed 00:35:44..00:37:55: logs_2.sqlite-shm, logs_2.sqlite-wal; files held open by 2 long-running dev codex processes (no CODEX_HOME, started 11-24 and 11-27)
processes with cwd under ~/phase0a-private after run: 0
~~~~
