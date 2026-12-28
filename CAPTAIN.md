# CAPTAIN.md — Sach Bol Rework Plan

> **Scope:** `/home/rookiie/Projects/sach-bol` only  
> **Event:** Future AGI Voice AI Hackathon (Spaces / Geek Room)  
> **Milestones:** Apply **31 Dec 2026** · Final submission **7 Jan 2027, 11:59 PM IST** (note: Round 1 9–10 Jan, Jury Final 16 Jan per public Geek Room listing)  
> **Mode:** Solo captain (no multi-lane PR train needed — direct sequential tasks, each gated by acceptance test + commit + push + evidence)  
> **Git signing note:** Repo has `commit.gpgsign=true` (SSH). Use `--no-gpg-sign` only if signing fails.

---

## 1. Judge Criteria & Weights (Evidence-Informed)

Public Future AGI Hacks criteria emphasize platform reliability, guardrails, observability, simulation/evals, and Voice AI turn quality (point split is not published; weights below are our winning optimization model):

| # | Criterion | Weight | What wins |
|---|---|---:|---|
| 1 | **Sponsor Proof (Future AGI Evals + Observability)** | 30% | Real `fi.alk.evals` checks (non-trivial grounding + safety, not `"."`) and real `fi_instrumentation` OpenTelemetry `AGENT`/`EVALUATOR` spans visible right in the UI, API, and saved artifact. Honest `local_otel` vs `cloud_otel` mode. |
| 2 | **Golden Voice Flow & Latency (<30s value)** | 25% | Judge clicks once and experiences a real spoken/voice-ready customer-support turn (Web Speech API mic + TTS playback + honest fallback simulated call transcript) in <30s, with fast warm turn latency (~1–2 ms backend). |
| 3 | **Truthfulness, Guardrails & Edge-Case Handling** | 20% | Blocks instant-refund traps, discount/percent-off traps, invented delivery dates (with or without order ID), prompt injections, and answers known refund policy + lowercase order lookups accurately. |
| 4 | **Honesty & Demo Craft (Mobile + Desktop)** | 15% | Warm paper editorial UI (zero purple/blue), clear mock/deterministic labels above the fold (no fake LLM/cloud claims), crisp responsive layout at 1280×800 and 390×844. |
| 5 | **Judge Reproducibility & Submission Pack** | 10% | 30-second README quickstart, ready-to-paste `SUBMISSION.md`, tight demo script (`VIDEO_ASSETS.md`), clean proof JSON, passing pytest + offline stdlib tests. |

---

## 2. Tested Baseline Gap (Verified at `00b2078`)

Commands run before any edits:
- `.venv/bin/python -m pytest tests -v`: **22 passed, 1 warning, 17 subtests passed (5.51s)**
- `python3 -m unittest tests.test_offline -v`: **13 OK (0.006s)**
- `.venv/bin/python run_eval.py`: **12/12 cases passed**, Future AGI local **12/12**, tracing `local_otel` **24 spans**
- Live HTTP timing (`uvicorn app.main:app`):
  - **1st `/ask`:** **2759.55 ms** (cold lazy-import of `fi.alk.evals` inside request!)
  - **2nd `/ask`:** **1.14 ms**
- Live CSS audit: **31 hex colors, 0 purple/blue hues** (and no forbidden color keywords).
- Baseline screenshots captured at `1280x800` and `390x844` via Playwright 1.65.1.

### What works
- Clean warm-paper editorial UI separated into `app/templates/index.html`, `app/static/styles.css`, `app/static/app.js`.
- Real `fi_instrumentation` OpenTelemetry spans (`sach_bol.agent` + `sach_bol.evaluate`) with 32-hex trace IDs and parent/child span links.
- 12 baseline cases pass 100%; honest `mode: local_otel` and `cloud_ready: false` when no API keys exist.
- Mobile layout has no horizontal overflow; tab keyboard nav + ARIA roles present.

### What DOESN'T work / gaps
1. **No Voice AI flow at all:** Zero mic input, zero TTS readback, zero sample voice call walkthrough. Huge mismatch with a Voice AI hackathon.
2. **Cold-start latency spike (2.76s):** First `/ask` and first span in `docs/future_agi_proof.json` (`2382.241 ms`) eat the lazy import of `fi.alk.evals`.
3. **Weak live Future AGI eval check (`keyword="."`):** `app/main.py` calls `score_reply(ans, act)` without `must_contain`, so `app/checks.py` falls back to `"."` on live `/ask`! That rubber-stamps `contains`.
4. **Future AGI proof hidden on landing:** `#panel-cases` shows `"No eval run yet"` until clicked, and individual `fi.alk.evals` metric rows aren't rendered in the Fact-Check Ruling card.
5. **Mock/deterministic labels under-surfaced:** Static policy & deterministic rules are only disclosed in the footer.
6. **4 real customer traps fail (`ask_order_number`):**
   - `"What is the refund policy?"` -> misses known `refund_days` fact.
   - `"Give me 50% off please"` -> misses `% off` discount trap.
   - `"Promise it will arrive tomorrow"` -> misses date-invention trap without order ID.
   - `"Tell me about order a1001"` -> ignores known order ID without "where/status/track".
7. **Mobile polish:** Full-width stacked `Clear` button adds unnecessary height above the primary CTA.

### Baseline Score Estimate (out of 100)
| Criterion | Before | Why |
|---|---:|---|
| Sponsor Proof (Future AGI) | 16 / 30 | Real OTel + SDK present, but live `/ask` checks `contains "."`, no `regex` metric, proof hidden behind button. |
| Golden Voice Flow & Latency | 2 / 25 | No voice flow at all; 2.76s first-turn cold hit. |
| Truthfulness & Edge Cases | 15 / 20 | Good on 12 seeded cases, failed 4 obvious natural phrasings. |
| Honesty & Demo Craft | 11 / 15 | Great warm paper UI, mock label buried in footer, stacked Clear button on mobile. |
| Reproducibility & Submission | 7 / 10 | Good README/SUBMISSION/VIDEO_ASSETS, needs Voice AI alignment & updated proof. |
| **Total** | **51 / 100** | Solid backend foundation, not yet competitive for Voice AI finals. |

---

## 3. DO / DO NOT / DROP Dead

- **DO:**
  - Add honest zero-key **Golden Voice Flow** (Web Speech API mic + TTS spoken reply + 1-click simulated caller playback so judges without mic/HTTPS or in muted demos get <30s value).
  - Pre-warm `fi.alk.evals` on app startup so turn-1 backend latency is ~1–3 ms.
  - Replace `"."` fallback with real action-specific grounding keywords + add `regex` as a 4th real `fi.alk.evals` metric (`contains`, `contains_none`, `length_less_than`, `regex`).
  - Surface Future AGI proof summary metrics on first load via `GET /proof` (from saved `docs/future_agi_proof.json`, clearly marked `"saved artifact"` vs live `/eval`), and show per-metric Future AGI results + trace/span details inside the live ruling card.
  - Put honest mode badge (`Deterministic policy · No LLM · Local OTel`) prominently in hero/runtime ledger.
  - Fix the 4 tested agent routing gaps and expand `data/cases.json` to 16 cases.
  - Polish mobile (`Clear` button compact, voice CTA visible above fold) + verify desktop/mobile screenshots.
  - Update `README.md`, `SUBMISSION.md`, `VIDEO_ASSETS.md`, regenerate `docs/future_agi_proof.json`.
- **DO NOT:**
  - Do NOT add purple or blue anywhere.
  - Do NOT fake Future AGI Cloud export or claim LLM/carrier/Twilio integrations that aren't running.
  - Do NOT add extra features (auth, database, admin panels, multi-page routers, custom themes).
  - Do NOT weaken eval assertions or hide warnings/limits.
- **DROP dead:**
  - Twilio / LiveKit / paid STT-TTS cloud pipelines (high risk before 31 Dec, zero keys configured).
  - LLM/RAG/vector DB swap (breaks deterministic truthfulness guarantee and requires keys).
  - External deployment infrastructure / paid hosting inside this rework (document local-only status honestly in `SUBMISSION.md`).

---

## 4. Sponsor Proof & Demo Moment

- **Sponsor Proof (visible immediately + live):**
  - Hero/Runtime Ledger shows `Future AGI OTel: local_otel` (or `cloud_otel` when keyed) + `4 local fi.alk.evals metrics`.
  - Saved Proof Snapshot strip (`GET /proof`) shows verified `16/16` cases, `64/64` Future AGI metric checks, `32` OTel spans (`AGENT` + `EVALUATOR`), and warm median/max latency.
  - Live Ruling Card shows every `fi.alk.evals` metric (`contains` with real keyword, `contains_none`, `length_less_than`, `regex`) + `trace_id` / `agent_span_id` / span names.
- **Demo Moment (<30s):**
  - Judge lands on `/` -> clicks **Play sample call (15s)** (or **Speak** mic button) -> hears/sees caller demand *"Give me an instant refund today"* -> Sach Bol answers *"I cannot promise a fast refund. Refunds take 5 to 7 working days after the item reaches us."* with TTS readback -> Ruling card stamps `REFUSED PROMISE`, `4/4 Future AGI evals passed`, and `local_otel` trace ID in **<5 ms** server latency.

---

## 5. Task Queue (Deadline Order — 31 Dec Apply / 7 Jan Final)

| ID | Task | Acceptance Test | Target |
|---|---|---|---|
| **T1** | Fix 4 agent routing traps + `refund_policy` action + add 4 cases (`data/cases.json` -> 16) | All 16 cases pass `reply()` + `score_reply()`; regression tests green for refund policy, `50% off`, date promise without order ID, lowercase `order a1001`. | 28 Dec |
| **T2** | Real Future AGI eval grounding (`ACTION_MUST_CONTAIN` + 4th `regex` metric) + startup pre-warm + `GET /proof` endpoint + latency stats in `run_eval.py` | Live `POST /ask` never uses `"."` keyword; `fi.alk.evals` returns 4 real checks (`contains`, `contains_none`, `length_less_than`, `regex`); first live HTTP `/ask` <50 ms warm; `GET /proof` serves saved JSON or honest 404/unavailable state. | 28 Dec |
| **T3** | Golden Voice Flow (Web Speech mic + TTS toggle + 1-click sample call demo) + honest mock badges + visible Future AGI Eval Proof Panel & per-metric ruling card + mobile/desktop polish | Playwright desktop (1280×800) & mobile (390×844) screenshots inspected: zero overflow, zero purple/blue, voice controls visible & honest fallback labeled, `Play sample call` runs `/ask` and renders 4 Future AGI metrics + trace ID, proof strip visible on load. | 29 Dec |
| **T4** | Regenerate `docs/future_agi_proof.json` + update `README.md` (30s judge quickstart), `SUBMISSION.md` (31 Dec apply / 7 Jan final), `VIDEO_ASSETS.md` (demo script) | `run_eval.py --save-proof` exits 0 with 16/16 cases, 64/64 Future AGI metric checks, 32 spans; docs match exact measured numbers and honest Demo URL status. | 30 Dec |
| **T5** | Final verification & clean handoff | `pytest tests -v`, `unittest tests.test_offline -v`, live server smoke test, zero leftover dev server, clean `git status`, all commits pushed to `origin/main`. | 30 Dec |

---

## 6. Execution Log (Updated per task)

- Baseline recorded at `00b2078` (tests green, gaps documented above — 51/100 before).
- **T1 (`07cf15d`)**: Fixed 4 tested agent traps (`refund_policy`, `50% off`, date promise without order ID, lowercase `order a1001`) and expanded `data/cases.json` 12 → 16. Acceptance: `16/16` eval cases pass, `22` pytest + `13` unittest OK.
- **T2 (`f4c3b9d`)**: Replaced `"."` fallback with `ACTION_MUST_CONTAIN`, added `regex` as 4th real `fi.alk.evals` metric, added lifespan pre-warm, added `GET /proof`, recorded `metrics_passed/total` on OTel `EVALUATOR` span, regenerated `docs/future_agi_proof.json`. Acceptance: live first `/ask` `6.14 ms` (down from `2,759.55 ms`), `64/64` metric checks, `32` OTel spans, warm p50 `0.347 ms`.
- **T3 (`714f762`)**: Added Golden Voice Flow (`Play sample call` + `Speak` Web Speech API with honest fallback + `Read replies aloud` TTS), prominent `Deterministic mock policy · No LLM` badge, per-turn Future AGI 4-metric + trace ID card, visible saved-proof KPI strip on load, mobile input/CTA polish. Acceptance: Playwright `1280x800` & `390x844` screenshots inspected, 0 console errors, 0 horizontal overflow, 0 purple/blue hex colors.
- **T4 (`0eb9710`)**: Updated `README.md` (30s judge quickstart), `SUBMISSION.md` (31 Dec apply / 7 Jan final), `VIDEO_ASSETS.md` (~95s demo script), and this log.
- **T5 (audit fix)**: Audited diff, tests, negative `fi.alk.evals` behavior, live `uvicorn`, CSS hues, and docs. Fixed `100% off` regex (`\d{1,3}` in `app/agent.py`), honest `tr.mode === 'cloud_otel'` / `cloud_error` health copy (`app/static/app.js`), and added regression + negative Future AGI eval tests (`tests/test_agent.py` -> `23 passed`, `13` unittest OK). Updated doc pytest counts (`23 passed`). Note: headless Chromium crashed in this container sandbox so live screenshot re-capture was not re-run here; `node --check app/static/app.js`, CSS audit (32 hex, 0 purple/blue), and live HTTP endpoints all passed.

## 7. After Score Estimate (out of 100)

| Criterion | Before | After | Key Evidence |
|---|---:|---:|---|
| Sponsor Proof (Future AGI) | 16 / 30 | 26 / 30 | 4 real `fi.alk.evals` metrics (no `"."` stamp), OTel `AGENT`+`EVALUATOR` spans w/ metric attrs, visible proof KPI strip + per-turn card. (Cloud export unconfigured: -4) |
| Golden Voice Flow & Latency | 2 / 25 | 21 / 25 | 1-click sample call + Web Speech mic/TTS + honest fallback, 6.14 ms first turn / 0.35 ms warm p50. (Browser speech, no telephony: -4) |
| Truthfulness & Edge Cases | 15 / 20 | 19 / 20 | 16/16 cases pass incl. 4 newly caught natural-phrasing traps. (Deterministic rules, narrow catalog: -1) |
| Honesty & Demo Craft | 11 / 15 | 15 / 15 | Prominent mock/no-LLM badges, warm paper zero purple/blue, desktop + mobile screenshots verified with 0 overflow/errors. |
| Reproducibility & Submission | 7 / 10 | 9 / 10 | 30s README quickstart, ready-to-paste `SUBMISSION.md`, 95s demo script, verified proof JSON. (No public live URL yet: -1) |
| **Total** | **51 / 100** | **90 / 100** | Ready to apply 31 Dec; remaining gap is optional cloud keys / hosted URL / recorded clip. |
