"""Runs ONE candidate on ONE case inside the candidate's own venv. Prints a JSON line."""
import base64, importlib.util, json, statistics, sys, time

def enc(o):
    if hasattr(o, "isoformat"):
        return o.isoformat()
    if isinstance(o, bytes):
        return {"__bytes__": base64.b64encode(o).decode()}
    return repr(o)

snippet, kind, value, repeats = sys.argv[1:5]
marker = "@@libtopper@@"
out = {}
try:
    if kind == "bytes":
        with open(value, "rb") as f: arg = f.read()
    elif kind == "path": arg = value
    else:
        with open(value, encoding="utf-8", newline="") as f: arg = f.read()
        if kind == "json": arg = json.loads(arg)
    t = time.perf_counter()
    spec = importlib.util.spec_from_file_location("candidate", snippet)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    out["import_ms"] = (time.perf_counter() - t) * 1000
    times = []
    for _ in range(int(repeats)):
        t = time.perf_counter(); res = mod.solve(arg); times.append((time.perf_counter() - t) * 1000)
    out["ms"] = statistics.median(times)
    out["output"] = res
except BaseException as e:
    out["error"] = f"{type(e).__name__}: {e}"[:300]
sys.stdout.write("\n" + marker + json.dumps(out, default=enc) + "\n")
