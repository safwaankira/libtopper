# Second test: a list in AGENTS.md instead of a tool

The model could not run code here. When it could, the list's lead over plain advice was no longer solid: see the [third test](AGENT.md).

**Yes. The list matched or beat the tool on every measure.** Run on 22 December 2026: 480 more attempts, $2.21.

| Covered prompts (18) | Nothing | Tool | Advice only | **List** |
| --- | --- | --- | --- | --- |
| Works first try, both models | 93.9% | 93.3% | 93.3% | **99.4%** |
| Works first try, Sonnet 5.6 | 98.9% | 100% | 94.4% | **100%** |
| Works first try, Haiku 5.5 | 88.9% | 86.7% | 92.2% | **98.9%** |
| Lines of code, Sonnet 5.6 | 62 | 20 | 22 | **15** |
| Lines of code, Haiku 5.5 | 70 | 41 | 31 | **15** |
| Cost per attempt, Sonnet 5.6 | $0.0195 | $0.0115 | $0.0112 | **$0.0080** |

| Uncovered prompts (6) | Nothing | Tool | Advice only | List |
| --- | --- | --- | --- | --- |
| Works first try | 100% | 100% | 100% | 100% |
| Cost per attempt, Sonnet 5.6 | $0.0067 | $0.0092 | $0.0052 | $0.0060 |

**Primary numbers, list against nothing, Sonnet 5.6:** 75% less code on covered prompts (95% interval 65% to 83%). Cost on uncovered prompts changed by -11% (-29% to +15%), so no sign of the extra cost the tool had.

**How much is the exams, and how much is just the advice?** Plain advice does most of the work on code length: Sonnet went from 62 lines to 22 with it, and to 15 with the list. Against advice alone, over both models, the list gave 42% less code (25% to 56%) and 30% lower cost (17% to 41%). On correctness it was 6.1 points better, but the interval (-0.6 to +16.7) includes zero, and most of that gap is one prompt: two-column PDFs, where models given only advice mostly chose PyMuPDF and passed 2 of 10.

**Read the pass rates with care.** The list was 5.6 points better than nothing (+1.1 to +12.2), and about half of that is one date prompt. The two-column PDF prompt also resembles an exam case by the same author.

## Method


`libtopper agents` prints the exam results as a few lines for `AGENTS.md`. Question: does that keep the savings without the extra cost on uncovered jobs?

- Same 24 prompts, hidden checks, models, settings and 5 attempts as the [first test](README.md). One new arm, `list`: 240 attempts.
- It is compared with the first test's `without` attempts, made the same afternoon. They are not repeated.
- **Primary numbers:** Sonnet 5.6's change in lines of code on the 18 covered prompts, and its change in cost on the 6 uncovered prompts.
- **Must not get worse:** pass rate on the covered prompts.
- **Known difference:** the list says "use the library, do not write your own parser". The tool's one-line instruction did not say that. So this compares two ways to ship libtopper, not list against tool alone.
- The list is generated from the exams and was not edited after seeing how models did with it.

**Control, added after seeing the `list` result and before running the control.** The `advice` arm has the list's instruction ("use a well-known library, do not write your own parser") with no library names and no exam results. If `advice` does as well as `list`, the exams add nothing.

Raw answers for all four versions are in `results/attempts.jsonl`. Reproduce the tables with `python eval/savings.py list` and `python eval/head_to_head.py`.
