"""Answer 'which library should I use?' from committed exam results. No network, no guessing."""
import json, re
from functools import lru_cache
from pathlib import Path

RESULTS = Path(__file__).with_name("results")

@lru_cache
def exams():
    return {d["task"]: d for d in (json.loads(p.read_text(encoding="utf-8")) for p in sorted(RESULTS.glob("*.json")))}

def match(need):
    """Exam ids that fit. An empty list means 'not tested', which is a valid answer."""
    if need in exams(): return [need]
    q = need.lower()
    return [t for t, d in exams().items() if all(re.search(rf"\b(?:{r})", q) for r in d["require"])
            and not any(re.search(rf"\b{n}", q) for n in d["not"])]

def pick(need, must_pass=(), permissive_only=False, max_size_mb=None):
    tasks = match(need)
    if not tasks:
        return {"status": "not_tested", "message": "No exam matched these words. If a task below is the same job, call again with its id as need. Otherwise nothing here is tested for it, so choose as you normally would.",
                "tested_tasks": {t: d["title"] for t, d in exams().items()}}
    if len(tasks) > 1:
        return {"status": "ambiguous", "message": "Several exams fit. Ask again with one of these task ids.", "tasks": {t: exams()[t]["title"] for t in tasks}}
    d = exams()[tasks[0]]; ids = [c["id"] for c in d["cases"]]
    unknown = [m for m in must_pass if m not in ids]
    if unknown:
        return {"status": "unknown_case", "message": f"No such case: {', '.join(unknown)}", "cases": {c["id"]: c["why"] for c in d["cases"]}}
    fits = [c for c in d["candidates"] if all(c["cases"][m]["pass"] for m in must_pass)
            and (not permissive_only or c["permissive"]) and (max_size_mb is None or c["size_mb"] <= max_size_mb)]
    if not fits:
        return {"status": "none_qualify", "task": d["task"], "message": "No tested library meets every condition.",
                "scores": {c["name"]: f"{c['passed']}/{c['total']}" for c in d["candidates"]}}
    why = {c["id"]: c["why"] for c in d["cases"]}
    def fails(c): return {k: {"case": why[k], "what_happened": r["note"]} for k, r in c["cases"].items() if not r["pass"]}
    top = fits[0]
    return {"status": "ok", "task": d["task"], "answers": d["title"], "pick": top["name"], "install": None if top["package"] == "stdlib" else top["package"],
            "version_tested": top["version"], "score": f"{top['passed']}/{top['total']}", "license": top["license"],
            "permissive_license": top["permissive"], "size_mb": top["size_mb"], "contract": d["contract"], "code": top["code"],
            "known_failures": fails(top),
            "tied_with": [{"name": c["name"], "fails": list(fails(c))} for c in fits[1:] if c["passed"] == top["passed"]],
            "others": {c["name"]: f"{c['passed']}/{c['total']}" for c in fits[1:] if c["passed"] < top["passed"]},
            "tested_on": f"{d['ran_at']}, Python {d['python']}, {d['platform']}"}

START, END = "<!-- libtopper:start -->", "<!-- libtopper:end -->"

def agents_block():
    """The whole result set as a short list for AGENTS.md, for agents that should not spend a tool call."""
    out = [START, "## Tested Python libraries", "",
           "For these jobs, use the library below and do not write your own parser. Each scored highest on a real test run. For any other job, choose as you normally would.", ""]
    def use(c):
        code, _, note = c["call"].partition(" | ")
        name = "the standard library" if c["package"] == "stdlib" else f"`{c['package'].replace(' ', '` + `')}`"
        return f"{name}, `{code}`" + (f" ({note})" if note else "")
    for d in exams().values():
        top = d["candidates"][0]; line = f"- {d['title']}: {use(top)}."; other = {}
        for case in d["cases"]:
            if not top["cases"][case["id"]]["pass"]:
                alt = next((c for c in d["candidates"] if c["call"] and c["cases"][case["id"]]["pass"]), None)
                other.setdefault(use(alt) if alt else "", []).append(case["why"].rstrip("."))
        for alt, whys in other.items(): line += f" It fails on: {'; '.join(whys)}." + (f" For that, use {alt}." if alt else "")
        out.append(line)
    return "\n".join(out + [END]) + "\n"

def write_block(path):
    """Add the block to a file, or replace the one already there. Everything else in the file is left alone."""
    p = Path(path); old = p.read_text(encoding="utf-8") if p.exists() else ""; new = agents_block()
    if START in old and END in old: text = old[:old.index(START)] + new + old[old.index(END) + len(END):].removeprefix("\n")
    else: text = old + ("" if not old or old.endswith("\n\n") else "\n" if old.endswith("\n") else "\n\n") + new
    p.write_text(text, encoding="utf-8")
