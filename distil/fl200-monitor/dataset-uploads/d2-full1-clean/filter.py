"""Drop full-1 train rows whose window does not have exactly 30 numbered lines (4 rows)."""
import json, sys
src, dst = sys.argv[1], sys.argv[2]
kept = dropped = 0
with open(dst, "w", encoding="utf-8") as out:
    for line in open(src, encoding="utf-8"):
        lines = json.loads(line)["messages"][-2]["content"].split("\n")
        if [l[:4] for l in lines] == [f"[{n:02d}]" for n in range(1, 31)]:
            out.write(line); kept += 1
        else:
            dropped += 1
print(f"kept {kept}, dropped {dropped}")
