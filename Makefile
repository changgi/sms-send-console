PY ?= python3

.PHONY: install test parity check serve preview send clean

install:
	$(PY) -m pip install -r requirements.txt

test:
	$(PY) -m pytest -q

parity:
	$(PY) scripts/parity_check.py

check: test parity
	@echo "테스트·대조 통과. 화면 감사는 design-17-harness 로 실행하세요."

serve:
	SMS_PROVIDER=mock uvicorn app.main:app --reload --port 8000

preview:
	$(PY) cli.py preview --text "{이름}님 안내" --csv examples/recipients.csv --sender 01011112222 --allowed-senders 01011112222

send:
	$(PY) cli.py send --text "{이름}님 안내" --csv examples/recipients.csv --sender 01011112222 --allowed-senders 01011112222

clean:
	rm -rf __pycache__ .pytest_cache app/__pycache__ tests/__pycache__ reports
