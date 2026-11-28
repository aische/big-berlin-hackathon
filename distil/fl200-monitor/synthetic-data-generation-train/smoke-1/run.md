# smoke-1 (train split)

Parent: D0 a6ff4aa7-0780-46e6-b350-8bedeab89882 (root, 8 seed rows as examples)
Change tested: first train-set settings: generation instructions, 19-value situation mutator (normals 20%, traps,
5 faults x early/warning/alarm), firmware mutator fw3/fw2 1:1, LLM validator re-deriving the answer.
Target: 128 rows. Price (dry run): $3.32 (165,824 tokens).
Full run with the same settings at 1,500 rows: $38.87 (1,943,250 tokens).
Status: submitted 2026-11-28, Dataset 284d2053-98ea-4f54-b38a-5470df8bed03

## Result
- Dataset 284d2053-98ea-4f54-b38a-5470df8bed03: train 233 rows = 8 seeds + 225 generated (2 batches; LLM validator accepted 107/124 and 118/123 = 91%).
- check_rows.py: all 225 valid JSON with the 5 keys, exactly 30 numbered lines, manual's exact action texts, alarms only with the fault's E-code, normal rows all none/[], 225 unique windows.
- Issues: 5 rows name a label in an alarm line ("ALM E-340 INF conveyor_jam"); 5 sensor faults on cur/spd (component sensor_cur/sensor_spd; the manual allows it, the simulator and test set only fault brg/tmp/vib).
- Mix: status warning 100 / alarm 96 / normal 29 (13%, target 20%); normal contexts: changeover 13, startup 10, steady 5, CIP 1 (too few); bearing_wear alarm only 6; firmware fw2 136 / fw3 89; early warnings without codes 55.
- Read by hand: CIP-with-restart normal and a bearing early warning, both realistic and correctly labelled. Early-warning rows push values past the simulator's warning thresholds without a W- code (vib 4.4, simulator raises W-207 above 3.5).
- Verdict: labels and format pass; fix the alarm-line texts, controller thresholds, sensor set and the mix before the full run.
