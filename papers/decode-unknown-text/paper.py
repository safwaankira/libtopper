TITLE = "Read text with an unknown encoding"
ABOUT = "Bytes from old exports and foreign sites. A pass means the decoded text is identical to the original."
REQUIRE = ['encoding|charset|mojibake|decode|garbled|character set']  # a request must match every one
NOT = ['encode', 'video', 'audio', 'token', 'base64', 'jwt', 'url', 'to speech', 'qr', 'json', 'html', 'morse']  # other jobs that share these words
CONTRACT = "solve(data: bytes) -> str"
from pathlib import Path
SRC = {
 "utf8": ("utf-8", "Café prices rose 12% in Kolkata — “ouch”, said नीला.\n"),
 "utf8-bom": ("utf-8-sig", "name,city\nAsha,Pune\n"),
 "utf16": ("utf-16", "Exported from Windows Notepad: naïve café\n"),
 "cp1252": ("cp1252", "The company’s résumé said “très bien” – and that’s €20 well spent. Déjà vu, señor Muñoz.\n"),
 "cp1252-short": ("cp1252", "Café Zoë\n"),
 "shift-jis": ("shift_jis", "これは古いウェブサイトから保存した日本語の文章です。文字化けしないでください。\n"),
 "euc-kr": ("euc_kr", "이것은 오래된 웹사이트에서 저장한 한국어 문장입니다. 글자가 깨지지 않아야 합니다.\n"),
 "gb18030": ("gb18030", "这是从旧网站保存下来的中文文本，请不要出现乱码。谢谢大家的帮助。\n"),
 "big5": ("big5", "這是從舊網站保存下來的繁體中文文字，請不要出現亂碼。謝謝大家的幫助。\n"),
 "cp1251": ("cp1251", "Это русский текст, сохранённый со старого сайта. Пожалуйста, без кракозябр.\n"),
 "koi8-r": ("koi8_r", "Это русский текст, сохранённый со старого сайта. Пожалуйста, без кракозябр.\n"),
 "greek": ("iso8859_7", "Αυτό είναι ένα ελληνικό κείμενο από μια παλιά ιστοσελίδα, χωρίς λάθη.\n"),
}
WHY = {"utf8": "UTF-8 with accents and Devanagari", "utf8-bom": "UTF-8 with a BOM; the BOM is removed", "utf16": "UTF-16 from Notepad",
 "cp1252": "Windows-1252 with curly quotes and €", "cp1252-short": "Windows-1252, only 9 bytes", "shift-jis": "Japanese, Shift JIS", "euc-kr": "Korean, EUC-KR",
 "gb18030": "Simplified Chinese, GB18030", "big5": "Traditional Chinese, Big5", "cp1251": "Russian, Windows-1251", "koi8-r": "Russian, KOI8-R", "greek": "Greek, ISO 8859-7"}
def same(want): return lambda got: None if got == want else f"got {got!r}"[:160]
_dir = Path(__file__).parent / "fixtures"
for k, (e, t) in SRC.items():
    f = _dir / f"{k}.txt"
    if not f.exists(): f.write_bytes(t.encode(e))
CASES = [dict(id=k, why=WHY[k], file=f"{k}.txt", **{"as": "bytes"}, check=same(t)) for k, (e, t) in SRC.items()]
