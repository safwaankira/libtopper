import hashlib, html, io, json, re, unittest
from pathlib import Path
from libtopper.mcp import serve
import tempfile
from libtopper.pick import agents_block, exams, match, pick, write_block
ROOT = Path(__file__).resolve().parent.parent

class T(unittest.TestCase):
    def test_every_exam_is_solvable_and_not_stale(self):
        for t, d in exams().items():
            for c in d["cases"]:
                self.assertTrue(any(x["cases"][c["id"]]["pass"] for x in d["candidates"]), f"{t}/{c['id']}: nobody passes")
            for c in d["candidates"]:
                src = (ROOT / "papers" / t / "candidates" / f"{c['name']}.py").read_bytes()
                self.assertEqual(hashlib.sha256(src).hexdigest(), c["code_sha256"], f"{t}/{c['name']}: re-run the exam")
            self.assertTrue(d["offline"])
    def test_matching(self):
        for q, want in {"fix malformed json from gpt": "repair-json", "parse LLM JSON output": "repair-json", "get text out of a PDF": "extract-pdf-text",
                        "turn a web page into markdown": "html-to-markdown", "read an excel spreadsheet": "read-xlsx", "parse human dates": "parse-dates", "parse dates written in many formats": "parse-dates",
                        "detect file encoding": "decode-unknown-text", "load xlsx": "read-xlsx", "read an xlsx file, keeping dates as dates": "read-xlsx", "pdf text extraction": "extract-pdf-text", "json-repair alternative for llm output": "repair-json", "html to md": "html-to-markdown", "natural language date parsing": "parse-dates"}.items(): self.assertEqual(match(q), [want], q)
        for q in ("resize an image", "send an email", "connect to postgres", "parse yaml", "generate a pdf report", "validate a json schema",
                  "render markdown to html", "write an excel file", "text to speech", "convert markdown to html", "ocr a scanned pdf", "html to pdf", "merge pdf files", "format a date", "encode text as base64", "parse and validate phone numbers to E.164", "update a parser", "extract tables from a PDF", "extract tables from a scanned PDF", "extract the main article text from a web page as markdown", "help"):
            self.assertEqual(pick(q)["status"], "not_tested", q)
    def test_filters(self):
        r = pick("extract-pdf-text", must_pass=("table",)); self.assertNotIn("table", r["known_failures"]); self.assertEqual(r["status"], "ok")
        self.assertEqual(pick("extract-pdf-text", must_pass=("nope",))["status"], "unknown_case")
        self.assertEqual(pick("extract-pdf-text", max_size_mb=0.001)["status"], "none_qualify")
    def test_agents_block(self):
        b = agents_block()
        for d in exams().values():
            self.assertTrue(d["candidates"][0]["call"], d["task"]); self.assertIn(d["title"], b)
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "AGENTS.md"; f.write_text("# Mine\n\nKeep me.\n"); write_block(f); once = f.read_text(); write_block(f)
            self.assertEqual(once, f.read_text()); self.assertTrue(once.startswith("# Mine\n\nKeep me.\n\n")); self.assertEqual(once.count("libtopper:start"), 1)
    def test_mcp(self):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "pick_library", "arguments": {}}}, {"jsonrpc": "2.0", "id": 3, "method": "nope"}]
        out = io.StringIO(); serve(io.StringIO("\n".join(map(json.dumps, msgs)) + "\n{bad\n"), out); r = [json.loads(l) for l in out.getvalue().splitlines()]
        self.assertEqual(len(r), 4); self.assertTrue(r[1]["result"]["isError"]); self.assertEqual(r[2]["error"]["code"], -32601); self.assertEqual(r[3]["error"]["code"], -32700)
    def test_page_and_readme_match_the_agent_test(self):
        note = re.search(r'ADVICE = """(.*?)"""', (ROOT / "eval/generate.py").read_text(encoding="utf-8"), re.S)[1]
        for f in ("template.html", "index.html"):
            page = (ROOT / "docs" / f).read_text(encoding="utf-8")
            self.assertEqual(html.unescape(re.search(r'data-text="([^"]*)"', page)[1]), note, f)
            report = (ROOT / "eval/results/agent/report.txt").read_text(encoding="utf-8")
            row = lambda k: [float(x) for x in re.search(rf"^{k} +without ([\d.]+) +advice ([\d.]+) +list ([\d.]+)", report, re.M).groups()]
            race = json.loads(re.search(r"RACE=(\[\[.*?\]\]);", page)[1])
            self.assertEqual([r[1] for r in race], [round(x) for x in row("lines")])
            for r, x in zip(race, row("ok"), strict=True): self.assertAlmostEqual(float(r[2][:-1]), x, delta=0.06)
            self.assertEqual([r[3] for r in race], [f"${x:.3f}" for x in row("usd")])
        self.assertIn(note.strip(), (ROOT / "README.md").read_text(encoding="utf-8"))
if __name__ == "__main__": unittest.main()
