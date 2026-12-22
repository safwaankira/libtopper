# package: html2text
import html2text

def solve(html):
    h = html2text.HTML2Text()
    h.body_width = 0          # default hard-wraps at 79 columns
    h.backquote_code_style = True
    return h.handle(html)
