# package: pypdfium2
import pypdfium2 as pdfium

def solve(path):
    pdf = pdfium.PdfDocument(path)
    try:
        return "\n".join(page.get_textpage().get_text_bounded() for page in pdf)
    finally:
        pdf.close()
