# Does libtopper help an agent?

This is the first test, of the MCP tool. The [second test](LIST.md) found that a short list in `AGENTS.md` works better.

**No, not on correctness. Yes, on how much the model has to write.** Run on 22 December 2026: 480 attempts, $3.58.

| 18 covered prompts, 90 attempts per cell | Without | With | Change (95% interval) |
| --- | --- | --- | --- |
| **Works first try, both models (primary)** | 93.9% | 93.3% | -0.6 points (-4.4 to +3.3) |
| Works first try, Sonnet 5.6 | 98.9% | 100% | +1.1 points (0 to +3.3) |
| Works first try, Haiku 5.5 | 88.9% | 86.7% | -2.2 points (-10.0 to +4.4) |
| Output tokens, Sonnet 5.6 | 1,918 | 708 | -63% (-73 to -51) |
| Output tokens, Haiku 5.5 | 3,082 | 2,312 | -25% (-47 to -4) |
| Lines of code, Sonnet 5.6 | 62 | 20 | -68% (-78 to -57) |
| Lines of code, Haiku 5.5 | 70 | 41 | -42% (-63 to -22) |
| API cost, Sonnet 5.6 | $0.0195 | $0.0115 | -41% (-52 to -26) |
| API cost, Haiku 5.5 | $0.0016 | $0.0014 | -9% (-29 to +12) |

**On the six uncovered prompts it only adds cost:** 100% pass either way, but +38% cost on Sonnet and +51% on Haiku.

Why: current models already get these jobs right, often by writing their own parser. For JSON repair and dates, neither model used a library once without libtopper. With it, Sonnet used json-repair or dateparser in 23 of 25 attempts on five of those six prompts. Haiku still wrote its own every time.

**What went wrong during the run**
- The first grader cut answers short when the code contained three backticks. It showed 87.8% without and 90.0% with. Both outputs are in `results/`.
- libtopper matched "vali**date** phone numbers" to the date exam in 5 attempts. The model ignored it each time and passed. Fixed afterwards; the numbers above are from the version with the bug.
- Three attempts hit the 10,000-token limit and count as failures.
- Haiku called libtopper in only 48 of 90 covered attempts.

## Method, as written before the run


**Question.** Given the same coding request, does the code work first try more often when the model can call libtopper?

- **Prompts:** 24. Eighteen are jobs the exams cover, six are not (`prompts.py`).
- **Arms:** the same model and request, `without` and `with` the two libtopper tools plus the one line the main README tells people to add.
- **Models:** Claude Sonnet 5.6 and Claude Haiku 5.5, through the Claude API, at default settings.
- **Attempts:** 5 per prompt, arm and model, 480 in total. The model writes one file and cannot run code.
- **Pass:** the answer installs, meets any licence or size limit in the request, and gets every hidden check right.
- **Primary number:** pass rate on the 18 covered prompts, `with` minus `without`, with a 95% interval from resampling prompts.
- **Also reported:** the six uncovered prompts (does it do harm?), each model, each prompt, wrong matches, tokens and cost.

The result is reported whichever way it goes. Prompts and checks do not change after the first model call; if a check turns out to be wrong, the fix and both scores are reported.

**Hidden checks are not exam cases.** They use different inputs and files. All 18 covered prompts can be solved by at least one library in the exams, and no single library setup solves all of its area's prompts in PDF text. libtopper's default PDF pick fails `pdf-paper` unless the agent asks for the `columns` case.

**Limits.** The same author wrote the exams and these prompts, so they probably test similar things. The model cannot run code, and real agents can, which may shrink any gap. Eighteen prompts is a small sample.

```
python eval/generate.py --estimate
ANTHROPIC_API_KEY=... python eval/generate.py --cap 5
python eval/score.py                       # grades eval/out
python eval/savings.py                     # tokens, cost, lines, from eval/results
```
