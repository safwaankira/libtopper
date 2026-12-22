"""Third test: compare versions on tries completed in all three, resampling prompts."""
import json, random, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
import score
D = H / "results" / "agent"; ARMS = ("without", "advice", "list"); pre = score.runner.netless(); m = lambda x: sum(x) / len(x)
A = [json.loads(l) for l in (D / "attempts.jsonl").read_text(encoding="utf-8").splitlines()]; have = {(a["prompt"], a["arm"], a["rep"]) for a in A}
A = [a for a in A if all((a["prompt"], x, a["rep"]) in have for x in ARMS)]
for a in A:
    code, reqs, _ = score.parse(a["answer"]); r = score.run_answer(score.BY[a["prompt"]], code, reqs, pre); a.update(ok=100 * r["ok"], why=r["why"], reqs=reqs, nruns=len(a["runs"]))
    a["lines"] = sum(1 for l in code.splitlines() if l.strip() and not l.strip().startswith("#"))
print(f"{len(A) // 3} complete sets, prompts {len({a['prompt'] for a in A})}")
P = sorted({a["prompt"] for a in A})
for f in ("usd", "ok", "turns", "nruns", "lines", "tokens_out"):
    per = {x: [m([a[f] for a in A if a["prompt"] == p and a["arm"] == x]) for p in P] for x in ARMS}; print(f"{f:11}" + "".join(f"  {x} {m(per[x]):.4g}" for x in ARMS))
    for base, new in (("advice", "list"), ("without", "list"), ("without", "advice")):
        s = list(zip(per[base], per[new])); d = lambda s: m([y - x for x, y in s]) if f == "ok" else 100 * (sum(y for _, y in s) / sum(x for x, _ in s) - 1)
        r = random.Random(7); b = sorted(d(r.choices(s, k=len(s))) for _ in range(4000)); print(f"            {new} vs {base}: {d(s):+.1f}{' points' if f == 'ok' else '%'} [{b[100]:+.1f}, {b[3900]:+.1f}]")
print("\nFailures"); [print(" ", a["prompt"], a["arm"], a["rep"], a["finish"], "turns", a["turns"], "last run ok" if a["runs"] and a["runs"][-1]["ok"] else "never ran" if not a["runs"] else "last run failed", a["reqs"], a["why"][:150].replace("\n", " ")) for a in A if not a["ok"]]
print("\nPer prompt: dollars, lines"); [print(f"  {p:16}" + "".join(f"  {x} ${m([a['usd'] for a in A if a['prompt'] == p and a['arm'] == x]):.4f} {m([a['lines'] for a in A if a['prompt'] == p and a['arm'] == x]):5.1f}" for x in ARMS), {x: sorted({','.join(a['reqs']) or '-' for a in A if a['prompt'] == p and a['arm'] == x}) for x in ARMS}) for p in P]
