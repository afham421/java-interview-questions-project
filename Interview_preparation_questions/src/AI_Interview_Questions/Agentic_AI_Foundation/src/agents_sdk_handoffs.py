"""
=============================================================================
MANAGER + HANDOFFS  (OpenAI Agents SDK multi-agent pattern)
=============================================================================

WHAT IS A HANDOFF?
------------------
A handoff = one agent *transfers control* to another specialist agent.

  User question
       |
       v
   [ Manager ]  ----handoff---->  [ Math specialist ]
       |                    \\--->  [ Cloud / OCI specialist ]
       |
   (Manager does NOT do the hard work itself.
    It only decides WHO should answer.)

Think of a company helpdesk:
  - Manager = receptionist who routes the call
  - Math agent = accountant with calculator tools
  - Cloud agent = cloud engineer with OCI demo tools

WHY USE A MANAGER?
------------------
1. Separation of skills - each specialist has fewer tools / clearer prompt
2. Safer - math agent cannot "accidentally" call cloud tools and vice versa
3. Scales - add more specialists later (DB, billing, support...)

HOW THE SDK DOES IT
-------------------
  manager = Agent(
      name="Manager",
      instructions="Route math to MathTutor, cloud to CloudHelper",
      handoffs=[math_agent, cloud_agent],   # <-- key line
  )
  Runner.run_sync(manager, user_message)

When Manager decides to hand off, the SDK:
  1. Calls a special transfer tool (transfer_to_<AgentName>)
  2. Switches the active agent to that specialist
  3. Specialist continues with tools until final answer

COMPARE TO LESSON 05 (LangChain multi-agent)
--------------------------------------------
Lesson 05: YOU manually ran Calculator then Explainer in Python.
Lesson 10: the SDK Manager *chooses* the specialist via handoffs.

Docs: https://openai.github.io/openai-agents-python/handoffs/
=============================================================================
"""

from __future__ import annotations

from agents import Agent, Runner, function_tool, handoff
from rich.console import Console
from rich.panel import Panel

from src.agents_sdk_demo import (
    _configure_gemini_for_agents_sdk,
    add,
    divide,
    multiply,
)
from src.logutil import get_logger

console = Console()
log = get_logger("handoffs")


# ---------------------------------------------------------------------------
# Cloud specialist tools (tiny OCI demo - same idea as mcp_oci_server, local)
# ---------------------------------------------------------------------------


@function_tool
def list_demo_compartments() -> str:
    """List demo OCI compartments (root, dev, prod). Use for cloud/OCI questions."""
    log.info("[HANDOFF TOOL] list_demo_compartments()")
    return "Demo compartments: root, dev, prod"


@function_tool
def get_demo_instance_status(display_name: str) -> str:
    """
    Get status of a demo OCI compute instance.
    Known names: web-server-1 (RUNNING), db-server-1 (STOPPED), api-server-1 (RUNNING).
    """
    log.info("[HANDOFF TOOL] get_demo_instance_status(%s)", display_name)
    statuses = {
        "web-server-1": "RUNNING",
        "db-server-1": "STOPPED",
        "api-server-1": "RUNNING",
    }
    state = statuses.get(display_name)
    if state is None:
        return f"Unknown instance '{display_name}'. Valid: {list(statuses)}"
    return f"{display_name} lifecycle_state={state} (DEMO data)"


def build_manager_with_handoffs() -> Agent:
    """
    Build:
      MathTutor  - specialist with add/multiply/divide
      CloudHelper - specialist with OCI demo tools
      Manager     - routes via handoffs=[...]

    You always start Runner with the Manager.
    """
    model = _configure_gemini_for_agents_sdk()

    # ----- Specialist 1: Math -----
    log.info("[HANDOFF] Building specialist: MathTutor")
    math_agent = Agent(
        name="MathTutor",
        handoff_description="Specialist for arithmetic: add, multiply, divide.",
        instructions=(
            "You are the Math specialist. "
            "Use add, multiply, divide tools for any calculation. "
            "Return a short clear numeric answer."
        ),
        model=model,
        tools=[add, multiply, divide],
    )

    # ----- Specialist 2: Cloud / OCI -----
    log.info("[HANDOFF] Building specialist: CloudHelper")
    cloud_agent = Agent(
        name="CloudHelper",
        handoff_description="Specialist for OCI / cloud questions (compartments, VM status).",
        instructions=(
            "You are the Cloud/OCI specialist for a DEMO tenancy. "
            "Use list_demo_compartments and get_demo_instance_status. "
            "Be concise. Say when data is DEMO."
        ),
        model=model,
        tools=[list_demo_compartments, get_demo_instance_status],
    )

    # ----- Manager (triage / router) -----
    # handoff(...) lets us log when a transfer happens (great for learning).
    def _on_math(ctx) -> None:  # noqa: ANN001
        log.info("[HANDOFF] Manager -> MathTutor  (routing to math specialist)")
        console.print(Panel("Manager handed off to [bold]MathTutor[/bold]", border_style="yellow"))

    def _on_cloud(ctx) -> None:  # noqa: ANN001
        log.info("[HANDOFF] Manager -> CloudHelper  (routing to cloud specialist)")
        console.print(Panel("Manager handed off to [bold]CloudHelper[/bold]", border_style="blue"))

    log.info("[HANDOFF] Building Manager with handoffs to MathTutor + CloudHelper")
    manager = Agent(
        name="Manager",
        instructions=(
            "You are the Manager / triage agent. You do NOT solve tasks yourself.\n"
            "Route the user to the correct specialist using handoffs:\n"
            "- Math questions (numbers, add, multiply, divide, calculate) -> MathTutor\n"
            "- Cloud / OCI questions (compartments, instances, VM status) -> CloudHelper\n"
            "Always hand off. Do not invent tool results."
        ),
        model=model,
        # handoffs= list of agents OR handoff(...) wrappers
        handoffs=[
            handoff(math_agent, on_handoff=_on_math),
            handoff(cloud_agent, on_handoff=_on_cloud),
        ],
    )

    log.info(
        "[HANDOFF] Manager ready. Specialists: %s",
        [h.agent_name for h in manager.handoffs],
    )
    return manager


def run_manager(user_message: str, *, verbose: bool = True) -> str:
    """Start with Manager; SDK may hand off to a specialist automatically."""
    if verbose:
        console.print(Panel(user_message, title="User -> Manager", border_style="cyan"))

    log.info("[HANDOFF] Building manager team...")
    manager = build_manager_with_handoffs()

    log.info("[HANDOFF] Runner.run_sync(manager, ...)  Manager decides handoff")
    result = Runner.run_sync(manager, user_message)

    # last_agent shows who actually finished the job (manager or specialist)
    last = getattr(result, "last_agent", None)
    last_name = getattr(last, "name", None) if last else "?"
    log.info("[HANDOFF] finished by agent: %s", last_name)

    answer = str(result.final_output)
    log.info("[HANDOFF] final_output: %s", answer[:300])
    if verbose:
        console.print(
            Panel(
                f"[dim]Answered by: {last_name}[/dim]\n\n{answer}",
                title="Final answer (Manager + handoffs)",
                border_style="green",
            )
        )
    return answer
