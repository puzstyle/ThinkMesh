# 대상 Ubuntu에서 Phase 0A 이어서 검증하기

운영 OS 계정은 `puzzle`이다. 현재 Ubuntu에서 ThinkMesh 전용 Claude·Codex 프로필의 구독 로그인을 확인했다. 실제 모델 호출은 Claude 20회, Codex 21회(시범 1회 한도 오류 + 새 시리즈 20회)다(2026-11-29, [기록](phase-0a.md)). 두 Provider의 스키마 20회 시리즈는 완료됐다(각 20/20 PASS). 이 절차의 호출 단위는 한 번이다. 자동 반복이나 스케줄 등록은 없다. 아래의 20과 7은 전체 게이트에 필요한 **호출 횟수 제안값**이다. 사용자 합의 전에는 적용하지 않는다. 호출은 구독 사용량 한도 안에서만 하며, 사용자는 유료 경로를 허용하지 않았다.

## 운영자 준비

1. 대상 Ubuntu에서 `puzzle`로 로그인한다. 현재 호스트에서 `id -un`은 `puzzle`, `id -u`는 1000을 반환했다. 계정을 새로 만들 필요가 없다.
2. 이 호스트에는 다음 전용 디렉터리를 생성했고 두 디렉터리 모두 소유자 `puzzle`, 권한 `0700`을 확인했다. 신규 호스트에서도 같은 계정으로 아직 없는 경로만 준비한다.

   ```sh
   (umask 077 && mkdir -p "$HOME/.local/share/thinkmesh/providers/codex" "$HOME/.local/share/thinkmesh/providers/claude")
   ```

3. 이 계정의 비공개 작업 사본과 PATH의 공식 바이너리를 사용한다. 저장소 루트에서 아래를 확인한다.

   ```sh
   id -un
   command -v codex claude
   codex --version
   codex exec --help
   claude --version
   claude --help
   python3 -c 'from importlib.metadata import version; print(version("jsonschema"))'
   python3 -m unittest discover -s tests/phase0a -v
   ```

   SSH 비대화형 셸에서는 Ubuntu `.bashrc`가 NVM과 `~/.local/bin`을 PATH에 넣지 않아 `command -v`가 실패한다. 2026-11-29에는 대화형 셸과 같은 경로를 `export PATH="$HOME/.nvm/versions/node/v26.12.0/bin:$HOME/.local/bin:$PATH"`로 앞에 지정했다. Node 버전이 바뀌면 이 경로도 바꾼다.

   이 개발 환경의 버전은 Codex 0.172.0, Claude Code 2.1.331이다. 버전이 다르면 help·결과 envelope·인증 방식·회귀 결과를 다시 기록한다. 필요한 Python 의존성은 [목록](../../tools/phase0a/requirements.txt)에 있다. 설치 승인 후 사용할 선택적 환경은 `python3 -m venv .venv`와 `.venv/bin/python -m pip install -r tools/phase0a/requirements.txt`로 만든다. 사용 시 venv를 활성화해 스크립트의 `python3`도 같은 환경을 쓰도록 한다.

## 정책·인증·예산

- Provider별로 [정책 기록](policy.md)을 갱신한다. Codex는 D-4의 적용 판단과 비공개 신뢰 환경을 확인한다. Google에는 승인된 테스트 경로가 없다.
- 사용자는 본인의 구독 플랜, 계정의 모델 개선 설정과 유료 초과 사용·크레딧 전환 설정을 확인한다. 구독 한도를 넘어 유료 요청이 발생할 수 있는 경로는 이 PoC에서 사용하지 않는다. 해당 Provider가 허용된 뒤에만 그 계정에 직접 로그인한다.
- 올바른 계정·경로에서 수행할 공식 로그인 명령은 다음과 같다. 화면의 계정 식별자·일회용 코드·토큰은 기록하거나 공유하지 않는다. 기존에 해당 위치에 올바르게 로그인했다면 상태만 확인한다.

  ```sh
  env CODEX_HOME="$HOME/.local/share/thinkmesh/providers/codex" codex -c 'cli_auth_credentials_store="file"' login
  env CODEX_HOME="$HOME/.local/share/thinkmesh/providers/codex" codex -c 'cli_auth_credentials_store="file"' login status
  env CLAUDE_CONFIG_DIR="$HOME/.local/share/thinkmesh/providers/claude" claude auth login --claudeai
  env CLAUDE_CONFIG_DIR="$HOME/.local/share/thinkmesh/providers/claude" claude auth status --text
  ```

- 2026-11-27 Codex 로그인은 SSH 환경이라 첫 명령 끝에 `--device-auth`를 붙여 기기 코드 방식으로 진행했다. 저장 위치와 상태 확인 결과는 위 명령과 같다.
- P0-ISO-1에서는 로그인 전후 **파일의 경로·생성 시각·모드**만 비교한다. 기존 운영 자격증명을 지우거나 열지 않는다. 기본 설정 위치에도 생성된 흔적이 있는지 확인하고 OS 키체인을 쓰는 버전은 관측 한계를 기록한다. 두 디렉터리의 권한이 UID 간 격리를 증명하지는 않는다.
- 대상과 예산을 Provider별로 합의한다. 스키마 20회에는 새 세션 쌍(1·2번)이 포함된다. Codex 7일 확인은 사용자 결정으로 제외했다(2026-11-29). 승인 현황은 [결정 로그](../decisions.md)에 있다. 내부 모델 턴·도구 호출·토큰은 달라질 수 있다. 재시도 예산은 0이다. 사용량 제한이나 인증 문제를 의도적으로 만들지 않는다.

## 한 번 실행하고 판정하기

예시는 해당 Provider에 스키마 20회가 승인된 뒤의 첫 시도다. 한 줄당 최대 한 번 요청한다. 첫 호출 뒤 로그인을 포함한 운영 프로필이나 버전이 바뀌면 같은 실험으로 합산하기 전에 영향을 기록한다.

```sh
THINKMESH_APPROVED_CALLS=20 bash tools/phase0a/capture-one.sh codex schema 1
THINKMESH_APPROVED_CALLS=20 bash tools/phase0a/capture-one.sh claude schema 1
```

스크립트는 현재 사용자가 `puzzle`인지, 구독 방식, 예산, 시도 번호를 검사한 뒤 전용 디렉터리를 예약한다. 호출 환경에 API 키를 상속하지 않는다. Codex는 ChatGPT 모드·읽기 전용·ephemeral·JSONL·최종 결과 파일을 사용한다. Claude는 `-p --no-session-persistence --tools '' --output-format json --json-schema`를 사용한다. `--bare`는 이 버전에서 구독 로그인을 읽지 않는다. 빈 cwd, MCP·도구 제한, 합성 산술 질문으로 검사한다. 실제 도구 차단 효과와 잔존 프로세스 검증은 0B에 배정했다.

재개 번호: Claude `schema` 시리즈는 20번까지 완료했다. 다시 측정하려면 새 시리즈 디렉터리와 승인이 필요하다. Codex 새 시리즈도 20번까지 완료했다(2026-11-29 00:35~00:37). 한도에 걸린 시범 1회는 `~/phase0a-private/codex/schema-pilot-quota-20261129/`로 옮겨 보존했고 집계하지 않는다.

각 시도 후 상태를 확인하며 다음 번호를 수동 지정한다. 1번에는 무작위 표식을 주고, 2번 이후는 새 cwd에서 그 값을 프롬프트에 넣지 않는다. 실패는 같은 슬롯에 덮어쓰지 않는다. 인증·한도·정책·시간초과·결과 불명은 중단하고 시도를 집계한다. 실제 오류가 자연 발생하면 정상화된 오류 코드와 시각만 기록한다. 오류 문구가 낯설면 미분류로 남긴다.

```sh
python3 tools/phase0a/check.py codex "$HOME/phase0a-private/codex/schema" --mode real
python3 tools/phase0a/check.py claude "$HOME/phase0a-private/claude/schema" --mode real
```

- 각 20개 슬롯의 스키마 결과를 분모 고정으로 집계한다. 19~20건 유효는 PASS, 18건은 INCONCLUSIVE(재검토), 17건 이하는 FAIL이다. 0회는 NOT_RUN, 미완료 시도는 INCONCLUSIVE다. 전체 실제 게이트에는 별도로 정책·인증·세션 근거가 필요하다.
- 세션 판정은 고유 thread/session ID, 1번 표식 재현, 이후 비전파를 조합한다. ID 재사용이나 실제 표식 누출은 FAIL이다. 결과만으로 CLI의 미저장까지 확정하지 않는다. 운영 프로필의 세션 저장 경로에서 전후 파일 생성 여부(메타데이터만)를 확인한다. 시작·종료 시각에서 응답 지연을 기록하고, 첫 이벤트를 계측할 수 없으면 기동 지연은 미측정으로 남긴다.
- 원본 stdout/stderr, Codex 최종 응답, CLI 명령·버전과 시각은 전용 `$HOME/phase0a-private/<provider>/<study>/<번호>/`에 보관한다. Git에는 공유 가능한 요약만 둔다. 보고 항목은 PoC ID, 실제/Mock, 대상 OS·계정 종류, 인증 방식, CLI 버전·모델(미보고는 미상), 시각, 비밀 제거 명령, 시도 수, 기대/실측, 상태, 비공개 증거 위치다. `--mode`는 시료의 출처 표기이므로 fixture 출력을 real로 표기하지 않는다.

## 7일 유지 확인 (사용자 결정으로 제외)

2026-11-29 사용자가 이 측정을 0A 완료 조건에서 뺐다. 아래는 나중에 필요할 때를 위해 남겨 둔 기존 절차다.

D0에 Codex 직접 로그인과 기준 시각을 기록한다. 그로부터 D1~D7에 하루 최대 1회, D7은 **최초 시각에서 168시간 이상 경과 후** 검사한다. 로그인 갱신을 위해 사람이 재로그인했거나 날짜가 누락됐다면 이번 관측으로 연속 유지 성공을 확정할 수 없다. 승인된 예산에서 아래의 마지막 인자만 일차(1~7)로 바꾼다.

```sh
THINKMESH_APPROVED_CALLS=7 bash tools/phase0a/capture-one.sh codex retention 1
```

비밀 없는 합성 질문에 대한 유효 결과, 일차별 시각·경과 시간·재로그인 유무를 진행표에 기록한다. 스키마 20회 점수와 별도로 집계한다. 현재 Codex D0는 2026-11-27 21:44 KST(전용 프로필 `auth.json` 생성 시각)다. D1(11-28) 확인이 없었고 계정 한도 때문에 12-02 16:37 전에는 호출할 수 없다. 그래서 이번 로그인으로는 연속 유지 성공을 확정할 수 없다. 일별 측정값은 0/7이고 retention 호출은 승인되지 않았다.
