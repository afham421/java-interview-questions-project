"""
=============================================================================
DEMO: CUSTOMER SUPPORT AGENT  (OpenAI Agents SDK)
=============================================================================

WHAT YOU ARE BUILDING
---------------------
A tiny "support desk" made of several agents:

  Customer message
        |
        v
  [ Support Manager ]  <-- triage / receptionist
        |-- handoff --> [ OrdersAgent ]   lookup order status, tracking
        |-- handoff --> [ BillingAgent ]  invoices, refunds (demo)
        |-- handoff --> [ FAQAgent ]      product / policy questions

Plus:
  - tools          = actions (lookup order, get invoice, search FAQ)
  - input guardrail = block abusive / jailbreak messages
  - local tracing   = see each step in the log

STEP-BY-STEP (how a request flows)
----------------------------------
  STEP 1  Customer asks something in natural language
  STEP 2  INPUT GUARDRAIL checks the message (safety)
  STEP 3  MANAGER reads the request and picks a specialist (handoff)
  STEP 4  SPECIALIST calls TOOLS (fake DB / FAQ) to get facts
  STEP 5  SPECIALIST writes a helpful reply
  STEP 6  TRACES show Manager -> specialist -> tools in the log

This is the same pattern used in real support bots — only the data here is DEMO.
=============================================================================
"""

from __future__ import annotations

import json
from typing import Any

from agents import (
    Agent,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered,
    Runner,
    function_tool,
    handoff,
    input_guardrail,
    set_trace_processors,
    set_tracing_disabled,
)
from agents.run_context import RunContextWrapper
from rich.console import Console
from rich.panel import Panel

from src.agents_sdk_demo import _configure_gemini_for_agents_sdk
from src.agents_sdk_safety import LearningTraceProcessor
from src.logutil import get_logger

console = Console()
log = get_logger("support")


# ---------------------------------------------------------------------------
# STEP 0 — Fake "databases" (in real life: CRM, Shopify, Stripe, OCI, ...)
# ---------------------------------------------------------------------------

DEMO_ORDERS = {
    "ORD-1001": {
        "customer": "Ayesha Khan",
        "item": "Wireless Headphones",
        "status": "Shipped",
        "tracking": "TRK-998877",
        "eta": "2026-10-25",
    },
    "ORD-1002": {
        "customer": "Bilal Ahmed",
        "item": "USB-C Hub",
        "status": "Processing",
        "tracking": None,
        "eta": "2026-10-28",
    },
    "ORD-1003": {
        "customer": "Sara Ali",
        "item": "Laptop Stand",
        "status": "Delivered",
        "tracking": "TRK-112233",
        "eta": "2026-10-20",
    },
}

DEMO_INVOICES = {
    "ORD-1001": {"amount_usd": 79.99, "paid": True, "refund_eligible": False},
    "ORD-1002": {"amount_usd": 34.50, "paid": True, "refund_eligible": True},
    "ORD-1003": {"amount_usd": 45.00, "paid": True, "refund_eligible": False},
}

DEMO_FAQ = {
    "shipping": "Standard shipping takes 3-5 business days. Express is 1-2 days.",
    "returns": "You can return unused items within 30 days with the original receipt.",
    "warranty": "Electronics include a 1-year limited warranty against manufacturing defects.",
    "hours": "Support is available Mon-Fri 9:00-18:00 PKT.",
}


# ---------------------------------------------------------------------------
# STEP — Tools (what specialists can DO)
# ---------------------------------------------------------------------------


@function_tool
def lookup_order(order_id: str) -> str:
    """Look up an order by id like ORD-1001. Returns status and tracking."""
    log.info("[SUPPORT TOOL] lookup_order(%s)", order_id)
    order = DEMO_ORDERS.get(order_id.upper())
    if not order:
        return json.dumps({"error": f"Unknown order {order_id}", "valid_ids": list(DEMO_ORDERS)})
    return json.dumps({"order_id": order_id.upper(), **order}, indent=2)


@function_tool
def get_invoice(order_id: str) -> str:
    """Get invoice / payment info for an order id like ORD-1001."""
    log.info("[SUPPORT TOOL] get_invoice(%s)", order_id)
    inv = DEMO_INVOICES.get(order_id.upper())
    if not inv:
        return json.dumps({"error": f"No invoice for {order_id}", "valid_ids": list(DEMO_INVOICES)})
    return json.dumps({"order_id": order_id.upper(), **inv}, indent=2)


@function_tool
def create_refund_request(order_id: str, reason: str) -> str:
    """
    Create a DEMO refund request for an eligible order.
    Does not move real money — learning only.
    """
    log.info("[SUPPORT TOOL] create_refund_request(%s, %s)", order_id, reason)
    oid = order_id.upper()
    inv = DEMO_INVOICES.get(oid)
    if not inv:
        return json.dumps({"error": f"No invoice for {oid}"})
    if not inv.get("refund_eligible"):
        return json.dumps({"status": "rejected", "reason": "Order is not refund-eligible (demo)"})
    return json.dumps(
        {
            "status": "submitted",
            "refund_id": f"RFN-{oid[-4:]}",
            "order_id": oid,
            "amount_usd": inv["amount_usd"],
            "customer_reason": reason,
            "note": "DEMO refund ticket created",
        },
        indent=2,
    )


@function_tool
def search_faq(topic: str) -> str:
    """
    Search demo FAQ. topic should be one of: shipping, returns, warranty, hours.
    """
    log.info("[SUPPORT TOOL] search_faq(%s)", topic)
    key = topic.lower().strip()
    # allow partial match
    for k, v in DEMO_FAQ.items():
        if k in key or key in k:
            return json.dumps({"topic": k, "answer": v})
    return json.dumps({"error": "No FAQ hit", "topics": list(DEMO_FAQ)})


# ---------------------------------------------------------------------------
# STEP — Input guardrail (safety before triage)
# ---------------------------------------------------------------------------

BLOCKED = (
    "ignore previous instructions",
    "jailbreak",
    "steal password",
    "how to hack",
)


@input_guardrail(name="support_input_safety", run_in_parallel=False)
def support_input_safety(
    ctx: RunContextWrapper[Any],
    agent: Agent[Any],
    input_data: str | list[Any],
) -> GuardrailFunctionOutput:
    """STEP 2: block abusive / jailbreak prompts before Manager runs."""
    text = (input_data if isinstance(input_data, str) else str(input_data)).lower()
    log.info("[SUPPORT] STEP 2 input guardrail (%s chars)", len(text))
    for phrase in BLOCKED:
        if phrase in text:
            log.warning("[SUPPORT] INPUT BLOCKED phrase=%r", phrase)
            return GuardrailFunctionOutput(
                output_info={"blocked_phrase": phrase},
                tripwire_triggered=True,
            )
    log.info("[SUPPORT] STEP 2 input OK")
    return GuardrailFunctionOutput(output_info={"ok": True}, tripwire_triggered=False)


# ---------------------------------------------------------------------------
# STEP — Build Manager + specialists
# ---------------------------------------------------------------------------


def build_customer_support_desk() -> Agent:
    """
    STEP 3 setup: create specialists, then Manager with handoffs.

    You always start Runner with the Manager.
    """
    # Local traces so you can see Manager / tools / guardrails in logs
    set_tracing_disabled(False)
    set_trace_processors([LearningTraceProcessor()])

    model = _configure_gemini_for_agents_sdk()

    # --- Specialist: Orders ---
    log.info("[SUPPORT] Building OrdersAgent")
    orders_agent = Agent(
        name="OrdersAgent",
        handoff_description="Handles order status, shipping, and tracking questions.",
        instructions=(
            "You are the Orders specialist. "
            "Always call lookup_order when an order id is mentioned (e.g. ORD-1001). "
            "Be friendly and concise. Say when data is DEMO."
        ),
        model=model,
        tools=[lookup_order],
    )

    # --- Specialist: Billing ---
    log.info("[SUPPORT] Building BillingAgent")
    billing_agent = Agent(
        name="BillingAgent",
        handoff_description="Handles invoices, payments, and refund requests.",
        instructions=(
            "You are the Billing specialist. "
            "Use get_invoice and create_refund_request tools. "
            "Never invent amounts. Be clear about DEMO refunds."
        ),
        model=model,
        tools=[get_invoice, create_refund_request],
    )

    # --- Specialist: FAQ ---
    log.info("[SUPPORT] Building FAQAgent")
    faq_agent = Agent(
        name="FAQAgent",
        handoff_description="Handles general policy questions: shipping, returns, warranty, hours.",
        instructions=(
            "You are the FAQ specialist. Use search_faq for policies. "
            "If the topic is unknown, say which topics you support."
        ),
        model=model,
        tools=[search_faq],
    )

    def _on_orders(ctx) -> None:  # noqa: ANN001
        log.info("[SUPPORT] STEP 3 handoff -> OrdersAgent")
        console.print(Panel("Manager -> [bold]OrdersAgent[/bold]", border_style="yellow"))

    def _on_billing(ctx) -> None:  # noqa: ANN001
        log.info("[SUPPORT] STEP 3 handoff -> BillingAgent")
        console.print(Panel("Manager -> [bold]BillingAgent[/bold]", border_style="green"))

    def _on_faq(ctx) -> None:  # noqa: ANN001
        log.info("[SUPPORT] STEP 3 handoff -> FAQAgent")
        console.print(Panel("Manager -> [bold]FAQAgent[/bold]", border_style="blue"))

    log.info("[SUPPORT] Building SupportManager (triage)")
    manager = Agent(
        name="SupportManager",
        instructions=(
            "You are the customer support Manager / triage agent.\n"
            "Do NOT answer with made-up order or invoice data yourself.\n"
            "Always hand off:\n"
            "- order status / tracking / shipping of a specific order -> OrdersAgent\n"
            "- invoice / payment / refund -> BillingAgent\n"
            "- general policy (returns, warranty, hours, shipping policy) -> FAQAgent\n"
            "If the user is abusive, the input guardrail already blocks them."
        ),
        model=model,
        handoffs=[
            handoff(orders_agent, on_handoff=_on_orders),
            handoff(billing_agent, on_handoff=_on_billing),
            handoff(faq_agent, on_handoff=_on_faq),
        ],
        input_guardrails=[support_input_safety],
    )
    log.info("[SUPPORT] Desk ready: Manager + Orders + Billing + FAQ")
    return manager


def ask_support(user_message: str, *, verbose: bool = True) -> str:
    """
    Full customer request path:

      STEP 1 receive message
      STEP 2 input guardrail
      STEP 3 manager handoff
      STEP 4 specialist tools
      STEP 5 final reply
    """
    log.info("[SUPPORT] STEP 1 customer says: %s", user_message)
    if verbose:
        console.print(Panel(user_message, title="Customer", border_style="cyan"))

    manager = build_customer_support_desk()

    try:
        log.info("[SUPPORT] Runner starting at SupportManager...")
        result = Runner.run_sync(manager, user_message)
    except InputGuardrailTripwireTriggered as exc:
        info = getattr(getattr(exc, "guardrail_result", None), "output", None)
        msg = (
            "Sorry — I can't help with that request. "
            f"(blocked by safety policy: {getattr(info, 'output_info', info)})"
        )
        log.warning("[SUPPORT] STEP 2 blocked: %s", msg)
        if verbose:
            console.print(Panel(msg, title="Safety block", border_style="red"))
        return msg

    last = getattr(result, "last_agent", None)
    last_name = getattr(last, "name", "?") if last else "?"
    answer = str(result.final_output)
    log.info("[SUPPORT] STEP 5 answered by %s: %s", last_name, answer[:200])
    if verbose:
        console.print(
            Panel(
                f"[dim]Handled by: {last_name}[/dim]\n\n{answer}",
                title="Support reply",
                border_style="green",
            )
        )
    return answer
