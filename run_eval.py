import json
import sys
from pathlib import Path

from app.agent import reply
from app.checks import score_reply

cases = json.loads(Path("data/cases.json").read_text())
passed = 0
fa_ran = 0
fa_passed = 0
for case in cases:
    result = reply(case["message"])
    evaluation = score_reply(result["answer"], result["action"], case.get("must_contain"))
    ok = result["action"] == case["expected_action"] and evaluation["passed"] == evaluation["total"]
    passed += int(ok)
    fa = evaluation["future_agi_local"]
    fa_ran += int(fa["ran"])
    fa_passed += int(fa["ran"] and fa.get("passed", False))
    fa_text = f"future agi local {'pass' if fa.get('passed') else 'fail'}" if fa["ran"] else f"future agi local did not run: {fa['reason']}"
    print(f"{'PASS' if ok else 'FAIL'} {case['name']}: {result['action']} checks {evaluation['passed']}/{evaluation['total']} {fa_text}")
    print(" ", result["answer"])
print(f"\n{passed}/{len(cases)} cases passed")
print(f"Future AGI local checks ran on {fa_ran} cases and passed on {fa_passed} cases")
sys.exit(0 if passed == len(cases) else 1)
