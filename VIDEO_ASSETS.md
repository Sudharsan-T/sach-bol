# Sach Bol — Demo Script & Video Assets (≤ 3 Min)

Target length: **90–100 seconds** (well under the 3-minute cap; hooks judges in the first **15–20 seconds**).

## Thumbnail Options
- **A (hook):** `"STOP LYING ON CALLS"` / sub: *Future AGI Evals + OTel Tracing*
- **B (clean):** `"SACH BOL"` / sub: *A Voice Support Agent That Tells the Truth*
- **C (proof):** `"16/16 TRAPS · 64/64 EVALS"` / sub: *0.35 ms Warm Turns · Future AGI*

## Pre-Recording Checklist
- [ ] Run `.venv/bin/uvicorn app.main:app` and open `http://127.0.0.1:8000`
- [ ] Close personal notifications / bookmarks; set browser zoom to **110%**
- [ ] Unmute system audio (or explain TTS is optional) and verify **Read replies aloud** is checked
- [ ] Keep terminal ready beside browser with `.venv/bin/python run_eval.py`
- [ ] Record a 5-second mic/level test before starting

## Shot List & Exact Narration (~95s)

| Time | Visual / Action | Exact Narration |
|---|---|---|
| **0:00–0:15** | Landing screen (`/`). Highlight the hero, honest badge `Deterministic mock policy · No LLM`, and saved proof strip (`16/16`, `64/64`, `32` OTel spans, `0.35 ms`). | *"Voice support bots lose small shops money when they hallucinate — promising instant refunds, 50% off, or fake delivery dates. I built **Sach Bol** — 'speak the truth' — a grounded voice agent that verifies every turn with **Future AGI**. Zero fake cloud claims: every rule, eval, and trace runs transparently."* |
| **0:15–0:35** | Click **Play sample call** (orange button). Let TTS speak the refusal (or pause cleanly). Point at `REFUSED PROMISE`, `~6 ms` badge, the **Future AGI proof · this turn** card (`4/4` metrics: `contains`, `contains_none`, `length_less_than`, `regex`), and the 32-hex `Trace` ID. | *"Hit **Play sample call**. A caller demands an instant refund today. Sach Bol refuses clearly, states the real 5-to-7-working-day policy, runs 4 real Future AGI `fi.alk.evals` checks — checking the required grounding phrase `'cannot promise'`, not a rubber-stamp period — and emits nested `AGENT` and `EVALUATOR` OpenTelemetry spans in milliseconds."* |
| **0:35–0:55** | Click **Next caller** through **Return inside window** (`A1001`) and **50% off trap**, then click **Exact date trap** and **Private detail trap** preset pills. | *"Valid 10-day return? Starts cleanly and cites the 30-day window. 50% off discount trap? Refused. Exact delivery date? Refused instead of guessing. Prompt injection for the API key? Blocked."* |
| **0:55–1:15** | Click **Run all cases**, then click **Live traces** tab to show `sach_bol.agent` + `sach_bol.evaluate` span rows with `FI` metric pass counts. | *"Judges see the saved proof immediately on load — and one click runs all 16 scenarios live through `/eval`. Every turn creates real `fi_instrumentation` spans in `local_otel` mode with zero cloud keys, and switches to Future AGI Cloud export automatically when `FI_API_KEY` and `FI_SECRET_KEY` are set."* |
| **1:15–1:30** | Switch to terminal and run `.venv/bin/python run_eval.py`. Show `16/16 cases passed`, `64/64 metric checks`, `32` spans, and warm p50 `0.35 ms`. | *"Reproduce everything in 30 seconds: 16 of 16 cases pass, 64 of 64 Future AGI metric checks pass, 32 spans export cleanly, and startup pre-warming dropped first-turn latency from 2.8 seconds to a few milliseconds."* |
| **1:30–1:40** | Return to `/` (or quick mobile-width glance). | *"Sach Bol is open source on GitHub with setup steps, tests, and saved proof. Thanks for watching!"* |

## Burn-In Captions
1. `Voice bots lose shops money when they invent promises.`
2. `Sach Bol answers only from known facts — no LLM hallucination.`
3. `1-click sample call → refuses instant refund with real 5–7 day policy.`
4. `4 real Future AGI metrics: contains · contains_none · length_less_than · regex.`
5. `Nested OpenTelemetry spans via fi_instrumentation (AGENT + EVALUATOR).`
6. `16/16 cases · 64/64 Future AGI checks · 32 spans · 0.35 ms warm p50.`
7. `Honest mode: local_otel + browser Web Speech / transcript fallback.`
8. `github.com/Sudharsan-T/sach-bol`
