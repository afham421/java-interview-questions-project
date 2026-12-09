"""
=============================================================================
OCI MCP SERVER  (Oracle Cloud Infrastructure) - learning demo
=============================================================================

WHAT IS OCI?
------------
OCI = Oracle Cloud Infrastructure = Oracle's public cloud
  (compute VMs, storage, networking, databases, Generative AI, ...).

Your Oracle LangChain course lives in that world: agents that can *act*
on cloud resources, not only chat.

WHAT IS AN "OCI MCP SERVER"?
----------------------------
Remember MCP from lesson 07:

  Agent (client)  <->  MCP Server  <->  tools

An OCI MCP server exposes *cloud* tools over MCP, for example:
  - list compartments
  - list compute instances
  - start / stop a VM
  - query Object Storage, Autonomous DB, etc.

Oracle publishes real ones on GitHub (oracle/mcp), e.g.:
  - oracle.oci-cloud-mcp-server   (recommended, uses OCI Python SDK)
  - oracle.oci-api-mcp-server    (wraps OCI CLI commands)

  Run (real server, needs OCI auth):
      uvx oracle.oci-cloud-mcp-server@latest

WHY THIS FILE EXISTS (DEMO MODE)
--------------------------------
Real OCI needs a tenancy + API keys (~/.oci/config).
For learning, THIS server *simulates* a tiny OCI tenancy in memory
so you can see the MCP + agent flow without cloud credentials.

Same pattern as the real thing:
  Agent -> MCP Client -> THIS process (stdio) -> OCI-style tools

Later you can swap THIS script for Oracle's official server in mcp_client.py
and keep the same Agent code.

TOOLS IN THIS DEMO
------------------
  list_compartments()           - folders that hold OCI resources
  list_compute_instances(...)   - virtual machines in a compartment
  get_instance_status(...)      - is a VM RUNNING / STOPPED?
  get_oci_overview()            - short map of OCI concepts

Run alone (optional):
    python src/mcp_oci_server.py
=============================================================================
"""

from __future__ import annotations

import json
import sys

from mcp.server.fastmcp import FastMCP

# ---------------------------------------------------------------------------
# Demo "tenancy" data (fake, in-memory).
# In a REAL OCI MCP server, tools would call the OCI Python SDK instead.
# ---------------------------------------------------------------------------
DEMO_REGION = "us-ashburn-1"
DEMO_TENANCY = "learning-tenancy"

DEMO_COMPARTMENTS = [
    {"id": "ocid1.compartment.oc1..root", "name": "root", "description": "Tenancy root"},
    {"id": "ocid1.compartment.oc1..dev", "name": "dev", "description": "Development"},
    {"id": "ocid1.compartment.oc1..prod", "name": "prod", "description": "Production"},
]

DEMO_INSTANCES = [
    {
        "id": "ocid1.instance.oc1..web1",
        "display_name": "web-server-1",
        "compartment_id": "ocid1.compartment.oc1..dev",
        "lifecycle_state": "RUNNING",
        "shape": "VM.Standard.E4.Flex",
    },
    {
        "id": "ocid1.instance.oc1..db1",
        "display_name": "db-server-1",
        "compartment_id": "ocid1.compartment.oc1..prod",
        "lifecycle_state": "STOPPED",
        "shape": "VM.Standard.E4.Flex",
    },
    {
        "id": "ocid1.instance.oc1..api1",
        "display_name": "api-server-1",
        "compartment_id": "ocid1.compartment.oc1..dev",
        "lifecycle_state": "RUNNING",
        "shape": "VM.Standard.A1.Flex",
    },
]

mcp = FastMCP("oci-demo")


def _log(msg: str) -> None:
    # stdout is reserved for MCP JSON-RPC; always log on stderr
    print(msg, file=sys.stderr, flush=True)


@mcp.tool()
def get_oci_overview() -> str:
    """
    Explain OCI basics and how this demo MCP server relates to real Oracle OCI MCP.
    Call this when the user asks what OCI is or how OCI MCP works.
    """
    _log("[OCI MCP SERVER] get_oci_overview()")
    return json.dumps(
        {
            "what_is_oci": (
                "Oracle Cloud Infrastructure - Oracle's cloud for VMs, storage, "
                "networks, databases, and Generative AI."
            ),
            "what_is_oci_mcp": (
                "An MCP server that exposes OCI operations as tools an AI agent can call."
            ),
            "this_server": (
                "DEMO mode with fake compartments/instances. No real cloud API calls."
            ),
            "real_oracle_server": (
                "Use uvx oracle.oci-cloud-mcp-server@latest with ~/.oci/config for real OCI."
            ),
            "demo_region": DEMO_REGION,
            "demo_tenancy": DEMO_TENANCY,
            "tools": [
                "get_oci_overview",
                "list_compartments",
                "list_compute_instances",
                "get_instance_status",
            ],
        },
        indent=2,
    )


@mcp.tool()
def list_compartments() -> str:
    """
    List OCI compartments in the demo tenancy.
    A compartment is like a folder that groups cloud resources (VMs, DBs, ...).
    """
    _log("[OCI MCP SERVER] list_compartments()")
    return json.dumps(
        {
            "region": DEMO_REGION,
            "tenancy": DEMO_TENANCY,
            "compartments": DEMO_COMPARTMENTS,
            "note": "DEMO data - real OCI would call IdentityClient.list_compartments()",
        },
        indent=2,
    )


@mcp.tool()
def list_compute_instances(compartment_name: str = "dev") -> str:
    """
    List compute instances (virtual machines) in a compartment.
    compartment_name: one of 'root', 'dev', 'prod' (demo names).
    """
    _log(f"[OCI MCP SERVER] list_compute_instances(compartment_name={compartment_name})")
    comp = next((c for c in DEMO_COMPARTMENTS if c["name"] == compartment_name), None)
    if comp is None:
        names = [c["name"] for c in DEMO_COMPARTMENTS]
        return json.dumps({"error": f"Unknown compartment '{compartment_name}'", "valid": names})

    instances = [i for i in DEMO_INSTANCES if i["compartment_id"] == comp["id"]]
    return json.dumps(
        {
            "compartment": comp["name"],
            "compartment_id": comp["id"],
            "instances": instances,
            "count": len(instances),
            "note": "DEMO data - real OCI would call ComputeClient.list_instances()",
        },
        indent=2,
    )


@mcp.tool()
def get_instance_status(display_name: str) -> str:
    """
    Get lifecycle status of one compute instance by display name
    (e.g. 'web-server-1', 'db-server-1', 'api-server-1').
    """
    _log(f"[OCI MCP SERVER] get_instance_status(display_name={display_name})")
    inst = next((i for i in DEMO_INSTANCES if i["display_name"] == display_name), None)
    if inst is None:
        names = [i["display_name"] for i in DEMO_INSTANCES]
        return json.dumps({"error": f"Unknown instance '{display_name}'", "valid": names})
    return json.dumps(
        {
            "display_name": inst["display_name"],
            "id": inst["id"],
            "lifecycle_state": inst["lifecycle_state"],
            "shape": inst["shape"],
            "note": "DEMO data - real OCI would call ComputeClient.get_instance()",
        },
        indent=2,
    )


if __name__ == "__main__":
    # stdio transport: LangChain MCP client starts this process and talks over pipes
    mcp.run(transport="stdio")
