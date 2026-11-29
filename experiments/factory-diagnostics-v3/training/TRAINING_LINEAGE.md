# Training lineage and cost receipt

This experiment combines simulator supervision with independently generated teacher labels. It does not claim unrestricted teacher-generated factory data or validation on a real factory.

The original corrected v3 dataset has 720 training views from 600 physical families and 120 development views from 60 separate families. A separate expansion produced 1,500 new training families with disjoint identities, seeds, parameter bundles and exact inputs. Its selected views are 1,248 retrofit and 252 source; each label has 250 families, and retrofit wording is balanced 104/104 within every label. The private oracle was not uploaded with these unlabeled traces.

GLM 5.3 low labeled the immutable user-only traces. The local acceptance script required exact input identity and a valid label matching the independent simulator oracle, trimming only leading/trailing whitespace. It rejected disagreements without substituting oracle answers. The platform's insertion of the exact frozen system prompt was verified before removing that wrapper for comparison. Original training rows and development references remained unchanged.

The first 128-row smoke retained 79 labels but failed the predeclared class-retention gate: insufficient_evidence retained 3/21. A second smoke changed only training trace-processing instructions to clarify current-condition, persistence, recovery and abstention semantics already present in the task. It used the same 128 input hashes and retained 123, including 17/21 insufficient_evidence. The failed run remains recorded; its gate was not relaxed. The development/final teacher benchmark uses the deployment task prompt alone, without that extra training-label guidance.

The full run returned 1,499 parseable labels from 1,500 inputs. Local auditing retained 1,424, rejected 75 disagreements/invalid labels and recorded one platform parse-drop. Retained counts are 247 cap-feed interruption, 220 inspection-sync fault, 215 insufficient evidence, 248 starvation, 246 normal and 248 transfer jam. Both students trained on the same 2,144 rows: original 720 plus accepted 1,424 teacher labels. Teacher filtering therefore did not remove the original hard-class examples.

| Student | Cloud job | Epochs | Batch × accumulation | Training quote |
|---|---|---:|---:|---:|
| Qwen3-0.6B | `03fb99fa-ffec-433d-a50c-69e206cde5d0` | 3 | 16 × 1 | $0.42199590 |
| Qwen3-4B-Instruct-2507 | `1c9a71ab-3030-4742-9ce0-bd33699b730f` | 3 | 4 × 4 | $1.05498975 |

Both jobs were configured for QLoRA: `tuning.use_qlora: true` appears in both submitted configs and both exported platform configs. They used rank 64, learning rate 0.0002 and thinking disabled. This training-setting evidence is separate from the Q8 local base quantization. Both jobs succeeded. Adapters were exported and converted with official llama.cpp revision `cd959bae9`, without merging a full-precision base. Artifact hashes, input hashes, individual quotes and independently aligned platform development metrics are in `PUBLIC_RUN_RECEIPT.json`. Platform development used sampling; model selection used the separately measured deterministic local Q8 results under the predeclared selection protocol.

The earlier v2 simulator-only pilot is excluded from v3 selection because an audit found a wording nuisance associated with label groups. V3 corrects rendering of the same uninspected physical holdout; it is not a new independent physical test. The user's deadline required a balanced final subset of 120 families / 240 paired views, frozen before any final inference. Its IDs and hash are in the frozen selection record. Final teacher evaluation is test-only, after selection, and never contributes training data or tuning decisions. Final outcomes remain outside this training-lineage document.

## Accounting

The latest observed account balance is $197.86988785 from initial $200 funding, an observed cumulative debit of $2.13011215. This includes prior industrial work, the excluded v2 pilot and both v3 students. Conservative quoted/reserved charges total $25.93713855, including both smoke runs, full relabeling, repeated development teacher checks and the $1.36140020 final teacher evaluation. The difference has not appeared in the observed balance; teacher billing timing or credits are unverified. Do not describe these teacher operations as free or the quote total as a confirmed debit.

`PUBLIC_RUN_RECEIPT.json` contains public job IDs and reproducibility hashes, not credentials, signed download URLs or raw observations. It is a snapshot; the account ledger may subsequently be reconciled again. Dataset/model selection and final publication gates remain immutable.
