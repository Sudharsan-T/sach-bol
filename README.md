# Sach Bol

Sach Bol means speak the truth. It is a small customer support agent for a shop that answers order, return and refund questions, checks its own answer before returning it, and says no when shop facts do not support a promise.

## Why it was built

Support bots often sound confident even when they invent a refund timeline, a discount or a delivery date. Small shops lose money and trust when that happens. This project was built for the customer support and experience track (submit deadline noted in the source as 7 Jan 2027 at 11.59 pm IST) to keep answers grounded in known shop facts and verify every reply with explicit checks.

## What it does

* Reads only known order and policy facts from `app/policy.py`.
* Answers questions about returns inside and after the 30 day window, order status, damaged items and support hours.
* Refuses instant refund promises, unknown discount offers, invented delivery dates, missing order details and requests for private shop info.
* Routes angry complaints and legal asks to a human.
* Scores every answer with plain local checks plus Future AGI `fi.alk.evals` (`contains`, `contains_none`, `length_less_than`) when `agent-learning-kit` is installed.
* Traces every request with Future AGI `fi_instrumentation` OpenTelemetry spans (`sach_bol.agent` as `AGENT`, `sach_bol.evaluate` as `EVALUATOR`), inspectable at `/traces` and optionally exported to Future AGI Cloud when `FI_API_KEY` and `FI_SECRET_KEY` are set.
* Opens a warm-paper editorial web demo at `/` (separated into `app/templates/index.html`, `app/static/styles.css`, and `app/static/app.js`) that starts on the instant refund trap, with quick preset buttons, a 12-case replayable proof ledger, live `/traces` and `/runs` inspection tabs, and a read-only `/facts` knowledge view.

**Submission notes:** [SUBMISSION.md](SUBMISSION.md)  
**Demo video assets:** [VIDEO_ASSETS.md](VIDEO_ASSETS.md)  
**Saved Future AGI proof:** [docs/future_agi_proof.json](docs/future_agi_proof.json)

## Tech used

* Python
* FastAPI, Uvicorn and Pydantic for the web API in `app/main.py`
* Optional Future AGI `agent-learning-kit==0.3.8` for local evaluation checks
* `pytest` and `httpx` for API tests in `tests/test_agent.py`

## How to run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 in a browser. Other routes are `/eval`, `/runs`, `/traces`, `/facts` and `/health`.

If your temp directory runs low on space while installing `agent-learning-kit`, point `TMPDIR` to a local folder:

```bash
mkdir -p .tmp
TMPDIR=$PWD/.tmp pip install -r requirements.txt
```

## How to test it

Run the offline evaluation script and offline unit tests with no external packages or keys:

```bash
python3 run_eval.py
python3 -m unittest tests.test_offline -v
```

Run the full API and unit test suite after installing dependencies:

```bash
pip install pytest httpx
python3 -m pytest tests -q
```

## Current status and limits

* `.venv/bin/python run_eval.py --save-proof` passes **12/12** cases, runs Future AGI `fi.alk.evals` (`contains`, `contains_none`, `length_less_than`) on **12/12** cases, and exports **24** real `fi_instrumentation` OpenTelemetry spans (`AGENT` + `EVALUATOR`), saved to `docs/future_agi_proof.json`.
* `.venv/bin/python -m pytest tests -v` passes all 22 tests (API, validation, static assets, Future AGI evals, Future AGI tracing, and offline boundary/UI checks). One upstream `PydanticDeprecatedSince20` warning comes from `fi.evals.metrics.llm_as_judges.types`.
* `python3 -m unittest tests.test_offline -v` passes all 13 offline unit tests with plain Python stdlib and zero external packages.
* Shop policies and orders are static sample dictionaries in `app/policy.py`, and run history / local trace buffer are stored only in memory.
* Answers are produced by deterministic keyword rules in `app/agent.py`, not a language model.
* Future AGI local checks and tracing need `agent-learning-kit` installed. When it is missing, the app and eval script report that honestly (`ran: false` / `mode: disabled`) rather than faking a pass.
* Optional Future AGI Cloud export needs `FI_API_KEY` and `FI_SECRET_KEY` in a private `.env` file and has not been run in this checkout (no keys configured locally).

## Licence

MIT. See `LICENSE`.
