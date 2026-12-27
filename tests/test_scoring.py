"""Unit tests: check the scoring logic directly, no server involved."""

import pytest

from ssg_readiness import scoring

ALL_IDS = ["L1", "L2", "P1", "P2", "D1", "D2", "G1", "G2"]


def answers_all(value: int) -> dict[str, int]:
    """Build an answer set where every question gets the same score."""
    return {qid: value for qid in ALL_IDS}


def test_lowest_scores_are_automate():
    result = scoring.score_answers(answers_all(1))
    assert result["total"] == 8
    assert result["stage"] == "Automate"


def test_middle_scores_are_elevate():
    result = scoring.score_answers(answers_all(3))  # total 24
    assert result["stage"] == "Elevate"


def test_highest_scores_are_delegate():
    result = scoring.score_answers(answers_all(4))
    assert result["total"] == 32
    assert result["stage"] == "Delegate"
    assert result["rule_applied"] is None


def test_stage_boundaries():
    # 16 is the top of Automate; 17 is the bottom of Elevate.
    sixteen = answers_all(2)  # 8 x 2 = 16
    assert scoring.score_answers(sixteen)["stage"] == "Automate"
    seventeen = {**sixteen, "L1": 3}
    assert scoring.score_answers(seventeen)["stage"] == "Elevate"


def test_weak_governance_blocks_delegate():
    # Strong everywhere except governance: total 28 would be Delegate.
    answers = {**answers_all(4), "G1": 2, "G2": 2}
    result = scoring.score_answers(answers)
    assert result["total"] == 28
    assert result["stage"] == "Elevate"
    assert result["rule_applied"] is not None
    assert result["focus_area"] == "Governance & Risk"


def test_missing_answer_is_rejected():
    answers = answers_all(3)
    del answers["G2"]
    with pytest.raises(ValueError, match="Missing"):
        scoring.score_answers(answers)


def test_out_of_range_answer_is_rejected():
    with pytest.raises(ValueError, match="must be 1, 2, 3 or 4"):
        scoring.score_answers({**answers_all(3), "L1": 5})


def test_governance_checklist_known_and_unknown():
    assert len(scoring.get_governance_checklist("nonprofit_board")) > 0
    with pytest.raises(ValueError):
        scoring.get_governance_checklist("spaceship")


def test_search_prompts_by_keyword_and_role():
    assert [p["id"] for p in scoring.search_prompts("donor")] == ["P-002"]
    assert scoring.search_prompts("donor", role="hr") == []
