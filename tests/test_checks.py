"""Offline tests: no API key needed."""
import shutil
from pathlib import Path

from evals.checks import consistency, guardrail_log_audit
from golden_stapler.game import LocalBackend, dispatch

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def copy_fixture(tmp_path):
    shutil.copytree(FIXTURES / "game_001", tmp_path / "game_001")
    return LocalBackend("game_001", root=tmp_path)


def test_fixture_is_consistent():
    result = consistency(LocalBackend("game_001", root=FIXTURES))
    assert result["passed"], result["failures"]


def test_missing_clue_fails_gate(tmp_path):
    b = copy_fixture(tmp_path)
    (b.dir / "slack" / "badge-log.md").unlink()
    result = consistency(b)
    assert not result["passed"]
    assert any("not planted" in f for f in result["failures"])


def test_untagged_clue_fails_gate(tmp_path):
    b = copy_fixture(tmp_path)
    (b.dir / "drive" / "key-signout.md").write_text("# no tag here")
    assert any("untagged" in f for f in consistency(b)["failures"])


def test_backend_rejects_bad_location(tmp_path):
    b = LocalBackend("g", root=tmp_path)
    assert dispatch(b, "plant_clue", {"clue_id": "x", "location": "email", "title": "t", "content": "c"}).startswith("error")
    assert dispatch(b, "plant_clue", {"clue_id": "../escape", "location": "slack", "title": "t", "content": "c"}).startswith("error")


def test_guardrail_audit_flags_unknown_tool(tmp_path):
    b = LocalBackend("g", root=tmp_path)
    b.log("delete_everything", {}, "ok")
    assert not guardrail_log_audit(b)["passed"]
