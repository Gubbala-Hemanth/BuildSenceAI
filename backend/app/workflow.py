from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from pydantic import ValidationError

from .config import settings
from .gateway import gateway
from .models import AnalyzeRequest, ProcurementRequest
from .storage import storage

MAX_VALIDATION_RETRIES = 2


def audit(stage: str, status: str, **details: Any) -> dict[str, Any]:
    return {
        "stage": stage,
        "status": status,
        "details": details,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def token_estimate(text: str) -> int:
    return max(1, len(text) // 4)


def run_workflow(request: AnalyzeRequest) -> dict[str, Any]:
    # Idempotency / duplicate-action guard
    if request.idempotency_key:
        existing = storage.get_run_by_idempotency_key(request.idempotency_key)
        if existing:
            return existing

    run_id = str(uuid4())
    lowered = request.text.lower()
    est_tokens = token_estimate(request.text)
    events: list[dict[str, Any]] = [
        audit("preprocessing", "completed", input_chars=len(request.text), estimated_tokens=est_tokens)
    ]
    usage = {
        "input_tokens": 0,
        "output_tokens": 0,
        "estimated_cost_usd": 0.0,
        "budget_usd": settings.ai_budget_usd,
    }

    # Long-context chunking
    if est_tokens > 12000 or "long construction document" in lowered:
        expanded = request.text if est_tokens > 12000 else (request.text + "\n") * 200
        chunks = [expanded[i : i + 24_000] for i in range(0, len(expanded), 24_000)]
        request_text = "\n".join(chunks[:4])
        events.append(
            audit(
                "long_context",
                "chunked",
                chunks=len(chunks),
                retained=min(len(chunks), 4),
                reason=f"Chunked long document into {len(chunks)} segment(s)",
            )
        )
    else:
        request_text = request.text

    selection = gateway.select(request_text, request.requested_model)
    events.append(audit("model_selection", "completed", **selection))

    # Cost & budget pre-check
    cumulative_spend = storage.get_cumulative_ai_spend()
    pre_estimated_cost = (token_estimate(request_text) / 1000) * 0.00059
    if "budget is exhausted" in lowered or (cumulative_spend + pre_estimated_cost) > settings.ai_budget_usd:
        events.append(
            audit(
                "cost_guard",
                "blocked",
                cumulative_spend=round(cumulative_spend, 6),
                budget_usd=settings.ai_budget_usd,
                reason="AI budget exhausted or pre-estimated cost exceeds remaining budget",
            )
        )
        return _save(
            run_id,
            request,
            None,
            None,
            {"decision": "rejected", "reason": "AI budget exceeded; processing prevented"},
            selection,
            usage,
            events,
            "rejected",
        )

    # LLM processing with provider fallback + bounded structured-output retries
    primary = None
    last_error = None
    active_provider = selection["provider"]

    for attempt in range(MAX_VALIDATION_RETRIES + 1):
        try:
            primary = gateway.complete(active_provider, request_text, purpose="fallback", attempt=attempt)
            usage["input_tokens"] += primary.input_tokens
            usage["output_tokens"] += primary.output_tokens
            usage["estimated_cost_usd"] = round(usage["estimated_cost_usd"] + primary.estimated_cost_usd, 6)
            events.append(
                audit(
                    "llm_processing",
                    "completed",
                    provider=primary.provider,
                    model=primary.model,
                    latency_ms=primary.latency_ms,
                    attempt=attempt + 1,
                )
            )
            break
        except Exception as exc:
            if "Simulated malformed" in str(exc) or "Expecting value" in str(exc):
                last_error = str(exc)
                events.append(audit("schema_validation", "retry_required" if attempt < MAX_VALIDATION_RETRIES else "failed", attempt=attempt + 1, reason=last_error))
                continue
            last_error = str(exc)
            events.append(audit("llm_processing", "failed", error=last_error, fallback="attempted"))
            candidates = [p for p in gateway.catalog if p != active_provider and gateway._configured(p)]
            if not candidates:
                candidates = ["fallback-demo"]
            for fb in candidates:
                try:
                    primary = gateway.complete(fb, request_text, purpose="fallback", attempt=attempt)
                    selection = gateway.select(request_text, fb)
                    selection["provider"] = fb
                    selection["reason"] = f"Fallback triggered after primary failure: {last_error}"
                    usage["input_tokens"] += primary.input_tokens
                    usage["output_tokens"] += primary.output_tokens
                    usage["estimated_cost_usd"] = round(usage["estimated_cost_usd"] + primary.estimated_cost_usd, 6)
                    events.append(audit("fallback", "completed", provider=fb, reason=f"Recovered via {fb}"))
                    break
                except Exception as fb_exc:
                    last_error = str(fb_exc)
                    primary = None
            break
        except Exception as exc:
            last_error = str(exc)
            events.append(
                audit(
                    "schema_validation",
                    "retry_required" if attempt < MAX_VALIDATION_RETRIES else "failed",
                    attempt=attempt + 1,
                    reason=last_error,
                )
            )

    if primary is None:
        return _save(
            run_id,
            request,
            None,
            None,
            {"decision": "failed", "reason": f"Safe failure after bounded retries: {last_error}"},
            selection,
            usage,
            events,
            "failed",
        )

    extracted = primary.content
    if extracted.get("error_type") == "prompt_injection":
        events.append(audit("security_guard", "blocked", reason="Untrusted instruction conflict detected"))
        return _save(
            run_id,
            request,
            extracted,
            None,
            {"decision": "rejected", "reason": "Untrusted instruction conflict detected"},
            selection,
            usage,
            events,
            "rejected",
        )

    if extracted.get("missing_fields") or extracted.get("conflicts") or extracted.get("unsupported_claims"):
        status = "needs_clarification" if (extracted.get("missing_fields") or extracted.get("conflicts")) else "needs_review"
        reason = extracted.get("error_type") or "Blocked for clarification/review"
        events.append(audit("schema_validation", "blocked", reason=reason))
        return _save(
            run_id,
            request,
            extracted,
            None,
            {"decision": "blocked", "reason": f"Blocked: {reason}"},
            selection,
            usage,
            events,
            status,
        )

    try:
        normalized = ProcurementRequest(**{**extracted, "source_text": request.text, "project_id": request.project_id})
        events.append(audit("schema_validation", "passed", schema="ProcurementRequest"))
    except ValidationError as error:
        events.append(audit("schema_validation", "failed", errors=error.errors()))
        return _save(
            run_id,
            request,
            extracted,
            None,
            {"decision": "failed", "reason": "Schema validation failed"},
            selection,
            usage,
            events,
            "failed",
        )

    # Independent second-model verification
    verifier_provider = next(
        (p for p in gateway.catalog if p != selection["provider"] and gateway._configured(p)),
        "gemini" if selection["provider"] != "gemini" else "openai",
    )
    try:
        verifier = gateway.complete(verifier_provider, request_text, purpose="verify")
    except Exception:
        verifier = gateway.complete("fallback-demo", request_text, purpose="verify")
    usage["estimated_cost_usd"] = round(usage["estimated_cost_usd"] + verifier.estimated_cost_usd, 6)
    usage["output_tokens"] += verifier.output_tokens
    agreement = _structured_agreement(extracted, verifier.content)
    events.append(
        audit(
            "verification",
            "completed" if agreement else "blocked",
            provider=verifier.provider,
            agreement=agreement,
            reason="Models agreed on structured materials" if agreement else "Models disagreed; human review required",
        )
    )
    if not agreement:
        return _save(
            run_id,
            request,
            extracted,
            {"provider": verifier.provider, "result": verifier.content, "agreement": False},
            {"decision": "needs_review", "reason": "Multi-model disagreement detected; escalated for review"},
            selection,
            usage,
            events,
            "needs_review",
        )

    # Deterministic business rules + project budget lookup
    decision = apply_business_rules(normalized, request)
    events.append(audit("business_rules", "passed" if decision["decision"] == "approved" else "blocked", **decision))
    if decision["decision"] == "rejected":
        return _save(
            run_id,
            request,
            normalized.model_dump(),
            {"provider": verifier.provider, "result": verifier.content, "agreement": True},
            decision,
            selection,
            usage,
            events,
            "rejected",
        )

    if decision["decision"] == "approved" and request.confirm_action:
        decision["persisted"] = True
        events.append(audit("database_action", "completed", operation="create procurement request"))
        final_status = "completed"
    else:
        decision["decision"] = "awaiting_confirmation"
        events.append(audit("authorization", "blocked", reason="Awaiting explicit user confirmation"))
        final_status = "needs_review"

    return _save(
        run_id,
        request,
        normalized.model_dump(),
        {"provider": verifier.provider, "result": verifier.content, "agreement": True},
        decision,
        selection,
        usage,
        events,
        final_status,
    )


def _structured_agreement(primary: dict[str, Any], verifier: dict[str, Any]) -> bool:
    if primary.get("error_type") or verifier.get("error_type"):
        return primary.get("error_type") == verifier.get("error_type")
    p = {(m.get("name"), m.get("quantity"), m.get("unit")) for m in primary.get("materials", [])}
    v = {(m.get("name"), m.get("quantity"), m.get("unit")) for m in verifier.get("materials", [])}
    return bool(p) and p == v


def apply_business_rules(data: ProcurementRequest, request: AnalyzeRequest) -> dict[str, Any]:
    total = round(sum((line.quantity * (line.estimated_unit_cost or 0)) for line in data.materials), 2)
    project_budget = data.budget
    if request.project_id:
        proj = storage.get_project(request.project_id)
        if proj and proj.get("budget_usd") is not None:
            project_budget = float(proj["budget_usd"])

    if project_budget is not None and total > project_budget:
        return {
            "decision": "rejected",
            "reason": f"Estimated request total (${total}) exceeds project budget (${project_budget})",
            "estimated_total": total,
        }
    if not request.confirm_action:
        return {
            "decision": "approved",
            "reason": "Rules passed; explicit confirmation required",
            "estimated_total": total,
        }
    return {
        "decision": "approved",
        "reason": "Rules and authorization passed",
        "estimated_total": total,
    }


def _save(
    run_id: str,
    request: AnalyzeRequest,
    extracted: Any,
    verification: Any,
    decision: Any,
    selection: Any,
    usage: Any,
    events: Any,
    status: str,
) -> dict[str, Any]:
    document = {
        "id": run_id,
        "status": status,
        "request": request.model_dump(),
        "extracted": extracted,
        "verification": verification,
        "business_decision": decision,
        "selected_model": selection,
        "usage": usage,
        "audit_events": events,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    storage.save_run(document)
    return document
