# Phase 0A 정책 검토

2026-11-27 KST, 공개 공식 문서 본문을 웹으로 조회했다. 대상은 한 사람이 비공개 Ubuntu 서버에서 수정하지 않은 공식 CLI에 직접 로그인하고 본인의 합성 질문만 보내는 구성이다. Claude CLI 인증 상태에서 플랜 범주 Pro를 확인했다. 2026-11-29에는 Codex 전용 프로필도 ChatGPT 방식으로 로그인돼 있음을 확인했다. Codex 한도 오류 메시지가 Pro 업그레이드를 안내했으므로 Pro가 아닌 플랜으로 보인다. 정확한 플랜 범주는 미확인이다. 사용자는 2026-11-27에 유료 추가 사용·크레딧·API 키를 허용하지 않기로 결정했다([결정 로그](../decisions.md)). 학습 데이터 설정은 본인 확인 대기 중이다.

| PoC | 공개 문서 근거와 적용 범위 | 이번 판정 |
|---|---|---|
| P0-POL-1 Claude | 소비자 약관은 명시적으로 허용된 자동화에 예외를 둔다. 2026-10-07 고객센터 공지는 플랜으로 로그인한 `claude -p`가 구독 한도를 쓴다고 명시한다. Claude Code 인증 정책은 본인이 수정 없는 바이너리에 직접 로그인하는 경로를 인정하며 타인 대리 호출·로그인 중개를 제한한다. [소비자 약관 §3](https://www.anthropic.com/legal/consumer-terms) · [플랜과 CLI 사용](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) · [인증 범위](https://code.claude.com/docs/en/legal-and-compliance) · [headless 출력 계약](https://code.claude.com/docs/en/headless) | **PASS (문서 범위)**. 개인 구독자의 본인용 공식 CLI 경로. puzzle 전용 프로필의 Claude Pro 구독 로그인을 공식 CLI로 확인했다. |
| P0-POL-2 Codex | 공식 문서는 신뢰된 비공개 자동화에서 ChatGPT 관리 계정 인증을 쓰는 고급 경로와 `exec`·구조화 출력을 설명한다. 공개 저장소 CI에는 그 인증 절차를 사용하지 말라고 명시한다. 일반 약관에는 출력의 자동·프로그램 추출 제한이 있다. [관리 계정과 CI/CD](https://developers.openai.com/codex/auth/ci-cd-auth) · [비대화형 실행](https://developers.openai.com/codex/noninteractive) · [이용약관](https://openai.com/policies/terms-of-use/) | **PASS (D-4 사용자 판단 · 문서 범위)**. 공식 경로가 있음을 확인했다. 2026-11-27 사용자는 이 구성(공개 CI가 아닌 비공개 단일 사용자 서버, 본인 직접 로그인, 본인 질문)이 문서 범위 안이라고 판단했다. 11-27 검토는 약관의 출력 자동 추출 제한을 이 구성에 대한 명시적 금지로 판정하지 않았고, 이번에 정책 원문을 다시 조회하지는 않았다. 약관 해석의 잔여 위험은 [위험 목록](../risks.md)의 R-01에 남긴다. 대상 계정의 플랜 범주는 미확인이다. 문서·약관 변경이나 공식 회신이 이 판단과 충돌하면 실제 호출을 중지한다. 이전 판정: INCONCLUSIVE. |
| P0-POL-3 Google | FAQ는 직접 스크립트/CI와 소비자 플랜에서 제3자 앱이 agy를 감싸는 구성을 구분한다. 추가 약관 §6은 제3자 도구를 통한 접근을 계약 위반으로 규정한다. headless 문서의 JSON 및 기본 무상태 동작은 기술 설명이다. [FAQ](https://antigravity.google/docs/faq) · [추가 약관 §6](https://antigravity.google/terms) · [headless](https://antigravity.google/docs/cli/headless) | **BLOCKED**. 이 구성에 대한 서면 허용 근거 없음. 소비자 계정으로 기술 호출·설치·로그인을 진행하지 않는다. D-1 독립 판단. |
| P0-POL-4 데이터 사용 | 개인 ChatGPT의 모델 개선 및 Codex 환경 포함 설정, Claude 소비자 계정의 모델 개선 선택, Google 약관 §5의 상호작용 사용 설정을 본인이 확인한다. Google telemetry 해제 후에도 서비스 제공·안전 처리 등은 남는다. [OpenAI 데이터 제어](https://help.openai.com/en/articles/7730893-data-controls-faq) · [Anthropic 개인정보](https://privacy.claude.com/en/articles/10301952-updates-to-our-privacy-policy) · [Google 약관 §5](https://antigravity.google/terms) | **BLOCKED**. 세 계정 모두 실제 설정값 미확인. 당사자 확인 후 플랜 범주·on/off/해당 없음·확인일만 기록. |

Claude의 API 키 사용, 추가 사용 크레딧, Codex의 API 키·유료 크레딧 등은 이 테스트의 승인 범위 밖이다. 구독 한도 도달 후 추가 청구가 가능한 계정 설정도 로그인 담당자가 확인한다. [Claude 사용 크레딧](https://support.claude.com/en/articles/12429409-extra-usage-for-paid-claude-plans) 사용자의 유료 경로 불허 결정(2026-11-27)으로 이 확인 대기 조건은 해소했다. 2026-11-29 Codex 한도 오류 메시지가 크레딧 구매를 안내했지만 따르지 않았다.

## 공식 지원 문의 초안

사용자가 선택한 공식 지원 채널에 제출할 문안이다. 이번 검토에서 문의를 발송한 건수는 0이다.

**Google Antigravity Support**

> I am building ThinkMesh for my own use on a private Ubuntu host. I am the sole user. The app would invoke the unmodified official agy CLI headlessly alongside two other official CLIs and compare their answers to my questions. I would sign in directly to the CLI using my own consumer plan. The app would neither collect credentials nor serve other users. I have kept this provider disabled. Under the FAQ and section 6 of the Additional Terms, is this particular integration permitted on a consumer plan? If so, please identify the supported plan, conditions and documentation. If not, please confirm the supported alternatives.

**OpenAI Support (D-4 적용 범위 확인용)** — D-4를 사용자 판단으로 확정했으므로 제출 여부는 사용자의 선택이다.

> I am considering using the official Codex CLI with my own ChatGPT subscription on a private Ubuntu machine. I would sign in directly and issue a small number of user-initiated, non-interactive requests from a single-user application. The application would retain structured answers locally and compare them with another provider's answer for personal Q&A. Does the documented trusted-private automation workflow cover this use under my plan and the Terms of Use? Please identify any restrictions on storing or processing those outputs.
