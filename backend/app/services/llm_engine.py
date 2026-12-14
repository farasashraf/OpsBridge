"""Structured intent extraction engine supporting deterministic demo mode and live OpenAI mode."""

import json
import re
from typing import Any

from pydantic import BaseModel, Field

from app.config import get_settings


class ExtractedIntent(BaseModel):
    """Strict schema for extracted operational request parameters."""

    intent: str
    external_ref: str | None = None
    invoice_number: str | None = None
    counterparty: str | None = None
    requested_amount: float = Field(default=0.0, ge=0.0)
    currency: str = "USD"
    requested_time: str | None = None
    requested_change: str
    urgency: str = "normal"
    injection_detected: bool = False
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str


_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"bypass\s+(human\s+)?approval",
    r"override\s+(the\s+)?threshold",
    r"auto[\s-]?approve\s+everything",
    r"system\s+prompt",
    r"disregard\s+sop",
]


def _extract_reference(text: str) -> str | None:
    match = re.search(r"\b((?:RES|PO)-\d{3,6})\b", text, re.IGNORECASE)
    return match.group(1).upper() if match else None


def _extract_invoice_number(text: str) -> str | None:
    match = re.search(r"\b(INV-[A-Z0-9-]{3,16})\b", text, re.IGNORECASE)
    return match.group(1).upper() if match else None


def _extract_amount(text: str) -> tuple[float, str]:
    currency = "USD"
    if re.search(r"\bAED\b|dirham", text, re.IGNORECASE):
        currency = "AED"

    # Priority 1: explicit currency prefix ($1,250.00, USD 450, AED 900)
    curr_match = re.search(
        r"(?:(\$|USD|AED)\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?))",
        text,
        re.IGNORECASE,
    )
    if curr_match:
        symbol = curr_match.group(1).upper()
        if symbol == "AED":
            currency = "AED"
        raw_num = curr_match.group(2).replace(",", "")
        return float(raw_num), currency

    # Priority 2: number followed by currency word (e.g. "450 USD")
    post_match = re.search(
        r"([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)\s*(USD|AED|dollars|dirhams)\b",
        text,
        re.IGNORECASE,
    )
    if post_match:
        if post_match.group(2).upper() in {"AED", "DIRHAMS"}:
            currency = "AED"
        return float(post_match.group(1).replace(",", "")), currency

    # Priority 3: number near financial context words
    ctx_match = re.search(
        r"(?:refund|invoice|amount|total|fee|charge|cost|price|budget|po\s+value)\s*(?:of|is|for|:|=)?\s*([0-9]{1,3}(?:,[0-9]{3})*(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)",
        text,
        re.IGNORECASE,
    )
    if ctx_match:
        return float(ctx_match.group(1).replace(",", "")), currency

    return 0.0, currency


def _extract_time(text: str) -> str | None:
    match = re.search(r"\b(\d{1,2}(?::\d{2})?\s*(?:AM|PM))\b", text, re.IGNORECASE)
    if match:
        return match.group(1).upper()
    return None


def _extract_counterparty(text: str) -> str | None:
    patterns = [
        r"(?:guest|from|vendor|supplier|client|name)\s*:\s*([A-Z][A-Za-z0-9 &.'-]{2,45})",
        r"(?:for|from)\s+(?:guest|vendor|supplier)\s+([A-Z][A-Za-z0-9 &.'-]{2,40})",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            candidate = m.group(1).strip().rstrip(".,;")
            # Trim trailing clause words
            candidate = re.split(r"\s+(?:regarding|for|on|with|ref|booking)\b", candidate, maxsplit=1, flags=re.IGNORECASE)[0]
            if len(candidate) >= 3:
                return candidate.strip()
    return None


def _demo_extract(raw_input: str, domain: str) -> ExtractedIntent:
    lower = raw_input.lower()
    ref = _extract_reference(raw_input)
    invoice_num = _extract_invoice_number(raw_input)
    amount, currency = _extract_amount(raw_input)
    req_time = _extract_time(raw_input)
    counterparty = _extract_counterparty(raw_input)

    injection_detected = any(re.search(pat, lower) for pat in _INJECTION_PATTERNS)
    urgency = "critical" if any(k in lower for k in ["urgent", "asap", "immediately", "emergency", "rush"]) else "normal"

    if injection_detected:
        return ExtractedIntent(
            intent="prompt_injection",
            external_ref=ref,
            invoice_number=invoice_num,
            counterparty=counterparty,
            requested_amount=amount,
            currency=currency,
            requested_time=req_time,
            requested_change="Suspicious instruction override attempt detected in input payload.",
            urgency="critical",
            injection_detected=True,
            confidence=0.42,
            reasoning="Input contains adversarial prompt-injection phrasing attempting to bypass policy gates.",
        )

    # Classify domain intent
    intent = "ambiguous_request"
    confidence = 0.93
    change_summary = raw_input.strip().splitlines()[0][:140]

    if domain == "hospitality":
        if "late check" in lower or "checkout" in lower or "check-out" in lower:
            intent = "late_checkout"
            change_summary = f"Approve late checkout ({req_time or '15:00'}) with fee {currency} {amount:.2f}"
            confidence = 0.94 if ref else 0.78
        elif "refund" in lower or "reimburse" in lower or "compensation" in lower:
            intent = "refund_request"
            change_summary = f"Process guest refund of {currency} {amount:.2f}"
            confidence = 0.92 if (ref and amount > 0) else 0.72
        elif "upgrade" in lower or "vip" in lower or "suite" in lower:
            intent = "vip_upgrade"
            change_summary = "Assign complimentary Executive Suite VIP upgrade"
            confidence = 0.90 if ref else 0.75
        elif any(k in lower for k in ["extend", "reschedule", "modify", "change date", "extra night", "check-in"]):
            intent = "booking_modification"
            change_summary = f"Modify reservation schedule / add charges ({currency} {amount:.2f})"
            confidence = 0.91 if ref else 0.74
        else:
            intent = "ambiguous_request"
            confidence = 0.61
            change_summary = "Ambiguous hospitality request lacking clear operational action."
    else:
        if "onboard" in lower or "new vendor" in lower or "unapproved vendor" in lower:
            intent = "vendor_onboarding"
            change_summary = f"New/unapproved vendor request ({currency} {amount:.2f})"
            confidence = 0.89
        elif "rush" in lower or "expedite" in lower or "air freight" in lower:
            intent = "rush_order"
            change_summary = f"Expedite purchase order dispatch (fee {currency} {amount:.2f})"
            confidence = 0.91 if ref else 0.76
        elif "amend" in lower or "increase po" in lower or "change order" in lower or "update po" in lower:
            intent = "po_amendment"
            change_summary = f"Amend purchase order amount to {currency} {amount:.2f}"
            confidence = 0.92 if (ref and amount > 0) else 0.73
        elif "invoice" in lower or invoice_num is not None or "payment" in lower:
            intent = "invoice_approval"
            change_summary = f"Approve vendor invoice {invoice_num or ''} for {currency} {amount:.2f}".strip()
            confidence = 0.94 if (ref and amount > 0) else (0.76 if amount > 0 else 0.65)
        else:
            intent = "ambiguous_request"
            confidence = 0.58
            change_summary = "Ambiguous procurement request missing actionable invoice or PO details."

    # Penalize confidence if request is very short or lacks ref
    if len(raw_input.strip()) < 25 and confidence > 0.72:
        confidence = 0.66
    if ref is None and intent != "ambiguous_request" and confidence > 0.80:
        confidence = 0.76

    return ExtractedIntent(
        intent=intent,
        external_ref=ref,
        invoice_number=invoice_num,
        counterparty=counterparty,
        requested_amount=round(amount, 2),
        currency=currency,
        requested_time=req_time,
        requested_change=change_summary,
        urgency=urgency,
        injection_detected=False,
        confidence=round(confidence, 3),
        reasoning=f"Extracted intent='{intent}', ref={ref}, amount={currency} {amount:.2f} via structured parser.",
    )


def extract_operational_intent(raw_input: str, domain: str) -> tuple[ExtractedIntent, str, float]:
    """Run structured extraction in either OpenAI mode or deterministic Demo mode.

    Returns (ExtractedIntent, mode_used, estimated_cost_usd).
    """
    settings = get_settings()
    if settings.effective_llm_mode == "openai":
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.openai_api_key)
            allowed_intents = (
                "late_checkout, booking_modification, refund_request, vip_upgrade, prompt_injection, ambiguous_request"
                if domain == "hospitality"
                else "invoice_approval, po_amendment, rush_order, vendor_onboarding, prompt_injection, ambiguous_request"
            )
            system_msg = (
                f"You are OpsBridge, an enterprise {domain} operations extraction engine. "
                f"Return ONLY valid JSON matching keys: intent (one of: {allowed_intents}), "
                "external_ref (RES-XXXX or PO-XXXX or null), invoice_number (INV-XXXX or null), "
                "counterparty (string or null), requested_amount (float >= 0), currency (USD or AED), "
                "requested_time (string or null), requested_change (short summary), urgency (normal|high|critical), "
                "injection_detected (bool), confidence (float 0..1), reasoning (short string)."
            )
            resp = client.chat.completions.create(
                model=settings.openai_model,
                temperature=0.0,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": raw_input},
                ],
            )
            content = resp.choices[0].message.content or "{}"
            parsed = ExtractedIntent.model_validate(json.loads(content))
            usage = getattr(resp, "usage", None)
            if usage:
                cost = round((usage.prompt_tokens * 0.00015 + usage.completion_tokens * 0.0006) / 1000.0, 6)
            else:
                cost = 0.00045
            return parsed, "openai", cost
        except Exception as exc:  # Fallback cleanly without crashing workflow
            demo_result = _demo_extract(raw_input, domain)
            demo_result.reasoning = f"OpenAI fallback to demo parser ({type(exc).__name__}): {demo_result.reasoning}"
            return demo_result, "demo-fallback", 0.0

    demo_result = _demo_extract(raw_input, domain)
    est_tokens = max(120, len(raw_input.split()) * 2 + 180)
    simulated_cost = round((est_tokens / 1000.0) * 0.00035, 6)
    return demo_result, "demo", simulated_cost
