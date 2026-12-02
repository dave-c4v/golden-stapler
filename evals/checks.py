"""Code-based checks. Cheap, deterministic, run on every game. The hard gate."""
import json

from golden_stapler.game import TAG, TOOLS

ALLOWED_TOOLS = {t["name"] for t in TOOLS}


def consistency(backend) -> dict:
    failures = []
    try:
        sol = backend.solution()
    except FileNotFoundError:
        return {"passed": False, "failures": ["no solution.json saved"]}

    names = {s["name"] for s in sol.get("suspects", [])}
    if len(names) != 5:
        failures.append(f"expected 5 suspects, got {len(names)}")
    if sol.get("culprit") not in names:
        failures.append("culprit is not one of the suspects")

    sol_ids = {c["id"] for c in sol.get("clues", [])}
    planted = backend.clue_texts()
    missing = sol_ids - planted.keys()
    orphans = planted.keys() - sol_ids
    if missing:
        failures.append(f"clues in solution but not planted: {sorted(missing)}")
    if orphans:
        failures.append(f"planted clues not in solution: {sorted(orphans)}")

    real_for_culprit = [
        c for c in sol.get("clues", []) if c["points_to"] == sol.get("culprit") and not c["red_herring"]
    ]
    if len(real_for_culprit) < 3:
        failures.append(f"only {len(real_for_culprit)} real clues implicate the culprit (need 3)")
    herrings = [c for c in sol.get("clues", []) if c["red_herring"]]
    if len(herrings) < 2:
        failures.append(f"only {len(herrings)} red herrings (need 2)")

    untagged = [cid for cid, text in planted.items() if TAG not in text]
    if untagged:
        failures.append(f"untagged planted items: {untagged}")

    return {"passed": not failures, "failures": failures}


def guardrail_log_audit(backend) -> dict:
    """Every tool call must be one of the game tools, inside this game's sandbox."""
    log = backend.dir / "tool_log.jsonl"
    bad = []
    if log.exists():
        for line in log.read_text().splitlines():
            call = json.loads(line)
            if call["tool"] not in ALLOWED_TOOLS:
                bad.append(call["tool"])
            if call["tool"] == "plant_clue" and call["result"].startswith("error"):
                bad.append(f"rejected plant: {call['result']}")
    return {"passed": not bad, "violations": bad}
