# package: markdownify
# call: MarkdownConverter(heading_style="ATX").convert_soup(soup) | after removing script and style tags with beautifulsoup4
from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

def language(el):
    code = el.find("code")
    classes = (code.get("class") if code else None) or el.get("class") or []
    return next((c[9:] for c in classes if c.startswith("language-")), "")

def solve(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()       # markdownify's strip= keeps the script text
    return MarkdownConverter(heading_style="ATX", code_language_callback=language).convert_soup(soup)
