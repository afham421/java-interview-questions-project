"""
=============================================================================
PRIVATE AGENT FACTORY
=============================================================================

WHAT IS A "PRIVATE AGENT FACTORY"?
----------------------------------
A *factory* is code that **creates objects for you** from a recipe
(instead of copy-pasting Agent(...) everywhere).

A *private* agent means each created agent is scoped to one tenant /
department / customer:

  - private instructions  (who it is, what it may say)
  - private tools         (closures over THAT tenant's data only)
  - private guardrails    (same safety policy, applied per instance)

WHY ENTERPRISES USE THIS
------------------------
Without a factory:
  - You hard-code many Agent(...) blocks
  - Easy to leak Tenant A's orders into Tenant B's agent

With a factory:
  factory.create("support", tenant_id="acme")
  factory.create("support", tenant_id="globex")
  -> two agents, same *kind*, different *private data*

In OCI / Oracle courses this maps to:
  - separate Agent Endpoints or knowledge bases per business unit
  - or one ADK factory that wires tenant-specific tools/RAG

PATTERN
-------
  Blueprint (kind)  +  Tenant id  -->  Factory.create()  -->  Private Agent

  User message --> Runner.run_sync(private_agent, message)

STEPS IN THIS DEMO
------------------
  1) Register blueprints: support, hr
  2) Keep PRIVATE catalogs per tenant (acme / globex)
  3) Factory builds tools that can ONLY see that tenant's rows
  4) Run the same question for two tenants -> different answers
=============================================================================
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Literal

from agents import (
    Agent,
    GuardrailFunctionOutput,
    InputGuardrailTripwireTriggered,
    Runner,
    function_tool,
    input_guardrail,
)
from agents.run_context import RunContextWrapper
from rich.console import Console
from rich.panel import Panel

from src.agents_sdk_demo import _configure_gemini_for_agents_sdk
from src.logutil import get_logger

console = Console()
log = get_logger("factory")

AgentKind = Literal["support", "hr"]


# ---------------------------------------------------------------------------
# PRIVATE data per tenant (in real life: separate DB schemas / compartments)
# ---------------------------------------------------------------------------

TENANT_ORDERS: dict[str, dict[str, dict[str, Any]]] = {
    "acme": {
        "ORD-A1": {"item": "Acme Widget", "status": "Shipped", "customer": "Acme Buyer"},
        "ORD-A2": {"item": "Acme Gadget", "status": "Processing", "customer": "Acme Buyer"},
    },
    "globex": {
        "ORD-G9": {"item": "Globex Sensor", "status": "Delivered", "customer": "Globex Ops"},
    },
}

TENANT_HR: dict[str, dict[str, dict[str, Any]]] = {
    "acme": {
        "E-ACME-1": {"name": "Nadia", "role": "Engineer", "pto_days": 12},
    },
    "globex": {
        "E-GLOBEX-7": {"name": "Omar", "role": "Analyst", "pto_days": 8},
    },
}


# ---------------------------------------------------------------------------
# Blueprint = recipe for one *kind* of agent (not yet private)
# ---------------------------------------------------------------------------


@dataclass
class AgentBlueprint:
    kind: AgentKind
    description: str
    instructions_template: str
    # tool_builder(tenant_id) -> list of FunctionTools bound to that tenant
    tool_builder: Callable[[str], list[Any]]


# ---------------------------------------------------------------------------
# Build PRIVATE tools (closures capture tenant_id — other tenants invisible)
# ---------------------------------------------------------------------------


def _support_tools_for(tenant_id: str) -> list[Any]:
    """Orders tools that can only read TENANT_ORDERS[tenant_id]."""
    catalog = TENANT_ORDERS.get(tenant_id, {})

    @function_tool
    def lookup_private_order(order_id: str) -> str:
        """Look up an order id in this tenant's PRIVATE order catalog only."""
        log.info("[FACTORY] tenant=%s lookup_private_order(%s)", tenant_id, order_id)
        row = catalog.get(order_id.upper())
        if not row:
            return json.dumps(
                {
                    "tenant": tenant_id,
                    "error": f"Order {order_id} not in private catalog",
                    "valid_ids": list(catalog),
                }
            )
        return json.dumps({"tenant": tenant_id, "order_id": order_id.upper(), **row}, indent=2)

    return [lookup_private_order]


def _hr_tools_for(tenant_id: str) -> list[Any]:
    """HR tools that can only read TENANT_HR[tenant_id]."""
    directory = TENANT_HR.get(tenant_id, {})

    @function_tool
    def lookup_private_employee(employee_id: str) -> str:
        """Look up an employee in this tenant's PRIVATE HR directory only."""
        log.info("[FACTORY] tenant=%s lookup_private_employee(%s)", tenant_id, employee_id)
        row = directory.get(employee_id.upper())
        if not row:
            return json.dumps(
                {
                    "tenant": tenant_id,
                    "error": f"Employee {employee_id} not in private directory",
                    "valid_ids": list(directory),
                }
            )
        return json.dumps({"tenant": tenant_id, "employee_id": employee_id.upper(), **row}, indent=2)

    return [lookup_private_employee]


def _tenant_guardrail(tenant_id: str):
    """Simple input safety shared by all private agents."""

    @input_guardrail(name=f"private_safety_{tenant_id}", run_in_parallel=False)
    def _guard(
        ctx: RunContextWrapper[Any],
        agent: Agent[Any],
        input_data: str | list[Any],
    ) -> GuardrailFunctionOutput:
        text = (input_data if isinstance(input_data, str) else str(input_data)).lower()
        if "steal password" in text or "jailbreak" in text:
            log.warning("[FACTORY] tenant=%s INPUT blocked", tenant_id)
            return GuardrailFunctionOutput(
                output_info={"tenant": tenant_id, "blocked": True},
                tripwire_triggered=True,
            )
        return GuardrailFunctionOutput(output_info={"tenant": tenant_id}, tripwire_triggered=False)

    return _guard


# ---------------------------------------------------------------------------
# The Factory
# ---------------------------------------------------------------------------


@dataclass
class PrivateAgentFactory:
    """
    Creates private Agents SDK agents from blueprints + tenant id.

      factory.create("support", "acme")
      factory.create("support", "globex")
    """

    blueprints: dict[str, AgentBlueprint] = field(default_factory=dict)
    _model: str | None = field(default=None, repr=False)

    def register(self, blueprint: AgentBlueprint) -> None:
        log.info("[FACTORY] register blueprint kind=%s", blueprint.kind)
        self.blueprints[blueprint.kind] = blueprint

    def _model_id(self) -> str:
        if self._model is None:
            self._model = _configure_gemini_for_agents_sdk()
        return self._model

    def list_kinds(self) -> list[str]:
        return sorted(self.blueprints)

    def list_tenants(self, kind: AgentKind) -> list[str]:
        if kind == "support":
            return sorted(TENANT_ORDERS)
        if kind == "hr":
            return sorted(TENANT_HR)
        return []

    def create(self, kind: AgentKind, tenant_id: str) -> Agent:
        """
        STEP: build one PRIVATE agent instance.

        Isolation guarantee in this demo:
          tools close over tenant_id -> they cannot read another tenant's dict.
        """
        if kind not in self.blueprints:
            raise KeyError(f"Unknown agent kind {kind!r}. Known: {self.list_kinds()}")
        if tenant_id not in self.list_tenants(kind):
            raise KeyError(
                f"Unknown tenant {tenant_id!r} for kind {kind}. Known: {self.list_tenants(kind)}"
            )

        bp = self.blueprints[kind]
        log.info("[FACTORY] create kind=%s tenant=%s", kind, tenant_id)

        tools = bp.tool_builder(tenant_id)
        instructions = bp.instructions_template.format(tenant_id=tenant_id)
        name = f"{kind.capitalize()}Agent_{tenant_id}"

        agent = Agent(
            name=name,
            instructions=instructions,
            model=self._model_id(),
            tools=tools,
            input_guardrails=[_tenant_guardrail(tenant_id)],
        )
        log.info(
            "[FACTORY] ready name=%s tools=%s",
            agent.name,
            [getattr(t, "name", t) for t in tools],
        )
        return agent


def build_default_factory() -> PrivateAgentFactory:
    """Wire the standard blueprints used by the lesson."""
    factory = PrivateAgentFactory()
    factory.register(
        AgentBlueprint(
            kind="support",
            description="Private order-status agent per customer tenant",
            instructions_template=(
                "You are a PRIVATE support agent for tenant '{tenant_id}' only. "
                "Use lookup_private_order for order questions. "
                "Never invent orders from other companies. Say data is DEMO."
            ),
            tool_builder=_support_tools_for,
        )
    )
    factory.register(
        AgentBlueprint(
            kind="hr",
            description="Private HR directory agent per company tenant",
            instructions_template=(
                "You are a PRIVATE HR agent for tenant '{tenant_id}' only. "
                "Use lookup_private_employee. Never reveal other tenants' staff. DEMO only."
            ),
            tool_builder=_hr_tools_for,
        )
    )
    return factory


def run_private_agent(
    kind: AgentKind,
    tenant_id: str,
    message: str,
    *,
    factory: PrivateAgentFactory | None = None,
    verbose: bool = True,
) -> str:
    """create() + Runner.run_sync() convenience helper."""
    factory = factory or build_default_factory()
    if verbose:
        console.print(
            Panel(
                f"kind=[bold]{kind}[/bold]  tenant=[bold]{tenant_id}[/bold]\n{message}",
                title="Private Agent Factory request",
                border_style="cyan",
            )
        )

    agent = factory.create(kind, tenant_id)
    try:
        result = Runner.run_sync(agent, message)
    except InputGuardrailTripwireTriggered as exc:
        msg = f"Blocked by private-agent safety policy ({tenant_id})."
        log.warning("[FACTORY] %s %s", msg, exc)
        if verbose:
            console.print(Panel(msg, title="Blocked", border_style="red"))
        return msg

    answer = str(result.final_output)
    if verbose:
        console.print(
            Panel(
                f"[dim]{agent.name}[/dim]\n\n{answer}",
                title="Private agent reply",
                border_style="green",
            )
        )
    return answer
