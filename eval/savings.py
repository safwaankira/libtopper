"""Output tokens, cost and code length, with vs without, on the covered prompts. Secondary numbers, not the primary one."""
import json, random, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
from score import BY, parse
D, ARM = H / "results", sys.argv[1] if len(sys.argv) > 1 else "with"   # "with" or "list"
A = [json.loads(l) for l in (D / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]
for a in A: a["lines"] = sum(1 for l in parse(a["answer"])[0].splitlines() if l.strip() and not l.strip().startswith("#"))
mean = lambda x: sum(x) / len(x)
for scope, keep in (("covered", True), ("uncovered", False)):
    for m in sorted({a["model"] for a in A}):
        for f in ("tokens_out", "usd", "lines"):
            per = []
            for p in BY.values():
                if bool(p["exam"]) != keep: continue
                g = {arm: mean([a[f] for a in A if a["model"] == m and a["prompt"] == p["id"] and a["arm"] == arm]) for arm in ("without", ARM)}; per.append((g["without"], g[ARM]))
            ch = lambda s: sum(w for _, w in s) / sum(o for o, _ in s) - 1
            r = random.Random(7); b = sorted(ch(r.choices(per, k=len(per))) for _ in range(4000))
            print(f"{scope:10}{m:20}{f:11} without {mean([o for o, _ in per]):9.4g}  with {mean([w for _, w in per]):9.4g}  change {ch(per):+.0%} [{b[100]:+.0%}, {b[3900]:+.0%}]")
