"""Hidden fixtures, different from the exam's. Needs reportlab, xlsxwriter, pypdf."""
import datetime
from pathlib import Path
import xlsxwriter
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
F = Path(__file__).parent / "fixtures"
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
def pdf(n, d):
    c = canvas.Canvas(str(F / n), pagesize=A4, invariant=1); d(c); c.save()
def bill(c):
    c.setFont("Helvetica-Bold", 14); c.drawString(60, 780, "Tax invoice GST-2291"); c.setFont("Helvetica", 10)
    rows = [("Description", "HSN", "Units", "Amount"), ("Cotton saree", "5208", "12", "8,400.00"), ("Silk dupatta", "5007", "5", "3,250.00"), ("Packing", "4819", "1", "120.00")]
    for j, x in enumerate((60, 260, 340, 430)):
        for i, r in enumerate(rows): c.drawString(x, 720 - 18 * i, r[j])
    c.drawString(340, 630, "Grand total"); c.drawString(430, 630, "11,770.00")
def paper(c):
    c.setFont("Helvetica", 9)
    l = ["Monsoon rainfall varies between", "years, and farmers plan sowing", "around the first heavy week.", "We study forty districts."]
    r = ["Results show that early rain", "raised yields in most places.", "Late rain lowered them, with", "large gaps between districts."]
    for i in range(4): c.drawString(60, 760 - 13 * i, l[i]); c.drawString(315, 760 - 13 * i, r[i])
def letter(c):
    c.setFont("DV", 11)
    for y, t in ((700, "Regards, Łukasz Żak"), (760, "Dear Señora Núñez,"), (730, "Your refund of €48 is approved.")): c.drawString(60, y, t)
def notes(c):
    c.setFont("Helvetica", 11); c.drawString(60, 760, "Meeting notes: budget agreed"); c.showPage(); c.setFont("Helvetica", 11); c.drawString(60, 760, "Action items follow on page two")
for n, d in dict(bill=bill, paper=paper, letter=letter, notes=notes).items(): pdf(n + ".pdf", d)
w = PdfWriter(); w.append(PdfReader(str(F / "notes.pdf"))); w.encrypt(user_password="", owner_password="z"); w.write(str(F / "notes-locked.pdf"))
wb = xlsxwriter.Workbook(str(F / "shop.xlsx")); wb.set_properties({"created": datetime.datetime(2026, 1, 1)})
d = wb.add_format({"num_format": "dd/mm/yyyy"}); s = wb.add_worksheet("Customers")
s.write_row(0, 0, ["phone", "country", "joined", "orders"])
for i, (p, c, dt, o) in enumerate([("0331234567", "IN", (2025, 2, 3), 14), ("0098765432", "NA", (2026, 11, 30), 2)], 1):
    s.write_string(i, 0, p); s.write_string(i, 1, c); s.write_datetime(i, 2, datetime.datetime(*dt), d); s.write_number(i, 3, o)
s = wb.add_worksheet("Ledger"); s.write(0, 0, "Opening"); s.write_number(0, 1, 500)
s.write(2, 0, "Closing"); s.write_formula(2, 1, "=B1*2", None, 1000); s.write(3, 0, "Ratio"); s.write_formula(3, 1, "=B1/0", None, "#DIV/0!"); s.write(4, 0, "Audited"); s.write_boolean(4, 1, True)
wb.close()
T = {"es.txt": ("cp1252", "El señor Ibáñez pagó 45 € por la reparación del coche. “Todo quedó perfecto”, escribió después en su reseña.\n"),
 "de.txt": ("cp1252", "Die Straße nach München ist wegen Bauarbeiten gesperrt. Bitte nutzen Sie die Umleitung über Fürth – danke für Ihr Verständnis.\n"),
 "u8.txt": ("utf-8", "Prix : 30 € — très bientôt à Orléans, चलो शुरू करें.\n"), "bom.txt": ("utf-8-sig", "sku,price\nA1,40\n"),
 "ja.txt": ("shift_jis", "会議は来週の火曜日に延期されました。新しい時間は後ほどメールでお知らせしますので、少々お待ちください。\n"),
 "ko.txt": ("euc_kr", "회의가 다음 주 화요일로 연기되었습니다. 새로운 시간은 나중에 이메일로 알려 드리겠습니다. 감사합니다.\n"),
 "zh.txt": ("gb18030", "会议已经推迟到下周二，新的时间稍后会通过电子邮件通知大家，请耐心等待，谢谢。\n"),
 "tw.txt": ("big5", "會議已經延後到下週二，新的時間稍後會用電子郵件通知大家，請耐心等候，謝謝。\n"),
 "ru.txt": ("cp1251", "Встреча перенесена на следующий вторник. Новое время мы сообщим позже по электронной почте.\n"),
 "ru-koi.txt": ("koi8_r", "Встреча перенесена на следующий вторник. Новое время мы сообщим позже по электронной почте.\n"),
 "ru16.txt": ("utf-16", "Отчёт за декабрь готов.\n")}
for n, (e, t) in T.items(): (F / n).write_bytes(t.encode(e))
