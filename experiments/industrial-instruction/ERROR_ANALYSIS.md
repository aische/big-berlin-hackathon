# Post-run error analysis

The tuned model matches 132/200 references. Of the 68 disagreements, 42 add extra choices, 20 choose a different set, and 6 omit choices. Single-answer questions: 89/144 (61.8%); multiple-answer questions: 43/56 (76.8%). These are tuned-only slices; Distil did not supply base per-row answers.

Example: the compressor over-current protection question expects only “overload protector”; the tuned answer also includes “current relay.” This is an extra-choice error. Conversely, some supposedly wrong outputs are plausible against the excerpt, so extra-choice counts alone do not prove over-selection is always the model's fault. The reference-free judge scores 83.5% versus 66% exact reference agreement; that discrepancy motivates label review but is not proof that the references are wrong.

Nine test rows and one train row contain a second original option block embedded in the question stem. This was found after scores were returned. No headline scores or labels were changed. The separate sensitivity check preserves a minimum +20.94 pp gain after removing the nine test rows, even under the best possible baseline result on the remaining rows.

Next: audit disputed labels and duplicate option blocks before making engineering claims; freeze a fresh test set for any further training. For the hackathon demo, present this result as industrial benchmark adaptation and show both a successful answer and a remaining failure. Obtain actual base predictions before claiming a specific example was fixed.
