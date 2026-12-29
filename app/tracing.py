"""Future AGI OpenTelemetry tracing for Sach Bol.

Uses ``fi_instrumentation`` (shipped with ``agent-learning-kit``).
- When ``FI_API_KEY`` and ``FI_SECRET_KEY`` are set, spans export to Future AGI
  Cloud via ``fi_instrumentation.register(project_name="sach-bol")``.
- Without cloud keys, spans still go through Future AGI's real
  ``TracerProvider`` + ``SimpleSpanProcessor`` into an in-memory OpenTelemetry
  exporter so ``/traces`` and ``run_eval.py`` can prove genuine trace/span output
  with zero external calls and zero fake passes.
- If ``fi_instrumentation`` is not installed, tracing degrades honestly and
  reports ``mode="disabled"``.
"""

from __future__ import annotations

import json
import os
import threading
from typing import Any, Callable, Dict, List, Tuple

MAX_STORED_SPANS = 500

_LOCK = threading.Lock()
_STATE: Dict[str, Any] = {
    "initialized": False,
    "enabled": False,
    "mode": "disabled",
    "reason": "not initialized",
    "tracer": None,
    "exporter": None,
    "span_kind_agent": "AGENT",
    "span_kind_evaluator": "EVALUATOR",
    "span_attrs": None,
    "cloud_error": None,
}


def _cloud_keys_configured() -> bool:
    return bool((os.getenv("FI_API_KEY") or "").strip() and (os.getenv("FI_SECRET_KEY") or "").strip())


def _init_tracer() -> Dict[str, Any]:
    with _LOCK:
        if _STATE["initialized"]:
            return _STATE
        _STATE["initialized"] = True
        try:
            import fi_instrumentation
            from fi_instrumentation.fi_types import FiSpanKindValues, SpanAttributes
            from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
                InMemorySpanExporter,
            )
        except Exception as exc:
            _STATE["reason"] = f"fi_instrumentation not available: {type(exc).__name__}"
            return _STATE

        class _BoundedInMemorySpanExporter(InMemorySpanExporter):
            def __init__(self, max_spans: int = MAX_STORED_SPANS) -> None:
                super().__init__()
                self._max_spans = max_spans

            def export(self, spans):
                result = super().export(spans)
                with self._lock:
                    if len(self._finished_spans) > self._max_spans:
                        del self._finished_spans[:-self._max_spans]
                return result

        exporter = _BoundedInMemorySpanExporter(MAX_STORED_SPANS)
        cloud_ready = _cloud_keys_configured()
        mode = "local_otel"
        cloud_error = None

        try:
            if cloud_ready:
                try:
                    provider = fi_instrumentation.register(
                        project_name=os.getenv("FI_PROJECT_NAME", "sach-bol"),
                        batch=True,
                        set_global_tracer_provider=False,
                        verbose=False,
                    )
                    from opentelemetry.sdk.trace.export import SimpleSpanProcessor

                    provider.add_span_processor(SimpleSpanProcessor(exporter))
                    mode = "cloud_otel"
                except Exception as exc:
                    cloud_error = f"cloud exporter unavailable ({type(exc).__name__})"
                    provider = fi_instrumentation.register(
                        project_name=os.getenv("FI_PROJECT_NAME", "sach-bol"),
                        batch=False,
                        span_exporter=exporter,
                        set_global_tracer_provider=False,
                        verbose=False,
                    )
                    mode = "local_otel"
            else:
                provider = fi_instrumentation.register(
                    project_name=os.getenv("FI_PROJECT_NAME", "sach-bol"),
                    batch=False,
                    span_exporter=exporter,
                    set_global_tracer_provider=False,
                    verbose=False,
                )
        except Exception as exc:
            _STATE["reason"] = f"tracer init failed ({type(exc).__name__})"
            return _STATE

        _STATE.update(
            {
                "enabled": True,
                "mode": mode,
                "reason": None,
                "tracer": provider.get_tracer("sach-bol"),
                "exporter": exporter,
                "span_kind_agent": FiSpanKindValues.AGENT.value,
                "span_kind_evaluator": FiSpanKindValues.EVALUATOR.value,
                "span_attrs": SpanAttributes,
                "cloud_error": cloud_error,
            }
        )
        return _STATE


def tracing_status() -> Dict[str, Any]:
    st = _init_tracer()
    out: Dict[str, Any] = {
        "enabled": st["enabled"],
        "mode": st["mode"],
        "exporter": "otlp_cloud" if st["mode"] == "cloud_otel" else ("in_memory" if st["enabled"] else "none"),
        "project_name": os.getenv("FI_PROJECT_NAME", "sach-bol"),
        "cloud_ready": _cloud_keys_configured(),
    }
    if st["reason"]:
        out["reason"] = st["reason"]
    if st["cloud_error"]:
        out["cloud_error"] = st["cloud_error"]
    return out


def _format_span(span: Any) -> Dict[str, Any]:
    ctx = span.get_span_context()
    attrs = dict(span.attributes or {})
    return {
        "name": span.name,
        "trace_id": format(ctx.trace_id, "032x"),
        "span_id": format(ctx.span_id, "016x"),
        "parent_span_id": format(span.parent.span_id, "016x") if span.parent else None,
        "kind": attrs.get("gen_ai.span.kind", "UNKNOWN"),
        "status": span.status.status_code.name,
        "duration_ms": round((span.end_time - span.start_time) / 1_000_000, 3)
        if span.end_time and span.start_time
        else 0.0,
        "attributes": {
            k: v
            for k, v in attrs.items()
            if k
            in {
                "gen_ai.span.kind",
                "sach_bol.action",
                "sach_bol.facts_used",
                "sach_bol.eval.score",
                "sach_bol.eval.passed",
                "sach_bol.eval.total",
                "sach_bol.future_agi.ran",
                "sach_bol.future_agi.passed",
                "sach_bol.future_agi.metrics_passed",
                "sach_bol.future_agi.metrics_total",
            }
        },
    }


def recent_traces(limit: int = 50) -> Dict[str, Any]:
    st = _init_tracer()
    status = tracing_status()
    if not st["enabled"] or st["exporter"] is None:
        return {**status, "span_count": 0, "spans": []}
    spans = [_format_span(s) for s in st["exporter"].get_finished_spans()[-limit:]]
    return {**status, "span_count": len(spans), "spans": spans}


def clear_traces() -> None:
    st = _init_tracer()
    if st["exporter"] is not None:
        st["exporter"].clear()


def trace_ask(
    message: str,
    agent_fn: Callable[[str], Dict[str, Any]],
    eval_fn: Callable[[str, str], Dict[str, Any]],
) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """Run one support turn + evaluation under Future AGI OpenTelemetry spans."""
    st = _init_tracer()
    if not st["enabled"] or st["tracer"] is None:
        result = agent_fn(message)
        evaluation = eval_fn(result["answer"], result["action"])
        return result, evaluation, {"enabled": False, "mode": "disabled", "reason": st["reason"]}

    tracer = st["tracer"]
    SA = st["span_attrs"]
    agent_kind = st["span_kind_agent"]
    eval_kind = st["span_kind_evaluator"]

    with tracer.start_as_current_span("sach_bol.agent") as agent_span:
        agent_span.set_attribute(SA.GEN_AI_SPAN_KIND, agent_kind)
        agent_span.set_attribute(SA.INPUT_VALUE, str(message or "")[:500])

        result = agent_fn(message)
        agent_span.set_attribute(SA.OUTPUT_VALUE, result["answer"][:500])
        agent_span.set_attribute("sach_bol.action", result["action"])
        agent_span.set_attribute("sach_bol.facts_used", json.dumps(result["facts_used"]))

        with tracer.start_as_current_span("sach_bol.evaluate") as eval_span:
            eval_span.set_attribute(SA.GEN_AI_SPAN_KIND, eval_kind)
            eval_span.set_attribute(SA.INPUT_VALUE, result["answer"][:500])

            evaluation = eval_fn(result["answer"], result["action"])
            fa = evaluation["future_agi_local"]
            eval_span.set_attribute("sach_bol.eval.score", float(evaluation["score"]))
            eval_span.set_attribute("sach_bol.eval.passed", int(evaluation["passed"]))
            eval_span.set_attribute("sach_bol.eval.total", int(evaluation["total"]))
            eval_span.set_attribute("sach_bol.future_agi.ran", bool(fa["ran"]))
            eval_span.set_attribute("sach_bol.future_agi.passed", bool(fa.get("passed", False)))
            eval_span.set_attribute("sach_bol.future_agi.metrics_passed", int(fa.get("passed_count", 0)))
            eval_span.set_attribute("sach_bol.future_agi.metrics_total", int(fa.get("total_count", 0)))
            eval_span.set_attribute(
                SA.OUTPUT_VALUE,
                f"{evaluation['passed']}/{evaluation['total']} local; "
                f"future_agi={fa.get('passed_count', 0)}/{fa.get('total_count', 0)} ran={fa['ran']}",
            )

        ctx = agent_span.get_span_context()
        trace_info = {
            "enabled": True,
            "mode": st["mode"],
            "exporter": "otlp_cloud" if st["mode"] == "cloud_otel" else "in_memory",
            "trace_id": format(ctx.trace_id, "032x"),
            "agent_span_id": format(ctx.span_id, "016x"),
            "span_names": ["sach_bol.agent", "sach_bol.evaluate"],
        }
    return result, evaluation, trace_info
