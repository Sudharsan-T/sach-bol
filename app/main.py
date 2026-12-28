from collections import deque
from contextlib import asynccontextmanager
import json
import os
import statistics
import threading
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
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

# Security headers (strict CSP without unsafe-inline for scripts or styles)
CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)

# Sliding-window in-memory rate limits (requests per window_seconds per client IP).
# Bounded bucket map prevents memory growth under spoofed client IPs.
RATE_LIMIT_RULES = {
    ("POST", "/ask"): (int(os.getenv("RATE_LIMIT_ASK", "60")), 60),
    ("GET", "/eval"): (int(os.getenv("RATE_LIMIT_EVAL", "20")), 60),
}
MAX_RATE_LIMIT_KEYS = 2048


class _SlidingWindowLimiter:
    def __init__(self, max_keys: int = MAX_RATE_LIMIT_KEYS) -> None:
        self._buckets: dict[tuple[str, str, str], deque[float]] = {}
        self._lock = threading.Lock()
        self._max_keys = max_keys

    def allow(self, key: tuple[str, str, str], limit: int, window_s: int) -> tuple[bool, int]:
        if limit <= 0:
            return True, 0
        now = time.monotonic()
        cutoff = now - window_s
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                if len(self._buckets) >= self._max_keys:
                    # Evict the oldest bucket to keep memory bounded.
                    oldest_key = next(iter(self._buckets))
                    del self._buckets[oldest_key]
                bucket = deque()
                self._buckets[key] = bucket
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(window_s - (now - bucket[0])) + 1)
                return False, retry_after
            bucket.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


_rate_limiter = _SlidingWindowLimiter()


def _client_key(request: Request) -> str:
    # Behind a single reverse proxy (e.g. Render), the rightmost X-Forwarded-For entry
    # is appended by the edge proxy and cannot be spoofed by client-prepended headers.
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        hops = [h.strip() for h in fwd.split(",") if h.strip()]
        if hops:
            return hops[-1][:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "unknown"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    warm_future_agi()
    tracing_status()
    yield


app = FastAPI(title="Sach Bol", lifespan=lifespan)

# Optional explicit CORS allowlist via CORS_ORIGINS (comma-separated origins, never wildcard credentials).
_cors_raw = os.getenv("CORS_ORIGINS", "").strip()
if _cors_raw:
    _allowed_origins = [o.strip() for o in _cors_raw.split(",") if o.strip() and o.strip() != "*"]
    if _allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=_allowed_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type"],
        )


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    path = request.url.path
    rule = RATE_LIMIT_RULES.get((request.method.upper(), path))
    if rule is not None:
        limit, window_s = rule
        allowed, retry_after = _rate_limiter.allow((_client_key(request), request.method.upper(), path), limit, window_s)
        if not allowed:
            resp = JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please try again shortly."},
                headers={"Retry-After": str(retry_after)},
            )
            _apply_security_headers(request, resp, path)
            return resp

    response = await call_next(request)
    _apply_security_headers(request, response, path)
    return response


def _apply_security_headers(request: Request, response, path: str) -> None:
    response.headers.setdefault("Content-Security-Policy", CSP_POLICY)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Permissions-Policy",
        "camera=(), geolocation=(), payment=(), usb=(), microphone=(self)",
    )
    proto = request.headers.get("x-forwarded-proto", request.url.scheme).lower()
    if proto == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    if path in {"/ask", "/eval", "/runs", "/traces", "/health", "/proof"}:
        response.headers.setdefault("Cache-Control", "no-store")


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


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
    try:
        data = json.loads(PROOF_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"available": False, "source": "saved_artifact", "reason": "proof artifact unreadable"}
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
