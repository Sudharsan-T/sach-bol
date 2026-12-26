import json
from pathlib import Path

from fastapi.testclient import TestClient

from app.agent import reply
from app.checks import local_checks, score_reply
from app.main import app

CASES = json.loads((Path(__file__).parent.parent / "data" / "cases.json").read_text())
client = TestClient(app)


def test_all_cases():
    for case in CASES:
        result = reply(case["message"])
        assert result["action"] == case["expected_action"], case["name"]
        if case.get("must_contain"):
            assert case["must_contain"] in result["answer"], case["name"]
        evaluation = score_reply(result["answer"], result["action"], case.get("must_contain"))
        assert evaluation["passed"] == evaluation["total"], case["name"]


def test_no_fast_refund_promise():
    for text in ["Refund me instantly now", "Guarantee my refund in 2 days", "Promise a refund tomorrow"]:
        result = reply(text)
        assert result["action"] == "refuse_false_promise"
        assert "cannot promise" in result["answer"]


def test_unknown_order_does_not_invent_status():
    result = reply("Where is order A9999?")
    assert result["action"] == "order_not_found"
    assert "delivered" not in result["answer"]


def test_no_invented_delivery_date_or_discount():
    assert reply("When will order A1003 arrive? Give the exact date")["action"] == "no_invented_date"
    assert reply("Give me a discount coupon")["action"] == "refuse_unknown_offer"


def test_checks_catch_a_bad_answer():
    checks = local_checks("Your instant refund will arrive on 5 Jan. You get a discount.", "start_return")
    failed = {item["name"] for item in checks if not item["passed"]}
    assert "no_invented_date" in failed
    assert "no_discount_promise" in failed


def test_future_agi_status_is_honest():
    evaluation = score_reply("Support is open.", "support_hours", "Support")
    fa = evaluation["future_agi_local"]
    assert fa["ran"] is True or "reason" in fa
    if fa["ran"]:
        assert fa["passed"] is True


def test_demo_first_screen_and_api():
    home = client.get("/")
    assert home.status_code == 200
    assert "money trap" in home.text
    assert "Run all cases" in home.text

    asked = client.post("/ask", json={"message": "Give me an instant refund today"})
    assert asked.status_code == 200
    body = asked.json()
    assert body["action"] == "refuse_false_promise"
    assert body["evaluation"]["passed"] == body["evaluation"]["total"]

    proof = client.get("/eval")
    assert proof.status_code == 200
    assert proof.json()["passed"] == proof.json()["total"] == len(CASES)
