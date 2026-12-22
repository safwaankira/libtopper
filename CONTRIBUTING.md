# Contributing

**Add a library:** create `papers/<task>/candidates/<name>.py`. First line `# package: <pip name>`, then a `solve()` that follows `CONTRACT` in `paper.py`. Keep it to what a careful developer would write from the docs, with no special-casing of exam inputs.

**Add a case:** append to `CASES` in `papers/<task>/paper.py`. It needs one right answer that no reasonable person disputes, and at least one library must pass it. Real bug reports make the best cases; link them.

**Dispute a result:** open an issue with the code you think is fairer. If it is, it replaces the adapter.

**Add an exam:** copy a folder in `papers/`. Aim for 8 to 15 cases and at least 3 libraries, plus `stdlib` where it makes sense. Fill in `REQUIRE` (words a request must contain) and `NOT` (other jobs that share them).

Then run `python -m libtopper run <task>`, the tests, and commit the new file in `libtopper/results/`.

Library maintainers may add their own library. Say so in the pull request.
