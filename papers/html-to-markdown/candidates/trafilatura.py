# package: trafilatura
# call: trafilatura.extract(html, output_format="markdown", include_links=True, include_tables=True)
import trafilatura

def solve(html):
    return trafilatura.extract(
        html, output_format="markdown", include_links=True, include_images=True,
        include_tables=True, include_formatting=True, favor_recall=True)
