"""
=============================================================================
OCI ENTERPRISE AI AGENT  (Oracle Generative AI Agents + ADK concepts)
=============================================================================

WHAT IS "OCI ENTERPRISE AI AGENT"?
---------------------------------
In Oracle Cloud, an *enterprise* agent is not only a local Python loop.
It is usually built on:

  OCI Generative AI Agents Service  = managed agent runtime in the cloud
  OCI Agent Development Kit (ADK)   = Python library in YOUR app

  Your app (ADK)  <----HTTPS---->  Agent Endpoint (OCI)
                                      |
                                      |-- talks to LLM
                                      |-- can call HOSTED tools (RAG / SQL / ...)
                                      |-- asks YOUR app to run LOCAL @tool functions

WHY ENTERPRISE?
---------------
- Runs behind OCI IAM (identity), networking, logging, quotas
- Knowledge bases (RAG) over company documents stay in OCI
- Same pattern for Slack bots, web apps, internal portals
- Local tools keep secrets/DBs in YOUR network (ADK runs the function locally)

COMPARE TO WHAT YOU ALREADY BUILT
---------------------------------
Lesson 09-12 (OpenAI Agents SDK):
  Everything (loop + tools) runs in your laptop process (or Gemini API).

OCI Enterprise AI Agents:
  The *core agent loop* can run on OCI's Agent Endpoint.
  Your ADK code syncs instructions/tools (setup) and handles each user turn (run).
  Hosted tools (e.g. RAG) execute on OCI without bouncing back to your laptop.
  Local function tools execute in your app when OCI asks for them.

REAL ADK SHAPE (from Oracle docs)
---------------------------------
  from oci.addons.adk import Agent, AgentClient, tool

  @tool
  def get_weather(location: str): ...

  client = AgentClient(auth_type="api_key", profile="DEFAULT", region="us-chicago-1")
  agent = Agent(client=client, agent_endpoint_id="<OCID>", instructions="...", tools=[get_weather])
  agent.setup()           # sync local tools/instructions to the remote agent
  response = agent.run("Is it cold in Seattle?")

THIS FILE = LEARNING DEMO
-------------------------
We mirror that ADK API with a local simulator (Gemini + Agents SDK underneath)
so you can learn WITHOUT creating an OCI agent endpoint first.

When you have a real tenancy:
  1) Create Agent + Agent Endpoint in OCI Console
  2) pip install oci
  3) Set OCI_AGENT_ENDPOINT_ID in .env
  4) Call run_real_oci_adk_if_configured()  (optional path below)

Docs:
  https://docs.oracle.com/en-us/iaas/Content/generative-ai-agents/adk/api-reference/introduction.htm
  https://docs.oracle.com/en-us/iaas/Content/generative-ai/agents.htm
=============================================================================
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any

from agents import Agent, Runner, function_tool
from rich.console import Console
from rich.panel import Panel

from src.agents_sdk_demo import _configure_gemini_for_agents_sdk
from src.logutil import get_logger

console = Console()
log = get_logger("oci_enterprise")


# ---------------------------------------------------------------------------
# DEMO "hosted" knowledge base  (simulates OCI RAG / Knowledge Base tool)
# In real OCI this lives on the Agent Endpoint as a HOSTED tool.
# ---------------------------------------------------------------------------

ENTERPRISE_KB = [
    {
        "id": "kb-hr-pto",
        "title": "PTO Policy",
        "text": "Employees receive 20 days PTO per year. Requests need manager approval 5 days ahead.",
    },
    {
        "id": "kb-it-laptop",
        "title": "Laptop Refresh",
        "text": "Laptops are refreshed every 3 years. Open an IT ticket with asset tag to start replacement.",
    },
    {
        "id": "kb-sec-mfa",
        "title": "MFA Requirement",
        "text": "All employees must enable MFA on SSO. Reset via https://sso.example.com/mfa (demo URL).",
    },
    {
        "id": "kb-oci-region",
        "title": "OCI Home Region",
        "text": "This demo tenancy home region is us-ashburn-1. Production workloads stay in prod compartment.",
    },
]


# ---------------------------------------------------------------------------
# LOCAL function tools  (run in YOUR process — like ADK @tool)
# ---------------------------------------------------------------------------


@function_tool
def search_enterprise_kb(query: str) -> str:
    """
    Simulate an OCI HOSTED RAG / Knowledge Base search.
    In real OCI Generative AI Agents this often runs on the server side.
    Here we run it locally but LABEL it as hosted-style for learning.
    """
    log.info("[OCI-ENTERPRISE] HOSTED-style KB search query=%r", query)
    q = query.lower()
    hits = [d for d in ENTERPRISE_KB if any(w in d["text"].lower() or w in d["title"].lower() for w in q.split())]
    if not hits:
        hits = ENTERPRISE_KB[:2]
    return json.dumps({"mode": "hosted_rag_demo", "hits": hits}, indent=2)


@function_tool
def lookup_employee(employee_id: str) -> str:
    """LOCAL tool: look up a demo employee in the corporate directory."""
    log.info("[OCI-ENTERPRISE] LOCAL tool lookup_employee(%s)", employee_id)
    directory = {
        "E100": {"name": "Ayesha Khan", "dept": "Engineering", "manager": "Omar Farooq", "location": "Karachi"},
        "E200": {"name": "Bilal Ahmed", "dept": "Finance", "manager": "Sara Ali", "location": "Lahore"},
        "E300": {"name": "Nora Hussain", "dept": "IT Support", "manager": "Omar Farooq", "location": "Islamabad"},
    }
    row = directory.get(employee_id.upper())
    if not row:
        return json.dumps({"error": "not found", "valid_ids": list(directory)})
    return json.dumps({"employee_id": employee_id.upper(), **row}, indent=2)


@function_tool
def open_it_ticket(employee_id: str, summary: str) -> str:
    """LOCAL tool: open a DEMO IT support ticket (no real system)."""
    log.info("[OCI-ENTERPRISE] LOCAL tool open_it_ticket(%s, %s)", employee_id, summary)
    return json.dumps(
        {
            "ticket_id": f"IT-{employee_id.upper()[-3:]}-42",
            "employee_id": employee_id.upper(),
            "summary": summary,
            "status": "OPEN",
            "note": "DEMO ticket only — real OCI would call ServiceNow / Jira / OCI Notifications",
        },
        indent=2,
    )


# ---------------------------------------------------------------------------
# ADK-shaped learning wrappers (so the lesson FEELS like Oracle ADK)
# ---------------------------------------------------------------------------


@dataclass
class DemoAgentClient:
    """
    Stands in for oci.addons.adk.AgentClient.

    Real ADK:
      AgentClient(auth_type='api_key', profile='DEFAULT', region='us-chicago-1')

    Demo:
      We only store region/profile labels for logging — auth is your Gemini key.
    """

    auth_type: str = "demo_gemini"
    profile: str = "DEFAULT"
    region: str = "us-ashburn-1"

    def describe(self) -> str:
        return f"DemoAgentClient(auth={self.auth_type}, profile={self.profile}, region={self.region})"


@dataclass
class DemoAgentResponse:
    """Minimal stand-in for ADK run() response."""

    output: str
    raw: Any = None

    def pretty_print(self) -> None:
        console.print(Panel(self.output, title="OCI Enterprise Agent reply", border_style="green"))


@dataclass
class DemoAgent:
    """
    Stands in for oci.addons.adk.Agent

    Real lifecycle:
      1) Agent(...) locally with instructions + tools + agent_endpoint_id
      2) setup()  -> sync definitions to OCI Agent Endpoint
      3) run(text) -> remote loop; local tools executed when OCI asks

    Demo lifecycle:
      1) DemoAgent(...) stores instructions/tools
      2) setup()  -> builds Gemini Agents-SDK agent (simulates 'synced' endpoint)
      3) run(text) -> Runner.run_sync (simulates talking to the endpoint)
    """

    client: DemoAgentClient
    agent_endpoint_id: str
    instructions: str
    tools: list[Any] = field(default_factory=list)
    _runtime: Agent | None = field(default=None, repr=False)

    def setup(self) -> None:
        """
        STEP: sync local agent config to the 'remote' endpoint.

        Real ADK setup():
          - uploads tool schemas + instructions to OCI Generative AI Agents
          - you call it again when tools/instructions change

        Demo setup():
          - configures Gemini client
          - creates an Agents SDK Agent with the same tools/instructions
        """
        log.info("[OCI-ENTERPRISE] setup() client=%s", self.client.describe())
        log.info("[OCI-ENTERPRISE] setup() endpoint=%s", self.agent_endpoint_id)
        log.info("[OCI-ENTERPRISE] setup() syncing %s tool(s) + instructions", len(self.tools))

        model = _configure_gemini_for_agents_sdk()
        self._runtime = Agent(
            name="OciEnterpriseDemoAgent",
            instructions=self.instructions,
            model=model,
            tools=list(self.tools),
        )
        log.info("[OCI-ENTERPRISE] setup() complete — demo endpoint is READY")

    def run(self, user_input: str) -> DemoAgentResponse:
        """
        STEP: handle one user request (like embedding ADK in a web app / Slack bot).

        Real ADK run():
          - calls Agent Endpoint on OCI
          - if remote needs a LOCAL tool -> ADK runs it here and sends result back
          - if remote uses HOSTED RAG -> happens on OCI without your code

        Demo run():
          - Runner.run_sync on the local Gemini agent (all in one process)
          - tools still teach LOCAL vs HOSTED labeling via logs
        """
        if self._runtime is None:
            raise RuntimeError("Call setup() before run() — same rule as real OCI ADK")

        log.info("[OCI-ENTERPRISE] run() input=%r", user_input)
        console.print(Panel(user_input, title="User -> OCI Enterprise Agent", border_style="cyan"))

        result = Runner.run_sync(self._runtime, user_input)
        output = str(result.final_output)
        log.info("[OCI-ENTERPRISE] run() output=%s", output[:240])
        resp = DemoAgentResponse(output=output, raw=result)
        resp.pretty_print()
        return resp


def build_enterprise_hr_it_agent() -> DemoAgent:
    """
    Factory used by the lesson — enterprise HR/IT helper with KB + local tools.
    """
    client = DemoAgentClient(region=os.getenv("OCI_REGION", "us-ashburn-1"))
    endpoint = os.getenv("OCI_AGENT_ENDPOINT_ID", "ocid1.genaiagentendpoint.oc1..DEMO_LOCAL")

    instructions = (
        "You are an OCI Enterprise AI assistant for employees (DEMO).\n"
        "Use search_enterprise_kb for company policy questions (hosted RAG style).\n"
        "Use lookup_employee for directory facts.\n"
        "Use open_it_ticket when the user needs IT help.\n"
        "Be concise. Clearly say when data is DEMO."
    )

    agent = DemoAgent(
        client=client,
        agent_endpoint_id=endpoint,
        instructions=instructions,
        tools=[search_enterprise_kb, lookup_employee, open_it_ticket],
    )
    return agent


def explain_architecture() -> str:
    """Return a short architecture cheat-sheet for printing in the lesson."""
    return """
OCI Enterprise AI Agent (mental model)
======================================
  [ Your app: Slack / API / script ]
            |  OCI ADK (Python)
            |  agent.setup() once
            |  agent.run(user_text) per request
            v
  [ Agent Endpoint  — OCI Generative AI Agents Service ]
            |-- LLM reasoning (managed)
            |-- HOSTED tools: Knowledge Base (RAG), SQL tool, ...
            |-- asks client to run LOCAL @tool functions when needed
            v
  [ Your local tools / DBs / microservices ]

Provisioning (Console or OCI SDK — NOT ADK):
  1. Create Knowledge Base (optional RAG)
  2. Create Agent
  3. Create Agent Endpoint  <-- you need this OCID for ADK
  4. ADK: AgentClient + Agent(endpoint_id) + setup() + run()
""".strip()


def run_real_oci_adk_if_configured(user_input: str) -> str | None:
    """
    Optional: try the REAL oci.addons.adk path when env is fully configured.

    Required:
      - pip install oci
      - ~/.oci/config (api key)
      - OCI_AGENT_ENDPOINT_ID=ocid1.genaiagentendpoint...
      - OCI_REGION / OCI_CONFIG_PROFILE as needed

    Returns reply text, or None if not configured / import failed.
    """
    endpoint = os.getenv("OCI_AGENT_ENDPOINT_ID", "").strip()
    if not endpoint or "DEMO" in endpoint:
        log.info("[OCI-ENTERPRISE] Real ADK skipped (no real OCI_AGENT_ENDPOINT_ID)")
        return None

    try:
        from oci.addons.adk import Agent as OciAgent  # type: ignore
        from oci.addons.adk import AgentClient  # type: ignore
        from oci.addons.adk import tool as oci_tool  # type: ignore
    except ImportError:
        log.warning("[OCI-ENTERPRISE] package 'oci' not installed - pip install oci")
        return None

    @oci_tool
    def get_demo_policy(topic: str) -> dict[str, str]:
        """Return a short demo policy blurb for topic (local ADK function tool)."""
        for row in ENTERPRISE_KB:
            if topic.lower() in row["title"].lower() or topic.lower() in row["text"].lower():
                return {"title": row["title"], "text": row["text"]}
        return {"title": "unknown", "text": "No demo policy hit"}

    client = AgentClient(
        auth_type="api_key",
        profile=os.getenv("OCI_CONFIG_PROFILE", "DEFAULT"),
        region=os.getenv("OCI_REGION", "us-chicago-1"),
    )
    agent = OciAgent(
        client=client,
        agent_endpoint_id=endpoint,
        instructions="Enterprise demo assistant. Use tools for facts.",
        tools=[get_demo_policy],
    )
    log.info("[OCI-ENTERPRISE] Real ADK setup() against %s", endpoint)
    agent.setup()
    response = agent.run(user_input)
    if hasattr(response, "pretty_print"):
        response.pretty_print()
    text = getattr(response, "output", None) or str(response)
    return str(text)


def run_enterprise_demo(user_input: str) -> str:
    """Default lesson entry: local ADK-shaped demo (works with Gemini)."""
    # Prefer real OCI if configured; otherwise demo simulator
    real = run_real_oci_adk_if_configured(user_input)
    if real is not None:
        return real

    agent = build_enterprise_hr_it_agent()
    log.info("[OCI-ENTERPRISE] Using DEMO simulator (Gemini). Real OCI ADK needs endpoint OCID.")
    agent.setup()
    return agent.run(user_input).output
