"""Score prediction files against the simulator's ground truth.

  python3 eval/score.py eval/preds/base.jsonl eval/preds/student.jsonl eval/preds/gemini.jsonl
  python3 eval/score.py --by-class eval/preds/student.jsonl
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["status", "fault", "component", "action"]


def parse(raw: str) -> dict | None:
    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw).strip()
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", raw, re.S)
        if not m:
            return None
        try:
            obj = json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
    return obj if isinstance(obj, dict) else None


def evidence_ok(pred, ref) -> bool:
    if not isinstance(pred, list):
        return False
    if not ref:
        return pred == []
    return bool(set(pred) & set(ref))


def score(truth: list[dict], preds: list[dict]) -> dict:
    stats = defaultdict(int)
    lat = []
    for p in preds:
        ref = json.loads(truth[p["id"]]["answer"])
        obj = parse(p["raw"])
        stats["n"] += 1
        if p.get("latency_s") is not None:
            lat.append(p["latency_s"])
        if obj is None:
            continue
        stats["valid_json"] += 1
        hits = {f: obj.get(f) == ref[f] for f in FIELDS}
        for f, h in hits.items():
            stats[f] += h
        ev = evidence_ok(obj.get("evidence"), ref["evidence"])
        stats["evidence"] += ev
        stats["all"] += all(hits.values()) and ev
    n = stats["n"] or 1
    out = {k: stats[k] / n for k in ["valid_json", *FIELDS, "evidence", "all"]}
    out["n"] = stats["n"]
    out["latency_s"] = sorted(lat)[len(lat) // 2] if lat else None
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("preds", nargs="+")
    ap.add_argument("--data", default=str(ROOT / "data" / "test.jsonl"))
    ap.add_argument("--meta", default=str(ROOT / "data" / "meta" / "test_meta.jsonl"))
    ap.add_argument("--by-class", action="store_true")
    a = ap.parse_args()

    truth = [json.loads(l) for l in open(a.data, encoding="utf-8")]
    cols = ["valid_json", *FIELDS, "evidence", "all"]
    print(f"{'model':<28}{'n':>5}" + "".join(f"{c:>12}" for c in cols) + f"{'p50 s':>8}")
    for path in a.preds:
        preds = [json.loads(l) for l in open(path, encoding="utf-8")]
        s = score(truth, preds)
        lat = f"{s['latency_s']:.2f}" if s["latency_s"] is not None else "-"
        print(f"{Path(path).stem:<28}{s['n']:>5}" + "".join(f"{s[c]:>12.3f}" for c in cols) + f"{lat:>8}")

    if a.by_class:
        meta = [json.loads(l) for l in open(a.meta, encoding="utf-8")]
        for path in a.preds:
            preds = [json.loads(l) for l in open(path, encoding="utf-8")]
            groups = defaultdict(list)
            for p in preds:
                m = meta[p["id"]]
                key = f"{m['fault']}/{m['status']}" + ("/tricky" if m["tricky"] else "")
                groups[key].append(p)
            print(f"\n{Path(path).stem} — 'all' accuracy by class")
            for k in sorted(groups):
                s = score(truth, groups[k])
                print(f"  {k:<32}{s['n']:>4}{s['all']:>8.3f}")


if __name__ == "__main__":
    main()
