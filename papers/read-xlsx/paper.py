TITLE = "Read an Excel file"
ABOUT = "Every sheet as rows of Python values, in the cell positions Excel shows."
REQUIRE = ['excel|xlsx|spreadsheet|workbook', 'read|load|pars|open|import|extract|ingest']  # a request must match every one
NOT = ['write', 'create', 'generate', 'chart', 'xls ', 'style', 'csv', 'export', 'edit']  # other jobs that share these words
CONTRACT = "solve(path: str) -> {sheet name: rows from cell A1}; empty cells are None, '' or NaN"
def cell(sheet, r, c, want, kind=None):
    def check(got):
        try: v = got[sheet][r][c]
        except (KeyError, IndexError, TypeError) as e: return f"no such cell ({type(e).__name__})"
        return None if v == want and (kind is None or type(v) in kind) else f"got {v!r}"
    return check
def every(*cs):
    def check(got): return next((p for p in (c(got) for c in cs) if p), None)
    return check
def empty(sheet, r, c):
    def check(got):
        try: v = got[sheet][r][c]
        except (KeyError, IndexError): return "row or column dropped"
        return None if v in (None, "") or v != v else f"got {v!r}"
    return check
def date(sheet, r, c, want):
    def check(got):
        try: v = str(got[sheet][r][c]).replace(" ", "T")
        except (KeyError, IndexError): return "no such cell"
        return None if v in (want, want + "T00:00:00") else f"got {v}"
    return check
F = "book.xlsx"
CASES = [
 dict(id="sheets", why="Every sheet, in order", file=F, check=lambda g: None if list(g) == ["Orders", "Offset", "Merged", "Literal", "Gaps", "Errors"] else f"got {list(g)}"),
 dict(id="leading-zeros", why="Text ID 00742 keeps its zeros", file=F, check=cell("Orders", 1, 0, "00742")),
 dict(id="date", why="A date cell is a date, not 46378", file=F, check=date("Orders", 1, 2, "2026-12-22")),
 dict(id="datetime", why="A date with a time keeps the time", file=F, check=date("Orders", 2, 2, "2026-12-23T09:30:00")),
 dict(id="whole-number", why="3 comes back as 3, not 3.0", file=F, check=cell("Orders", 1, 3, 3, (int,))),
 dict(id="bool", why="TRUE is True, not 1", file=F, check=cell("Orders", 1, 4, True, (bool,))),
 dict(id="formula", why="A formula gives its saved value", file=F, check=cell("Orders", 1, 5, 30)),
 dict(id="unicode", why="Zoë survives", file=F, check=cell("Orders", 2, 1, "Zoë")),
 dict(id="offset", why="A table starting at B3 stays at B3", file=F, check=every(cell("Offset", 2, 1, "start"), empty("Offset", 0, 0))),
 dict(id="merged", why="A merged title sits in its first cell", file=F, check=every(cell("Merged", 0, 0, "Q4 sales"), empty("Merged", 0, 1))),
 dict(id="literal-na", why="The words NA and null stay text", file=F, check=every(cell("Literal", 0, 0, "NA"), cell("Literal", 0, 1, "null"))),
 dict(id="gaps", why="Blank cells and blank rows keep their place", file=F, check=every(empty("Gaps", 0, 1), cell("Gaps", 0, 2, "z"), cell("Gaps", 2, 0, "y"))),
 dict(id="error-cell", why="#DIV/0! is visible, not silently blank", file=F, check=cell("Errors", 0, 0, "#DIV/0!")),
]
