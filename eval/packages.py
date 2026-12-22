"""Does the one line of advice add packages on jobs it isn't about? Six uncovered prompts, second test (no code running)."""
import json
from pathlib import Path
R = [json.loads(l) for l in (Path(__file__).parent / "results" / "scored-advice.jsonl").read_text(encoding="utf-8").splitlines()]
R = [r for r in R if r["prompt"].startswith("x-")]
for arm, name in (("without", "nothing"), ("with", "the one line")):
    x = [r for r in R if r["arm"] == arm]
    print(f"{name:13} adds a package {sum(bool(r['requires']) for r in x)}/{len(x)}   mean install {sum(r.get('size_mb') or 0 for r in x) / len(x):.1f} MB   passes {sum(r['ok'] for r in x)}/{len(x)}")
