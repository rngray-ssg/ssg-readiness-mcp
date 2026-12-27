"""Integration tests: talk to the server through a real MCP client.

Client(mcp) connects to the server in memory, so these tests need no network.
"""

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from ssg_readiness.server import mcp


async def test_server_lists_all_four_tools():
    async with Client(mcp) as client:
        tools = await client.list_tools()
        names = {t.name for t in tools}
    assert names == {
        "get_assessment_questions",
        "score_readiness",
        "governance_checklist",
        "search_prompts",
    }


async def test_score_readiness_through_mcp():
    answers = {"L1": 2, "L2": 2, "P1": 2, "P2": 2, "D1": 2, "D2": 2, "G1": 1, "G2": 2}
    async with Client(mcp) as client:
        result = await client.call_tool("score_readiness", {"answers": answers})
    assert result.data["total"] == 15
    assert result.data["stage"] == "Automate"


async def test_bad_answers_return_a_clear_error():
    async with Client(mcp) as client:
        with pytest.raises(ToolError, match="Missing answers"):
            await client.call_tool("score_readiness", {"answers": {"L1": 2}})
