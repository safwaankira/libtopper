"""Maintainer side: install each candidate in its own venv, run every case offline, write results.

Isolation per case: fresh process, no network (Linux user+net namespace), CPU/memory/file limits,
empty environment, temp working directory, wall-clock timeout. It limits accidents; it is not a
security boundary for hostile packages, so run it in a throwaway VM or CI job.
"""
import datetime, hashlib, importlib.util, json, os, platform, re, resource, shutil, statistics
import subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAPERS, RESULTS = ROOT / "papers", ROOT / "libtopper" / "results"
VENVS = Path(os.environ.get("LIBTOPPER_VENVS", ROOT / ".venvs"))
CHILD = Path(__file__).with_name("child.py")
TIMEOUT, REPEATS, COOLDOWN_DAYS = 20, 5, 7
PERMISSIVE = re.compile(r"\b(MIT|0?BSD|Apache|ISC|PSF|Python Software|Unlicense|CC0|Zlib|HPND)", re.I)
COPYLEFT = re.compile(r"GPL|Affero|MPL|Mozilla", re.I)

def load(path):
    spec = importlib.util.spec_from_file_location(path.stem + "_paper", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def header(path):
    """Candidate files start with '# package: name' (or 'stdlib') and optional '# import: x'."""
    return dict(re.findall(r"^# (\w+): (.+)$", path.read_text(encoding="utf-8"), re.M))

def install(name, pkg):
    venv = VENVS / name; py = venv / "bin" / "python"
    cutoff = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=COOLDOWN_DAYS)).strftime("%Y-%m-%dT00:00:00Z")
    if not py.exists():
        subprocess.run(["uv", "venv", "-q", "--python", sys.executable, str(venv)], check=True)
        if pkg != "stdlib":
            # wheels only: nothing from the package executes at install time
            r = subprocess.run(["uv", "pip", "install", "-q", "--only-binary", ":all:", "--exclude-newer", cutoff,
                                "--python", str(py), *pkg.split()], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if "KEY" not in k and "TOKEN" not in k})
            if r.returncode:
                shutil.rmtree(venv); raise RuntimeError(r.stderr.strip()[-400:])
    return venv, py

META = """
import importlib.metadata as m, json, sys
n = sys.argv[1]; d = m.distribution(n); md = d.metadata
lic = md.get("License-Expression") or "; ".join(c.split("::")[-1].strip() for c in md.get_all("Classifier") or [] if c.startswith("License ::")) or (md.get("License") or "").splitlines()[0:1]
print(json.dumps({"version": d.version, "license": lic if isinstance(lic, str) else (lic or ["unknown"])[0], "packages": len(list(m.distributions()))}))
"""

def metadata(venv, py, pkg):
    if pkg == "stdlib":
        return {"version": platform.python_version(), "license": "PSF-2.0", "permissive": True, "installed_packages": 0, "size_mb": 0.0}
    name = re.split(r"[\[=<> ]", pkg)[0]
    d = json.loads(subprocess.run([str(py), "-c", META, name], capture_output=True, text=True, check=True).stdout)
    site = next((venv / "lib").glob("python*/site-packages"))
    size = sum(f.stat().st_size for f in site.rglob("*") if f.is_file() and "__pycache__" not in f.parts)
    lic = d["license"][:80]
    return {"version": d["version"], "license": lic, "permissive": bool(PERMISSIVE.search(lic)) and not COPYLEFT.search(lic),
            "installed_packages": d["packages"], "size_mb": round(size / 1e6, 1)}

def limits():
    resource.setrlimit(resource.RLIMIT_CPU, (TIMEOUT, TIMEOUT))
    resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 << 20, 64 << 20))

def netless():
    ok = shutil.which("unshare") and subprocess.run(["unshare", "-rn", "true"], capture_output=True).returncode == 0
    return ["unshare", "-rn"] if ok else []

def run_case(py, snippet, case, fixtures, prefix):
    with tempfile.TemporaryDirectory() as tmp:
        if "file" in case: kind, val = case.get("as", "path"), str(fixtures / case["file"])
        else:
            kind, val = case.get("as", "text"), os.path.join(tmp, "input.txt")
            Path(val).write_text(case["input"], encoding="utf-8", newline="")
        env = {"PATH": "/usr/bin:/bin", "HOME": tmp, "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1", "TZ": "UTC"}
        try:
            p = subprocess.run(prefix + [str(py), "-I", str(CHILD), str(snippet), kind, val, str(REPEATS)],
                               capture_output=True, text=True, timeout=TIMEOUT, cwd=tmp, env=env, preexec_fn=limits)
        except subprocess.TimeoutExpired:
            return {"pass": False, "note": f"timed out after {TIMEOUT}s"}
    lines = [l for l in p.stdout.splitlines() if l.startswith("@@libtopper@@")]
    if not lines: return {"pass": False, "note": f"process died (exit {p.returncode})"}
    r = json.loads(lines[-1][len("@@libtopper@@"):])
    if "error" in r:
        ok = bool(case.get("may_raise"))
        return {"pass": ok, "note": ("rejected it: " if ok else "raised ") + r["error"]}
    problem = case["check"](r["output"])
    return {"pass": not problem, "note": problem or "", "ms": round(r["ms"], 3), "import_ms": round(r["import_ms"], 1)}

def rank_key(c):
    # Ties go to a permissive licence, then the smaller install. Speed varies by machine, so it is last.
    return (-c["passed"], not c["permissive"], c["size_mb"], c["ms"] if c["ms"] is not None else 1e9)

def run_paper(task):
    d = PAPERS / task; paper = load(d / "paper.py"); prefix = netless(); cands = []
    for s in sorted((d / "candidates").glob("*.py")):
        pkg = header(s)["package"]; hint = header(s).get("call", "")
        try: venv, py = install(re.sub(r"\W+", "-", pkg), pkg)
        except RuntimeError as e:
            print(f"  {pkg}: install failed: {e}", file=sys.stderr); raise
        res = {c["id"]: run_case(py, s, c, d / "fixtures", prefix) for c in paper.CASES}
        ms = [r["ms"] for r in res.values() if "ms" in r]
        code = s.read_text(encoding="utf-8")
        cands.append({"name": s.stem, "package": pkg, "call": hint, **metadata(venv, py, pkg),
                      "passed": sum(r["pass"] for r in res.values()), "total": len(res),
                      "ms": round(statistics.median(ms), 3) if ms else None, "cases": res,
                      "code": re.sub(r"^# \w+: .+\n", "", code, flags=re.M).strip() + "\n",
                      "code_sha256": hashlib.sha256(code.encode()).hexdigest()})
        print(f"  {s.stem:22} {cands[-1]['passed']:>2}/{len(res)}  {cands[-1]['ms']} ms  {cands[-1]['size_mb']} MB  {cands[-1]['license']}")
    cands.sort(key=rank_key)
    out = {"task": task, "title": paper.TITLE, "about": paper.ABOUT, "require": paper.REQUIRE, "not": paper.NOT, "contract": paper.CONTRACT,
           "ran_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
           "python": platform.python_version(), "platform": f"{platform.system()} {platform.machine()}", "offline": bool(prefix),
           "cases": [{"id": c["id"], "why": c["why"]} for c in paper.CASES], "candidates": cands}
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"{task}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return out

def main(tasks=None):
    for t in tasks or sorted(p.name for p in PAPERS.iterdir() if (p / "paper.py").exists()):
        print(t); r = run_paper(t)
        for c in r["cases"]:
            if not any(x["cases"][c["id"]]["pass"] for x in r["candidates"]): print(f"  ! nobody passes {c['id']}: check the case")

if __name__ == "__main__": main(sys.argv[1:])
