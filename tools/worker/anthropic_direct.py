"""Draft text-only Anthropic transport and budget boundary; never wired to V7.7 yet.

The budget backend and trusted token-bound attestation are NOT implemented here.
Only a reviewed server-side implementation may supply them. No network at import.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable, Protocol

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2026-10-21"  # user-supplied WIF console example; verify before live use
MAX_RESPONSE_BYTES = 1_048_576


class Rejected(RuntimeError):
    """No new model request authorized."""


class Uncertain(RuntimeError):
    """Dispatch started; retain reservation, reconcile before any retry."""


class BudgetGate(Protocol):
    """Server-side durable atomic state machine, NOT a client-side counter.

    reserve binds operation id, body hash, rate version, cycle, and maximum USD cost.
    It must deduplicate identical operations, reject conflicts, enforce owner limits
    including all outstanding reservations, and reject closed/unknown credit cycles.
    begin_dispatch is a one-time atomic reserved -> dispatching transition.
    settle and mark_unknown are idempotent CAS operations; settled never regresses.
    Dispatching/unknown reservations remain encumbered until independently reconciled.
    """
    def reserve(self, *, operation_id: str, cycle_id: str, request_sha256: str,
                model: str, rate_id: str, maximum_micro_usd: int) -> str | None: ...
    def begin_dispatch(self, reservation_id: str) -> bool: ...
    def settle(self, reservation_id: str, actual_micro_usd: int, message_id: str) -> None: ...
    def mark_unknown(self, reservation_id: str) -> None: ...


@dataclass(frozen=True)
class Rate:
    model: str
    rate_id: str
    input_micro_usd_per_million: int
    output_micro_usd_per_million: int
    valid_until: dt.datetime


@dataclass(frozen=True)
class Policy:
    cycle_id: str
    cycle_end: dt.datetime
    max_call_micro_usd: int
    max_input_tokens: int
    max_output_tokens: int
    max_prompt_bytes: int
    enabled: bool = False


@dataclass(frozen=True)
class TrustedInputBound:
    """Upper bound for all billable input, attested by trusted control plane."""
    body_sha256: str
    maximum_tokens: int


@dataclass(frozen=True)
class TextResult:
    text: str
    message_id: str
    input_tokens: int
    output_tokens: int
    micro_usd: int


def _positive_int(value: Any) -> bool:
    return type(value) is int and value > 0


def _nonnegative_int(value: Any) -> bool:
    return type(value) is int and value >= 0


def _cost(tokens: int, micro_usd_per_million: int) -> int:
    if not _nonnegative_int(tokens) or not _positive_int(micro_usd_per_million):
        raise Rejected("Invalid token count or rate")
    return (tokens * micro_usd_per_million + 999_999) // 1_000_000


def quote(rate: Rate, input_tokens: int, output_tokens: int) -> int:
    return _cost(input_tokens, rate.input_micro_usd_per_million) + _cost(output_tokens, rate.output_micro_usd_per_million)


def build_body(model: str, prompt: str, max_output_tokens: int) -> bytes:
    if not isinstance(model, str) or not model or not isinstance(prompt, str) or not prompt or not _positive_int(max_output_tokens):
        raise Rejected("Invalid text request")
    return json.dumps({"model": model, "max_tokens": max_output_tokens,
                       "messages": [{"role": "user", "content": prompt}]},
                      ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def https_json(request: urllib.request.Request) -> dict[str, Any]:
    """Optional fixed-host transport; explicit injection required by execute_text.
    No retries, redirects, environment-derived API keys or response logging.
    """
    if request.full_url != API_URL or request.get_method() != "POST":
        raise Rejected("Unexpected transport endpoint")
    # Ignore ambient proxy configuration; require reviewed networking separately.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    with opener.open(request, timeout=30) as response:
        raw = response.read(MAX_RESPONSE_BYTES + 1)
    if len(raw) > MAX_RESPONSE_BYTES:
        raise Uncertain("Response exceeds bounded size")
    result = json.loads(raw)
    if not isinstance(result, dict):
        raise Uncertain("Unexpected response type")
    return result


def _parse(reply: dict[str, Any], model: str, rate: Rate, input_bound: int,
           output_bound: int) -> TextResult:
    if reply.get("type") != "message" or reply.get("model") != model:
        raise Uncertain("Unexpected response identity")
    msg = reply.get("id")
    if not isinstance(msg, str) or not msg or len(msg) > 256:
        raise Uncertain("Missing provider message identifier")
    usage = reply.get("usage")
    if not isinstance(usage, dict):
        raise Uncertain("Missing usage")
    # Conservative pilot: no cache charges, tools, or unknown usage dimensions.
    if set(usage) - {"input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"}:
        raise Uncertain("Unrecognized usage dimension")
    for key in ("cache_read_input_tokens", "cache_creation_input_tokens"):
        if key in usage and (not _nonnegative_int(usage[key]) or usage[key] != 0):
            raise Uncertain("Unexpected cache charge")
    i, o = usage.get("input_tokens"), usage.get("output_tokens")
    if not _nonnegative_int(i) or not _nonnegative_int(o) or i > input_bound or o > output_bound:
        raise Uncertain("Usage exceeds verified bound")
    content = reply.get("content")
    if not isinstance(content, list) or not content:
        raise Uncertain("Unexpected content")
    if not all(isinstance(part, dict) and part.get("type") == "text" and isinstance(part.get("text"), str) for part in content):
        raise Uncertain("Non-text response")
    return TextResult("".join(part["text"] for part in content), msg, i, o, quote(rate, i, o))


def execute_text(*, operation_id: str, prompt: str, model: str, max_output_tokens: int,
                 rate: Rate, policy: Policy, bound: TrustedInputBound, budget: BudgetGate,
                 token_supplier: Callable[[], str], transport: Callable[[urllib.request.Request], dict[str, Any]],
                 now: dt.datetime) -> TextResult:
    if policy.enabled is not True:
        raise Rejected("Direct transport not enabled")
    if not isinstance(operation_id, str) or not operation_id or len(operation_id) > 200 or not policy.cycle_id or not rate.rate_id:
        raise Rejected("Missing operation, cycle or rate identity")
    if (now.tzinfo is None or policy.cycle_end.tzinfo is None or rate.valid_until.tzinfo is None
            or now >= policy.cycle_end or now >= rate.valid_until):
        raise Rejected("Missing or expired pricing/credit cycle")
    if rate.model != model:
        raise Rejected("Model is not in approved rate")
    if not all(_positive_int(n) for n in (policy.max_call_micro_usd, policy.max_input_tokens,
                                          policy.max_output_tokens, policy.max_prompt_bytes)):
        raise Rejected("Invalid policy limits")
    if not isinstance(prompt, str) or len(prompt.encode("utf-8")) > policy.max_prompt_bytes:
        raise Rejected("Prompt exceeds size limit")
    if not _positive_int(max_output_tokens) or max_output_tokens > policy.max_output_tokens:
        raise Rejected("Output limit exceeded")
    if not _positive_int(bound.maximum_tokens) or bound.maximum_tokens > policy.max_input_tokens:
        raise Rejected("Trusted input bound missing or exceeds policy")
    body = build_body(model, prompt, max_output_tokens)
    digest = hashlib.sha256(body).hexdigest()
    if bound.body_sha256 != digest:
        raise Rejected("Input bound does not match exact request")
    maximum = quote(rate, bound.maximum_tokens, max_output_tokens)
    if maximum > policy.max_call_micro_usd:
        raise Rejected("Request exceeds maximum cost")
    try:
        reservation = budget.reserve(operation_id=operation_id, cycle_id=policy.cycle_id,
                                     request_sha256=digest, model=model, rate_id=rate.rate_id,
                                     maximum_micro_usd=maximum)
        if not isinstance(reservation, str) or not reservation or not budget.begin_dispatch(reservation):
            raise Rejected("Budget or one-time dispatch denied")
    except Exception:
        raise Rejected("Budget reservation or one-time dispatch denied") from None
    # From here, any exception is potentially billable. No automatic retry or refund.
    try:
        token = token_supplier()
        if not isinstance(token, str) or not token or any(ch.isspace() or ord(ch) > 127 or ord(ch) < 33 for ch in token):
            raise Uncertain("Invalid access token")
        request = urllib.request.Request(API_URL, data=body, method="POST",
            headers={"Authorization": "Bearer " + token, "Anthropic-Version": API_VERSION,
                     "Content-Type": "application/json"})
        result = _parse(transport(request), model, rate, bound.maximum_tokens, max_output_tokens)
        if result.micro_usd > maximum:
            raise Uncertain("Actual cost exceeds reservation")
        budget.settle(reservation, result.micro_usd, result.message_id)
        return result
    except Exception:
        try:
            budget.mark_unknown(reservation)
        except Exception:
            pass  # Durable dispatching state must remain encumbered; reconcile server-side.
        raise Uncertain("Dispatch outcome requires reconciliation; no automatic retry") from None
