"""Check generated FL-200 rows against the manual's rules.

  python3 check_rows.py <train.jsonl> [skip_first_n]
Prints counts, the label mix, and every rule violation with the row index.
"""
import collections, json, re, sys
from pathlib import Path
import yaml

spec = yaml.safe_load(open(Path(__file__).resolve().parents[3] / "machine_spec.yaml"))
FAULTS = list(spec["faults"])
rows = [json.loads(l) for l in open(sys.argv[1])][int(sys.argv[2]) if len(sys.argv) > 2 else 0:]
issues = collections.defaultdict(list)
mix, fw_mix, stat = collections.Counter(), collections.Counter(), collections.Counter()
E_CODE = {f: spec["faults"][f]["codes"][1] for f in FAULTS}
W_CODE = {f: spec["faults"][f]["codes"][0] for f in FAULTS}

for i, r in enumerate(rows):
    user, ans = r["messages"][-2]["content"], r["messages"][-1]["content"]
    lines = user.split("\n")
    try:
        a = json.loads(ans)
    except Exception:
        issues["answer not JSON"].append(i); continue
    if set(a) != {"status", "fault", "component", "action", "evidence"}:
        issues["wrong keys"].append(i)
    st, f, comp, act, ev = a.get("status"), a.get("fault"), a.get("component"), a.get("action"), a.get("evidence")
    mix[(f, st)] += 1; stat[st] += 1
    if len(lines) != 30: issues[f"not 30 lines"].append((i, len(lines)))
    if [l[:4] for l in lines] != [f"[{n:02d}]" for n in range(1, len(lines) + 1)]: issues["bad numbering"].append(i)
    fw2 = sum("|FL200|fw2" in l for l in lines); fw3 = sum(" FL200 " in l for l in lines)
    fw_mix["fw2" if fw2 > fw3 else "fw3"] += 1
    if fw2 and fw3: issues["mixed firmware in one window"].append(i)
    # codes present
    text = user
    def has(code):
        num = code[2:]
        return (f" {code} " in text) or bool(re.search(rf"\|(WARN|ALRM)\|{num}\|", text))
    # label consistency
    if st not in ("normal", "warning", "alarm") or f not in FAULTS + ["none"]:
        issues["invalid status/fault value"].append(i); continue
    if st == "normal":
        if (f, comp, act, ev) != ("none", "none", "none", []): issues["normal but fields not none/[]"].append(i)
        for ff in FAULTS:
            if has(E_CODE[ff]): issues["normal but an E-code present"].append(i)
    else:
        exp_comp = spec["faults"][f]["component"]
        if "{" not in exp_comp and comp != exp_comp: issues["wrong component"].append((i, f, comp))
        if f == "valve_clog" and not re.fullmatch(r"filler_valve_V[1-6]", str(comp)): issues["bad valve component"].append((i, comp))
        if f == "sensor_fault" and comp not in ("sensor_brg", "sensor_tmp", "sensor_vib"): issues["bad sensor component"].append((i, comp))
        if act != spec["faults"][f]["action"][st]: issues["action text not exact"].append((i, f, st))
        if st == "alarm" and not has(E_CODE[f]): issues["alarm without the fault's E-code"].append(i)
        if st == "warning" and has(E_CODE[f]): issues["warning but E-code present"].append(i)
        if not isinstance(ev, list) or not ev or not all(isinstance(x, int) and 1 <= x <= 30 for x in ev) or ev != sorted(ev) or len(ev) > 5:
            issues["evidence malformed"].append((i, ev))
    # label leaks in the window
    low = text.lower()
    if any(k in low for k in FAULTS + ["drive_bearing", "main_motor", "infeed_conveyor", "filler_valve_v", "sensor_brg", "sensor_tmp", "sensor_vib"]):
        issues["window names a label"].append(i)

print(f"rows checked: {len(rows)}")
print("status:", dict(stat), "| firmware:", dict(fw_mix))
print("fault/status mix:", dict(sorted(mix.items(), key=lambda x: (str(x[0][0]), str(x[0][1])))))
print("unique windows:", len({r['messages'][-2]['content'] for r in rows}))
for k, v in issues.items():
    print(f"ISSUE {k}: {len(v)} -> {v[:8]}")
if not issues: print("no rule violations found")
