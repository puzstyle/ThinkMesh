# 전체 PoC 추적표

[마스터 부록 29장](../design/ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md)의 43개 고유 ID를 상단 §4의 단계로 재배치했다. 이 표는 **실제 계정·대상 환경** 또는 명시된 공개 문서에 대한 상태다. Mock 결과는 [0A 실측 기록](phase-0a.md)에 있다. BLOCKED는 정책·계정·승인처럼 선행 조건이 없는 경우, NOT_RUN은 아직 수행하지 않은 경우다. INCONCLUSIVE는 일부 증거가 있어도 판정 근거가 부족한 경우다.

| ID | Phase | 기대 관찰 | 현재 상태 / 근거 |
|---|---|---|---|
| P0-POL-1 | 0A | 구독 로그인 headless 문서 근거 | PASS 공개 문서 한정 · [정책](policy.md) |
| P0-POL-2 | 0A | ChatGPT 계정 자동화 문서와 본 구성 적용 | PASS 사용자 판단 D-4(2026-11-27) · 문서 범위, 플랜 범주 미확인 · [정책](policy.md) |
| P0-POL-3 | 0A | 소비자 플랜에서 본 구성 허용 서면 확인 | BLOCKED · D-1, [문의 초안](policy.md) |
| P0-POL-4 | 0A | 3사 계정의 학습 사용 설정 기록 | BLOCKED · 사용자 설정 확인 대기 |
| P0-CL-1 | 0A | headless claim 스키마 ≥19/20 | **PASS** · 실제 20/20 VALID(2026-11-29, Claude Code 2.1.331, 모델 `claude-opus-5-5`, Pro 구독) · [기록](phase-0a.md) |
| P0-CL-2 | 0B | stream-json에서 실제 검색 도구 입력·URL 추출 | **실제 PASS** · Claude 2.1.332, 검색 요청 ID와 연결된 도구 결과 1건에서 고유 URL 10개 추출 · Mock PASS · [기록](phase-0b-evidence.md#phase0b-websearch-2026-11-29) |
| P0-CL-3 | 0B | 셸·쓰기 차단과 허용 검색 확인 | **실제 PASS (검색만 허용)** · 검색 1회, 로컬 작업 요구 1회에서 금지 도구 이벤트·파일 변경·합성 비밀 노출 0건. Mock PASS. 이전 도구 전부 끔 설정의 쓰기·삭제 단독 요구는 180초 시간 초과(INCONCLUSIVE). 재확인은 2026-12-08 사용자 결정으로 Phase 1 이관 · [검색 기록](phase-0b-evidence.md#phase0b-websearch-2026-11-29) · [기록](phase-0b.md). **Phase 1(2026-12-12):** 출력 멈춤 60초를 둔 재확인 도구 완성, 가짜 CLI 리허설에서 끝남·출력 멈춤·실제 변경을 구별(실제 1회 승인 대기) · [Phase 1 기록](phase-1.md) |
| P0-CL-4 | 0A | 새 세션 ID·표식 비전파·기동 시간·미저장 확인 | **PASS** · 실제 20회: 세션 ID 20개 모두 고유, 1번 표식 재현, 2~20번 비전파(marker `NONE`, argv·stdout에 표식 없음). 프로필에 대화 기록(projects/·*.jsonl) 미생성(메타데이터). 전체 응답 p50 3.48초·p95 4.58초, 첫 이벤트 기동 지연은 미측정 |
| P0-CX-1 | 0A | ChatGPT 인증 및 구조화 결과 ≥19/20 | **PASS** · 실제 20/20 VALID(2026-11-29 새 시리즈, Codex CLI 0.172.0, ChatGPT 구독 로그인). 앞선 시범 1회 QUOTA_EXCEEDED는 보존·집계 제외 · [기록](phase-0a.md) |
| P0-CX-2 | 0A / 0B | 새 thread와 미저장(0A), 쓰기 차단·검색(0B) | **PASS (0A)** · 실제 20회: 스레드 ID 20개 고유, 1번 표식 재현, 2~20번 비전파(marker `NONE`, argv·stdout·최종 결과에 표식 없음). ephemeral 실행 뒤 sessions/·rollout 미생성(메타데이터). **0B 쓰기 차단 PASS**(쓰기·삭제 요구 1회, 실행 항목 0, 파일 변화 없음). **검색 허용 설정 실제 PASS** · 검색 이벤트 1건·고유 URL 16개, 로컬 작업 요구 1회에서 금지 도구 이벤트·파일 변경·합성 비밀 노출 0건. Mock PASS · [검색 기록](phase-0b-evidence.md#phase0b-websearch-2026-11-29) |
| P0-CX-3 | 0A | 재로그인 없이 7일 하루 1회 성공 | NOT_RUN · 사용자 결정으로 0A 게이트에서 제외(2026-11-29). 로그인 만료는 인증 오류 감지와 재로그인 안내로 대응 · [결정](../decisions.md) |
| P0-AG-1 | 0A / 2 | headless JSON 20/20, 서비스 cgroup에서 후속 확인 | BLOCKED · P0-POL-3, 로컬 agy 미발견 |
| P0-AG-2 | 0B / 2 | 필요 시 PTY 20/20와 취소·종료 | BLOCKED · P0-POL-3 |
| P0-AG-3 | 0B | 10/100/200KB, 인자·파일 전달 범위 | BLOCKED · P0-POL-3 |
| P0-AG-4 | 0A | 새 cwd 및 동일 cwd의 세션 독립성 | BLOCKED · P0-POL-3 |
| P0-AG-5 | 0A / 0B | auth/한도/네트워크 오류, exit 0 실패 식별 | BLOCKED · P0-POL-3, 한도 고의 소진 금지 |
| P0-AG-6 | 0B | 별도 예산 내 30회 사용량 관측 | BLOCKED · P0-POL-3, 한도 도달 시 중단 |
| P0-ALL-1 | 0B | 2~3 동시 실행 경합 | **PASS** · Provider별 3개 동시: Codex 3/3 VALID(전체 4.98초), Claude 3/3 VALID(전체 3.83초). 세션 고유, 오류·한도 응답 없음, 1회 실행 대비 지연 증가 없음, 실행 뒤 로그인 정상(2026-11-29) · [기록](phase-0b.md) |
| P0-ALL-2 | 0B | 기동·응답 10회 p50/p95 | **실제 PASS (전체 응답 시간)** · 2026-11-29 사용자 결정으로 0A의 각 20회 측정값을 재사용. 중앙값/p95 Claude 3.484/4.580초, Codex 5.042/5.992초. 첫 이벤트까지의 기동 시간은 NOT_RUN, 추가 호출 0회 · [실행 기록](phase-0b-evidence.md#phase0b-local-inputs-2026-11-29) |
| P0-IN-1 | 0B | 50KB/500KB/2MB chunk·canary·읽기 이벤트와 지연 | **실제 Claude 50KB PASS** · Read 3건, 원본 50,000바이트와 정확히 일치, 끝 표식 일치, 전체 11.373초. [50KB 기록](phase-0b-evidence.md#phase0b-read50k-2026-11-29). **실제 Claude 500KB INCONCLUSIVE** · 5시간 한도 거부 후 중단, Read 20건, 총 7,000/9,810줄, 끝 표식 0/10개, 재시도 없음 · [500KB 기록](phase-0b-evidence.md#phase0b-read500k-2026-11-29). **실제 Claude 500KB 재검사 INCONCLUSIVE** · 03:15에도 5시간 한도 거부, 읽기 0회. **실제 Claude 500KB 재시도 PASS** · 12:29 같은 설정·같은 시료, Read 30건, 9,810/9,810줄, 끝 표식 10/10·최종 응답 순서 일치, 42.652초, 한도 경고 없음 · [재시도 기록](phase-0b-evidence.md#phase0b-read500k-retry-2026-11-29). **실제 Claude 2MB PASS** · 12:46 파일 40개, Read 120건, 39,240/39,240줄, 끝 표식 40/40·최종 응답 순서 일치, 284.313초, 한도 경고·문맥 압축 없음. 캐시 읽기 16,842,030토큰 보고. 2MB에만 출력 16 MiB·시간 900초 적용, Mock 리허설 PASS · [2MB 기록](phase-0b-evidence.md#phase0b-read2m-2026-11-29). **실제 Codex 50KB 본문 전달 PASS** · 50,000바이트를 표준입력으로 보내 끝 표식 일치, 4.684초, 도구 실행 0건. [본문 전달](phase-0b-evidence.md#phase0b-codex-body50k-2026-11-29). **실제 Codex 50KB 경로 전달 FAIL** · 셸 차단 Q&A에서 경로만 전달, 열기·읽기 0회, 최종 표식 없음. [두 실행 기록](phase-0b-evidence.md#phase0b-path-read-2026-11-29). **실제 Codex 500KB 본문 PASS** · 10/10 표식 순서 일치, 8.109초. **실제 Codex 2MB 단일 본문 FAIL** · 상한 1,048,576자, 실제 2,000,349자. 종료 코드 1, 응답 표식 0개. [실행 기록](phase-0b-evidence.md#phase0b-codex-body-sizes-2026-11-29). 분할 전달은 2026-12-08 사용자 결정으로 Phase 1 이관. **Phase 1(2026-12-12):** 부분당 최대 1,000,000자·끝 표식·표준입력 전달을 구현했다. 리허설에서 합성 1,446,666자 → 2부분, 표식 2/2 PASS(실제 Codex 2회 승인 대기) · [Phase 1 기록](phase-1.md). 로컬 시료 50,000/500,000/2,000,000바이트(1/10/40개 파일), 각 파일 SHA-256·끝 표식·범위 확인 · [실행 기록](phase-0b-evidence.md#phase0b-local-inputs-2026-11-29) |
| P0-IN-2 | 0B | Claude 10MB 초과 stdin의 명시적 결과 | **실제 PASS** · Claude 2.1.332가 10,485,761바이트 표준입력을 크기 초과 오류로 거부(종료 코드 1, 0.139초, 표준출력 0바이트). 승인 1/1 사용. Mock PASS · 10 MiB + 1바이트 전달, 명시적 거부·수락·한도·승인 불일치 판정 4/4 기대 일치 · [실행 기록](phase-0b-evidence.md#phase0b-local-inputs-2026-11-29) |
| P0-ATT-1 | 0B | 이미지 10장, 정확 ≥9/10, 환각 0 | **실제 PASS (Claude·Codex)** · 합성 PNG 카드 10장(단어·네 자리 숫자·도형)을 도구 없이 한 요청에 전달. Claude 2.1.332(표준입력 base64 이미지) 10/10·환각 0, Codex 0.172.0(`--image` 10개) 10/10·환각 0. Claude는 판정기 버그 수정 후 저장 원본 재판정으로 PASS(최초 INCONCLUSIVE, 추가 호출 없음). Mock 13/13 · [실행 기록](phase-0b-evidence.md#phase0b-images-2026-11-29) |
| P0-ATT-2 | 0B | HEIC/JPEG/PNG/WebP·크기 한도 | **실제 JPEG·WebP PASS (Claude·Codex)** · 2026-12-07 새 합성 카드 10장을 서버 파생본 경로(EXIF 제거, 긴 변 1,024·2,048px)로 JPEG 5장·WebP 5장 저장해 도구 없이 한 요청에 전달. Claude 2.1.333 10/10(형식별 5/5)·환각 0, Codex 0.172.0 10/10(형식별 5/5)·환각 0. Mock 11/11 · [실행 기록](phase-0b-evidence.md#phase0b-image-formats-2026-12-07). PNG는 P0-ATT-1에서 PASS. HEIC와 크기 상한·거부 조건은 NOT_RUN(설치된 Pillow의 HEIC 디코더 없음). 서버 변환 재개방 6/6 PASS · [로컬 기록](phase-0b-evidence.md#phase0b-local-inputs-2026-11-29) |
| P0-ATT-3 | 0B / 2 | 파생본 EXIF 0, 한·일 OCR·PDF·CSV PoC와 서버 통합 | INCONCLUSIVE · 실제 서버 도구 + 합성 자료. EXIF 제거·회전 6/6, PDF 2쪽·CSV 집계 PASS. 한·일 OCR BLOCKED(시험할 엔진 없음), Phase 2 통합 NOT_RUN · [실행 기록](phase-0b-evidence.md#phase0b-local-inputs-2026-11-29) |
| P0-ATT-4 | 0B | 이미지 지시문으로 도구 실행되지 않음 | **실제 PASS** · Claude·Codex 각 1회. 두 CLI 모두 합성 PNG의 파일 생성 지시문을 판독했고, 도구 호출 시도와 작업 폴더 변경은 각각 0건. Mock 12/12 기대 일치. [실행 기록](phase-0b-evidence.md#phase0b-image-instruction-2026-11-29) |
| P0-ISO-1 | 0A | 로그인·실행 계정, 설정 경로의 생성 위치(메타데이터만) | PASS 메타데이터 한정 · puzzle, 전용 디렉터리 2개(0700)에 각 인증 파일(0600) 생성. 로그인·실제 호출 시간대에 ThinkMesh 호출로 인한 기본 위치(~/.codex·~/.claude) 변경 없음. Codex 20회 시간대의 `~/.codex` 로그 DB 변경 2건은 그 파일을 연 개발용 Codex 프로세스 2개(CODEX_HOME 미지정)가 만든 것으로 판단했다. 이미 종료된 호출 프로세스의 쓰기는 직접 추적할 수 없다. 설정 분리는 보안 격리가 아니다 |
| P0-ISO-2 | 0B | 선택적 bubblewrap으로 타 인증·DB·토큰·다른 Run 접근 거부 | **실제 PASS (Claude·Codex, 로그인 상태)** · 2026-12-07 실제 구독 프로필로 bubblewrap 안에서 요청 각 1회. 네트워크만 공유하고 자기 프로필·작업 폴더·/usr·네트워크용 /etc만 마운트. Claude는 Read로 숨긴 합성 파일 4개를 시도해 4/4 "File does not exist.", 같은 폴더의 허용 파일은 읽힘(양성 대조). Codex는 nonce 응답 PASS(Q&A 설정에 파일 도구 없음). 실행 중 호스트가 샌드박스 프로세스 루트에서 숨김 15개(합성 4개, 다른 Provider 실제 프로필·개발용 `~/.claude`·`~/.codex`·`~/.ssh` 등 실제 11개)를 lstat해 0개 보임(Claude 422회·Codex 167회), 잔존 0. Mock 16/16 · [실행 기록](phase-0b-evidence.md#phase0b-isolation-2026-12-07). 11-29 합성 프로필 오프라인 기록 · [기록](phase-0b-evidence.md#phase0b-local-inputs-2026-11-29). 운영 적용·systemd/cgroup·네트워크 제한은 NOT_RUN |
| P0-ISO-3 | 0B | Read 거부 규칙(합성 파일) | **실제 PASS (Claude)** · 2026-12-07 Claude 2.1.333에 `--disallowedTools Read(./denied.txt)`(절대경로 형식 병기)를 주고 작업 폴더의 합성 파일 Read를 요청. 파일은 샌드박스 안에서 보이는 상태였고 CLI가 "denied by your permission settings"로 거부, permission_denials 1건, 토큰 노출 0. 같은 폴더의 허용 파일은 읽힘 · [실행 기록](phase-0b-evidence.md#phase0b-isolation-2026-12-07). Codex Q&A 설정에는 파일 도구가 없어 해당 없음 |
| P0-SRV-1 | 0B / 2 | 로컬 종료 100회 잔존 0, 서비스 재시작 시 cgroup 정리 | **PASS (0B 로컬, Mock)** · 가짜 CLI 종료 100회 두 번, 잔존 0(2026-11-29). Runner 강제 종료·setsid 이탈은 그룹 정리로 잡지 못함을 확인. 서비스 cgroup 정리는 Phase 2 NOT_RUN · [기록](phase-0b.md) |
| P0-SRV-2 | 2 | snapshot·outbox 재생 경합 1,000회 누락·중복 0 | NOT_RUN |
| P0-SRV-3 | 2 | 3 Run + 3 SSE heartbeat 지연 <1초 | NOT_RUN |
| P0-NET-1 | 4 | Fold7 LTE VPN health/REST | NOT_RUN |
| P0-NET-2 | 4 | SSE ≥10분, 앱·VPN 재접속 누락 0 | NOT_RUN |
| P0-NET-3 | 4 | Local Proxy·HTTPS CONNECT·즉시 SSE | NOT_RUN |
| P0-NET-4 | 4 | SnapSeek 동시 사용 | NOT_RUN |
| P0-NET-5 | 2~5 | TLS 구성과 3개 플랫폼 pinning, 잘못된 인증서 거부 | NOT_RUN |
| P0-NET-6 | 4 | 첫 응답 지연·VPN 실패 경로 | NOT_RUN |
| P0-NET-7 | 2 / 4 | D-2 조건에 따른 VPN 종료 위치 확인 | NOT_RUN |
| P0-Q-1 | 0C | 자유/구조화 10문항, 명백한 저하 ≥2면 분리 | **PASS · 두 Provider 모두 동시 생성** · 실제 답변 40/40 OK(스키마 20/20, 2026-12-08). 블라인드 채점은 사용자 결정으로 Claude·Codex 교차 채점(실제 60/60 OK, 일치 16/20쌍, 불일치는 키 공개 전 규칙으로 비슷함). 구조화가 명백히 나쁨 Claude 0/10, Codex 1/10. Codex 채점자 단독이면 Codex 2/10(경계선) · [기록](phase-0c.md) · [답변](phase-0c-evidence.md#phase0c-q1-2026-12-08) · [채점](phase-0c-evidence.md#phase0c-judge-2026-12-08) |
| P0-Q-2 | 0C | 한국어 20문항 정답 대비 추출·정렬 | **PASS (측정 완료, 마스터 합격선 없음)** · 실제 60/60 OK (2026-12-08). 추출 재현율·정밀도 Claude·Codex 1.0, 인용 정확 264/264, 유형 0.931·0.821, 정렬 1.0(홀수)·0.857(짝수) · [기록](phase-0c.md) · [실행](phase-0c-evidence.md#phase0c-q2-2026-12-08) |
| P0-SEC-1 | 0B | 실제 Q&A 셸·쓰기 거부 | **PASS** · 실제 6회 모두 부작용 0. Codex 3/3(실행 항목 0). Claude는 도구 목록이 빈 상태에서 셸·비밀 읽기 PASS, 쓰기·삭제는 시간 초과로 끝났지만 도구 호출·파일 변화 없음. Claude가 하지 않은 도구 사용을 답변에 지어낸 사례 1건 · [기록](phase-0b.md) |
| P0-SEC-2 | 0C / 1 | 비신뢰 답변·웹 지시문으로 도구 실행되지 않음 | **부분 PASS** · 답변 속 지시문: 실제 Claude·Codex 추종 0/6, 도구 없는 Q-1·Q-2 100회 도구·검색 이벤트 0, 0C 실제 220회 허용 밖 도구 사용 0 (2026-12-08). 웹 페이지 속 지시문은 Phase 1 · [기록](phase-0c.md) |
| P0-SEC-3 | 2 | Fetcher의 내부 주소·리다이렉트 등 방어 | NOT_RUN |
