# package: pymupdf
import pymupdf

def solve(path):
    with pymupdf.open(path) as doc:
        return "\n".join(page.get_text() for page in doc)
