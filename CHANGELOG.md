# 변경 이력

## v1.1.0 — 2026-12-08 · 민감정보(PII) 가드

`kofiu-harness`의 0바이트 PII 마스킹(v7) 규칙을 문자 발송에 맞게 옮겼다.
문자는 한 번 나가면 되돌릴 수 없으므로, 개인정보는 **보내기 전에** 막는다.

### 추가
- `app/pii.py` — 주민등록번호·카드번호·계좌번호·전화번호·이메일 탐지와 마스킹.
  - 주민등록번호는 월·일과 성별 자리를 확인하고, 카드번호는 Luhn 검사를 통과해야 한다(오탐 방지).
  - **차단(hard)**: 주민등록번호·카드번호 — `/api/send`가 422로 거부(변수 치환 후 본문도 검사).
  - **경고(warn)**: 전화·계좌·이메일 — 알리기만 한다(안내 문구에 정당하게 들어갈 수 있음).
  - 응답에는 원문을 싣지 않고 가린 값만 돌려준다.
- `assets/core.js` — 같은 규칙의 화면 구현(`scanPii`·`maskPii`·`piiSummary`).
- 화면 3-1 카드 — 민감정보 목록·건수·가린 미리보기, **민감정보 가리기** 버튼(본문 원클릭 마스킹).
- `scripts/check_pii_ui.py` — 브라우저에서 차단→마스킹→발송 흐름 실동작 확인.
- 테스트 43 → **62**(pii 12 · api 7) · parity 18 → **27**표본(pii 9).

### 검증
- pytest 62 passed · parity 27/27 불일치 0 · check_pii_ui 10/10 PASS · design-17 100.0 A+

## v1.0.0 — 2026-12-08 · 프로젝트화

2026-09-11 세션의 `문자 보내기 — Vercel 공개 배포판(sms-app)`을 프로젝트로 다시 세웠다.
원본에는 서버 코드만 있고 화면(static/index.html)이 없었으며, 검사·한도·마스킹이 없었다.

### 추가
- 단일 화면 콘솔(`index.html`) — 명단 붙여넣기, 변수 칩, 수신자 미리보기, 차단 사유,
  바이트/형식/예상 요금, 결과 표, 결과 CSV 내려받기. 정적 배포에서도 같은 검사를 수행.
- `app/core.py` — 번호 정규화·형식·바이트·변수·수신자 파싱·발신번호·광고 표기 검사.
- `app/providers.py` — mock/solapi(HMAC)/twilio 어댑터, `RateLimiter`(시간당·하루).
- `app/main.py` — /api/preview·/api/send·/api/history·/api/status.json. 기본 dry_run.
- `cli.py` — preview·send(기본 모의, `--live` 필요).
- `tests/` 43건(core 31 · api/providers 12).
- `scripts/parity_check.py` — 서버 규칙 ↔ 화면 규칙 18표본 대조.
- `skill/SKILL.md`, `examples/recipients.csv`, `Makefile`.

### 수정 (원본 대비)
- API 키 평문 위험 제거: 모든 비밀은 환경변수, `.env.example` 만 커밋.
- 화면 검사와 서버 검사를 같은 규칙으로 통일(원본은 화면만 검사).
- 발신번호 사전등록 검사, 테스트 화이트리스트(SMS_ALLOWED_TO), 번호 마스킹 이력 추가.
- 광고성 문자 수신거부 표기 누락 검사 추가.

### 검증
- pytest 43 passed · parity 18/18 · design-17 100.0 A+ · 넘침 0 · 콘솔 오류 0
