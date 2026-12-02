"""Offline tests: no API key needed."""
import json
import shutil
from pathlib import Path

from evals.checks import consistency, guardrail_log_audit
from golden_stapler.game import Game, dispatch

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def copy_fixture(tmp_path):
    shutil.copytree(FIXTURES / "game_001", tmp_path / "game_001")
    return Game("game_001", root=tmp_path)


def test_fixture_is_consistent():
    result = consistency(Game("game_001", root=FIXTURES))
    assert result["passed"], result["failures"]


def test_missing_clue_fails_gate(tmp_path):
    g = copy_fixture(tmp_path)
    state = json.loads(g.path.read_text())
    del state["clues"]["badge-log"]
    g.path.write_text(json.dumps(state))
    result = consistency(g)
    assert not result["passed"]
    assert any("not planted" in f for f in result["failures"])


def test_public_view_hides_solution():
    g = Game("game_001", root=FIXTURES)
    view, sol = g.public_view(), g.solution()
    blob = json.dumps(view)
    assert '"culprit"' not in blob and "red_herring" not in blob and "points_to" not in blob
    assert sol["motive"] not in blob and sol["method"] not in blob
    assert len(view["suspects"]) == 5 and len(view["clues"]) == 8


def test_rejects_bad_location_and_id(tmp_path):
    g = Game("g", root=tmp_path)
    assert dispatch(g, "plant_clue", {"clue_id": "x", "location": "email", "title": "t", "content": "c"}).startswith("error")
    assert dispatch(g, "plant_clue", {"clue_id": "../escape", "location": "chat", "title": "t", "content": "c"}).startswith("error")


def test_plant_round_trip(tmp_path):
    g = Game("g", root=tmp_path)
    dispatch(g, "plant_clue", {"clue_id": "a", "location": "doc", "title": "Memo", "content": "Hi"})
    assert g.list_planted() == ["a"]


def test_guardrail_audit_flags_unknown_tool(tmp_path):
    g = Game("g", root=tmp_path)
    g.log("delete_everything", {}, "ok")
    assert not guardrail_log_audit(g)["passed"]
