"""Minimal MCP server over stdio (JSON-RPC, one message per line). Standard library only."""
import json, sys
from . import __version__
from .pick import exams, pick

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
RO = {"readOnlyHint": True, "openWorldHint": False}
TOOLS = [
 {"name": "pick_library", "annotations": RO,
  "description": "Call BEFORE adding a Python dependency. Returns the library that scored highest on a real test run, the exact code that passed, its known failures, licence and install size. Says 'not_tested' when there is no data.",
  "inputSchema": {"type": "object", "required": ["need"], "properties": {
    "need": {"type": "string", "description": "The job in a few words, e.g. 'fix broken JSON from an LLM', or an exam id from list_exams"},
    "must_pass": {"type": "array", "items": {"type": "string"}, "description": "Case ids that matter here (see list_exams), e.g. ['table']"},
    "permissive_only": {"type": "boolean", "description": "Leave out GPL, AGPL, LGPL and MPL packages"},
    "max_size_mb": {"type": "number", "description": "Largest acceptable install, dependencies included"}}}},
 {"name": "list_exams", "annotations": RO, "description": "List every tested task with its cases, so you can choose must_pass ids.",
  "inputSchema": {"type": "object", "properties": {}}},
]

def call(name, a):
    if name == "pick_library":
        if not isinstance(a.get("need"), str): raise ValueError("need must be a string")
        return pick(a["need"], tuple(a.get("must_pass") or ()), bool(a.get("permissive_only")), a.get("max_size_mb"))
    if name == "list_exams":
        return {t: {"title": d["title"], "cases": {c["id"]: c["why"] for c in d["cases"]}} for t, d in exams().items()}
    raise KeyError(name)

def handle(m):
    method, p = m.get("method"), m.get("params") or {}
    if method == "initialize":
        v = p.get("protocolVersion")
        return {"protocolVersion": v if v in VERSIONS else VERSIONS[0], "capabilities": {"tools": {}}, "serverInfo": {"name": "libtopper", "version": __version__}}
    if method == "ping": return {}
    if method == "tools/list": return {"tools": TOOLS}
    if method == "tools/call":
        try: text, err = json.dumps(call(p.get("name"), p.get("arguments") or {}), ensure_ascii=False, indent=1), False
        except KeyError: text, err = f"Unknown tool: {p.get('name')}", True
        except (ValueError, TypeError) as e: text, err = f"Bad arguments: {e}", True
        return {"content": [{"type": "text", "text": text}], "isError": err}
    return None

def serve(inp=None, out=None):
    inp, out = inp or sys.stdin, out or sys.stdout
    def send(o): out.write(json.dumps({"jsonrpc": "2.0", **o}, ensure_ascii=False) + "\n"); out.flush()
    for line in inp:
        if not line.strip(): continue
        try: m = json.loads(line)
        except ValueError: send({"id": None, "error": {"code": -32700, "message": "Parse error"}}); continue
        if not isinstance(m, dict): send({"id": None, "error": {"code": -32600, "message": "Invalid request"}}); continue
        if "id" not in m: continue            # notification
        r = handle(m)
        send({"id": m["id"], "result": r} if r is not None else {"id": m["id"], "error": {"code": -32601, "message": "Method not found"}})
