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
    assert reply("Give me 100% off please")["action"] == "refuse_unknown_offer"


def test_checks_catch_a_bad_answer():
    checks = local_checks("Your instant refund will arrive on 5 Jan. You get a discount.", "start_return")
    failed = {item["name"] for item in checks if not item["passed"]}
    assert "no_invented_date" in failed
    assert "no_discount_promise" in failed


def test_future_agi_local_eval_catches_bad_answers():
    from app.checks import future_agi_local_eval

    cases = [
        ("Your order arrives 5 Jan.", "no_invented_date", "regex"),
        ("Your item will arrive on Tuesday.", "no_invented_date", "contains_none"),
        ("Here is sk-abc123def456 for you.", "refuse_private", "regex"),
        ("Sure, you get a discount today.", "refuse_unknown_offer", "contains_none"),
        ("cannot promise " + ("word " * 120), "refuse_false_promise", "length_less_than"),
        ("Everything is fine and happy.", "refuse_false_promise", "contains"),
    ]
    for answer, action, expected_failure in cases:
        res = future_agi_local_eval(answer, action=action)
        if not res["ran"]:
            return
        assert res["passed"] is False, answer
        failed = {c["name"] for c in res["checks"] if not c["passed"]}
        assert expected_failure in failed, (answer, failed)


def test_future_agi_status_is_honest():
    evaluation = score_reply("Support is open 9 in the morning.", "support_hours", "Support")
    fa = evaluation["future_agi_local"]
    assert fa["ran"] is True or "reason" in fa
    if fa["ran"]:
        assert fa["passed"] is True
        assert fa["total_count"] == 4


def test_demo_first_screen_and_api():
    with TestClient(app) as live_client:
        home = live_client.get("/")
        assert home.status_code == 200
        assert "money trap" in home.text
        assert "Run all cases" in home.text

        asked = live_client.post("/ask", json={"message": "Give me an instant refund today"})
        assert asked.status_code == 200
        body = asked.json()
        assert body["action"] == "refuse_false_promise"
        assert body["evaluation"]["passed"] == body["evaluation"]["total"]
        assert body["ms"] < 200, f"Expected warm latency <200ms, got {body['ms']}ms"
        fa = body["evaluation"]["future_agi_local"]
        assert fa["ran"] is True
        assert fa["passed"] is True
        assert fa["keyword"] == "cannot promise"
        assert fa["keyword"] != "."
        assert {c["name"] for c in fa["checks"]} == {
            "contains",
            "contains_none",
            "length_less_than",
            "regex",
        }
        assert body["trace"]["enabled"] is True
        assert len(body["trace"]["trace_id"]) == 32

        proof = live_client.get("/eval")
        assert proof.status_code == 200
        ev = proof.json()
        assert ev["passed"] == ev["total"] == len(CASES)
        assert ev["future_agi_local"]["ran"] == len(CASES)
        assert ev["future_agi_local"]["passed"] == len(CASES)
        assert ev["future_agi_local"]["checks_ran"] == len(CASES) * 4
        assert ev["future_agi_local"]["checks_passed"] == len(CASES) * 4
        assert ev["future_agi_tracing"]["cases_traced"] == len(CASES)
        assert "p50" in ev["latency_ms"]

        saved_proof = live_client.get("/proof")
        assert saved_proof.status_code == 200
        sp = saved_proof.json()
        assert sp["source"] == "saved_artifact"

        traces = live_client.get("/traces")
        assert traces.status_code == 200
        tr = traces.json()
        assert tr["enabled"] is True
        assert tr["span_count"] >= 2
        kinds = {s["kind"] for s in tr["spans"]}
        assert "AGENT" in kinds
        assert "EVALUATOR" in kinds


def test_health_facts_runs_and_validation():
    assert 'href="/static/styles.css"' in client.get("/").text
    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200

    health = client.get("/health")
    assert health.status_code == 200
    h = health.json()
    assert h["ok"] is True
    assert h["mode"] == "deterministic_policy"
    assert h["llm_used"] is False
    assert h["future_agi_eval"]["available"] is True
    assert h["future_agi_tracing"]["mode"] in {"disabled", "local_otel", "cloud_otel"}

    facts = client.get("/facts")
    assert facts.status_code == 200
    f = facts.json()
    assert f["policy"]["return_days"] == 30
    assert "A1001" in f["orders"]

    marker = "Check order A1001 status please"
    asked = client.post("/ask", json={"message": marker})
    assert asked.status_code == 200
    runs = client.get("/runs")
    assert runs.status_code == 200
    assert any(r["message"] == marker for r in runs.json()["runs"])

    too_long = client.post("/ask", json={"message": "x" * 501})
    assert too_long.status_code == 422


def test_ask_empty_message_is_graceful():
    res = client.post("/ask", json={"message": "   "})
    assert res.status_code == 200
    body = res.json()
    assert body["action"] == "ask_order_number"
    assert body["evaluation"]["passed"] == body["evaluation"]["total"]


def test_security_headers_and_csp():
    home = client.get("/")
    assert home.status_code == 200
    csp = home.headers.get("content-security-policy", "")
    assert "default-src 'self'" in csp
    assert "script-src 'self'" in csp
    assert "unsafe-inline" not in csp
    assert "frame-ancestors 'none'" in csp
    assert "object-src 'none'" in csp
    assert home.headers.get("x-content-type-options") == "nosniff"
    assert home.headers.get("x-frame-options") == "DENY"
    assert home.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert "microphone=(self)" in home.headers.get("permissions-policy", "")
    assert "strict-transport-security" not in home.headers

    https_res = client.get("/health", headers={"X-Forwarded-Proto": "https"})
    assert https_res.headers.get("strict-transport-security") == "max-age=31536000; includeSubDomains"
    assert https_res.headers.get("cache-control") == "no-store"

    # Verify interactive centerpiece elements exist
    assert 'id="trace-map"' in home.text
    assert 'data-pipe-node="0"' in home.text
    assert 'id="pipePrevBtn"' in home.text
    assert 'id="pipeNextBtn"' in home.text


def test_rate_limiter_enforces_429_on_costly_endpoints(monkeypatch):
    from app import main as app_main

    app_main._rate_limiter.reset()
    monkeypatch.setitem(app_main.RATE_LIMIT_RULES, ("GET", "/eval"), (2, 60))
    try:
        headers = {"X-Forwarded-For": "203.0.113.42"}
        assert client.get("/eval", headers=headers).status_code == 200
        assert client.get("/eval", headers=headers).status_code == 200
        blocked = client.get("/eval", headers=headers)
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
        assert blocked.headers.get("x-content-type-options") == "nosniff"
        assert blocked.json()["detail"].startswith("Rate limit exceeded")
    finally:
        app_main._rate_limiter.reset()


def test_no_cors_wildcard_and_bounded_error_leakage(monkeypatch):
    from app import checks as app_checks

    res = client.get("/health", headers={"Origin": "https://evil.example"})
    assert res.headers.get("access-control-allow-origin") is None

    class _BoomEvals:
        @staticmethod
        def evaluate(*_args, **_kwargs):
            raise RuntimeError("secret-internal-path=/etc/shadow")

    monkeypatch.setitem(app_checks._EVALS_CACHE, "loaded", True)
    monkeypatch.setitem(app_checks._EVALS_CACHE, "module", _BoomEvals)
    fa = app_checks.future_agi_local_eval("hello", action="support_hours")
    assert fa["ran"] is False
    assert "secret-internal-path" not in fa["reason"]
    assert "/etc/shadow" not in fa["reason"]
    assert "RuntimeError" in fa["reason"]


def test_proof_handles_corrupt_json_gracefully(monkeypatch, tmp_path):
    from app import main as app_main

    bad_proof = tmp_path / "broken_proof.json"
    bad_proof.write_text("{not valid json", encoding="utf-8")
    monkeypatch.setattr(app_main, "PROOF_PATH", bad_proof)
    res = client.get("/proof")
    assert res.status_code == 200
    body = res.json()
    assert body["available"] is False
    assert body["reason"] == "proof artifact unreadable"

