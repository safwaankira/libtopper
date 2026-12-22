# package: pypdf[crypto]
from pypdf import PdfReader

def solve(path):
    return "\n".join(page.extract_text() for page in PdfReader(path).pages)
