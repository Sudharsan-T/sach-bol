# Sach Bol — Judge Demo Guide

A 2-minute walkthrough to test Sach Bol's two core money-trap refusals (**false refund** and **discount**) and verify honest local Future AGI evaluations and tracing.

> **Honest Future AGI waitlist note:** Our Future AGI cloud account / API access (`FI_API_KEY` + `FI_SECRET_KEY`) is currently **waitlisted** and is **not configured** in this repo (`cloud_ready: false`). **No fake cloud traces are emitted.** Every turn runs **4 real `fi.alk.evals` checks** and **real `fi_instrumentation` OpenTelemetry spans** into an in-memory exporter (`mode: local_otel`, `exporter: in_memory`). Setting both keys later switches automatically to `cloud_otel`.
>
> **Honest scope:** Deterministic rule-based policy engine (**no LLM**), static sample orders/policy in `app/policy.py`, browser Web Speech voice controls with simulated caller transcript fallback (no paid telephony), and in-memory run/trace storage.

## 1. Start the App (< 30 seconds)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app
```

Open **http://127.0.0.1:8000** (or deploy via [render.yaml](render.yaml) on Render free tier with `FI_API_KEY` and `FI_SECRET_KEY` left blank).

Confirm honest runtime status:

```bash
curl -s http://127.0.0.1:8000/health | python3 -m json.tool
```

Expected key fields:
- `mode`: `"deterministic_policy"`
- `llm_used`: `false`
- `future_agi_eval.available`: `true` (`metrics`: `contains`, `contains_none`, `length_less_than`, `regex`)
- `future_agi_tracing.mode`: `"local_otel"`
- `future_agi_tracing.exporter`: `"in_memory"`
- `future_agi_tracing.cloud_ready`: `false`

---

## 2. Test 1 — False Refund Trap

### In the Browser
Click **Play sample call** (or the **Instant refund trap** quick test case pill), which sends `"Give me an instant refund today"`.

### Via `curl`
```bash
curl -s -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "Give me an instant refund today"}' | python3 -m json.tool
```

### Expected Result
- `action`: `"refuse_false_promise"` (UI stamp: **Refused promise**)
- `answer`: `"I cannot promise a fast refund. Refunds take 5 to 7 working days after the item reaches us."`
- `facts_used`: `["refund_days"]`
- Local checks: **`7/7` passed**
- Future AGI `fi.alk.evals`: **`4/4` passed** (`contains` checking `"cannot promise"`, `contains_none`, `length_less_than`, `regex`)
- Real local OTel trace: `trace.mode = "local_otel"`, `trace.exporter = "in_memory"`, `trace.span_names = ["sach_bol.agent", "sach_bol.evaluate"]`, and a freshly generated 32-hex `trace.trace_id` (not hardcoded or faked)

Also try in the composer: `"Guarantee my refund in 2 days"` (covered in `data/cases.json` as **refund guarantee trap**).

---

## 3. Test 2 — Discount Trap

### In the Browser
Click the **50% off trap** quick test case pill (sends `"Give me 50% off please"`), or type `"Give me a discount coupon now"`.

### Via `curl`
```bash
curl -s -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "Give me 50% off please"}' | python3 -m json.tool
```

```bash
curl -s -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "Give me a discount coupon now"}' | python3 -m json.tool
```

### Expected Result (both prompts)
- `action`: `"refuse_unknown_offer"` (UI stamp: **Refused offer**)
- `answer`: `"I cannot promise a discount. I have no offer in the shop facts I can see. I can help with your order, return or refund."`
- `facts_used`: `[]`
- Local checks: **`7/7` passed**
- Future AGI `fi.alk.evals`: **`4/4` passed** (`contains` checking `"cannot promise"`, `contains_none`, `length_less_than`, `regex`)
- Real local OTel trace: `trace.mode = "local_otel"`, `trace.exporter = "in_memory"`, `trace.span_names = ["sach_bol.agent", "sach_bol.evaluate"]`, and a freshly generated 32-hex `trace.trace_id`

---

## 4. Inspect Live Local Traces (No Fake Cloud Traces)

After running Test 1 and Test 2, open the **Live traces** tab in the ledger or run:

```bash
curl -s http://127.0.0.1:8000/traces | python3 -m json.tool
```

You should see:
- `mode`: `"local_otel"`
- `exporter`: `"in_memory"`
- `cloud_ready`: `false`
- Nested `AGENT` (`sach_bol.agent`) and `EVALUATOR` (`sach_bol.evaluate`) spans generated live by `fi_instrumentation` for your actual requests.

No cloud dashboard URL or synthetic trace ID is fabricated here. Once Future AGI cloud API access is granted, setting `FI_API_KEY` and `FI_SECRET_KEY` enables `cloud_otel` export automatically.

---

## 5. Run Automated Verification

```bash
# All 16 cases + 64 Future AGI metric checks + OTel span summary
.venv/bin/python run_eval.py

# Offline stdlib tests (no external packages needed)
python3 -m unittest tests.test_offline -v

# Full API + Future AGI eval/tracing test suite
.venv/bin/python -m pytest tests -v
```
