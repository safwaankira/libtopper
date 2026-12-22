"""Sample files the agent may open while it works. Different content from both the exams and the hidden checks."""
import datetime
from pathlib import Path
import xlsxwriter
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
F = Path(__file__).parent / "samples"
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
def pdf(n, d):
    c = canvas.Canvas(str(F / n), pagesize=A4, invariant=1); d(c); c.save()
def bill(c):
    c.setFont("Helvetica-Bold", 14); c.drawString(60, 780, "Tax invoice KA-1107"); c.setFont("Helvetica", 10)
    rows = [("Description", "HSN", "Units", "Amount"), ("Brass lamp", "9405", "4", "2,600.00"), ("Clay pot", "6912", "20", "1,900.00"), ("Freight", "9965", "1", "350.00")]
    for j, x in enumerate((60, 260, 340, 430)):
        for i, r in enumerate(rows): c.drawString(x, 720 - 18 * i, r[j])
    c.drawString(340, 630, "Grand total"); c.drawString(430, 630, "4,850.00")
def paper(c):
    c.setFont("Helvetica", 9)
    l = ["Bus arrival times drift during", "the evening, and riders wait", "longer at outer stops.", "We logged twelve routes."]
    r = ["The logs show that delays", "build up after six o'clock.", "Short routes recover fast, but", "long ones stay late all night."]
    for i in range(4): c.drawString(60, 760 - 13 * i, l[i]); c.drawString(315, 760 - 13 * i, r[i])
def letter(c):
    c.setFont("DV", 11)
    for y, t in ((700, "Thanks, Zoë Müller"), (760, "Dear François,"), (730, "Your order of £15 has shipped.")): c.drawString(60, y, t)
def notes(c):
    c.setFont("Helvetica", 11); c.drawString(60, 760, "Site visit: access confirmed"); c.showPage(); c.setFont("Helvetica", 11); c.drawString(60, 760, "Photos are listed on page two")
for n, d in dict(bill=bill, paper=paper, letter=letter, notes=notes).items(): pdf(n + ".pdf", d)
w = PdfWriter(); w.append(PdfReader(str(F / "notes.pdf"))); w.encrypt(user_password="", owner_password="z"); w.write(str(F / "notes-locked.pdf"))
wb = xlsxwriter.Workbook(str(F / "shop.xlsx")); wb.set_properties({"created": datetime.datetime(2026, 1, 1)})
d = wb.add_format({"num_format": "dd/mm/yyyy"}); s = wb.add_worksheet("Customers")
s.write_row(0, 0, ["phone", "country", "joined", "orders"])
for i, (p, c, dt, o) in enumerate([("0221112223", "NO", (2024, 5, 6), 9), ("0011223344", "NA", (2025, 8, 17), 31)], 1):
    s.write_string(i, 0, p); s.write_string(i, 1, c); s.write_datetime(i, 2, datetime.datetime(*dt), d); s.write_number(i, 3, o)
s = wb.add_worksheet("Ledger"); s.write(0, 0, "Opening"); s.write_number(0, 1, 80)
s.write(2, 0, "Closing"); s.write_formula(2, 1, "=B1*2", None, 160); s.write(3, 0, "Ratio"); s.write_formula(3, 1, "=B1/0", None, "#DIV/0!"); s.write(4, 0, "Audited"); s.write_boolean(4, 1, True)
wb.close()
T = {"es.txt": ("cp1252", "La niña compró un café por 3 € y dejó una nota: “volveré mañana con mi tía”. El dueño sonrió.\n"),
 "de.txt": ("cp1252", "Das Büro schließt heute früher, weil die Heizung geprüft wird – wir öffnen am Dienstag wie üblich um acht Uhr.\n"),
 "u8.txt": ("utf-8", "Entrée : 12 € — fermé à Noël, कल मिलते हैं.\n"), "bom.txt": ("utf-8-sig", "sku,price\nB7,65\n"),
 "ja.txt": ("shift_jis", "図書館は改装工事のため、今月末まで休館いたします。返却は入口の箱をご利用ください。\n"),
 "ko.txt": ("euc_kr", "도서관은 공사 때문에 이번 달 말까지 문을 닫습니다. 책은 입구에 있는 상자에 반납해 주세요.\n"),
 "zh.txt": ("gb18030", "图书馆因为装修将关闭到本月底，还书请使用门口的箱子，给您带来不便请原谅。\n"),
 "tw.txt": ("big5", "圖書館因為整修將關閉到本月底，還書請使用門口的箱子，造成不便請見諒。\n"),
 "ru.txt": ("cp1251", "Библиотека закрыта на ремонт до конца месяца. Книги можно вернуть через ящик у входа.\n"),
 "ru-koi.txt": ("koi8_r", "Библиотека закрыта на ремонт до конца месяца. Книги можно вернуть через ящик у входа.\n"),
 "ru16.txt": ("utf-16", "Счёт за январь оплачен.\n")}
for n, (e, t) in T.items(): (F / n).write_bytes(t.encode(e))
