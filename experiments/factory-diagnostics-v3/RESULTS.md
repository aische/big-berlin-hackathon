# Factory Observatory — final comparison

**Predeclared result: GO.** Selected model: **Qwen3-4B-Instruct-2507**.

**Equipment-shift claim: NOT_DEMONSTRATED.** This is a separate decision: passing the recovery gates alone does not establish a demonstrated equipment-shift effect.

The model diagnoses six conditions from timestamped simulated machine events and grounded maintenance notes. These measurements cover 120 held-out physical families, each rendered as original and updated equipment logs (240 observations): time-limited balanced final subset, declared before final inference. Model selection used development data only.

## Before and after training

| Model | Equipment | Accuracy | Macro F1 | Valid output | n |
|---|---|---:|---:|---:|---:|
| Before training | Original | 39.2% | 0.277 | 100.0% | 120 |
| Before training | Updated | 29.2% | 0.146 | 100.0% | 120 |
| After training | Original | 99.2% | 0.992 | 100.0% | 120 |
| After training | Updated | 100.0% | 1.000 | 100.0% | 120 |

Updated-equipment macro-F1 gain: **0.854**; paired family bootstrap 95% interval: **[0.823, 0.889]**. Resampling uses physical families, not independent paired text variants.

## Teacher and conventional controls

Teacher: **zai.glm-5.3-low-thinking**. Teacher and student use the same final observations and exact labels; only outer whitespace is trimmed. Invalid strings remain errors.

| Model / control | Original accuracy | Original F1 | Updated accuracy | Updated F1 |
|---|---:|---:|---:|---:|
| Qwen3-4B-Instruct-2507 | 99.2% | 0.992 | 100.0% | 1.000 |
| zai.glm-5.3-low-thinking | 74.2% | 0.731 | 64.2% | 0.612 |
| Unigram NB — seed-only reference | 85.8% | 0.852 | 87.5% | 0.869 |
| Context-blind keyword rules | 16.7% | 0.048 | 83.3% | 0.764 |
| Unigram NB — exact student training data | 66.7% | 0.583 | 85.0% | 0.840 |

The matched-data NB receives exactly the selected student training rows. The seed-only and context-blind controls are weaker references. A conventional baseline may outperform the student; these results do not establish universal ML superiority.

## Decision gates

| Predeclared gate | Observed | Threshold | Passed |
|---|---:|---:|---|
| tuned target macro f1 | 1.000 | 0.800 | Yes |
| target macro f1 gain | 0.854 | 0.100 | Yes |
| source regression | -0.714 | 0.050 | Yes |
| minimum output validity all cells | 1.000 | 0.990 | Yes |
| target recall material starvation | 1.000 | 0.800 | Yes |
| target recall transfer jam | 1.000 | 0.800 | Yes |
| target recall cap feed interruption | 1.000 | 0.800 | Yes |
| target recall inspection sync fault | 1.000 | 0.800 | Yes |
| target normal false alarm rate | 0.000 | 0.100 | Yes |
| positive paired bootstrap lower bound | 0.823 | 0.000 | Yes |

The verdict and shift decision above are copied from the frozen evaluator; this report does not replace or relax its gates.

## Training and artifact provenance

Both candidates trained on **2,144 rows**: **720 simulator-supervised seeds** plus **1,424 accepted teacher labels**. Teacher disagreements were rejected, not silently replaced with simulator labels. The simulator supplies evidence and an independent reference; reference labels are excluded from model input.

Selection and artifact hashes below come from the frozen local selection.json receipt; its hash and public training provenance are in the [public run receipt](training/PUBLIC_RUN_RECEIPT.json). Local base and tuned inference use the same selected base checkpoint; the adapter is enabled only for the tuned arm.

| Artifact | SHA256 |
|---|---|
| Selected base | `391c1e410fd9f4cf2de2b510273b56a84c19ce18f4fa3bfb3774031dac4ef068` |
| Selected adapter | `19d52417d73e4f47d5beb16ed93d767f4a49f492af44296f322078d068877ab3` |
| Exact student training JSONL | `81f88f11f6be38efce6ad410d62d5752b00b689a19d21b15e84e3637deea638b` |
| Frozen benchmark manifest | `b7c93188936bb1c0dab339f7b1d74fc71ddfa529d78e50b5b554dedbc2d85584` |
| Task prompt | `fbb6f036440c42480fca52b2d814cd77ad1e6472bd6d29121f09f594b4432bbd` |
| Predeclared evaluation policy | `7ad2c67662eec0ba30ed640a9b194b31c43f8d0e5d2b6bb7af83da1b05b0ae0a` |

Base artifact: `Qwen3-4B-Instruct-2507-Q8_0.gguf`. Adapter artifact: `factory-diagnostics-lora-f16.gguf`.
Teacher result SHA256: `243e7925fe5164453661a98537d04670b484bef385943e4802a5e307251e24db`.

## Cost accounting

Recorded quote reservations: **$25.937139**. These are conservative submitted-job reservations, **not measured account debit**.
Measured account debit: **$2.130112**. Scope: Cumulative account movement since initial$200 funding, including industrial/v2/v3 and finalteacher; not solely selected model.. As of: 2026-11-29T12:54:31.895688+00:00.
Account movement can lag billing or reflect credits; an unresolved teacher debit does not establish that teacher operations were free.

## Limits and reproducibility

- This is invented, balanced simulation, not validated factory reliability or real-site transfer.
- V3 corrects rendering leakage in the same physical holdout; it is not a fresh independent physical test. The earlier partial final pilot was stopped without inspecting final outcomes.
- Source and updated views share physical mechanisms and rendering templates. A contextual parser can implement this closed-world oracle.
- Outputs are labels only. Displayed evidence comes from the simulator, not generated model reasoning.
- Samples are illustrative inputs, not selected proof of performance. See [samples](SAMPLES.md), [method and launch instructions](README.md), and [training lineage](training/TRAINING_LINEAGE.md).

From this experiment directory, after the frozen final evaluation has completed:

```sh
python3 complete_comparison.py --matched-baseline --teacher-results teacher-final/results.json
python3 write_results.py
python3 run_demo.py
```

The report writer refuses pending or mismatched comparisons and requires both the aligned teacher and matched-training NB. The launcher checks the frozen selection and artifact hashes. Local-only artifact receipts and results must be present to reproduce this report.
