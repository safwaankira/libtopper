TITLE = "Convert a whole HTML page to Markdown"
ABOUT = "Turning a web page into Markdown an LLM can read, without losing tables or code."
REQUIRE = ['html|web ?page|web ?site', 'markdown|\\bmd\\b']  # a request must match every one
NOT = ['article text', 'main (article|content|text)', 'boilerplate', 'readab', 'without (the )?(menu|nav|ads)', 'markdown (in)?to html', 'to pdf', 'to docx', 'render', 'template', 'selector', 'sanitize', 'minify', 'generate']  # other jobs that share these words
CONTRACT = "solve(html: str) -> Markdown string"
import re
def has(*wants, absent=()):
    def check(got):
        if not isinstance(got, str): return f"got {type(got).__name__}"
        for w in wants:
            if not re.search(w, got, re.M): return f"missing {w!r} in {got[:160]!r}"
        for a in absent:
            if a in got: return f"left {a!r} in the text"
    return check
P = "<p>Filler paragraph so the page has a normal amount of body text for extractors to work with.</p>"
def page(b): return f"<!doctype html><html><head><title>T</title></head><body><article><h1>Doc title</h1>{P}{b}{P}</article></body></html>"
CASES = [
 dict(id="headings", why="Heading levels are kept", input=page("<h2>Setup</h2><p>x</p><h3>Linux</h3><p>y</p>"), check=has(r"^## Setup *#*$", r"^### Linux *#*$")),
 dict(id="links", why="Links keep their address", input=page('<p>See <a href="https://x.dev/a_b">the docs</a> now.</p>'), check=has(r"\[the docs\]\(<?https://x\.dev/a_b>?\)")),
 dict(id="nested-list", why="Nested bullets stay nested", input=page("<ul><li>One<ul><li>Inner</li></ul></li><li>Two</li></ul>"), check=has(r"^ {0,3}[-*+] +One", r"^(?: {2,}|\t)+[-*+] +Inner", r"^ {0,3}[-*+] +Two")),
 dict(id="ordered-list", why="Numbered steps keep their numbers", input=page("<ol><li>First</li><li>Second</li></ol>"), check=has(r"^ *1[.)] +First", r"^ *2[.)] +Second")),
 dict(id="table", why="A table becomes a pipe table", input=page("<table><thead><tr><th>Plan</th><th>Price</th></tr></thead><tbody><tr><td>Pro</td><td>$20</td></tr></tbody></table>"), check=has(r"^\|? *Plan *\| *Price *\|?\s*$", r"^\|? *:?-{3,}:? *\| *:?-{3,}:? *\|?\s*$", r"^\|? *Pro *\| *\\?\$20 *\|?\s*$")),
 dict(id="code-block", why="Code is fenced with its indentation", input=page('<pre><code class="language-python">def f():\n    return 1\n</code></pre>'), check=has(r"^```.*\n(?:\s*\n)*def f\(\):\n    return 1\n+```")),
 dict(id="code-lang", why="The code fence names the language", input=page('<pre><code class="language-python">x = 1\n</code></pre>'), check=has(r"^``` ?python\s*$")),
 dict(id="inline", why="Bold and inline code", input=page("<p>Run <code>pip_install</code> <strong>first</strong> please.</p>"), check=has(r"`pip_install`", r"(\*\*|__)first(\*\*|__)")),
 dict(id="scripts", why="Script and style text is dropped", input=page("<script>var secret=1;</script><style>.a{color:red}</style><p>Visible words here.</p>"), check=has("Visible words here", absent=("var secret", "color:red"))),
 dict(id="entities", why="&amp; &lt; and nbsp decode", input=page("<p>Fish &amp; chips &lt; 5&nbsp;km é</p>"), check=has(r"Fish & chips \\?(<|&lt;) 5[ \u00a0]km é")),
 dict(id="long-line", why="Long paragraphs are not hard-wrapped", input=page("<p>" + "word " * 40 + "end</p>"), check=has(r"(word ){40}end")),
 dict(id="whole-page", why="Menus and footers are kept, not stripped as clutter", input="<html><body><nav><a href='/docs'>Docs menu</a></nav>" + page("<p>Middle.</p>")[len("<!doctype html><html><head><title>T</title></head><body>"):-len("</body></html>")] + "<footer><p>Company address line</p></footer></body></html>", check=has("Docs menu", "Middle", "Company address line")),
 dict(id="image", why="Images keep alt text and source", input=page('<p>Look: <img src="https://x.dev/i.png" alt="A chart"> done.</p>'), check=has(r"!\[A chart\]\(<?https://x\.dev/i\.png>?\)")),
]
