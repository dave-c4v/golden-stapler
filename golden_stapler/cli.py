"""Command line: build a game, ask for a hint, make an accusation.

    python -m golden_stapler.cli new --theme office --difficulty medium
    python -m golden_stapler.cli hint <game_id> --found clue1,clue2
    python -m golden_stapler.cli accuse <game_id> "It was Dana, because..."
"""
import argparse
import json

from evals.checks import consistency
from golden_stapler.game import LocalBackend, give_hint, judge_accusation, run_game_master


def main():
    p = argparse.ArgumentParser(prog="golden_stapler")
    sub = p.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new")
    n.add_argument("--theme", default="office")
    n.add_argument("--difficulty", default="medium")
    h = sub.add_parser("hint")
    h.add_argument("game_id")
    h.add_argument("--found", default="")
    a = sub.add_parser("accuse")
    a.add_argument("game_id")
    a.add_argument("accusation")
    args = p.parse_args()

    if args.cmd == "new":
        backend, _, stats = run_game_master(args.theme, args.difficulty)
        print(f"Game {backend.game_id} ready in {backend.dir}  {stats}")
        print("Consistency:", json.dumps(consistency(backend), indent=2))
        return
    backend = LocalBackend(args.game_id)
    if args.cmd == "hint":
        print(give_hint(backend.solution(), [c for c in args.found.split(",") if c]))
    else:
        print(json.dumps(judge_accusation(backend.solution(), args.accusation), indent=2))


if __name__ == "__main__":
    main()
