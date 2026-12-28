from contextlib import asynccontextmanager
import json
import statistics
import time
import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .agent import reply
from .checks import FUTURE_AGI_METRICS, future_agi_status, score_reply, warm_future_agi
from .policy import ORDERS, POLICY
from .tracing import recent_traces, trace_ask, tracing_status

BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
CASES_PATH = ROOT_DIR / "data" / "cases.json"
PROOF_PATH = ROOT_DIR / "docs" / "future_agi_proof.json"
INDEX_PATH = BASE_DIR / "templates" / "index.html"
STATIC_DIR = BASE_DIR / "static"
MAX_STORED_RUNS = 200


@asynccontextmanager
async def lifespan(_app: FastAPI):
    warm_future_agi()
    tracing_status()
    yield


app = FastAPI(title="Sach Bol", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

RUNS = []


class Ask(BaseModel):
    message: str = Field(max_length=500)


def _latency_summary(values):
    if not values:
        return {"p50": 0.0, "mean": 0.0, "max": 0.0}
    ordered = sorted(values)
    return {
        "p50": round(statistics.median(ordered), 2),
        "mean": round(sum(ordered) / len(ordered), 2),
        "max": round(ordered[-1], 2),
    }


@app.get("/")
def home():
    return FileResponse(INDEX_PATH, media_type="text/html")


@app.get("/health")
def health():
    return {
        "ok": True,
        "name": "Sach Bol",
        "mode": "deterministic_policy",
        "llm_used": False,
        "voice_mode": "browser_web_speech_with_transcript_fallback",
        "future_agi_eval": future_agi_status(),
        "future_agi_tracing": tracing_status(),
    }


@app.get("/facts")
def facts():
    return {"policy": POLICY, "orders": ORDERS}


@app.get("/proof")
def proof():
    if not PROOF_PATH.exists():
        return {"available": False, "source": "saved_artifact", "reason": "docs/future_agi_proof.json not generated"}
    data = json.loads(PROOF_PATH.read_text(encoding="utf-8"))
    return {"available": True, "source": "saved_artifact", "artifact_path": "docs/future_agi_proof.json", **data}


@app.post("/ask")
def ask(body: Ask):
    started = time.perf_counter()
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
        "ms": round((time.perf_counter() - started) * 1000, 2),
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
    latencies = []
    for case in cases:
        must = case.get("must_contain")
        started = time.perf_counter()
        result, evaluation, trace_info = trace_ask(
            case["message"],
            reply,
            lambda ans, act, m=must: score_reply(ans, act, m),
        )
        turn_ms = round((time.perf_counter() - started) * 1000, 2)
        latencies.append(turn_ms)
        rows.append(
            {
                "name": case["name"],
                "message": case["message"],
                "expected_action": case["expected_action"],
                "action": result["action"],
                "answer": result["answer"],
                "ms": turn_ms,
                "passed": result["action"] == case["expected_action"]
                and evaluation["passed"] == evaluation["total"],
                "evaluation": evaluation,
                "trace": trace_info,
            }
        )
    passed = sum(1 for row in rows if row["passed"])
    fa_rows = [row["evaluation"]["future_agi_local"] for row in rows]
    fa_ran = sum(1 for fa in fa_rows if fa["ran"])
    fa_passed = sum(1 for fa in fa_rows if fa["ran"] and fa.get("passed"))
    fa_checks_ran = sum(int(fa.get("total_count", 0)) for fa in fa_rows if fa["ran"])
    fa_checks_passed = sum(int(fa.get("passed_count", 0)) for fa in fa_rows if fa["ran"])
    traced = sum(1 for row in rows if row["trace"].get("enabled"))
    return {
        "passed": passed,
        "total": len(rows),
        "score": round(passed / len(rows), 3) if rows else 0,
        "latency_ms": _latency_summary(latencies),
        "future_agi_local": {
            "ran": fa_ran,
            "passed": fa_passed,
            "checks_ran": fa_checks_ran,
            "checks_passed": fa_checks_passed,
            "metrics": list(FUTURE_AGI_METRICS),
        },
        "future_agi_tracing": {**tracing_status(), "cases_traced": traced},
        "rows": rows,
    }
