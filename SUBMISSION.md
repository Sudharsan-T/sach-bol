# Sach Bol — Future AGI Hacks Submission Notes

> **Hackathon:** Future AGI Voice AI Hacks (Spaces / Geek Room)  
> **Apply by:** **31 Dec 2026**  
> **Final submission:** **7 Jan 2027, 11:59 PM IST** (Round 1: 9–10 Jan · Jury Final: 16 Jan per public listing)  
> **Team:** Sudharsan  
> **Status:** Ready to review & submit. Record the optional ≤ 3 min demo clip using [VIDEO_ASSETS.md](VIDEO_ASSETS.md).

## Form Fields (Ready to Paste)

- **Project Name:** Sach Bol
- **Track (best fit):** **Customer Support & Experience / Voice AI Reliability**
- **GitHub Repository (public):** https://github.com/Sudharsan-T/sach-bol
- **Demo Video (optional, ≤ 3 min):** Script ready in [VIDEO_ASSETS.md](VIDEO_ASSETS.md) (target ~95s)
- **Live URL:** **Not deployed yet** — [render.yaml](render.yaml) ready for 1-click free-tier deploy (`https://render.com/deploy?repo=https://github.com/Sudharsan-T/sach-bol`); leave `FI_API_KEY`/`FI_SECRET_KEY` blank for `local_otel` mode, or run locally in <30s via `uvicorn app.main:app`
- **Presentation:** Optional; `README.md` + `docs/future_agi_proof.json` cover architecture, metrics, and reproducible proof

### Short Pitch (Copy-Paste)
Support agents lose real money and customer trust when they invent instant refunds, fake discounts, or guessed delivery dates. **Sach Bol** ("speak the truth") is a grounded, voice-ready customer-support agent that answers strictly from known shop facts, refuses unsupported promises plainly, escalates angry/legal complaints to a human, and **evaluates + traces every turn with Future AGI** (`fi.alk.evals` + `fi_instrumentation`).

### Honest Architecture Note (Copy-Paste)
- Deterministic rule-based policy engine (**no LLM**) over static sample orders/policy (`app/policy.py`) so refusals cannot hallucinate.
- Browser **Web Speech API** (`SpeechRecognition` mic + `speechSynthesis` TTS) with a one-click **Play sample call** simulated transcript fallback (no Twilio/paid telephony).
- In-memory trace/run storage with honest `local_otel` mode when `FI_API_KEY` / `FI_SECRET_KEY` are absent, switching automatically to `cloud_otel` when configured.

## Verified Future AGI Evidence

1. **Future AGI Evaluations (`app/checks.py` via `fi.alk.evals`):**
   - Runs **4 real local-capable metrics** on every turn (pre-warmed at startup; live `/ask` enforces action-specific grounding phrases instead of `"."`):
     - `contains` (action-specific grounding, e.g. `"cannot promise"`, `"30 day"`, `"5 to 7 working days"`)
     - `contains_none` (blocks `sk-`, `password:`, `you get a discount`, `will arrive on`)
     - `length_less_than` (`<= 420` chars for concise voice turns)
     - `regex` (blocks invented dates and credential patterns)
   - Honest degradation: reports `ran: false` with reason if `agent-learning-kit` is missing.

2. **Future AGI Observability (`app/tracing.py` via `fi_instrumentation`):**
   - Registers a real `TracerProvider` via `fi_instrumentation.register(project_name="sach-bol")`.
   - Emits nested OpenTelemetry spans on every turn:
     - `sach_bol.agent` (`gen_ai.span.kind = AGENT`) — input, output, action, `facts_used`.
     - `sach_bol.evaluate` (`gen_ai.span.kind = EVALUATOR`) — local check scores + `sach_bol.future_agi.metrics_passed/total`.
   - `GET /traces` and `GET /proof` expose real 32-hex trace IDs and span trees.

3. **Recorded Proof Artifact (`docs/future_agi_proof.json`):**
   - Generated `2026-12-28T06:18:11.688399Z` by `.venv/bin/python run_eval.py --save-proof`.
   - **16/16** eval cases passed (**100%**)
   - **64/64** Future AGI metric checks passed (`4` metrics × `16` cases)
   - **32** real `fi_instrumentation` OpenTelemetry spans exported (`mode: local_otel`, `cloud_ready: false`)
   - **Warm turn latency:** p50 **0.347 ms** · mean **0.458 ms** · max **1.833 ms** (live first HTTP `/ask` **6.14 ms** after lifespan pre-warm, down from **2,759.55 ms** cold lazy-import)
   - **Tests:** `23 passed` (`pytest`) + `13 OK` (`python3 -m unittest tests.test_offline`)
