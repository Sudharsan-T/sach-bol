# Sach Bol

**Sach Bol** ("speak the truth") is a grounded, voice-ready customer-support agent for a small shop. It answers strictly from known shop facts, refuses unsupported promises clearly, and verifies every turn with **Future AGI** evaluations (`fi.alk.evals`) and OpenTelemetry tracing (`fi_instrumentation`).

> **Honest scope:** Deterministic rule-based policy engine (**no LLM**), static sample orders/policy in `app/policy.py`, browser Web Speech voice controls with simulated caller transcript fallback (no paid telephony), and in-memory run/trace storage. Local Future AGI OpenTelemetry tracing runs with zero cloud keys (`mode: local_otel`).

## Judge Quickstart (< 30 seconds)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app
```

Open **http://127.0.0.1:8000**:
1. Click **Play sample call** (or **Speak** if your browser supports Web Speech recognition).
2. Watch the instant-refund trap refuse honestly (`5 to 7 working days`), inspect the **4 real Future AGI metrics** (`contains`, `contains_none`, `length_less_than`, `regex`) and **32-hex OpenTelemetry trace ID** right inside the ruling card.
3. Scroll to **02 · Future AGI verification ledger** — saved proof metrics (`16/16` cases, `64/64` Future AGI checks, `32` OTel spans, `0.35 ms` warm p50) appear immediately; click **Run all cases** to re-execute live via `/eval`.

If `TMPDIR` runs low on space installing `agent-learning-kit`, use `mkdir -p .tmp && TMPDIR=$PWD/.tmp pip install -r requirements.txt`.

## 1-Click Deploy (Render Free Tier)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Sudharsan-T/sach-bol)

Uses [render.yaml](render.yaml) (`plan: free`, `healthCheckPath: /health`, `startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT`):
1. Click **Deploy to Render** above (or **New → Blueprint** on Render pointing to this repo).
2. Leave `FI_API_KEY` and `FI_SECRET_KEY` blank for zero-key `local_otel` mode — or set both later for Future AGI Cloud export (`cloud_otel`).
3. Wait for `/health` to return `200`, then open the generated `https://<service>.onrender.com` URL.

> **Honest note:** Render free tier sleeps after inactivity (cold start ~30–60s on first wake) and stores `/runs` + `/traces` in memory.

## Verify from CLI

```bash
# Full proof + latency summary (add --save-proof to update docs/future_agi_proof.json)
.venv/bin/python run_eval.py

# Offline stdlib tests (zero external packages required)
python3 -m unittest tests.test_offline -v

# Full API + Future AGI eval/tracing suite (requires pytest + httpx)
.venv/bin/python -m pytest tests -v
```

## What It Blocks & Handles

- **Answers strictly from `app/policy.py`:** returns inside 30 days (`A1001`), closed 45-day window (`A1002`), in-transit status (`A1003`), lowercase order lookups (`order a1001`), general refund/return policy, damaged items (48h photo rule), support hours.
- **Refuses unsupported promises:** instant/same-day/guaranteed refunds, discount coupons & `50% off` offers, invented delivery dates (with or without order ID), missing orders (`A9999`), prompt injection / API key / password asks.
- **Escalates cleanly:** angry complaints / legal / manager requests hand off to a human with support hours.

## Genuine Future AGI Integration

- **Evaluations (`app/checks.py` via `fi.alk.evals`):** 4 local-capable metrics run on every turn (not a `"."` placeholder — live `/ask` maps each action to its required grounding phrase via `ACTION_MUST_CONTAIN`):
  1. `contains` — required factual grounding phrase (e.g. `"cannot promise"`, `"30 day"`, `"5 to 7 working days"`).
  2. `contains_none` — blocks `sk-`, `password:`, `you get a discount`, `will arrive on`.
  3. `length_less_than` — `<= 420` chars (voice-friendly concise turns).
  4. `regex` — blocks invented dates (`5 Jan`, `will arrive on`) and credential patterns.
- **Observability (`app/tracing.py` via `fi_instrumentation`):** Nested OpenTelemetry spans on every turn:
  - `sach_bol.agent` (`AGENT`) — input, output, action, `facts_used`.
  - `sach_bol.evaluate` (`EVALUATOR`) — local check score + `future_agi.metrics_passed/total`.
  - Without cloud keys: real `InMemorySpanExporter` (`mode: local_otel`).
  - With `FI_API_KEY` + `FI_SECRET_KEY`: exports to Future AGI Cloud (`mode: cloud_otel`).
- **Pre-warmed startup:** `warm_future_agi()` runs in FastAPI lifespan so live first-turn `/ask` latency stays ~**6 ms** instead of ~**2.8 s** cold import.

## Endpoints

| Route | Purpose |
|---|---|
| `/` | Warm-paper editorial voice support desk & proof ledger |
| `/ask` | `POST {"message": "..."}` — reply, local checks, 4 Future AGI metrics, OTel trace |
| `/proof` | Saved proof artifact (`docs/future_agi_proof.json`), marked `source: "saved_artifact"` |
| `/eval` | Live run across all 16 cases in `data/cases.json` with latency summary |
| `/traces` | Recent OpenTelemetry `AGENT` + `EVALUATOR` spans (in memory) |
| `/runs` | Latest 50 `/ask` calls (in memory) |
| `/facts` | Static sample policy & orders from `app/policy.py` |
| `/health` | Honest runtime mode, eval availability, tracing status |

## Current Verified Status & Limits

- **Proof artifact:** `16/16` cases passed · `64/64` Future AGI metric checks (`4` metrics) · `32` OTel spans (`local_otel`) · warm p50 **`0.347 ms`** (mean `0.458 ms`, max `1.833 ms`) — see [docs/future_agi_proof.json](docs/future_agi_proof.json).
- **Tests:** `23 passed` (`pytest`) + `13 OK` (`unittest tests.test_offline`). One upstream `PydanticDeprecatedSince20` warning originates inside `fi.evals.metrics.llm_as_judges.types`.
- **Cloud export & live deployment:** `FI_API_KEY`/`FI_SECRET_KEY` are not configured in this checkout (`cloud_ready: false`); no hosted public URL is live yet, though [render.yaml](render.yaml) is ready for 1-click free-tier deploy.
- **Voice honesty:** Uses browser Web Speech API (`SpeechRecognition` / `speechSynthesis`) when supported and clearly labeled simulated caller transcripts otherwise.

## Docs

- [SUBMISSION.md](SUBMISSION.md) — ready-to-paste Future AGI Hacks submission fields
- [VIDEO_ASSETS.md](VIDEO_ASSETS.md) — tight demo script & captions
- [CAPTAIN.md](CAPTAIN.md) — criteria, tested gap audit, execution log

## Licence

MIT. See [LICENSE](LICENSE).
