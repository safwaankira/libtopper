# package: pdfplumber
# call: page.extract_text()
import pdfplumber

def solve(path):
    with pdfplumber.open(path) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)
