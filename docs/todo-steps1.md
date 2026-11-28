Your medical-summary idea works for this track, but you should narrow it first (step 1 below). The plan is: build a small model (0.6B–4B) on the distil labs platform, get it to score as well as the large "teacher" model on your task, then run it offline on your laptop for the demo. Running offline is also a strong pitch for medical data, since nothing leaves the laptop.

## Narrow the task first

"Summarize medical documents" is too open-ended. The doc warns against "long open-ended writing", because it's hard to score and hard for a small model. Pick one bounded thing the model does every time. Two options:

- **Free text with a fixed format:** e.g. discharge letter → patient-friendly summary in five fixed sections (diagnosis, treatment, medications, follow-up, warning signs). A second model (the "judge") scores the answers without a reference answer (`llm-as-a-judge-reference-free`).
- **JSON extraction (my recommendation):** discharge letter → `{diagnoses, medications: [{name, dose, frequency}], allergies, follow_ups}`. This is easier to score reliably; the invoice-extraction example reached 0.996. Your costliest mistake, a wrong or invented dose, is then directly checkable. A UI can still show the JSON as a readable summary.

Keep the input documents short (1–2 pages). Long rows make data generation slower (~25 min instead of 5), cost more, and make inference on the laptop slower.

## The steps

| # | Step | What you do | Time |
|---|---|---|---|
| 0 | **Setup** | Install the CLI and run `distil auth` and `distil skill install`. Run `brew install llama.cpp` now. Post your account email in #general on Slack for the $150 credits. | 10 min |
| 1 | **Use case** | Write `use-case.md`: the task in one sentence, the input, the output format, 3 real examples with exact outputs, the costly mistakes (invented meds, wrong doses, missed allergies), your laptop's RAM and chip. | 20–30 min |
| 2 | **Test set** | You have no real patient data, which is fine. Generate 100–150 synthetic test documents covering edge cases (German and English, lab reports, missing fields, several medications). Your 3 examples go in `train.jsonl` as seed rows, never in the test set. **Read 15–20 test rows together** and fix any that don't look like real documents. | ~30 min |
| 3 | **Teacher check** | Run the teacher twice in parallel on the test set; the gap between the two runs is the noise. Read its wrong answers and add one rule per convention the prompt never stated (dose format, "PRN", how to handle discontinued meds). Up to 3 rounds. **Keep the best round, not the last.** Then freeze the system prompt, judge and test set. | ~5 min/round, <1 h |
| 4 | **First training data** | Set mutators: document type (discharge, radiology, lab, referral), length, language, weighted to match the test set. Set a validator: "reject if the answer adds a fact the input does not give or drops one". Generate a 128-row test batch (a "smoke") and check it, then generate 1,500 rows. Price it first with `--dry-run`. | 5–25 min |
| 5 | **Train two sizes at once** | e.g. Qwen3.5-2B and Qwen3.5-4B. Use 3 epochs (2 for JSON). Batch 4×4 for JSON; the defaults for free text. | 30–50 min |
| 6 | **Iterate** | Run error analysis and find the biggest failure mode. Change one thing: add 300–700 rows aimed at it, or a sentence in the generation prompt plus a matching validator rule. Retrain. Never change the frozen system prompt. | 1–1.5 h per iteration |
| 7 | **Laptop inference** | Download the model, then merge, convert to GGUF, quantize to Q4_K_M and serve with `llama-server`. Check it with `score_local.py --show`. You need about 25 GB free disk for a 4B model. | ~10 min once set up |
| 8 | **Demo** | 5 min: the task, one live answer from the laptop (network off), student vs teacher score and model size, one iteration that worked and one that didn't. | — |

## Timeline (today is Sat 28 Nov)

**Saturday**
- **Morning → noon:** steps 0–2. Settle the task and output format fast; this is where teams lose the most time.
- **Noon–13:00:** step 3 (teacher rounds), then freeze.
- **Before lunch:** run the smoke and start the 1,500-row generation (step 4). It runs on the platform while you eat.
- **Afternoon:** first training of two sizes, error analysis, iteration 2.
- **Evening:** run the iteration-1 model on the laptop once (step 7). This builds the Python environment and downloads the base model, so problems show up while the distil team is still around. **Start a top-up or training before you leave.**

**Sunday**
- **Morning:** 1–2 more iterations, then stop. Stop when the student matches the teacher within the noise, when two iterations in a row don't improve it, or when a training wouldn't finish in time.
- **Late morning:** merge, convert and serve the final model (~10 min). Prepare the demo and have the model already running before you go on stage.

Overall that's 4–6 iterations if you have the first data generating by Saturday midday.

## Open points

- **Submission:** the doc doesn't say how or when to submit beyond the 5-minute demo. Ask Vineeth, Maciej or Lev, or #general on Slack, for the exact deadline and format.
- **Budget:** you start with $50 + $150 in credits. Long medical documents cost more to generate than short messages, so always run `--dry-run` first.
- **Laptop:** RAM caps the model size. A 4B model at 4-bit needs about 2.5 GB of RAM. With 16 GB you can run the 4B model, which is safer for long inputs.

To start, I need from you: the final task in one sentence, JSON or free text, your 3 example documents with the exact outputs you want, and your laptop specs. Then I'll run setup and write `use-case.md`. I can also turn this plan into a page you can share with your team.