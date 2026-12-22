"""list against advice: does naming tested libraries beat plain advice? Covered prompts, resampling prompts."""
import json, random, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
from score import BY, parse
D = H / "results"; ok = {}
for arm in ("list", "advice"):
    for l in (D / f"scored-{arm}.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(l)
        if r["arm"] == "with": ok[r["prompt"], arm, r["model"], r["rep"]] = r["ok"]
A = [json.loads(l) for l in (D / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]; A = [a for a in A if a["arm"] in ("list", "advice")]
for a in A: a["ok"] = 100 * ok[a["prompt"], a["arm"], a["model"], a["rep"]]; a["lines"] = sum(1 for l in parse(a["answer"])[0].splitlines() if l.strip() and not l.strip().startswith("#"))
m = lambda x: sum(x) / len(x)
for model in (None, *sorted({a["model"] for a in A})):
    for f in ("ok", "lines", "tokens_out", "usd"):
        per = [tuple(m([a[f] for a in A if a["prompt"] == p["id"] and a["arm"] == arm and model in (None, a["model"])]) for arm in ("advice", "list")) for p in BY.values() if p["exam"]]
        d = lambda s: m([y - x for x, y in s]) if f == "ok" else 100 * (sum(y for _, y in s) / sum(x for x, _ in s) - 1)
        r = random.Random(7); b = sorted(d(r.choices(per, k=len(per))) for _ in range(4000))
        print(f"{model or 'both':20}{f:11} advice {m([x for x, _ in per]):9.4g}  list {m([y for _, y in per]):9.4g}  {'points' if f == 'ok' else 'percent'} {d(per):+.1f} [{b[100]:+.1f}, {b[3900]:+.1f}]")
