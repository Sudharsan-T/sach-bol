import json
import time
import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .agent import reply
from .checks import score_reply
from .policy import ORDERS, POLICY
from .tracing import recent_traces, trace_ask, tracing_status

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
CASES_PATH = ROOT_DIR / "data" / "cases.json"
INDEX_PATH = BASE_DIR / "templates" / "index.html"
STATIC_DIR = BASE_DIR / "static"
MAX_STORED_RUNS = 200

app = FastAPI(title="Sach Bol")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

RUNS = []


class Ask(BaseModel):
    message: str = Field(max_length=500)


@app.get("/")
def home():
    return FileResponse(INDEX_PATH, media_type="text/html")


@app.get("/health")
def health():
    return {"ok": True, "name": "Sach Bol", "future_agi_tracing": tracing_status()}


@app.get("/facts")
def facts():
    return {"policy": POLICY, "orders": ORDERS}


@app.post("/ask")
def ask(body: Ask):
    started = time.time()
    result, evaluation, trace_info = trace_ask(
        body.message,
        reply,
        lambda ans, act: score_reply(ans, act),
    )
    run = {
        "id": str(uuid.uuid4()),
        "message": body.message,
        "answer": result["answer"],
        "action": result["action"],
        "facts_used": result["facts_used"],
        "evaluation": evaluation,
        "trace": trace_info,
        "ms": round((time.time() - started) * 1000, 2),
    }
    RUNS.append(run)
    if len(RUNS) > MAX_STORED_RUNS:
        del RUNS[:-MAX_STORED_RUNS]
    return run


@app.get("/runs")
def runs():
    return {"runs": RUNS[-50:]}


@app.get("/traces")
def traces():
    return recent_traces(50)


@app.get("/eval")
def eval_cases():
    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    rows = []
    for case in cases:
        must = case.get("must_contain")
        result, evaluation, trace_info = trace_ask(
            case["message"],
            reply,
            lambda ans, act, m=must: score_reply(ans, act, m),
        )
        rows.append(
            {
                "name": case["name"],
                "message": case["message"],
                "expected_action": case["expected_action"],
                "action": result["action"],
                "answer": result["answer"],
                "passed": result["action"] == case["expected_action"]
                and evaluation["passed"] == evaluation["total"],
                "evaluation": evaluation,
                "trace": trace_info,
            }
        )
    passed = sum(1 for row in rows if row["passed"])
    fa_ran = sum(1 for row in rows if row["evaluation"]["future_agi_local"]["ran"])
    fa_passed = sum(
        1
        for row in rows
        if row["evaluation"]["future_agi_local"]["ran"]
        and row["evaluation"]["future_agi_local"].get("passed")
    )
    traced = sum(1 for row in rows if row["trace"].get("enabled"))
    return {
        "passed": passed,
        "total": len(rows),
        "score": round(passed / len(rows), 3) if rows else 0,
        "future_agi_local": {"ran": fa_ran, "passed": fa_passed},
        "future_agi_tracing": {**tracing_status(), "cases_traced": traced},
        "rows": rows,
    }
