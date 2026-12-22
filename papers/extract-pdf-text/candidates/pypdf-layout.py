# package: pypdf[crypto]
# call: page.extract_text(extraction_mode="layout")
from pypdf import PdfReader

def solve(path):
    pages = PdfReader(path).pages
    return "\n".join(page.extract_text(extraction_mode="layout") for page in pages)
