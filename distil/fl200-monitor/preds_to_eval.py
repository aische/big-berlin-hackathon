"""Turn a distil predictions.jsonl into eval/preds format ({id, raw}) by matching each prompt to data/test.jsonl.

    python3 distil/fl200-monitor/preds_to_eval.py <predictions.jsonl> <eval/preds/out.jsonl>
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
src, out = sys.argv[1], sys.argv[2]
ids = {json.loads(l)["question"]: i for i, l in enumerate(open(ROOT / "data" / "test.jsonl"))}
rows = []
for line in open(src):
    r = json.loads(line)
    question = r["prompt"][-1]["content"]
    rows.append({"id": ids[question], "raw": r["prediction"]["content"]})
rows.sort(key=lambda r: r["id"])
assert len(rows) == len(ids), f"{len(rows)} predictions for {len(ids)} test rows"
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"{len(rows)} rows -> {out}")
