# ThinkMesh

Independent minds. Connected reasoning.

ThinkMesh는 한 사람이 여러 기기에서 쓰는 AI 답변 검증 플랫폼이다. Codex와 Claude가 같은 질문에 독립적으로 답하고, 서버가 불일치와 중요한 공통 주장을 근거와 대조한다. 최종 답변에는 사용한 근거, 소수 의견, 미해결 쟁점과 검증 범위가 함께 남는다.

Phase 0A는 Go로 끝났다(Claude·Codex 실제 구조화 출력 각 20/20). **Phase 0B**도 2026-12-08에 Go로 끝났다(최소 ProcessRunner, 실제 CLI 입력·첨부·권한·격리 검증). **Phase 0C**도 2026-12-08에 Go로 끝났다(실제 220회 모두 OK: 자유/구조화 비교, 한국어 claim 추출·정렬과 답변 속 지시문, 최소 Dual 파이프라인 10문항, Claude·Codex 교차 블라인드 채점). 두 Provider 모두 답변과 claim을 한 번에 생성해도 되고, 단일 답변 대비 파이프라인의 우위는 이번 10문항에서 확인되지 않았다. **Phase 1**은 2026-12-12에 착수해 1~3단계를 모델 호출 없이 마쳤다. 기획 초안 교차검토부터 개발 인계본까지의 엔진, 실제 실행 도구, 평가 자료 초안을 만들었다. 사용자 검토 의견 5개, 재검토 의견 4개, 이후 확인 의견 3개를 반영했다. 확정된 사례 9개와 평가 계획을 등록했고 Ubuntu에서 등록 후 회귀 115/115개가 통과했다. 실제 Codex 분할 전달에서 양쪽 끝 표식이 모두 일치했다(2/2 PASS). 실제 Claude 쓰기·삭제 제한 확인도 통과했다(도구 사용·파일 변경 0건). `load-100` 시범은 실제 9회가 정상 종료됐고, 기록 대조에서 6항목 중 5개를 통과했다. 채점과 인계 검증을 보강한 뒤 Ubuntu 회귀 121/121개가 통과했다. 재시범은 기록 대조에서 6/6을 통과했다. [재시범 후 보강](docs/poc/phase-1.md#pilot-v2-fix)에서 기존 기록의 미결 선택 충돌 2건을 탐지했고 Ubuntu 126/126, Windows 56/56개가 통과했다. 기존 인계본의 검증 지적은 남아 있다. [재시범 기록](docs/poc/phase-1.md#pilot-v2) [실행 순서](docs/design/phase-1-resume-prompt.md) 이 저장소에서 실행할 수 있는 것은 0A의 Provider 출력 검증 도구, 0B의 최소 ProcessRunner와 실제 CLI 탐침, 0C와 Phase 1의 실행·채점 도구와 Phase 1 엔진, 그리고 각각의 로컬 fake CLI 테스트다. 실행 계정은 `puzzle`이며 ThinkMesh 전용 Claude·Codex 프로필에서 구독 로그인을 확인했다. 최신 판정과 재개 지점은 [단계 진행표](docs/phase-status.md)에 있다.

## 로컬 재현

저장소 루트에서 Python 3.10과 `jsonschema`가 있는 환경으로 실행한다. 네트워크나 구독 로그인이 필요하지 않다.

```sh
python3 -m unittest discover -s tests/phase0a -v
python3 tools/phase0a/anonymous-status.py
bash -n tools/phase0a/capture-one.sh
python3 -m unittest discover -s server/tests -t server -v
python3 tools/phase0b/stress_runner.py --iterations 100
```

0B 테스트는 표준 라이브러리만 쓰지만 Linux의 프로세스 그룹과 `/proc`이 필요하다.

이 개발 환경에서는 Ubuntu 기본 Python 3.10.12, 배포판의 jsonschema 3.2.0, 표준 unittest를 사용했다. 별도 개발 환경이 필요하면 같은 Python의 프로젝트 전용 venv와 [PoC 의존성 목록](tools/phase0a/requirements.txt)이 후보이다. 의존성 설치는 필요할 때 승인받는다. FastAPI·Pydantic 계약과 Flutter 프로젝트는 각 구현 단계에서 도입한다.

## 새 세션에서 읽을 문서

| 문서 | 용도 |
|---|---|
| [AGENTS.md](AGENTS.md) · [CLAUDE.md](CLAUDE.md) | 공통 작업 규칙과 재개 순서 |
| [마스터 개발 지시서](ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md) · [원본 보존 사본](docs/design/ThinkMesh_MASTER_DEVELOPMENT_PROMPT.md) | 상단 지시와 상세 설계·검토 기록 |
| [아키텍처](docs/architecture.md) · [결정 로그](docs/decisions.md) · [위험 목록](docs/risks.md) | 확정사항, 권고, 충돌 해소 및 잔여 위험 |
| [아키텍처·워크플로 그림(HTML)](docs/architecture.html) | 질문 한 건의 검증 흐름, 층과 경계, 구현된 부분과 목표의 구분, 폴더별 역할 |
| [단계 진행표](docs/phase-status.md) · [전체 PoC 추적표](docs/poc/matrix.md) | 현재 상태와 단계별 통과 조건 |
| [0C 검증 기록](docs/poc/phase-0c.md) · [평가 데이터 검토본](evaluation/phase0c/REVIEW.md) | 품질 비교 사전 등록·최소 파이프라인·실측·AI 교차 채점·종료 판정 |
| [Phase 1 기록](docs/poc/phase-1.md) · [평가 자료 검토본](evaluation/phase1/REVIEW.md) | 기획 초안 검토·인계 엔진, 실제 실행 도구, 평가 자료 초안과 호출 묶음 |
| [0B 검증 기록](docs/poc/phase-0b.md) | ProcessRunner 구현, 종료 검증, 실제 CLI 탐침, 0B 종료 판정 |
| [0A 검증 기록](docs/poc/phase-0a.md) · [공식 정책 검토](docs/poc/policy.md) · [대상 서버 절차](docs/poc/phase-0a.md#phase-0a-target) | 실제로 확인한 항목, 차단 사유, 승인 후 사용할 명령 |
