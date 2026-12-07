# 변경 이력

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
