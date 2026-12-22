"""Builds the PDF and XLSX fixtures. Needs: reportlab xlsxwriter pypdf. Output is committed."""
import datetime
from pathlib import Path
import xlsxwriter
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

H = Path(__file__).parent
P = H / "extract-pdf-text" / "fixtures"; X = H / "read-xlsx" / "fixtures"
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))

def pdf(name, draw):
    c = canvas.Canvas(str(P / name), pagesize=A4, invariant=1); draw(c); c.save()

def simple(c):
    c.setFont("Helvetica", 12); c.drawString(72, 760, "Invoice 4471 for Asha Traders"); c.drawString(72, 740, "Total due: 1,250.00 INR"); c.showPage()
    c.setFont("Helvetica", 12); c.drawString(72, 760, "Page two begins here")
def columns(c):
    c.setFont("Helvetica", 11)
    L = ["Left one opens", "Left two follows", "Left three ends"]; R = ["Right one opens", "Right two follows", "Right three ends"]
    for i, (a, b) in enumerate(zip(L, R)):          # drawn row by row, as many exporters do
        c.drawString(72, 700 - i * 16, a); c.drawString(330, 700 - i * 16, b)
def table(c):
    c.setFont("Helvetica", 11)
    rows = [("Item", "Qty", "Price"), ("Rice", "3", "240"), ("Oil", "1", "185")]
    for col, x in enumerate((72, 220, 320)):        # drawn column by column
        for i, r in enumerate(rows): c.drawString(x, 700 - i * 20, r[col])
def uni(c): c.setFont("DV", 12); c.drawString(72, 740, "Zażółć gęślą jaźń — Привет, 25 € ≥ 20 €")
def kerned(c):
    c.setFont("Helvetica", 14); x = 72
    for w in ("Words", "placed", "without", "space", "characters"):
        c.drawString(x, 700, w); x += pdfmetrics.stringWidth(w, "Helvetica", 14) + 4
def order(c):
    c.setFont("Helvetica", 12)
    for y, t in ((640, "Third line"), (680, "First line"), (660, "Second line")): c.drawString(72, y, t)
def rotated(c):
    c.setPageRotation(90); c.translate(300, 100); c.rotate(90); c.setFont("Helvetica", 14); c.drawString(0, 0, "Landscape scan text reads fine")
def blank(c): c.rect(72, 600, 200, 100, fill=1)
for n, d in dict(simple=simple, columns=columns, table=table, unicode=uni, kerned=kerned, order=order, rotated=rotated, blank=blank).items(): pdf(n + ".pdf", d)
w = PdfWriter(); w.append(PdfReader(str(P / "simple.pdf"))); w.encrypt(user_password="", owner_password="owner"); w.write(str(P / "locked.pdf"))

wb = xlsxwriter.Workbook(str(X / "book.xlsx"), {"default_date_format": "yyyy-mm-dd"})
wb.set_properties({"created": datetime.datetime(2026, 1, 1)})
s = wb.add_worksheet("Orders")
s.write_row(0, 0, ["id", "name", "on", "qty", "ok", "total"])
s.write_string(1, 0, "00742"); s.write(1, 1, "Asha"); s.write_datetime(1, 2, datetime.datetime(2026, 12, 22)); s.write_number(1, 3, 3); s.write_boolean(1, 4, True); s.write_formula(1, 5, "=D2*10", None, 30)
s.write_string(2, 0, "00743"); s.write(2, 1, "Zoë"); s.write_datetime(2, 2, datetime.datetime(2026, 12, 23, 9, 30), wb.add_format({"num_format": "yyyy-mm-dd hh:mm"})); s.write_number(2, 3, 2.5); s.write_boolean(2, 4, False); s.write_formula(2, 5, "=D3*10", None, 25)
s = wb.add_worksheet("Offset"); s.write(2, 1, "start"); s.write(3, 1, "below")
s = wb.add_worksheet("Merged"); s.merge_range("A1:C1", "Q4 sales"); s.write_row(1, 0, ["a", "b", "c"])
s = wb.add_worksheet("Literal"); s.write_string(0, 0, "NA"); s.write_string(0, 1, "null"); s.write_number(0, 2, 7)
s = wb.add_worksheet("Gaps"); s.write(0, 0, "x"); s.write(0, 2, "z"); s.write(2, 0, "y")
s = wb.add_worksheet("Errors"); s.write_formula(0, 0, "=1/0", None, "#DIV/0!"); s.write(0, 1, "after")
wb.close()
