"""The MCP server: wraps the readiness logic as tools an AI assistant can call."""

import os

from fastmcp import FastMCP
from starlette.requests import Request
from starlette.responses import JSONResponse

from ssg_readiness import scoring

mcp = FastMCP(
    name="SSG AI Readiness",
    instructions=(
        "Tools for assessing an organization's AI readiness with the Stronger Systems "
        "Group framework (Automate, Elevate, Delegate). To run an assessment, call "
        "get_assessment_questions, ask the user each question, then pass their answers "
        "to score_readiness."
    ),
)


@mcp.tool
def get_assessment_questions() -> dict:
    """Get the SSG AI readiness questionnaire.

    Returns the dimensions and the questions, each with four answer options
    scored 1 (lowest readiness) to 4 (highest). Ask the user every question.
    """
    return scoring.get_questions()


@mcp.tool
def score_readiness(answers: dict[str, int]) -> dict:
    """Score a completed SSG readiness questionnaire.

    answers: maps each question id to the chosen score, 1 to 4,
    for example {"L1": 2, "L2": 1, "P1": 3, ...}. All eight questions are required.
    Returns the stage (Automate, Elevate or Delegate), dimension averages,
    the focus area and recommended next steps.
    """
    return scoring.score_answers(answers)


@mcp.tool
def governance_checklist(org_type: str) -> list[str]:
    """Get AI governance questions an organization should be able to answer.

    org_type: one of "nonprofit_board", "small_business", "corporate_team".
    """
    return scoring.get_governance_checklist(org_type)


@mcp.tool
def search_prompts(keyword: str, role: str | None = None) -> list[dict]:
    """Search SSG's sample prompt library by keyword, optionally filtered by role.

    keyword: a word to look for in prompt titles and tags, such as "donor" or "meetings".
    role: optional, such as "board", "manager", "hr" or "staff".
    """
    return scoring.search_prompts(keyword, role)


@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    """A plain web page the host can check to see the server is alive."""
    return JSONResponse({"status": "ok"})


def main() -> None:
    """Start the server over HTTP. The host sets PORT; 8000 is the local default."""
    port = int(os.environ.get("PORT", "8000"))
    mcp.run(transport="http", host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
