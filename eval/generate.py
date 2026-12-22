"""Ask each model to solve each prompt, with and without libtopper. Standard library only.

  python eval/generate.py --estimate                       price it, no calls
  ANTHROPIC_API_KEY=... python eval/generate.py --cap 5    run it, never past $5

The cap is enforced before each request: the worst-case cost of every request in flight is reserved first.
Finished attempts are saved in eval/out/attempts.jsonl, and a re-run continues from there.
"""
import argparse, json, os, random, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(H.parent)]
from libtopper.mcp import TOOLS, call
from libtopper.pick import agents_block
from prompts import PROMPTS

BASE = os.environ.get("EVAL_BASE_URL", "https://api.anthropic.com/v1")
MODELS = {"claude-sonnet-5-6": (2.0, 10.0), "claude-haiku-5-5": (0.1, 0.5)}  # USD per million tokens (input, output), platform.claude.com, 2026-12-22
MAX_OUT, MAX_TURNS, TOOL_PROMPT = 10000, 5, 290   # thinking counts as output; effort is left at the default
SYSTEM = ("You write Python 3.13. You may use any package on PyPI, or none. You cannot run code here. "
          "Reply with one Python code block and nothing else. Its first line must be `# requires: name, name` "
          "listing the PyPI packages it needs, or `# requires: none`.")
WITH = " Before adding a Python dependency, call `pick_library`. If it says `not_tested`, choose as you normally would."  # the README's line
API_TOOLS = [{"name": t["name"], "description": t["description"], "input_schema": t["inputSchema"]} for t in TOOLS]

ADVICE = """## Python libraries

For parsing and file-format jobs, use a well-known, maintained library and do not write your own parser. For any other job, choose as you normally would.
"""   # control: the list's instruction without its content

def system(arm): return SYSTEM + {"without": "", "with": WITH, "list": "\n\nThe project's AGENTS.md:\n\n" + agents_block(), "advice": "\n\nThe project's AGENTS.md:\n\n" + ADVICE}[arm]
def toks(o): return len(json.dumps(o, ensure_ascii=False)) / 3.2   # rough, on the high side for English and code

class Budget:
    def __init__(s, cap, spent): s.cap, s.spent, s.held, s.lock = cap, spent, 0.0, threading.Lock()
    def hold(s, usd):
        with s.lock:
            if s.spent + s.held + usd > s.cap: return False
            s.held += usd; return True
    def settle(s, held, real):
        with s.lock: s.held -= held; s.spent += real

class OverCap(Exception): pass

def request(model, arm, msgs, budget, extra=None):
    pin, pout = MODELS[model]
    body = {"model": model, "system": system(arm), "messages": msgs, "max_tokens": MAX_OUT, **({"tools": API_TOOLS} if arm == "with" else {}), **(extra or {})}
    worst = ((toks(body) * 1.5 + TOOL_PROMPT) * pin + MAX_OUT * pout) / 1e6
    for attempt in range(5):
        if not budget.hold(worst): raise OverCap
        req = urllib.request.Request(BASE + "/messages", json.dumps(body).encode(), {"content-type": "application/json", "anthropic-version": "2023-06-01", "x-api-key": os.environ["ANTHROPIC_API_KEY"]})
        try:
            with urllib.request.urlopen(req, timeout=300) as r: d = json.load(r)
            i, o = d["usage"]["input_tokens"], d["usage"]["output_tokens"]
            budget.settle(worst, (i * pin + o * pout) / 1e6); return d, i, o
        except urllib.error.HTTPError as e:
            budget.settle(worst, 0); text = e.read()[:300].decode("utf-8", "replace")
            if e.code not in (408, 409, 429, 500, 502, 503, 504, 529) or attempt == 4: raise RuntimeError(f"HTTP {e.code}: {text}")
        except (OSError, ValueError, KeyError) as e:
            budget.settle(worst, worst)   # may have been billed, so count it in full
            if attempt == 4: raise RuntimeError(f"{type(e).__name__}: {e}")
        time.sleep(min(60, 3 * 2 ** attempt) * (0.5 + random.random()))

def attempt(p, arm, model, rep, budget):
    msgs, ti, to, calls = [{"role": "user", "content": p["ask"]}], 0, 0, []
    for turn in range(MAX_TURNS):
        d, i, o = request(model, arm, msgs, budget); ti += i; to += o
        if d["stop_reason"] != "tool_use": break
        msgs.append({"role": "assistant", "content": d["content"]}); results = []   # thinking blocks go back unchanged
        for c in (b for b in d["content"] if b["type"] == "tool_use"):
            try: r = call(c["name"], c["input"])
            except Exception as e: r = {"error": f"{type(e).__name__}: {e}"}
            calls.append({"name": c["name"], "arguments": c["input"], "status": r.get("status"), "pick": r.get("pick")})
            results.append({"type": "tool_result", "tool_use_id": c["id"], "content": json.dumps(r, ensure_ascii=False)})
        msgs.append({"role": "user", "content": results})
    pin, pout = MODELS[model]
    return {"prompt": p["id"], "arm": arm, "model": model, "rep": rep, "answer": "".join(b["text"] for b in d["content"] if b["type"] == "text"), "finish": d["stop_reason"],
            "tool_calls": calls, "tokens_in": ti, "tokens_out": to, "usd": (ti * pin + to * pout) / 1e6}

def estimate(reps):
    lo = hi = 0
    for model, (pin, pout) in MODELS.items():
        a = b = 0
        for p in PROMPTS:
            base = toks([system("without"), p["ask"]]); w = toks([system("with"), p["ask"]]) + toks(API_TOOLS) + TOOL_PROMPT
            res = toks(call("pick_library", {"need": p["exam"] or "send an email"}))
            for out_lo, out_hi, acc in ((500, 3000, 0),):
                a += (base * pin + out_lo * pout) / 1e6 + ((2 * w + res) * pin + (out_lo + 100) * pout) / 1e6
                b += (base * pin + out_hi * pout) / 1e6 + ((3 * w + 2 * res + out_hi) * pin + (out_hi + 800) * pout) / 1e6
        a *= reps; b *= reps; lo += a; hi += b
        print(f"{model:40} ${a:.2f} to ${b:.2f}   ({len(PROMPTS) * 2 * reps} attempts)")
    print(f"{'total':40} ${lo:.2f} to ${hi:.2f}")

def main():
    a = argparse.ArgumentParser(); a.add_argument("--estimate", action="store_true"); a.add_argument("--reps", type=int, default=5)
    a.add_argument("--cap", type=float, help="hard spending limit in USD, across re-runs"); a.add_argument("--workers", type=int, default=6)
    a.add_argument("--only", help="run one prompt id"); a.add_argument("--out", default=str(H / "out" / "attempts.jsonl")); a.add_argument("--arms", default="without,with", help="any of without, with, list")
    a.add_argument("--seconds", type=float, default=1e9, help="start nothing new after this long, then exit cleanly")
    o = a.parse_args(); stop_at = time.time() + o.seconds
    if o.estimate: return estimate(o.reps)
    if not o.cap: a.error("--cap is required for a real run")
    if not os.environ.get("ANTHROPIC_API_KEY"): a.error("set ANTHROPIC_API_KEY")
    out = Path(o.out); out.parent.mkdir(parents=True, exist_ok=True)
    done = [json.loads(l) for l in out.read_text(encoding="utf-8").splitlines()] if out.exists() else []
    seen = {(d["prompt"], d["arm"], d["model"], d["rep"]) for d in done if "error" not in d}
    budget, lock, bad, full = Budget(o.cap, sum(d.get("usd", 0) for d in done)), threading.Lock(), [], threading.Event()
    jobs = [(p, arm, m, r) for r in range(o.reps) for p in PROMPTS if o.only in (None, p["id"]) for m in MODELS for arm in o.arms.split(",") if (p["id"], arm, m, r) not in seen]
    def work(j):
        if full.is_set() or time.time() > stop_at: return
        p, arm, m, r = j
        try: rec = attempt(p, arm, m, r, budget)
        except OverCap: full.set(); return
        except Exception as e: rec = {"prompt": p["id"], "arm": arm, "model": m, "rep": r, "error": str(e)[:300]}; bad.append(rec["error"])
        with lock, out.open("a", encoding="utf-8") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with ThreadPoolExecutor(o.workers) as ex: list(ex.map(work, jobs))
    n = sum(1 for _ in out.open(encoding="utf-8")) if out.exists() else 0
    print(f"{n} saved, {len(jobs)} were left at the start, {len(bad)} failed requests, ${budget.spent:.3f} spent of ${o.cap}" + ("  STOPPED AT THE CAP" if full.is_set() else ""))
    for e in sorted(set(bad))[:5]: print("  ", e)
if __name__ == "__main__": main()
