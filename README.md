# 문자 발신 콘솔 · sms-send-console

**보내기 전에 확인한다.** 명단·본문·변수·발신번호를 발송 전에 검사하고,
기본값을 **모의 발송(mock)** 으로 두는 문자 발신 도구입니다.

- 라이브(정적 데모): <https://changgi.github.io/sms-send-console/>
- 미러: <https://sms-send-console-alpha.vercel.app/>
- 서버: FastAPI 1개 앱 · 화면: 단일 HTML · 테스트 62건 · 서버↔화면 규칙 대조 27건
- **민감정보 사전 검사** — 본문·명단의 주민등록번호·카드번호는 발송 차단, 전화·계좌·이메일은 경고 (브라우저 안에서 0바이트)
- design-17 **100.0 A+** · 가로 넘침 0px · 콘솔 오류 0

> 문자의 사고는 되돌릴 수 없습니다. 잘못된 번호로 한 통, 빈 이름으로 한 통은
> 이미 상대방 휴대폰에 있습니다. 이 도구는 그 한 통을 보내기 전에 막는 데 씁니다.

## 1. 무엇을 검사하는가

| 검사 | 내용 | 막는 사고 |
| --- | --- | --- |
| 번호 정규화 | `010-1234-5678`·`+82 10 …` → `01012345678` | 형식 불일치로 발송 실패 |
| 중복 제거 | 같은 번호는 한 번만 | 한 사람에게 두 통 |
| 형식 검증 | 휴대(010·011…019)·유선만 통과, 오류는 이유와 함께 보고 | 엑셀 오타·빈 칸 |
| 바이트 계산 | 한글 2바이트 기준 90(SMS)·2,000(LMS) | LMS로 나가 요금이 오르는 일 |
| 변수 치환 | `{이름}` 값이 없으면 **보내지 않고 중단** | "안녕하세요 님" |
| 발신번호 | 등록 목록에 없으면 차단 | 사전등록제 위반으로 전량 실패 |
| 광고 표기 | 광고·홍보 문구에 수신거부 안내가 없으면 경고 | 정보통신망법 제50조 위반 |
| 한도 | IP당 시간당·하루 총량·1회 인원 | 실수로 수천 건 발송 |
| **민감정보** | 본문·명단의 주민등록번호·카드번호(차단) · 전화·계좌·이메일(경고), 원클릭 마스킹 | 개인정보가 문자로 나가 **되돌릴 수 없게** 되는 일 |

## 2. 안전장치 (기본값이 안전한 쪽)

1. **`SMS_PROVIDER` 를 지정하지 않으면 mock** — 실제로 나가지 않습니다.
2. **`--live` 와 발송사 키가 모두 있어야** CLI 실발송이 일어납니다.
3. `SMS_ALLOWED_TO` 를 채우면 그 번호로만 보낼 수 있습니다(테스트용).
4. 이력에는 가린 번호(`010****5678`)만 남습니다.
5. 서버는 화면의 검사를 신뢰하지 않고 **같은 규칙을 다시 적용**합니다(422 거부).
6. **민감정보는 마스킹 전에는 나가지 않습니다.** 주민등록번호·카드번호가 본문(변수 치환 후)이나 명단에 있으면 422로 막고, 응답에는 원문 대신 가린 값(`900101-1******`)만 싣습니다.

## 3. 구조

```
sms-send-console/
├── index.html              # 콘솔 화면(정적 데모 + API 연결 시 서버 사용)
├── api/status.json         # 정적 배포판의 모드 표시(404 없이 판별)
├── app/
│   ├── core.py             # 검사 규칙 — 서버·CLI 의 단일 구현
│   ├── pii.py              # 민감정보 탐지·마스킹 (kofiu-harness v7 이식)
│   ├── providers.py        # mock · solapi(HMAC) · twilio 어댑터, 한도기
│   └── main.py             # FastAPI: /api/preview /api/send /api/history
├── assets/core.js          # 화면용 거울 구현(같은 규칙, 미리보기용)
├── assets/console.css      # 디자인 시스템
├── cli.py                  # preview · send (기본 모의)
├── scripts/parity_check.py # 서버 규칙 ↔ 화면 규칙 대조 하네스(27표본)
├── scripts/check_pii_ui.py # 민감정보 가드 실동작 확인(Playwright)
├── tests/                  # pytest 62건(core 31 · api/providers 19 · pii 12)
├── skill/SKILL.md          # 도구를 확장·운영하는 절차
└── examples/recipients.csv
```

## 4. 실행

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1) 화면만 (서버 없이, 모의)
python -m http.server 8080          # http://localhost:8080

# 2) 서버와 함께 (같은 화면이 /api 로 연결됨)
SMS_PROVIDER=mock uvicorn app.main:app --reload --port 8000

# 3) CLI
python cli.py preview --text "{이름}님 안내" --csv examples/recipients.csv \
  --sender 01011112222 --allowed-senders 01011112222
python cli.py send --text "{이름}님 안내" --csv examples/recipients.csv \
  --sender 01011112222 --allowed-senders 01011112222          # 모의 발송
```

실발송으로 바꾸려면 `.env.example` 을 `.env` 로 복사해 키를 채우고
`SMS_PROVIDER=solapi`(또는 `twilio`)를 지정한 뒤 `--live` 를 줍니다.

## 5. 검증

```bash
python -m pytest -q                 # 62 passed
python scripts/parity_check.py      # 서버 ↔ 화면 규칙 27건 불일치 0
python scripts/check_pii_ui.py      # 민감정보 가드 UI 실동작(브라우저)
make check                          # 위 둘
```

`parity_check.py` 가 중요한 이유: 화면은 API 없이도 미리보기를 보여 주려고
규칙을 한 번 더 구현합니다. 두 구현이 어긋나면 "화면은 통과, 서버는 거부"가
생기므로, 같은 입력 18종을 양쪽에 넣어 결과를 비교합니다.

## 6. API

| 메서드 | 경로 | 설명 |
| --- | --- | --- |
| GET | `/api/health` | 상태·공급자 |
| GET | `/api/status.json` | 모드 판별(정적 배포판과 같은 주소) |
| POST | `/api/preview` | 검사 결과(차단 사유·바이트·예상 요금) |
| POST | `/api/send` | 발송(기본 `dry_run: true`) · 422=차단, 429=한도, 403=화이트리스트 |
| GET | `/api/history` | 최근 이력(번호 가림) |

## 7. 운영에서 남는 것

- 이력은 인메모리입니다(재시작 시 사라짐). 영구 보관은 별도 저장소가 필요합니다.
- 한도는 서버 1대 기준 근사치입니다. 인스턴스를 늘리면 Redis 같은 공용 저장소로 옮겨야 합니다.
- 발송사 요금·발신번호 등록·야간 광고 제한은 발송사 콘솔과 규정을 따릅니다.

## 8. 배포 메모

Vercel 의 `sms-send-console` 이라는 이름은 다른(무관한) 프로젝트가 이미 쓰고 있어,
이 저장소의 배포에는 `-alpha` 접미사가 붙은 주소를 씁니다. Pages 와 Vercel 두 곳 모두
같은 정적 파일을 올리며, 서버 기능(FastAPI)은 로컬/별도 호스팅에서만 동작합니다.

## 9. 출처

2026-09-11 세션의 `문자 발송 웹앱(sms-app)` 을 프로젝트로 다시 세운 것입니다.
화면(정적)·서버(FastAPI)·CLI·검사 규칙·테스트·대조 하네스를 갖췄고,
원본에 없던 UI 와 발신번호 검사·화이트리스트·한도·마스킹을 추가했습니다.
라이선스 MIT.
