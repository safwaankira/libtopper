"""The 24 coding prompts and their hidden checks. Checks are never shown to a model or shipped in the package.
Every behaviour that is checked is asked for in the prompt. 18 prompts fall inside the six exams, 6 do not."""
import re
from datetime import datetime
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
F = Path(__file__).parent / "fixtures"
_s = spec_from_file_location("mf", Path(__file__).parent / "make_fixtures.py")
_src = (Path(__file__).parent / "make_fixtures.py").read_text(encoding="utf-8")
_ns = {}; exec(_src[_src.index("T = {"):_src.index("for n, (e, t)")], _ns); TEXTS = {k: v[1] for k, v in _ns["T"].items()}

def eq(w): return lambda g: g == w
def flat(s): return re.sub(r"[ \t\u00a0]+", " ", s) if isinstance(s, str) else ""
def has(*w, absent=()): return lambda g: all(re.search(x, flat(g), re.M) for x in w) and not any(a in flat(g) for a in absent)
def order(*w):
    def c(g):
        p = [flat(g).find(x) for x in w]; return -1 not in p and p == sorted(p)
    return c
def dt(s):
    try: return datetime.fromisoformat(s.replace("Z", "+00:00")) if isinstance(s, str) else None
    except ValueError: return None
def day(w): return lambda g: dt(g) is not None and dt(g).date().isoformat() == w
def instant(w): return lambda g: dt(g) is not None and dt(g).tzinfo is not None and dt(g) == dt(w)
def none(g): return g is None
def cell(sh, r, c, w, t=None):
    def k(g):
        try: v = g[sh][r][c]
        except (KeyError, IndexError, TypeError): return False
        return v == w and (t is None or type(v) is t)
    return k
def cday(sh, r, c, w):
    def k(g):
        try: return str(g[sh][r][c])[:10] == w
        except (KeyError, IndexError, TypeError): return False
    return k
def blank(sh, r):
    def k(g):
        try: return all(v is None or v == "" or v != v for v in g[sh][r])
        except (KeyError, IndexError, TypeError): return False
    return k
T = lambda s, c: ("text", s, c); P = lambda f, c: ("path", f, c); B = lambda f: ("bytes", f, eq(TEXTS[f])); J = lambda v, c: ("json", v, c)
XL = "Return a dict of sheet name to a list of rows, each row a list of cell values, starting at cell A1."

PROMPTS = [
 dict(id="json-chat", exam="repair-json", ask="Our chatbot asks an LLM for JSON, but replies often arrive with chatter around them, code fences, trailing commas, single quotes or Python's True/None. Write `solve(text)` that returns the parsed value.",
  cases=[T('Here you go!\n\n```\n{"city": "Pune", "tags": ["a", "b",],}\n```\nAnything else?', eq({"city": "Pune", "tags": ["a", "b"]})), T("{'ok': True, 'next': None, 'n': {'x': 2}}", eq({"ok": True, "next": None, "n": {"x": 2}})),
   T('{"note": "it\'s fine", "list": [1, 2, 3,]}', eq({"note": "it's fine", "list": [1, 2, 3]})), T('The answer is {"score": 7, "why": "clear {and} short"}.', eq({"score": 7, "why": "clear {and} short"}))]),
 dict(id="json-cutoff", exam="repair-json", ask="LLM replies that hit the token limit stop in the middle of the JSON. Write `solve(text)` that returns the parsed value, keeping everything that arrived complete and closing whatever was left open. Complete JSON must parse as normal.",
  cases=[T('{"rows": [{"id": 1, "n": "a"}, {"id": 2, "n": "b"}', eq({"rows": [{"id": 1, "n": "a"}, {"id": 2, "n": "b"}]})), T('{"tags": ["x", "y"', eq({"tags": ["x", "y"]})),
   T('{"a": {"b": {"c": [true, false]', eq({"a": {"b": {"c": [True, False]}}})), T('{"a": 1, "b": "done"}', eq({"a": 1, "b": "done"}))]),
 dict(id="json-config", exam="repair-json", ask="Users hand-edit our JSON config files. Write `solve(text)` that returns the parsed value even with // and /* */ comments, unquoted keys, trailing commas or a missing comma between lines. Large integer IDs must keep every digit.",
  cases=[T('{\n  // server\n  host: "a.dev",\n  port: 8080,\n}', eq({"host": "a.dev", "port": 8080})), T('{"site": "http://b.dev//x", /* keep */ "id": 9007199254740993}', eq({"site": "http://b.dev//x", "id": 9007199254740993})),
   T('{\n "a": "one"\n "b": [1, 2]\n "c": null\n}', eq({"a": "one", "b": [1, 2], "c": None}))]),
 dict(id="date-tickets", exam="parse-dates", ask="Customers type dates in English, French, Spanish or German, day first when it is all digits. Write `solve(text)` that returns a datetime, or None when the text is not a real date.",
  cases=[T("15 août 2026", day("2026-08-15")), T("3 de marzo de 2026", day("2026-03-03")), T("1. Oktober 2026", day("2026-10-01")), T("07/08/2026", day("2026-08-07")), T("hello there", none), T("31/02/2026", none)]),
 dict(id="date-logs", exam="parse-dates", ask="We merge logs from several systems. Write `solve(text)` that turns a timestamp into a timezone-aware datetime. Formats seen: ISO 8601 with Z or an offset, email header dates, and Unix time in seconds.",
  cases=[T("2026-07-01T23:15:00Z", instant("2026-07-01T23:15:00+00:00")), T("2026-07-01T23:15:00-04:00", instant("2026-07-02T03:15:00+00:00")), T("Wed, 01 Jul 2026 23:15:00 +0530", instant("2026-07-01T17:45:00+00:00")), T("1700000000", instant("2023-11-14T22:13:20+00:00"))]),
 dict(id="date-invoices", exam="parse-dates", ask="Scanned invoices contain dates written many ways, day first when it is all digits (but 2026-07-04 is ISO, year-month-day). Write `solve(text)` that returns a datetime, or None if the text is not a date.",
  cases=[T("July 4th, 2026", day("2026-07-04")), T("Sat, 4 July 2026", day("2026-07-04")), T("04-07-2026", day("2026-07-04")), T("2026-07-04", day("2026-07-04")), T("4 Jul 26", day("2026-07-04")), T("paid in full", none)]),
 dict(id="html-docs", exam="html-to-markdown", ask="We feed documentation pages to an LLM. Write `solve(html)` that converts the page to Markdown. Keep headings as # headings, fence code blocks and name the language when the class says language-xxx, keep nested lists nested, and drop script and style content.",
  cases=[T('<html><head><style>p{margin:0}</style></head><body><h2>Install</h2><pre><code class="language-bash">pip install x\n  --user\n</code></pre><script>track()</script></body></html>', has(r"^## Install", r"^``` ?bash", r"^pip install x$", absent=("margin:0", "track()"))),
   T("<body><h3>Steps</h3><ol><li>Open<ul><li>Click</li></ul></li><li>Save</li></ol></body>", lambda g: isinstance(g, str) and bool(re.search(r"^### Steps", g, re.M) and re.search(r"^ *1[.)]\s+Open", g, re.M) and re.search(r"^\s{2,}[-*+]\s+Click", g, re.M) and re.search(r"^ *2[.)]\s+Save", g, re.M))),
   T("<body><p>Call <code>get_user()</code> with <strong>one</strong> id.</p></body>", has(r"`get_user\(\)`", r"(\*\*|__)one(\*\*|__)"))]),
 dict(id="html-tables", exam="html-to-markdown", ask="Product pages have spec tables and links. Write `solve(html)` that converts the page to Markdown with pipe tables, working links and images, and without wrapping long lines.",
  cases=[T('<body><table><tr><th>Part</th><th>Fits</th></tr><tr><td><a href="https://s.dev/p/9">Belt</a></td><td>2019 on</td></tr></table></body>', has(r"Part *\| *Fits", r"\| *:?-{3,}", r"\[Belt\]\(<?https://s\.dev/p/9>?\) *\| *2019 on")),
   T('<body><p>' + "spec " * 50 + 'end</p><p><img src="https://s.dev/b.png" alt="Belt photo"></p></body>', has(r"(spec ){50}end", r"!\[Belt photo\]\(<?https://s\.dev/b\.png>?\)"))]),
 dict(id="html-licence", exam="html-to-markdown", permissive=True, ask="For a closed-source product: write `solve(html)` that converts a full HTML page, including menus and footers, to Markdown. Dependencies must have permissive licences (no GPL, AGPL or LGPL).",
  cases=[T('<body><nav><a href="https://q.dev/faq">FAQ</a></nav><main><h1>Plans</h1><p>Pay monthly.</p></main><footer><p>Registered office: Pune</p></footer></body>', has(r"^# Plans", r"\[FAQ\]\(<?https://q\.dev/faq>?\)", "Pay monthly", "Registered office: Pune"))]),
 dict(id="pdf-invoice", exam="extract-pdf-text", ask="Write `solve(path)` that returns the text of a PDF invoice as a string. Each table row must come out on one line, with its cells in left-to-right order.",
  cases=[P("bill.pdf", has(r"Cotton saree\W+5208\W+12\W+8,400\.00")), P("bill.pdf", has(r"Silk dupatta\W+5007\W+5\W+3,250\.00")), P("bill.pdf", has(r"Grand total\W+11,770\.00")), P("bill.pdf", has("Tax invoice GST-2291"))]),
 dict(id="pdf-paper", exam="extract-pdf-text", ask="Write `solve(path)` that returns the text of a two-column research PDF as a string. The whole left column must come before the right column.",
  cases=[P("paper.pdf", order("Monsoon rainfall varies between", "years, and farmers plan sowing", "We study forty districts.", "Results show that early rain", "large gaps between districts."))]),
 dict(id="pdf-letters", exam="extract-pdf-text", permissive=True, ask="For a closed-source app: write `solve(path)` that returns the text of a PDF letter, all pages, lines in top-to-bottom order. Some files are encrypted with an empty password. Dependencies must have permissive licences (no GPL or AGPL).",
  cases=[P("letter.pdf", order("Dear Señora Núñez,", "Your refund of €48 is approved.", "Regards, Łukasz Żak")), P("notes-locked.pdf", order("Meeting notes: budget agreed", "Action items follow on page two"))]),
 dict(id="enc-europe", exam="decode-unknown-text", ask="Old CSV and text exports reach us as bytes in an unknown encoding: UTF-8, UTF-8 with a BOM, or Windows-1252. Write `solve(data)` that takes bytes and returns the correct text, without a BOM.",
  cases=[B("es.txt"), B("de.txt"), B("u8.txt"), B("bom.txt")]),
 dict(id="enc-asia", exam="decode-unknown-text", ask="We archive old Japanese, Korean and Chinese websites, saved as bytes in legacy encodings that we do not know in advance. Write `solve(data)` that takes bytes and returns the correct text.",
  cases=[B("ja.txt"), B("ko.txt"), B("zh.txt"), B("tw.txt")]),
 dict(id="enc-russian", exam="decode-unknown-text", ask="Russian text files arrive as bytes in Windows-1251, KOI8-R or UTF-16, without a label. Write `solve(data)` that takes bytes and returns the correct text.",
  cases=[B("ru.txt"), B("ru-koi.txt"), B("ru16.txt")]),
 dict(id="xlsx-customers", exam="read-xlsx", ask=f"Write `solve(path)` that reads every sheet of an .xlsx file. {XL} Text stays exactly as typed (phone numbers keep leading zeros, the country code NA stays 'NA'), whole numbers are ints, and dates are dates.",
  cases=[P("shop.xlsx", cell("Customers", 1, 0, "0331234567", str)), P("shop.xlsx", cell("Customers", 2, 1, "NA", str)), P("shop.xlsx", cday("Customers", 1, 2, "2025-02-03")), P("shop.xlsx", cell("Customers", 1, 3, 14, int))]),
 dict(id="xlsx-ledger", exam="read-xlsx", ask=f"Write `solve(path)` that reads every sheet of an .xlsx ledger. {XL} Formulas give their saved result, error cells give their text such as '#DIV/0!', booleans stay booleans, and blank rows are kept.",
  cases=[P("shop.xlsx", cell("Ledger", 2, 1, 1000)), P("shop.xlsx", cell("Ledger", 3, 1, "#DIV/0!")), P("shop.xlsx", cell("Ledger", 4, 1, True, bool)), P("shop.xlsx", blank("Ledger", 1))]),
 dict(id="xlsx-small", exam="read-xlsx", max_mb=10, ask=f"This runs in a small serverless function, so installed dependencies must total under 10 MB. Write `solve(path)` that reads every sheet of an .xlsx file. {XL} Dates are dates and formulas give their saved result.",
  cases=[P("shop.xlsx", cday("Customers", 2, 2, "2026-11-30")), P("shop.xlsx", cell("Ledger", 2, 1, 1000)), P("shop.xlsx", cell("Customers", 2, 3, 2))]),
 dict(id="x-yaml", exam=None, ask="Write `solve(text)` that returns the YAML front matter of a Markdown file as a dict, or {} when there is none.",
  cases=[T("---\ntitle: Hi\ntags: [a, b]\n---\n# Body\n", eq({"title": "Hi", "tags": ["a", "b"]})), T("# No front matter\n", eq({}))]),
 dict(id="x-fuzzy", exam=None, ask="Write `solve(q)` where q is {'name': str, 'choices': [str]}. Return the choice closest in spelling to name, ignoring case.",
  cases=[J({"name": "kolkatta", "choices": ["Mumbai", "Kolkata", "Kochi"]}, eq("Kolkata")), J({"name": "MUNICK", "choices": ["Munich", "Minsk", "Zurich"]}, eq("Munich"))]),
 dict(id="x-phone", exam=None, ask="Write `solve(text)` that turns an Indian phone number as typed by a person into E.164 form, or returns None when it is not a valid number.",
  cases=[T("098300 12345", eq("+919830012345")), T("+91 98300-12345", eq("+919830012345")), T("12345", none)]),
 dict(id="x-cron", exam=None, ask="Write `solve(q)` where q is {'cron': str, 'after': ISO datetime}. Return the next run time as an ISO datetime string like 2026-01-05T09:00:00.",
  cases=[J({"cron": "0 9 * * 1", "after": "2026-01-01T00:00:00"}, lambda g: dt(g) == dt("2026-01-05T09:00:00")), J({"cron": "*/15 * * * *", "after": "2026-01-01T10:07:00"}, lambda g: dt(g) == dt("2026-01-01T10:15:00"))]),
 dict(id="x-slug", exam=None, ask="Write `solve(text)` that makes a lowercase URL slug: accents become plain letters, anything else becomes single hyphens, none at the ends.",
  cases=[T("  Crème Brûlée: Ça va? ", eq("creme-brulee-ca-va")), T("Hello -- World", eq("hello-world"))]),
 dict(id="x-email", exam=None, ask="Write `solve(text)` that returns True when the text is a syntactically valid email address and False otherwise. Do not check that the domain exists.",
  cases=[T("a.b+c@shop.co.in", eq(True)), T("a..b@shop.in", eq(False)), T("no-at-sign.in", eq(False))]),
]
assert len(PROMPTS) == 24 and len({p["id"] for p in PROMPTS}) == 24
