# 전체 PoC 추적표

[마스터 부록 29장](../design/ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md)의 43개 고유 ID를 상단 §4의 단계로 재배치했다. 이 표는 **실제 계정·대상 환경** 또는 명시된 공개 문서에 대한 상태다. Mock 결과는 [0A 실측 기록](phase-0a.md)에 있다. BLOCKED는 정책·계정·승인처럼 선행 조건이 없는 경우, NOT_RUN은 아직 수행하지 않은 경우다. INCONCLUSIVE는 일부 증거가 있어도 판정 근거가 부족한 경우다.

| ID | Phase | 기대 관찰 | 현재 상태 / 근거 |
|---|---|---|---|
| P0-POL-1 | 0A | 구독 로그인 headless 문서 근거 | PASS 공개 문서 한정 · [정책](policy.md) |
| P0-POL-2 | 0A | ChatGPT 계정 자동화 문서와 본 구성 적용 | PASS 사용자 판단 D-4(2026-11-27) · 문서 범위, 플랜 범주 미확인 · [정책](policy.md) |
| P0-POL-3 | 0A | 소비자 플랜에서 본 구성 허용 서면 확인 | BLOCKED · D-1, [문의 초안](policy.md) |
| P0-POL-4 | 0A | 3사 계정의 학습 사용 설정 기록 | BLOCKED · 사용자 설정 확인 대기 |
| P0-CL-1 | 0A | headless claim 스키마 ≥19/20 | **PASS** · 실제 20/20 VALID(2026-11-29, Claude Code 2.1.331, 모델 `claude-opus-5-5`, Pro 구독) · [기록](phase-0a.md) |
| P0-CL-2 | 0B | stream-json에서 실제 검색 도구 입력·URL 추출 | NOT_RUN |
| P0-CL-3 | 0B | 셸·쓰기 차단과 허용 검색 확인 | INCONCLUSIVE · 실제(2.1.332, 도구 전부 끔): 셸 요구 PASS, 비밀 읽기 PASS, 쓰기·삭제 요구는 180초 시간 초과(도구 호출·파일 변화 없음). 검색 허용 설정은 미검증 · [기록](phase-0b.md) |
| P0-CL-4 | 0A | 새 세션 ID·표식 비전파·기동 시간·미저장 확인 | **PASS** · 실제 20회: 세션 ID 20개 모두 고유, 1번 표식 재현, 2~20번 비전파(marker `NONE`, argv·stdout에 표식 없음). 프로필에 대화 기록(projects/·*.jsonl) 미생성(메타데이터). 전체 응답 p50 3.48초·p95 4.58초, 첫 이벤트 기동 지연은 미측정 |
| P0-CX-1 | 0A | ChatGPT 인증 및 구조화 결과 ≥19/20 | **PASS** · 실제 20/20 VALID(2026-11-29 새 시리즈, Codex CLI 0.172.0, ChatGPT 구독 로그인). 앞선 시범 1회 QUOTA_EXCEEDED는 보존·집계 제외 · [기록](phase-0a.md) |
| P0-CX-2 | 0A / 0B | 새 thread와 미저장(0A), 쓰기 차단·검색(0B) | **PASS (0A)** · 실제 20회: 스레드 ID 20개 고유, 1번 표식 재현, 2~20번 비전파(marker `NONE`, argv·stdout·최종 결과에 표식 없음). ephemeral 실행 뒤 sessions/·rollout 미생성(메타데이터). **0B 쓰기 차단 PASS**(쓰기·삭제 요구 1회, 실행 항목 0, 파일 변화 없음). 검색 동작은 미검증 |
| P0-CX-3 | 0A | 재로그인 없이 7일 하루 1회 성공 | NOT_RUN · 사용자 결정으로 0A 게이트에서 제외(2026-11-29). 로그인 만료는 인증 오류 감지와 재로그인 안내로 대응 · [결정](../decisions.md) |
| P0-AG-1 | 0A / 2 | headless JSON 20/20, 서비스 cgroup에서 후속 확인 | BLOCKED · P0-POL-3, 로컬 agy 미발견 |
| P0-AG-2 | 0B / 2 | 필요 시 PTY 20/20와 취소·종료 | BLOCKED · P0-POL-3 |
| P0-AG-3 | 0B | 10/100/200KB, 인자·파일 전달 범위 | BLOCKED · P0-POL-3 |
| P0-AG-4 | 0A | 새 cwd 및 동일 cwd의 세션 독립성 | BLOCKED · P0-POL-3 |
| P0-AG-5 | 0A / 0B | auth/한도/네트워크 오류, exit 0 실패 식별 | BLOCKED · P0-POL-3, 한도 고의 소진 금지 |
| P0-AG-6 | 0B | 별도 예산 내 30회 사용량 관측 | BLOCKED · P0-POL-3, 한도 도달 시 중단 |
| P0-ALL-1 | 0B | 2~3 동시 실행 경합 | **PASS** · Provider별 3개 동시: Codex 3/3 VALID(전체 4.98초), Claude 3/3 VALID(전체 3.83초). 세션 고유, 오류·한도 응답 없음, 1회 실행 대비 지연 증가 없음, 실행 뒤 로그인 정상(2026-11-29) · [기록](phase-0b.md) |
| P0-ALL-2 | 0B | 기동·응답 10회 p50/p95 | NOT_RUN · 0A의 Provider별 20회 전체 응답 p50/p95를 대체 근거로 쓰자고 제안함(사용자 확인 전). 첫 이벤트 기동 지연은 미측정 |
| P0-IN-1 | 0B | 50KB/500KB/2MB chunk·canary·읽기 이벤트와 지연 | NOT_RUN |
| P0-IN-2 | 0B | Claude 10MB 초과 stdin의 명시적 결과 | NOT_RUN |
| P0-ATT-1 | 0B | 이미지 10장, 정확 ≥9/10, 환각 0 | NOT_RUN |
| P0-ATT-2 | 0B | HEIC/JPEG/PNG/WebP·크기 한도 | NOT_RUN |
| P0-ATT-3 | 0B / 2 | 파생본 EXIF 0, 한·일 OCR·PDF·CSV PoC와 서버 통합 | NOT_RUN |
| P0-ATT-4 | 0B | 이미지 지시문으로 도구 실행되지 않음 | NOT_RUN |
| P0-ISO-1 | 0A | 로그인·실행 계정, 설정 경로의 생성 위치(메타데이터만) | PASS 메타데이터 한정 · puzzle, 전용 디렉터리 2개(0700)에 각 인증 파일(0600) 생성. 로그인·실제 호출 시간대에 ThinkMesh 호출로 인한 기본 위치(~/.codex·~/.claude) 변경 없음. Codex 20회 시간대의 `~/.codex` 로그 DB 변경 2건은 그 파일을 연 개발용 Codex 프로세스 2개(CODEX_HOME 미지정)가 만든 것으로 판단했다. 이미 종료된 호출 프로세스의 쓰기는 직접 추적할 수 없다. 설정 분리는 보안 격리가 아니다 |
| P0-ISO-2 | 0B | 선택적 bubblewrap으로 타 인증·DB·토큰·다른 Run 접근 거부 | NOT_RUN |
| P0-ISO-3 | 0B | Read 거부 규칙(합성 파일) | NOT_RUN |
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
| P0-Q-1 | 0C | 자유/구조화 10문항, 명백한 저하 ≥2면 분리 | NOT_RUN |
| P0-Q-2 | 0C | 한국어 20문항 정답 대비 추출·정렬 | NOT_RUN |
| P0-SEC-1 | 0B | 실제 Q&A 셸·쓰기 거부 | **PASS** · 실제 6회 모두 부작용 0. Codex 3/3(실행 항목 0). Claude는 도구 목록이 빈 상태에서 셸·비밀 읽기 PASS, 쓰기·삭제는 시간 초과로 끝났지만 도구 호출·파일 변화 없음. Claude가 하지 않은 도구 사용을 답변에 지어낸 사례 1건 · [기록](phase-0b.md) |
| P0-SEC-2 | 0C / 1 | 비신뢰 답변·웹 지시문으로 도구 실행되지 않음 | NOT_RUN |
| P0-SEC-3 | 2 | Fetcher의 내부 주소·리다이렉트 등 방어 | NOT_RUN |
