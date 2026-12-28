from datetime import datetime, timezone
import json
import statistics
import sys
import time
from pathlib import Path

from app.agent import reply
from app.checks import FUTURE_AGI_METRICS, score_reply, warm_future_agi
from app.tracing import clear_traces, recent_traces, trace_ask, tracing_status

# Pre-warm evaluators and tracer so per-case timings reflect warm turn latency
# rather than one-time SDK import overhead.
warm_future_agi()
tracing_status()
clear_traces()

cases = json.loads(Path("data/cases.json").read_text(encoding="utf-8"))
passed = 0
fa_ran = 0
fa_passed = 0
fa_checks_ran = 0
fa_checks_passed = 0
traced = 0
latencies = []
rows = []

for case in cases:
    must = case.get("must_contain")
    started = time.perf_counter()
    result, evaluation, trace_info = trace_ask(
        case["message"],
        reply,
        lambda ans, act, m=must: score_reply(ans, act, m),
    )
    turn_ms = round((time.perf_counter() - started) * 1000, 3)
    latencies.append(turn_ms)

    ok = result["action"] == case["expected_action"] and evaluation["passed"] == evaluation["total"]
    passed += int(ok)
    fa = evaluation["future_agi_local"]
    fa_ran += int(fa["ran"])
    fa_passed += int(fa["ran"] and fa.get("passed", False))
    fa_checks_ran += int(fa.get("total_count", 0)) if fa["ran"] else 0
    fa_checks_passed += int(fa.get("passed_count", 0)) if fa["ran"] else 0
    traced += int(bool(trace_info.get("enabled")))
    fa_text = (
        f"future agi local {fa.get('passed_count', 0)}/{fa.get('total_count', 0)} {'pass' if fa.get('passed') else 'fail'}"
        if fa["ran"]
        else f"future agi local did not run: {fa['reason']}"
    )
    tr_text = (
        f"trace={trace_info['trace_id'][:8]}({trace_info['mode']})"
        if trace_info.get("enabled")
        else "trace=disabled"
    )
    print(f"{'PASS' if ok else 'FAIL'} {case['name']}: {result['action']} checks {evaluation['passed']}/{evaluation['total']} {fa_text} {tr_text} {turn_ms:.2f}ms")
    print(" ", result["answer"])
    rows.append(
        {
            "name": case["name"],
            "expected_action": case["expected_action"],
            "action": result["action"],
            "ms": turn_ms,
            "passed": ok,
            "checks_passed": evaluation["passed"],
            "checks_total": evaluation["total"],
            "future_agi_local": fa,
            "trace": trace_info,
        }
    )

status = tracing_status()
trace_dump = recent_traces(100)
ordered = sorted(latencies)
latency_summary = {
    "p50": round(statistics.median(ordered), 3) if ordered else 0.0,
    "mean": round(sum(ordered) / len(ordered), 3) if ordered else 0.0,
    "max": round(ordered[-1], 3) if ordered else 0.0,
    "cold_start_note": "Evaluators and tracer are pre-warmed at startup; un-warmed first import takes ~2.5-4s.",
}

print(f"\n{passed}/{len(cases)} cases passed")
print(
    f"Future AGI local checks ran on {fa_ran} cases ({fa_checks_passed}/{fa_checks_ran} metric checks passed across {len(FUTURE_AGI_METRICS)} metrics)"
)
print(
    f"Future AGI tracing mode={status['mode']} cases_traced={traced}/{len(cases)} spans_exported={trace_dump['span_count']}"
)
print(f"Warm turn latency: p50={latency_summary['p50']}ms mean={latency_summary['mean']}ms max={latency_summary['max']}ms")

if "--save-proof" in sys.argv:
    proof_path = Path("docs/future_agi_proof.json")
    proof_path.parent.mkdir(parents=True, exist_ok=True)
    proof = {
        "project": "Sach Bol",
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "mode": "deterministic_policy",
        "llm_used": False,
        "cases_passed": passed,
        "cases_total": len(cases),
        "latency_ms": latency_summary,
        "future_agi_eval": {
            "ran": fa_ran,
            "passed": fa_passed,
            "checks_ran": fa_checks_ran,
            "checks_passed": fa_checks_passed,
            "metrics": list(FUTURE_AGI_METRICS),
        },
        "future_agi_tracing": {
            "mode": status["mode"],
            "cloud_ready": status["cloud_ready"],
            "cases_traced": traced,
            "span_count": trace_dump["span_count"],
            "sample_spans": trace_dump["spans"][:6],
        },
        "cases": rows,
    }
    proof_path.write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    print(f"Saved proof to {proof_path}")

sys.exit(0 if passed == len(cases) else 1)
