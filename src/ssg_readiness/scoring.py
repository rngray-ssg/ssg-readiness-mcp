"""SSG readiness logic: plain Python, no MCP code here.

Keeping the logic separate from the server means it can be tested on its own,
and the scoring rules live in data/questions.json rather than in code.
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


def load_json(name: str) -> dict:
    """Read one of the JSON files in the data folder."""
    with open(DATA_DIR / name, encoding="utf-8") as f:
        return json.load(f)


def get_questions() -> dict:
    """Return the questionnaire: dimensions and questions with their answer options."""
    data = load_json("questions.json")
    return {
        "version": data["version"],
        "scale_note": data["scale_note"],
        "dimensions": data["dimensions"],
        "questions": data["questions"],
    }


def score_answers(answers: dict[str, int]) -> dict:
    """Score a completed questionnaire.

    answers maps each question id to a score from 1 to 4,
    for example {"L1": 2, "L2": 3, ...}. Every question must be answered.
    """
    data = load_json("questions.json")
    questions = data["questions"]

    # 1. Check the input before doing any math.
    expected_ids = {q["id"] for q in questions}
    missing = expected_ids - set(answers)
    unknown = set(answers) - expected_ids
    if missing:
        raise ValueError(f"Missing answers for: {', '.join(sorted(missing))}")
    if unknown:
        raise ValueError(f"Unknown question ids: {', '.join(sorted(unknown))}")
    for qid, value in answers.items():
        if value not in (1, 2, 3, 4):
            raise ValueError(f"Answer for {qid} must be 1, 2, 3 or 4, got {value!r}")

    # 2. Total score and average per dimension.
    total = sum(answers.values())
    dimension_scores = {}
    for dim in data["dimensions"]:
        values = [answers[q["id"]] for q in questions if q["dimension"] == dim["id"]]
        dimension_scores[dim["id"]] = {
            "name": dim["name"],
            "average": round(sum(values) / len(values), 2),
        }

    # 3. Map the total to a stage.
    stage = next(
        (s for s in data["stages"] if s["min_total"] <= total <= s["max_total"]), None
    )
    if stage is None:
        raise ValueError(
            f"No stage covers a total of {total}. Check the ranges in questions.json."
        )

    # 4. Governance gate: no Delegate without strong governance.
    rule_applied = None
    governance_avg = dimension_scores["governance"]["average"]
    required = data["rules"]["delegate_requires_governance_average"]
    if stage["id"] == "delegate" and governance_avg < required:
        stage = next(s for s in data["stages"] if s["id"] == "elevate")
        rule_applied = data["rules"]["rule_note"]

    # 5. The weakest dimension is where to focus first.
    weakest_id = min(dimension_scores, key=lambda d: dimension_scores[d]["average"])

    return {
        "total": total,
        "max_total": 4 * len(questions),
        "stage": stage["name"],
        "summary": stage["summary"],
        "next_steps": stage["next_steps"],
        "dimension_scores": dimension_scores,
        "focus_area": dimension_scores[weakest_id]["name"],
        "rule_applied": rule_applied,
        "framework_version": data["version"],
    }


def get_governance_checklist(org_type: str) -> list[str]:
    """Return the governance questions for one kind of organization."""
    org_types = load_json("governance.json")["org_types"]
    if org_type not in org_types:
        raise ValueError(
            f"Unknown org_type {org_type!r}. Choose one of: {', '.join(org_types)}"
        )
    return org_types[org_type]


def search_prompts(keyword: str, role: str | None = None) -> list[dict]:
    """Find sample prompts whose title or tags contain the keyword, optionally filtered by role."""
    keyword = keyword.lower().strip()
    results = []
    for p in load_json("prompts.json")["prompts"]:
        haystack = " ".join([p["title"], *p["tags"]]).lower()
        if keyword in haystack and (role is None or role.lower() in p["roles"]):
            results.append(p)
    return results
