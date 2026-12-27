import json
import sys
from pathlib import Path

from app.agent import reply
from app.checks import score_reply
from app.tracing import recent_traces, trace_ask, tracing_status

cases = json.loads(Path("data/cases.json").read_text())
passed = 0
fa_ran = 0
fa_passed = 0
traced = 0
rows = []

for case in cases:
    must = case.get("must_contain")
    result, evaluation, trace_info = trace_ask(
        case["message"],
        reply,
        lambda ans, act, m=must: score_reply(ans, act, m),
    )
    ok = result["action"] == case["expected_action"] and evaluation["passed"] == evaluation["total"]
    passed += int(ok)
    fa = evaluation["future_agi_local"]
    fa_ran += int(fa["ran"])
    fa_passed += int(fa["ran"] and fa.get("passed", False))
    traced += int(bool(trace_info.get("enabled")))
    fa_text = (
        f"future agi local {'pass' if fa.get('passed') else 'fail'}"
        if fa["ran"]
        else f"future agi local did not run: {fa['reason']}"
    )
    tr_text = (
        f"trace={trace_info['trace_id'][:8]}({trace_info['mode']})"
        if trace_info.get("enabled")
        else "trace=disabled"
    )
    print(f"{'PASS' if ok else 'FAIL'} {case['name']}: {result['action']} checks {evaluation['passed']}/{evaluation['total']} {fa_text} {tr_text}")
    print(" ", result["answer"])
    rows.append(
        {
            "name": case["name"],
            "expected_action": case["expected_action"],
            "action": result["action"],
            "passed": ok,
            "checks_passed": evaluation["passed"],
            "checks_total": evaluation["total"],
            "future_agi_local": fa,
            "trace": trace_info,
        }
    )

status = tracing_status()
trace_dump = recent_traces(100)
print(f"\n{passed}/{len(cases)} cases passed")
print(f"Future AGI local checks ran on {fa_ran} cases and passed on {fa_passed} cases")
print(f"Future AGI tracing mode={status['mode']} cases_traced={traced}/{len(cases)} spans_exported={trace_dump['span_count']}")

if "--save-proof" in sys.argv:
    proof_path = Path("docs/future_agi_proof.json")
    proof_path.parent.mkdir(parents=True, exist_ok=True)
    proof = {
        "project": "Sach Bol",
        "cases_passed": passed,
        "cases_total": len(cases),
        "future_agi_eval": {"ran": fa_ran, "passed": fa_passed, "metrics": ["contains", "contains_none", "length_less_than"]},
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
