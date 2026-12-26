# libtopper

**We tested 22 Python libraries to make a list for coding agents. The list couldn't beat one short note in `AGENTS.md`:**

```
## Python libraries

For parsing and file-format jobs, use a well-known, maintained library and do not write your own parser. For any other job, choose as you normally would.
```

[![Lines of code the agent wrote, one bubble per line: 69 with no help, 26 with the note, 23 with our tested list](docs/preview.png)](https://safwaankira.github.io/libtopper/)

**[See the results page](https://safwaankira.github.io/libtopper/)**: every library, every question, and the code that passed.

Our tested list looked like a clear winner while the model could not run its code. Once it could, the lead was gone. So this repo is a write-up with its evidence, more than a tool to install.

## What we found

Claude Sonnet 5.6, able to run code, on 18 parsing and file-format requests with hidden checks:

| | Nothing | The note | Tested list |
| --- | --- | --- | --- |
| Lines of code | 69 | 26 | 23 |
| Cost per attempt | $0.057 | $0.055 | $0.041 |
| Passes every hidden check | 98.1% | 100% | 100% |

- **The note against nothing: 62% less code** (95% interval 46% to 75%). It did not cut cost: the model wrote less but took 27% more turns.
- The list against nothing: 66% less code (55% to 75%).
- The list against the note: no solid difference in code, cost or correctness. The list cost 26% less on average, but that could be chance (48% less to 20% more).
- When the model could *not* run code, the list did beat the note: 42% less code and 30% lower cost. **A benchmark that never lets the agent run code would have told us to ship.**
- An MCP lookup tool did worse than the list, and added cost to unrelated jobs.

### The note has a price

On six jobs it wasn't meant for, such as slugs, email checks and cron times, models added more packages and got nothing for it (second test, Sonnet 5.6 and Haiku 5.5, no code running):

| | Nothing | The note |
| --- | --- | --- |
| Answers that add a package | 27 of 60 | 46 of 60 |
| Average install size | 2.6 MB | 5.6 MB |
| Passes every hidden check | 60 of 60 | 60 of 60 |

Shorter code is also what you would expect when a model imports a parser instead of writing one. Whether 43 fewer lines are worth a dependency is your call.

Three tests, about 1,100 attempts, with every prompt, check and raw answer: [tool](eval/README.md), [list](eval/LIST.md), [agents that run code](eval/AGENT.md).

## The tested list

If you still want named picks, this adds about 400 tokens to `AGENTS.md`. It covers six jobs, all Python: broken JSON from LLMs, mixed-format dates, HTML to Markdown, PDF text, unknown text encodings, and Excel files. It is most likely to help an agent that cannot run code.

Needs [uv](https://docs.astral.sh/uv/). Nothing to clone:

```
uvx --from git+https://github.com/safwaankira/libtopper libtopper agents --write AGENTS.md
```

**Look things up instead:** `libtopper pick "extract text from pdf" --must-pass columns` prints the full code and every known failure. The same lookup is an MCP server (`libtopper mcp`) with `pick_library` and `list_exams`. In our test the server cut code less than the list did, and added 38% to Sonnet's cost on jobs without an exam, so prefer the list.

## What makes a result trustworthy

- **The code you get is the code that ran.** A test fails if a candidate file changes without a re-run (`tests/test_libtopper.py`).
- **It says "not tested" when it has no data**, instead of the nearest match.
- **Ties are shown.** They go to a permissive licence, then the smaller install, then speed.
- **Runs are offline and isolated**: own venv, own process, no network, CPU, memory and time limits (`libtopper/runner.py`).
- **Installs are cautious**: wheels only, and nothing released in the last 7 days.

## Known limits

- Cases are small and hand-written. A high score means "handles these cases", not "best library".
- Each candidate is one short adapter. A better configuration may score higher; send it as a new candidate.
- Timings come from tiny inputs on one machine. Use them for order of magnitude only.
- The exams are shallow. Sonnet found gaps in json-repair and dateparser that our exams, where both have full marks, had missed.
- Tested on Claude models only, with requests and exams by the same author.
- The sandbox limits accidents. It is not a security boundary against a hostile package.

## Re-run or add an exam

```
python -m libtopper run                 # all exams, needs uv and Linux
python -m libtopper run repair-json     # one exam
python -m unittest discover -s tests
```

See [CONTRIBUTING.md](CONTRIBUTING.md). MIT licensed.
