TITLE = "Extract text from a PDF"
ABOUT = "Digital PDFs, no OCR. Line breaks inside a row or sentence count as failures."
REQUIRE = ['pdf', 'text|extract|read|pars|content']  # a request must match every one
NOT = ['tables? (from|in|out)', 'extract\\w* tables?', 'generate', 'create', 'write', 'merge', 'split', 'sign', 'scan', 'ocr', 'image', 'form', 'watermark', 'html to pdf', 'compress', 'to pdf', 'render']  # other jobs that share these words
CONTRACT = "solve(path: str) -> str, all pages"
import re
def norm(s): return re.sub(r"[ \t\u00a0]+", " ", s)
def has(*wants):
    def check(got):
        if not isinstance(got, str): return f"got {type(got).__name__}"
        for w in wants:
            if not re.search(w, norm(got), re.M): return f"wanted {w!r}, got {got[:140]!r}"
    return check
def in_order(*parts):
    def check(got):
        pos = [norm(got).find(p) for p in parts]
        return None if -1 not in pos and pos == sorted(pos) else f"got {got[:140]!r}"
    return check
CASES = [
 dict(id="simple", why="Two plain pages, in order", file="simple.pdf", check=in_order("Invoice 4471 for Asha Traders", "Total due: 1,250.00 INR", "Page two begins here")),
 dict(id="columns", why="Two columns: left column first, then right", file="columns.pdf", check=in_order("Left one opens", "Left two follows", "Left three ends", "Right one opens", "Right two follows", "Right three ends")),
 dict(id="table", why="Table cells stay on their own row", file="table.pdf", check=has(r"Item ?\|? ?Qty ?\|? ?Price", r"Rice ?\|? ?3 ?\|? ?240", r"Oil ?\|? ?1 ?\|? ?185")),
 dict(id="unicode", why="Polish, Russian and currency signs", file="unicode.pdf", check=has("Zażółć gęślą jaźń — Привет, 25 € ≥ 20 €")),
 dict(id="kerned", why="Spaces restored when the PDF has none", file="kerned.pdf", check=has("Words placed without space characters")),
 dict(id="order", why="Lines drawn out of order read top to bottom", file="order.pdf", check=in_order("First line", "Second line", "Third line")),
 dict(id="rotated", why="Text on a rotated page", file="rotated.pdf", check=has("Landscape scan text reads fine")),
 dict(id="locked", why="Encrypted with an empty password", file="locked.pdf", check=has("Invoice 4471 for Asha Traders")),
 dict(id="blank", why="A page with no text gives an empty result", file="blank.pdf", check=lambda g: None if isinstance(g, str) and not g.strip() else f"got {g!r}"),
]
