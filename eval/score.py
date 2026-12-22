"""Install what each answer asked for, run it offline on the hidden cases, and compare the two arms. No model calls."""
import argparse, ast, collections, hashlib, json, os, random, re, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
from libtopper import runner
from prompts import F, PROMPTS
runner.VENVS = Path(os.environ.get("EVAL_VENVS", H / ".venvs")); BY = {p["id"]: p for p in PROMPTS}
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*(\[[A-Za-z0-9_, -]+\])?([=<>!~]=?[0-9][0-9A-Za-z.*]*)?$")
STD = set(sys.stdlib_module_names)

def parses(code):
    try: ast.parse(code); return True
    except (SyntaxError, ValueError): return False

def parse(answer):
    # A closing fence is alone on its line; code may contain ``` in strings, so take the longest span that parses.
    opens = [m.end() for m in re.finditer(r"^```(?:python|py)?[ \t]*\n", answer, re.M | re.I)]
    closes = [m.start() for m in re.finditer(r"^```[ \t]*$", answer, re.M)]
    spans = sorted((answer[i:j] for i in opens for j in closes if j > i), key=len, reverse=True)
    code = next((c for c in spans if "def solve" in c and parses(c)), spans[0] if spans else answer)
    r = re.search(r"^\s*#\s*requires:\s*(.*)$", code, re.M | re.I)
    raw = re.split(r",(?![^\[]*\])", r.group(1)) if r else []
    return code, sorted({x.strip().replace(" ", "") for x in raw if x.strip() and x.strip().lower() not in ("none", "stdlib") and x.strip() not in STD}), bool(r)

def run_answer(p, code, reqs, prefix):
    if any(not NAME.match(r) for r in reqs): return {"ok": False, "why": "bad requirement line"}
    key = "e" + hashlib.sha256(" ".join(reqs).encode()).hexdigest()[:12]
    try: venv, py = runner.install(key, " ".join(reqs) if reqs else "stdlib")
    except RuntimeError as e: return {"ok": False, "why": "install failed", "detail": str(e)[-200:]}
    size, licences = 0.0, True
    if reqs:
        ms = [runner.metadata(venv, py, r) for r in reqs]; size, licences = ms[0]["size_mb"], all(m["permissive"] for m in ms)
    passed, notes = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "answer.py"; f.write_text(code, encoding="utf-8")
        for kind, val, check in p["cases"]:
            hit = {}
            def chk(got, check=check): hit["ok"] = bool(check(got)); return None if hit["ok"] else f"got {str(got)[:120]}"
            case = {"file": val, "as": kind, "check": chk} if kind in ("path", "bytes") else {"input": val if kind == "text" else json.dumps(val), "as": kind, "check": chk}
            r = runner.run_case(py, f, case, F, prefix); passed += r["pass"]
            if not r["pass"]: notes.append(r["note"][:160])
    lic = not p.get("permissive") or licences; mb = not p.get("max_mb") or size <= p["max_mb"]
    return {"ok": passed == len(p["cases"]) and lic and mb, "passed": passed, "total": len(p["cases"]), "licence_ok": lic, "size_ok": mb, "size_mb": size,
            "why": "" if passed == len(p["cases"]) and lic and mb else "; ".join((["licence"] if not lic else []) + (["size"] if not mb else []) + notes)[:400]}

def rate(rows): return sum(r["ok"] for r in rows) / len(rows) if rows else float("nan")

def interval(rows, n=4000):
    """95% interval for (with - without), resampling whole prompts because attempts at one prompt are alike."""
    by = collections.defaultdict(lambda: {"with": [], "without": []})
    for r in rows: by[r["prompt"]][r["arm"]].append(r["ok"])
    d = [sum(v["with"]) / len(v["with"]) - sum(v["without"]) / len(v["without"]) for v in by.values() if v["with"] and v["without"]]
    if len(d) < 2: return None
    rng = random.Random(7); s = sorted(sum(rng.choices(d, k=len(d))) / len(d) for _ in range(n)); return sum(d) / len(d), s[int(n * .025)], s[int(n * .975)]

def main():
    a = argparse.ArgumentParser(); a.add_argument("--attempts", default=str(H / "out" / "attempts.jsonl")); a.add_argument("--arm", default="with", choices=["with", "list", "advice"], help="which arm to compare against without"); o = a.parse_args(); src = Path(o.attempts)
    last = {}
    for l in src.read_text(encoding="utf-8").splitlines():
        d = json.loads(l)
        if d["arm"] not in ("without", o.arm): continue
        d["arm"] = "without" if d["arm"] == "without" else "with"
        if "error" not in d: last[d["prompt"], d["arm"], d["model"], d["rep"]] = d
    prefix = runner.netless(); assert prefix, "needs Linux with unprivileged network namespaces"
    rows, cache = [], {}
    for d in last.values():
        code, reqs, declared = parse(d["answer"]); k = (d["prompt"], code, tuple(reqs))
        if k not in cache: cache[k] = run_answer(BY[d["prompt"]], code, reqs, prefix)
        rows.append({**{x: d[x] for x in ("prompt", "arm", "model", "rep", "tokens_in", "tokens_out", "usd", "finish", "tool_calls")}, "requires": reqs, "declared": declared, **cache[k]})
    # keep only attempts that have a partner in the other arm, so a cut-short run stays fair
    keys = collections.Counter((r["prompt"], r["model"], r["rep"]) for r in rows); rows = [r for r in rows if keys[r["prompt"], r["model"], r["rep"]] == 2]
    (src.parent / ("scored.jsonl" if o.arm == "with" else f"scored-{o.arm}.jsonl")).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    def line(label, rs):
        w, wo = [r for r in rs if r["arm"] == "with"], [r for r in rs if r["arm"] == "without"]; iv = interval(rs)
        print(f"{label:42} without {rate(wo):6.1%}   with {rate(w):6.1%}   n={len(w)} each" + (f"   diff {iv[0]:+.1%} [{iv[1]:+.1%}, {iv[2]:+.1%}]" if iv else ""))
    inside = [r for r in rows if BY[r["prompt"]]["exam"]]; outside = [r for r in rows if not BY[r["prompt"]]["exam"]]
    print("Works first try (every hidden check passes)\n"); line("PRIMARY: 18 prompts inside the exams", inside); line("6 prompts outside the exams", outside)
    for m in sorted({r["model"] for r in rows}): line("  " + m.split("/")[-1], [r for r in inside if r["model"] == m])
    for p in PROMPTS: line("  " + p["id"], [r for r in rows if r["prompt"] == p["id"]])
    w = [r for r in rows if r["arm"] == "with"]; wo = [r for r in rows if r["arm"] == "without"]
    if w and wo:
        print(f"\ncalled pick_library: {sum(any(c['name'] == 'pick_library' for c in r['tool_calls']) for r in w) / len(w):.0%}   false match outside exams: {sum(c['status'] == 'ok' for r in w if not BY[r['prompt']]['exam'] for c in r['tool_calls'])}")
        print(f"mean output tokens: without {sum(r['tokens_out'] for r in wo) / len(wo):.0f}, with {sum(r['tokens_out'] for r in w) / len(w):.0f}   cost: ${sum(r['usd'] for r in rows):.3f}")
if __name__ == "__main__": main()
