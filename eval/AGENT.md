# Third test: agents that can run their code

**The list is not proven better than a short note of plain advice.** Run on 22 December 2026 with Claude Sonnet 5.6: 157 of 162 attempts, stopped at the $8 cap ($7.91 spent). The table uses the 49 sets completed in all three versions.

| | Nothing | Plain advice | List | List against advice (95% interval) |
| --- | --- | --- | --- | --- |
| **Cost per attempt (primary)** | $0.057 | $0.055 | $0.041 | -26% (-48 to +20), not solid |
| Passes every hidden check | 98.1% | 100% | 100% | no difference |
| Lines of code | 69 | 26 | 23 | -11% (-37 to +42), not solid |
| Turns | 2.9 | 3.7 | 3.1 | -17% (-30 to +1), not solid |

**Solid: the list against nothing.** 66% less code (55% to 75%) and 42% fewer output tokens (17% to 59%). Cost fell 29%, but that interval (-50 to +5) includes zero.

**Solid: plain advice against nothing.** 62% less code (46% to 75%) and 27% fewer output tokens (8% to 45%), but 27% more turns, so cost did not change (-4%, -32 to +20).

**What changed from the [second test](LIST.md).** There the list clearly beat advice on code and cost, and models given only advice failed the two-column PDF prompt 8 times out of 10. Once Sonnet could run its code, it noticed the scrambled columns and fixed them, every time.

**Where the list did worse than advice.** On cut-off JSON, config files and log timestamps it cost more or produced longer code. Sonnet tested the named library, found gaps, and wrote workarounds instead of switching. Examples from its answers: json-repair keeps the comment in `1//note` as part of the value and keeps `tr` from a cut-off `true` as text; dateparser rejects `+05` offsets. Both libraries had full marks in our exams, so the exams are too shallow.

One attempt failed a hidden check: a hand-written date parser, with no help, that Sonnet never ran.

## Method

In the first two tests the model could not run anything. Real agents can, and may fix their own mistakes. Does the list still help then?

- The 18 covered prompts and their hidden checks, unchanged. Claude Sonnet 5.6, 3 attempts each.
- Three versions: nothing, a short note of plain advice (`ADVICE` in [generate.py](generate.py)), and the list. 162 attempts.
- The model has a `run_python` tool: any PyPI package, no network at run time, up to 10 turns. PDF, Excel and encoding prompts come with sample files. They look like the hidden files but have different content.
- **Primary number:** cost per attempt, list against advice. It counts every turn, so it includes the time spent testing and fixing.
- **Also reported:** pass rate, turns, lines of code, and answers that ran cleanly for the model but fail a hidden check.
- Model-written code runs in bubblewrap with no network, no environment variables and no access to other files.

Reproduce the numbers with `python eval/agent_report.py`. Raw answers are in `results/agent/`.
