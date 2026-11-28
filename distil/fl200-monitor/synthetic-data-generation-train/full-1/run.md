# full-1 (train split, iteration 1)

Parent: D0 a6ff4aa7-0780-46e6-b350-8bedeab89882
Change: smoke-1 settings plus the smoke fixes (same change, repaired): exact controller line texts and thresholds,
early stage below warning thresholds, sensor faults only brg/tmp/vib (also in the validator), reweighted mix
(CIP 1.5, steady 1.5, bearing alarm 2; normals ~22%).
Not re-smoked (user decision, time): fixes are additive descriptions; check_rows.py runs on the full output.
Target: 1,500 rows. Price (dry run): $38.87 (1,943,250 tokens).
Dataset: 74007d28-6c54-4142-a9f5-17cd5fbeb15b, submitted 2026-11-28.

## Result
- D1 74007d28-6c54-4142-a9f5-17cd5fbeb15b: train 1,516 rows = 8 seeds + 1,508 generated; LLM validator accepted 1,508 of 1,584 (95%).
- check_rows.py: no label leaks, no wrong sensors, exact action texts everywhere; 4 rows have 31 lines (dropped, see D2).
- Mix: warning 670 / alarm 578 / normal 260 (17%); normal contexts CIP 93, run-up 72, steady 51, changeover 44;
  early warnings without codes 367; firmware fw3 799 / fw2 709; sensor faults brg 89, tmp 56, vib 48.
