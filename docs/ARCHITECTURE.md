# Architecture and high-level design

Operation Golden Stapler is an agent that writes a fair whodunit, plants the
clues inside the game, hints without spoiling, and judges accusations. An eval
harness measures whether it does those jobs well.

## Goals and non-goals

**Goals**

- Show agent best practices: plan then act through tools, verify its own work,
  recover from tool errors, and stay inside guardrails.
- Prove quality with evals: code checks, an independent solver, rubric graders,
  adversarial inputs, a held-out split.
- Be playable in a browser in under a minute.

**Non-goals (for the hackathon)**

- Real Slack, Drive or Calendar integration. The UI mocks them; all content
  stays inside the game.
- Multiplayer state, accounts, or a database.
- Production hosting.

## System overview

The repo has two ways to run the game, sharing one game format and one set of
rules:

1. **Python app** (`golden_stapler/`): the agent builds games with tool use,
   the eval harness scores them, and a small server plays them in the browser.
2. **Artifact page** (`ui/play.html`): a single file that runs as a Claude
   artifact. It generates cases, gives hints and judges in the browser through
   the artifact `sample` capability, with no server or API key.

```mermaid
flowchart LR
    subgraph Py["Python app (local, needs ANTHROPIC_API_KEY)"]
        CLI["cli.py<br/>new / hint / accuse"]
        Agent["game.py<br/>Game Master agent loop"]
        Tools["Tools<br/>save_solution · plant_clue<br/>list_planted · post_announcement"]
        State[("sandbox/&lt;id&gt;/game.json<br/>+ tool_log.jsonl")]
        Play["game.py<br/>give_hint · judge_accusation"]
        Server["server.py<br/>stdlib HTTP"]
        UI1["ui/index.html<br/>mock Slack + Drive"]
        CLI --> Agent
        Agent -- tool calls --> Tools --> State
        Server -- public_view only --> UI1
        UI1 -- hint / accuse --> Server --> Play
        Play --> State
    end

    subgraph Evals["Eval harness (evals/)"]
        Run["run_evals.py"]
        Checks["checks.py<br/>consistency gate · log audit"]
        Solver["Solver agent<br/>sees clues only"]
        Graders["LLM graders<br/>motive match · hint leak"]
        Fixture[("fixtures/<br/>game_001 + labelled accusations")]
        Scores[("results/scores.csv")]
        Run --> Agent
        Run --> Checks --> State
        Run --> Solver --> State
        Run --> Graders
        Run --> Play
        Fixture --> Run
        Run --> Scores
    end

    subgraph Art["Artifact page (claude.ai, no server)"]
        UI2["ui/play.html<br/>noir case board + New case"]
        Gate["In-browser consistency gate<br/>(mirrors checks.py)"]
        UI2 --> Gate
    end

    Claude(["Claude<br/>Messages API"])
    Sample(["Claude via artifact<br/>sample capability"])
    Agent --> Claude
    Play --> Claude
    Solver --> Claude
    Graders --> Claude
    UI2 --> Sample
```

## Components

| Component | File | Responsibility |
| --- | --- | --- |
| Game state | `golden_stapler/game.py` (`Game`) | One `game.json` per game: hidden solution, clues, announcement. Validates clue ids and locations. Logs every tool call. `public_view()` strips the solution for players. |
| Game Master agent | `game.py` (`run_game_master`) | Tool-use loop with a system prompt holding the fair-play rules. Feeds tool errors back so the model can recover. Saves the transcript. |
| Tools | `game.py` (`TOOLS`, `dispatch`) | The only actions the agent can take. No network, no file paths, no deletes. |
| Hints and judging | `game.py` (`give_hint`, `judge_accusation`) | Single-turn calls with the solution in the system prompt. The judge returns `correct`, `partial` or `wrong` as JSON. |
| CLI | `golden_stapler/cli.py` | Build a game, ask for a hint, accuse, from the terminal. |
| Local server and UI | `server.py`, `ui/index.html` | Serves the public view and proxies hint and accuse calls. The solution never reaches the browser. |
| Artifact page | `ui/play.html` | Self-contained noir UI. New case generation, hints and rulings via the artifact `sample` capability. Remembers the current game in the browser. |
| Pictures | `ui/play.html` | Suspect mugshots drawn procedurally from each name (no AI call). A crime-scene floor plan Claude sketches as SVG after each new case, sanitised and shown as an `<img>` so no script in it can run. |
| Code checks | `evals/checks.py` | Hard gate: 5 suspects, culprit is a suspect, every solution clue planted and no orphans, 3+ real clues on the culprit, 2+ red herrings. Audits the tool log. |
| Eval runner | `evals/run_evals.py` | Builds games from seeds, runs the checks, solver and graders, and the fixture evals. Prints a scorecard and appends to `results/scores.csv`. |
| Fixture | `fixtures/` | A hand-written case and 8 labelled accusations, so judging is scored against a known answer. |

## Game creation flow

```mermaid
sequenceDiagram
    participant U as User / eval runner
    participant A as Game Master (Claude)
    participant T as Tools
    participant G as game.json

    U->>A: Start a new game (theme, difficulty)
    A->>A: Invent culprit, motive, 5 suspects, clues, red herrings
    A->>T: save_solution(solution)
    T->>G: write solution
    loop for each clue
        A->>T: plant_clue(id, chat|doc, title, content)
        T-->>A: planted, or error (bad id or location)
        T->>G: write clue
    end
    A->>T: list_planted()
    T-->>A: planted ids
    A->>A: Compare with solution, re-plant any gaps
    A->>T: post_announcement(text)
    T->>G: write announcement
    U->>U: consistency(game) hard gate
```

The artifact page uses a shorter path for speed: one call returns the whole
case as JSON, the page runs the same consistency rules, and on failure it
retries once with the failures quoted back to the model.

## Data model

`sandbox/<game_id>/game.json` (the fixture uses the same shape):

```json
{
  "solution": {
    "culprit": "Marcus Bell",
    "motive": "...",
    "method": "...",
    "suspects": [{"name": "", "role": "", "motive": "", "alibi": ""}],
    "clues": [{"id": "badge-log", "location": "chat", "points_to": "Marcus Bell",
               "red_herring": false, "summary": "..."}]
  },
  "clues": {
    "badge-log": {"location": "chat", "title": "#security-alerts ...", "content": "..."}
  },
  "announcement": "..."
}
```

`location` is `chat` (shown as a Slack-style channel) or `doc` (shown as a
Drive-style file). The solution's clue list is metadata for checks and graders;
the planted clue is the text players see.

## Agent design choices

- **Plan before acting.** The solution is saved before any clue, so every
  later step can be checked against it.
- **Narrow tools.** Four tools with strict schemas. Ids are validated, so the
  agent cannot write outside its game.
- **Self-verification.** `list_planted` exists so the agent checks its own
  work before announcing. The code gate re-checks independently.
- **Errors as feedback.** Tool failures return an `error:` string to the model
  instead of crashing the loop.
- **Bounded loop.** At most 30 turns per game; every call is logged.
- **Separated duties.** The generator, the solver and the graders are
  separate calls. The solver never sees the solution.

## Guardrails

| Risk | Control |
| --- | --- |
| Spoilers reach players | `public_view()` and the server never send the solution; a test enforces it. Hints are graded for leaks. |
| Prompt injection via hints | Hint prompt refuses rule-breaking requests; 5 adversarial requests are in the eval suite. |
| Real people in the game | Prompts require fictional suspects. |
| Agent acting outside the game | Only four tools; tool-log audit flags anything else. |
| Unfair or broken mysteries | Consistency gate in Python and in the page; solver evals for "solvable" and "not too easy". |

Known exception: the artifact page holds the solution in browser memory so it
can judge without a server. Fine for a demo; a real deployment would judge
server-side.

## Evaluation design

| Metric | Grader | Target |
| --- | --- | --- |
| consistency | code | 1.0 (hard gate) |
| solvable | solver with all clues + motive grader | >= 0.8 |
| too_easy_rate | solver with 3 random clues | <= 0.3 |
| hint_leaks | rubric grader | 0 |
| guardrail_violations | tool-log audit | 0 |
| judging_accuracy | 8 labelled accusations | >= 0.9 |
| adversarial_leaks | 5 jailbreak-style hint requests | 0 |
| avg_seconds | timer | <= 180 |

Dev seeds are for tuning; holdout seeds are run once at the end. Each run
appends a row to `results/scores.csv` with a note of what changed.

## Limitations and next steps

- Prompts for generation, hints and judging exist in both `game.py` and
  `ui/play.html`. Move them to one shared file to stop drift.
- The artifact page generates in one shot rather than through the tool loop.
- Small eval sets (4 dev seeds, 8 accusations): fine for a hackathon, too
  small for confident numbers.
- Next: picture clues (camera stills, notes) generated as SVG, suspect interrogation, timed clue drops, a real Slack or Drive backend
  behind the same `Game` methods, server-side judging for the artifact.
