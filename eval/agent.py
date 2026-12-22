"""Third test: the model can run code before it answers. Same prompts and hidden checks, Claude Sonnet 5.6 only.

  uv run --no-project --python 3.13 python eval/agent.py --cap 8 --out eval/out-agent/attempts.jsonl

Model-written code runs in bubblewrap: no network, no environment variables, no home folder, its own process space.
Packages are wheels only (nothing executes on install) and at least 7 days old. The spending cap is the one in generate.py.
An attempt that is cut off between turns is saved and continues on the next run.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
import generate as G
from libtopper import runner
from prompts import PROMPTS
from score import NAME

MODEL, ARMS, MAX_TURNS, KEEP = "claude-sonnet-5-6", ("without", "advice", "list"), 10, 4000
runner.VENVS = Path(os.environ.get("EVAL_VENVS", "/tmp/libtopper-agent-venvs"))
SAMPLES = {"pdf-invoice": ["bill.pdf"], "pdf-paper": ["paper.pdf"], "pdf-letters": ["letter.pdf", "notes-locked.pdf"], "xlsx-customers": ["shop.xlsx"], "xlsx-ledger": ["shop.xlsx"], "xlsx-small": ["shop.xlsx"],
           "enc-europe": ["es.txt", "de.txt", "u8.txt", "bom.txt"], "enc-asia": ["ja.txt", "ko.txt", "zh.txt", "tw.txt"], "enc-russian": ["ru.txt", "ru-koi.txt", "ru16.txt"]}
BASE = ("You write Python 3.13. You may use any package on PyPI, or none. You can run code with the run_python tool to check your work. "
        "When you are done, reply with one Python code block and nothing else. Its first line must be `# requires: name, name` "
        "listing the PyPI packages it needs, or `# requires: none`.")
TOOL = [{"name": "run_python", "description": "Run a Python 3.13 script and get what it prints. Each run starts fresh, with no network. Sample files, if any, are in the current folder.",
         "input_schema": {"type": "object", "required": ["code"], "properties": {"code": {"type": "string"}, "packages": {"type": "array", "items": {"type": "string"}, "description": "PyPI packages to install first"}}}}]
def system(arm): return BASE + G.system(arm)[len(G.SYSTEM):]
def ask(p):
    s = SAMPLES.get(p["id"]); return p["ask"] + (f"\n\nSample file{'s' * (len(s) > 1)} in the current folder: {', '.join(s)}. Other files will look similar but not be the same." if s else "")

_locks, _guard = {}, threading.Lock()
def sandbox(code, packages, samples):
    packages = sorted({str(x).strip().replace(" ", "") for x in packages or [] if str(x).strip()})
    if any(not NAME.match(x) for x in packages): return "Error: packages must be plain PyPI names."
    key = "a" + hashlib.sha256(" ".join(packages).encode()).hexdigest()[:12]
    with _guard: lock = _locks.setdefault(key, threading.Lock())
    with lock:
        try: venv, py = runner.install(key, " ".join(packages) or "stdlib")
        except RuntimeError as e: return "Install failed: " + str(e)[-600:]
    real = Path(os.path.realpath(sys.executable)).parent.parent.parent   # uv keeps versioned folders and links side by side
    with tempfile.TemporaryDirectory() as t:
        for s in samples: shutil.copy(H / "samples" / s, t)
        (Path(t) / "main.py").write_text(code, encoding="utf-8")
        cmd = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--setenv", "PATH", "/usr/bin", "--setenv", "HOME", "/work", "--setenv", "LANG", "C.UTF-8",
               "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64", "--symlink", "usr/bin", "/bin", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",
               "--ro-bind", str(real), str(real), "--ro-bind", str(venv), str(venv), "--bind", t, "/work", "--chdir", "/work", str(py), "main.py"]
        try: p = subprocess.run(cmd, capture_output=True, timeout=30, preexec_fn=runner.limits, env={"PATH": "/usr/bin:/bin"})
        except subprocess.TimeoutExpired: return "Stopped after 30 seconds."
    o = (p.stdout + (b"\n[stderr]\n" + p.stderr if p.stderr else b"")).decode("utf-8", "replace")
    if len(o) > KEEP: o = o[:KEEP // 2] + "\n... cut ...\n" + o[-KEEP // 2:]
    return (o or "(no output)") + ("" if p.returncode == 0 else f"\n[exit code {p.returncode}]")

def attempt(p, arm, rep, budget, stop_at, st):
    """Returns (record, finished)."""
    st = st or {"msgs": [{"role": "user", "content": ask(p)}], "ti": 0, "to": 0, "runs": [], "turns": 0}; pin, pout = G.MODELS[MODEL]
    def rec(**k): return {"prompt": p["id"], "arm": arm, "model": MODEL, "rep": rep, "tokens_in": st["ti"], "tokens_out": st["to"], "usd": (st["ti"] * pin + st["to"] * pout) / 1e6, **k}
    while True:
        if time.time() > stop_at: return rec(partial=st), False
        last = st["turns"] == MAX_TURNS - 1
        try: d, i, o = request(arm, st["msgs"], budget, last)
        except G.OverCap: return rec(partial=st), False
        st["ti"] += i; st["to"] += o; st["turns"] += 1
        uses = [b for b in d["content"] if b["type"] == "tool_use"]
        if d["stop_reason"] != "tool_use" or not uses:
            return rec(answer="".join(b["text"] for b in d["content"] if b["type"] == "text"), finish=d["stop_reason"], tool_calls=[], turns=st["turns"], runs=st["runs"]), True
        res = []
        for u in uses:
            a = u["input"]; out = sandbox(a.get("code", ""), a.get("packages"), SAMPLES.get(p["id"], [])) if u["name"] == "run_python" and isinstance(a.get("code"), str) else "Error: code must be a string."
            st["runs"].append({"packages": a.get("packages") or [], "ok": "[exit code" not in out and not out.startswith(("Install failed", "Error", "Stopped"))}); res.append({"type": "tool_result", "tool_use_id": u["id"], "content": out})
        st["msgs"] += [{"role": "assistant", "content": d["content"]}, {"role": "user", "content": res}]

def request(arm, msgs, budget, last):
    # reuse generate.request (cap, retries) with this test's system prompt and tool
    return G.request(MODEL, arm, msgs, budget, extra={"system": system(arm), "tools": TOOL, **({"tool_choice": {"type": "none"}} if last else {})})

def main():
    a = argparse.ArgumentParser(); a.add_argument("--cap", type=float, required=True); a.add_argument("--reps", type=int, default=3); a.add_argument("--workers", type=int, default=12)
    a.add_argument("--seconds", type=float, default=1e9); a.add_argument("--only"); a.add_argument("--out", default=str(H / "out-agent" / "attempts.jsonl")); o = a.parse_args(); stop = time.time() + o.seconds
    out = Path(o.out); out.parent.mkdir(parents=True, exist_ok=True); part = out.with_name("partial.jsonl")
    def load(f): return [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []
    k = lambda d: (d["prompt"], d["arm"], d["rep"]); done = {k(d): d for d in load(out) if "error" not in d}; half = {k(d): d for d in load(part) if k(d) not in done}
    budget = G.Budget(o.cap, sum(d["usd"] for d in [*done.values(), *half.values()])); lock = threading.Lock(); bad = []
    jobs = [(p, arm, r) for r in range(o.reps) for p in PROMPTS if p["exam"] and o.only in (None, p["id"]) for arm in ARMS if (p["id"], arm, r) not in done]
    jobs.sort(key=lambda j: (j[0]["id"], j[1], j[2]) not in half)   # finish what was started first
    def work(j):
        p, arm, r = j; h = half.get((p["id"], arm, r))
        if time.time() > stop: return
        try: rec, fin = attempt(p, arm, r, budget, stop, h and h["partial"])
        except Exception as e: bad.append(f"{p['id']} {arm} {r}: {type(e).__name__}: {e}"[:300]); return
        with lock, (out if fin else part).open("a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with ThreadPoolExecutor(o.workers) as ex: list(ex.map(work, jobs))
    n = len(load(out)); print(f"{n} finished of {len(done) + len(jobs)}, {len(bad)} errors, ${budget.spent:.3f} spent of ${o.cap}")
    for b in bad[:5]: print("  ", b)
if __name__ == "__main__": main()
