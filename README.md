# Sach Bol

**Demo link:** No public URL is live yet. Deploy your own free copy on Render using [render.yaml](render.yaml):

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Sudharsan-T/sach-bol)

Leave `FI_API_KEY` and `FI_SECRET_KEY` blank during deploy for zero secret mode. Render free tier sleeps when idle and keeps runs and traces in memory.

Future AGI cloud access is currently on a waitlist, so cloud export is not active here (`cloud_ready: false`). No fake cloud traces are emitted. Every reply runs local OpenTelemetry tracing in memory through `fi_instrumentation` and switches to cloud export automatically once both keys are added.

## What it does

Sach Bol answers customer support questions using only known shop facts stored in `app/policy.py`. It uses plain rules with no language model and no paid phone service.

It handles order status, returns inside 30 days, closed 45 day return windows, damaged item photo requests, refund timelines, and support hours. It clearly refuses instant refunds, made up discounts, guessed delivery dates, missing orders, and requests for private details. Angry complaints and manager requests go to a human. Voice controls use browser speech when available and a clearly labeled sample caller fallback otherwise.

## What we use

* Python, FastAPI, Uvicorn, and Pydantic for the web API, security headers, strict CSP, and rate limits
* `agent-learning-kit` for 4 local Future AGI checks (`contains`, `contains_none`, `length_less_than`, `regex`) and `fi_instrumentation` OpenTelemetry spans (`AGENT` and `EVALUATOR`)
* Plain HTML, CSS, and JavaScript in separate files with full HTML escaping, no inline scripts, and no frameworks
* `pytest` and `unittest` for automated checks

## How to run

### Deploy on Render

1. Click **Deploy to Render** above or choose **New, Blueprint** in Render for this repo.
2. Leave `FI_API_KEY` and `FI_SECRET_KEY` blank for zero secret `local_otel` mode.
3. Wait for `/health` to return `200`, then open your new service URL and click **Play sample call**.

### Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app
```

Open `http://127.0.0.1:8000` and click **Play sample call** to test the instant refund refusal and inspect the 4 Future AGI checks and live trace ID.

### Verify

```bash
.venv/bin/python run_eval.py
.venv/bin/python -m pytest tests -v
python3 -m unittest tests.test_offline -v
```

Latest saved proof in [docs/future_agi_proof.json](docs/future_agi_proof.json): 16 of 16 cases passed, 64 of 64 Future AGI checks passed, 32 OpenTelemetry spans recorded locally, and 0.409 ms warm median turn time. Automated suite: 27 pytest tests passed and 13 offline tests passed.

## Docs

[SUBMISSION.md](SUBMISSION.md), [VIDEO_ASSETS.md](VIDEO_ASSETS.md), [CAPTAIN.md](CAPTAIN.md), and [LICENSE](LICENSE) (MIT).
