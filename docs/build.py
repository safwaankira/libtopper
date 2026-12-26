"""Writes docs/index.html (the GitHub Pages site) from the committed results."""
import json
from pathlib import Path
H = Path(__file__).parent
order = ["extract-pdf-text", "repair-json", "parse-dates", "html-to-markdown", "read-xlsx", "decode-unknown-text"]
R = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (H.parent / "libtopper/results").glob("*.json")}
data = [R[k] for k in order if k in R] + [R[k] for k in sorted(R) if k not in order]
js = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace("\u2028", "\\u2028")
(H / "index.html").write_text((H / "template.html").read_text(encoding="utf-8").replace("/*DATA*/[]", js), encoding="utf-8")
