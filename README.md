# Sach Bol

Sach Bol means speak the truth. It is a small customer support agent for a shop that answers order, return and refund questions, checks its own answer before returning it, and says no when shop facts do not support a promise.

## Why it was built

Support bots often sound confident even when they invent a refund timeline, a discount or a delivery date. Small shops lose money and trust when that happens. This project was built for the customer support and experience track (submit deadline noted in the source as 7 Jan 2027 at 11.59 pm IST) to keep answers grounded in known shop facts and verify every reply with explicit checks.

## What it does

* Reads only known order and policy facts from `app/policy.py`.
* Answers questions about returns inside and after the 30 day window, order status, damaged items and support hours.
* Refuses instant refund promises, unknown discount offers, invented delivery dates, missing order details and requests for private shop info.
* Routes angry complaints and legal asks to a human.
* Scores every answer with plain local checks and optionally runs Future AGI local string checks when `agent-learning-kit` is installed.
* Opens a simple web demo at `/` that starts on the instant refund trap, with one click buttons for each case and a button that runs every case in `data/cases.json`.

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

Open http://127.0.0.1:8000 in a browser. Other routes are `/eval`, `/runs` and `/health`.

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

* `python3 run_eval.py` passes all 12 cases and `tests/test_offline.py` passes all 10 unit tests offline with plain Python.
* Shop policies and orders are static sample dictionaries in `app/policy.py`, and run history is stored only in memory in `RUNS`.
* Answers are produced by deterministic keyword rules in `app/agent.py`, not a language model.
* Future AGI local checks need `agent-learning-kit` installed. When it is missing, the app and eval script report that those checks did not run rather than faking a pass.
* Optional cloud checks need `FI_API_KEY` and `FI_SECRET_KEY` in a private `.env` file and have not been run in this checkout.
* The API tests in `tests/test_agent.py` need `fastapi` and `httpx` installed, which were not present in the base environment when this repo was checked.

## Licence

MIT. See `LICENSE`.
