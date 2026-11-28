"""Convert the simulator's flat {question, answer} rows into distil chat rows.

  python3 distil/fl200-monitor/convert.py <in.jsonl> <out.jsonl>
"""
import json
import sys

src, dst = sys.argv[1], sys.argv[2]
n = 0
with open(src, encoding="utf-8") as f, open(dst, "w", encoding="utf-8") as out:
    for line in f:
        r = json.loads(line)
        json.loads(r["answer"])  # every answer must parse (output_is_json)
        out.write(json.dumps({"messages": [{"role": "user", "content": r["question"]},
                                           {"role": "assistant", "content": r["answer"]}]}, ensure_ascii=False) + "\n")
        n += 1
print(f"{dst}: {n} rows")
