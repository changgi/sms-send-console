---
name: sms-send-console
description: 문자 발신 콘솔(sms-send-console)을 고치거나 확장하거나 운영할 때 쓴다 — 검사 규칙·발송사 어댑터·화면 미리보기·한도·화이트리스트·이력, 그리고 서버 규칙과 화면 규칙의 대조(parity)와 테스트. 문자 발송 기능을 만들거나 안전장치를 점검할 때 이 절차를 따른다.
---

# sms-send-console 스킬

이 저장소의 계약: **발송 전 검사는 `app/core.py` 하나에만 있다.**
화면(`assets/core.js`)은 같은 규칙의 거울이고, `scripts/parity_check.py` 가 둘을 매일 대조한다.

## 0. 절대 규칙

1. 검사 규칙을 바꾸면 `app/core.py` → `tests/test_core.py` → `assets/core.js` → `parity_check.py` 순서로 고친다.
   화면만 고치면 서버가 거부하고, 서버만 고치면 화면이 거짓말을 한다.
2. 기본값은 언제나 **mock(모의 발송)** 이다. 실발송은 `SMS_PROVIDER` + 키 + `--live` 세 조건이 모두 있어야 한다.
3. 비밀은 환경변수로만. `.env` 는 커밋하지 않는다(`.env.example` 만).
4. 이력·로그·화면 어디에도 전체 번호를 남기지 않는다(`mask_number`).
5. 변수 값이 비면 빈칸으로 보내지 않고 **차단**한다.
6. **민감정보 가드(`app/pii.py`)는 화면과 서버가 같은 규칙을 쓴다.** 규칙을 바꾸면 `assets/core.js`의 `scanPii`/`maskPii`도 같이 고치고 `parity_check.py`에 표본을 더한다.
   - 차단(hard)=주민등록번호·카드번호, 경고(warn)=전화·계좌·이메일. 새 유형을 차단으로 올리면 기존 사용자 흐름이 막히므로 CHANGELOG에 근거를 남긴다.
   - API 응답에 원문을 싣지 않는다(가린 값만). 로그·이력도 같다.
   - 변수로 본문에 들어가는 값도 검사한다 — `/api/send`는 치환 후 본문을 한 번 더 본다.

## 1. 검사 규칙 바꾸기 (예: 유선 번호 차단)

1. `app/core.py` 의 해당 함수(`is_valid_number` 등)를 고친다.
2. `tests/test_core.py` 에 성질 테스트를 추가한다(정상·경계·실패 3종).
3. `assets/core.js` 의 같은 함수를 고친다.
4. `python scripts/parity_check.py` → 불일치 0 확인(표본을 하나 더 넣는다).
5. `python -m pytest -q` → 전부 통과.
6. CHANGELOG 에 "왜"를 적는다(규정 근거 포함).

## 2. 발송사 추가

1. `app/providers.py` 에 `class XProvider` 를 만들고 `send_many(messages) -> [{ok,message_id,error}]` 를 구현한다.
2. `get_provider()` 에 분기를 추가한다(키가 없으면 mock 으로 떨어지게).
3. 서명·인증은 `auth_header()` 처럼 **시각·salt 를 주입받는 형태**로 만들어 테스트가 값을 고정할 수 있게 한다.
4. `tests/test_api.py` 에 서명 형식 테스트를 추가한다(실제 호출 없이).
5. `.env.example` 에 키 이름을 추가하고 README 표를 갱신한다.

## 3. 한도·화이트리스트

- `PER_IP_PER_HOUR`, `MAX_RECIPIENTS`, `DAILY_CAP` 은 `app/providers.RateLimiter` 와 `app/main._build` 에서 함께 본다.
- `SMS_ALLOWED_TO` 는 **발송 직전**에 검사한다(미리보기는 막지 않는다 — 테스트 편의).
- 여러 인스턴스로 늘릴 때는 `RateLimiter` 를 Redis 구현으로 바꾼다(현재는 프로세스 메모리).

## 4. 화면

- `index.html` 한 파일. 검사는 `SmsCore`(assets/core.js) 로 미리 계산하고,
  서버가 있으면(`api/status.json` 의 `mode === "server"`) `/api/send` 응답을 우선한다.
- 없던 주소를 fetch 하지 않는다 — 404 가 콘솔 오류로 남아 감사에서 감점된다.
- 44px 터치, 16px 이상 본문, `prefers-reduced-motion`, 단일 h1, 3열 푸터를 유지한다.

## 5. 배포·점검

```bash
python -m pytest -q                    # 62
python scripts/parity_check.py         # 27 표본
python scripts/check_pii_ui.py         # 민감정보 가드 UI(브라우저)
# 화면 감사(design-17-harness) 100.0 A+ 유지
```

배포 전 체크:
- [ ] `.env` 가 커밋되지 않았는가
- [ ] `SMS_PROVIDER` 기본값이 mock 인가
- [ ] 발신번호 미등록 시 422 로 막히는가(`tests/test_api.py`)
- [ ] 이력에 마스킹이 적용되는가

## 6. 하지 말 것

- `APP_TOKEN` 없이 공개 서버에 올리기(누구나 발송).
- `SMS_ALLOWED_TO` 를 비운 채 실발송 모드로 테스트하기.
- 변수 누락을 빈 문자열로 대체해 발송하기.
- 실패한 발송을 재시도 루프로 반복하기(발송사가 중복 발송으로 처리할 수 있다).
