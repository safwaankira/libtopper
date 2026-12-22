import argparse, json, sys
from .pick import agents_block, exams, pick, write_block

def show(r):
    if r["status"] != "ok":
        print(r["message"])
        for group in ("tested_tasks", "tasks", "cases", "scores"):
            for k, v in r.get(group, {}).items(): print(f"  {k:22} {v}")
        return 1
    print(f"{r['pick']}  {r['score']}  ({r['license']}, {r['size_mb']} MB)")
    print(f"install: {'nothing, it is built in' if not r['install'] else 'pip install ' + ' '.join(repr(p) if '[' in p else p for p in r['install'].split())}   tested: {r['version_tested']}")
    for f in r["known_failures"].values(): print(f"fails:   {f['case']}")
    for t in r["tied_with"]: print(f"tied:    {t['name']}" + (f", which fails {', '.join(t['fails'])}" if t["fails"] else ""))
    if r["others"]: print("others:  " + ", ".join(f"{k} {v}" for k, v in r["others"].items()))
    print("\n" + r["code"], end=""); return 0

def main(argv=None):
    a = argparse.ArgumentParser(prog="libtopper", description="Library picks backed by code that was actually run.")
    s = a.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("pick", help="get the top library for a job"); p.add_argument("need", nargs="+")
    p.add_argument("--must-pass", action="append", default=[], metavar="CASE"); p.add_argument("--permissive", action="store_true")
    p.add_argument("--max-mb", type=float); p.add_argument("--json", action="store_true")
    s.add_parser("exams", help="list tested tasks and cases"); s.add_parser("mcp", help="run the MCP server on stdio")
    g = s.add_parser("agents", help="print the tested picks as a list for AGENTS.md"); g.add_argument("--write", metavar="FILE", help="add or update the list in this file")
    r = s.add_parser("run", help="re-run exams (from a source checkout)"); r.add_argument("tasks", nargs="*")
    o = a.parse_args(argv)
    if o.cmd == "mcp":
        from .mcp import serve; serve(); return 0
    if o.cmd == "agents":
        if o.write: write_block(o.write); print(f"Updated {o.write}")
        else: print(agents_block(), end="")
        return 0
    if o.cmd == "run":
        from . import runner
        if not runner.PAPERS.is_dir(): print("Exam papers are not in the installed package. Run this from a source checkout.", file=sys.stderr); return 2
        runner.main(o.tasks); return 0
    if o.cmd == "exams":
        for t, d in exams().items():
            print(f"{t}: {d['title']}")
            for c in d["cases"]: print(f"  {c['id']:18} {c['why']}")
        return 0
    res = pick(" ".join(o.need), tuple(o.must_pass), o.permissive, o.max_mb)
    if o.json: print(json.dumps(res, indent=1, ensure_ascii=False)); return 0 if res["status"] == "ok" else 1
    return show(res)
