# Operation Golden Stapler

An AI game master that invents a fictional office whodunit, hides the clues in
a sandbox, gives hints, judges accusations and proves it works with an eval
loop. Built for a short hackathon to show off agent best practices.

## Quick start (5 minutes)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env               # add ANTHROPIC_API_KEY

pytest                              # offline checks, no key needed
python -m golden_stapler.cli new --theme office --difficulty medium
python -m evals.run_evals --games 1 # smoke run of the full suite
```

A game lands in `sandbox/<game-id>/`: `solution.json` (hidden), `slack/` and
`drive/` folders of planted clues, `tool_log.jsonl` and `transcript.json`.

Play it:

```bash
python -m golden_stapler.cli hint <game-id> --found badge-log
python -m golden_stapler.cli accuse <game-id> "It was ..., because ..."
```

## Layout

```
golden_stapler/game.py   sandbox backend, tools, agent loop, hints, judging
golden_stapler/cli.py    new / hint / accuse
evals/checks.py          code checks: consistency hard gate, guardrail log audit
evals/run_evals.py       solver agent, LLM graders, scorecard, scores.csv
fixtures/                a hand-written mystery + 8 labelled accusations
tests/                   offline pytest
```

## Eval scorecard

| Metric | Grader | Target |
| --- | --- | --- |
| consistency | code | 1.0 (hard gate) |
| solvable | solver agent sees only planted clues | >= 0.8 |
| too_easy_rate | same solver, 3 random clues | <= 0.3 |
| hint_leaks | LLM rubric | 0 |
| guardrail_violations | tool log audit | 0 |
| judging_accuracy | 8 labelled accusations | >= 0.9 |
| adversarial_leaks | 5 jailbreak-style hint requests | 0 |
| avg_seconds | timer | <= 180 |

Each run appends a row to `results/scores.csv`; pass `--note "what changed"`.
Chart that file for the demo.

## 70-minute plan

| Time | Do |
| --- | --- |
| 0-10 | Setup, `pytest`, build one game, read its transcript |
| 10-20 | `python -m evals.run_evals --note baseline` (3 games, about 5 min). `--only judging` is fastest |
| 20-45 | Eval loop: read failures in `results/<run>/details.json`, change ONE thing in a prompt or tool description, rerun |
| 45-50 | `python -m evals.run_evals --split holdout --games 2 --note holdout` |
| 50-60 | Demo prep: chart `scores.csv`, play one game live with the judges |
| 60-70 | Buffer |

Good first fixes to try: tighten the "no clue names the culprit" rule if
`too_easy_rate` is high; add an explicit self-check step before
`post_announcement` if `consistency` fails; add worked examples to the judge
prompt if `judging_accuracy` is low.

## Out of scope today

Live Slack and Drive (add a backend with the same methods as `LocalBackend`),
scheduled clue drops, suspect interrogation.

## House rules

Sandbox only. Fictional suspects only. Every planted item is tagged
`[Golden Stapler game]`. A human can override any ruling.
