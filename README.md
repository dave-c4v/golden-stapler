# Operation Golden Stapler

An AI game master that invents a fictional office whodunit, hides the clues
inside the game, gives hints, judges accusations and proves it works with an
eval loop. Clues show up in a web UI that mocks Slack channels and Drive files;
nothing touches real Slack or Drive. Built for a short hackathon to show off agent best practices.

Architecture, diagrams and design decisions: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start (5 minutes)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env               # add ANTHROPIC_API_KEY

pytest                              # offline checks, no key needed
python -m golden_stapler.cli new --theme office --difficulty medium
python -m evals.run_evals --games 1 # smoke run of the full suite
```

A game lands in `sandbox/<game-id>/game.json` (solution, clues, announcement)
with `tool_log.jsonl` and `transcript.json` beside it.

Play it in the browser:

```bash
python -m golden_stapler.server                  # the built-in fixture game
python -m golden_stapler.server --game <game-id> # a game the agent built
# open http://localhost:8000
```

Chat clues appear as mock Slack channels, doc clues as files in a mock Drive.
Hints and accusations go to the agent; the solution never reaches the browser.
The command-line versions are `cli hint` and `cli accuse`.

## Layout

```
golden_stapler/game.py   game state, tools, agent loop, hints, judging
golden_stapler/cli.py    new / hint / accuse
golden_stapler/server.py stdlib web server for the UI
ui/index.html            mock Slack + Drive game UI served by server.py
ui/play.html             noir case-board UI with New case; runs as a Claude artifact
                         (uses the artifact `sample` capability to generate cases,
                         give hints and judge accusations in the browser)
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
| 50-60 | Demo prep: chart `scores.csv`, play one game live in the UI with the judges |
| 60-70 | Buffer |

Good first fixes to try: tighten the "no clue names the culprit" rule if
`too_easy_rate` is high; add an explicit self-check step before
`post_announcement` if `consistency` fails; add worked examples to the judge
prompt if `judging_accuracy` is low.

## Out of scope today

Real Slack or Drive integration, scheduled clue drops, suspect interrogation.

## House rules

Everything stays inside the game. Fictional suspects only. A human can
override any ruling.
