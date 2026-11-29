# Double Diamond: converging on a local generative SLM demo

Research date: 2026-11-29. **Recommendation: audit SGD conversational state tracking first; keep ShARC clarification as one conditional fallback. Do not select the clinical writing-change detector for this hackathon on the evidence available.** No domain or model is selected by this report. No model inference, training, platform upload, paid job, user interview, prototype, or clinical validation was performed.

This applies the Design Council's [Double Diamond](https://www.designcouncil.org.uk/resources/the-double-diamond/): Discover possibilities, Define the problem, Develop alternatives, Deliver by testing and rejecting. It is a **desk-research adaptation**. The proposed users and needs below are hypotheses, not findings from interviews. “Develop” compares solution designs; “Deliver” specifies falsifiable audits, not completed product tests.

The controlling requirements are [the project brief](local-slm-demo-project-brief.md). Prior evidence comes from [the contextual follow-up](contextual-log-dataset-followup.md), [the broader log shortlist](edge-log-slm-dataset-shortlist.md), and [the factory research](factory-log-research-shortlist.md). This report narrows their conclusions and checks one new alternative rather than restarting an unrestricted dataset search.

## Discover: six concrete problem hypotheses

| Hypothesis: user, evidence, useful output | Data anchor | Reason for local generation | Initial disposition |
|---|---|---|---|
| **Service intake:** an assistant operator needs a correct structured request when a customer confirms, changes, or refers to an earlier suggestion. Short dialogue plus previous state → updated slots. | Google's [SGD/SGD-X](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue), simulator-assisted human conversations and annotated states. | Private ongoing requests; generate variable-length structured state from contextual language. | **First audit.** Best existing evidence of contextual decisions; meaningful shift still unproven. |
| **Rule clarification:** a desk assistant needs to know which missing fact to ask for before interpreting a supplied rule. Rule paragraph + scenario + dialogue → answer type and, when needed, a question. | [ShARC](https://sharc-data.github.io/), real rule text with crowdsourced dialogue/scenarios. | Offline access to an approved rule snapshot; open-ended question generation has a direct purpose. | **Conditional fallback.** Public licensed data; annotation quality and compact-domain shift need checks. |
| **On-prem operations:** an operator wants to recognize anomalous Hadoop executions after a version change. Bounded log sequence → normal/anomalous. | [EvLog](https://arxiv.org/html/2306.01509v2), accessible [FlexLog replication artifact](https://doi.org/10.6084/m9.figshare.25988170). | Logs stay on premises; repeated small outputs. Generation itself has no demonstrated advantage over a classifier. | **Reserve only.** Natural version shift, but template shortcuts and execution grouping unresolved. |
| **Workflow conformance:** an administrator wants to spot wrongly ordered steps in an onboarding or procurement trace. Complete short trace → conformance label. | [DABL](https://github.com/guanwei49/DABL), synthetic traces generated from business-process models. | Private workflow text and varied activity names; supported generative substitute is conceivable. | **Blocked.** License, process IDs, and realistic shift unverified; a conformance engine is a strong alternative. |
| **Personal writing/check-in:** an opted-in person wants help reviewing their own writing and self-reported changes over time, potentially with flags for discussion. | Longitudinal [Fitbit study](https://pubmed.ncbi.nlm.nih.gov/39397313/) and [BiAffect study](https://www.jmir.org/2018/7/e241/) motivate monitoring research, but do not supply validated writing labels. | Sensitive journals support a strong local-inference rationale; summarization is generative, clinical episode detection is a separate claim. | **Clinical version blocked.** Nonclinical journaling would be a different task and currently lacks the requested dataset-backed adaptation story. |
| **Equipment maintenance:** a technician wants to recognize degradation after operating conditions change. Sensor history → remaining life or condition. | NASA's [C-MAPSS](https://catalog.data.gov/dataset/cmapss-jet-engine-simulated-data), simulated engine trajectories with different conditions/fault settings. | Offline equipment monitoring is plausible. | **Deprioritize.** Temporal numeric data fit specialized predictors; turning numbers into prose does not establish a reason for a generative SLM. |

These are diverse problem settings, not six demonstrated market opportunities. The framework's useful convergence is to prefer **contextual language interpretation with native structured/generative targets**, where the intended model has a credible job, over merely placing a language model around any public labeled dataset.

## Define: what a surviving idea must establish

The preferred claim is source competence → realistic domain/configuration shift → measured degradation → Distil adaptation → held-out recovery. This is a hypothesis chain: a convincing interface cannot fill a missing link. Keep evidence sufficient, split independent units before teacher expansion, and preserve source/target identity without arbitrary obfuscation. Prompting and tuning are complementary: the practical question is whether adaptation adds worthwhile quality or consistency for the chosen compact interface.

**Met** means evidence checked; **unknown** means an audit or experiment is needed; **blocked** means the current evidence cannot support the intended claim. Documentation of a deployment path is not a successful deployment.

| Candidate | Public access/license | Contextual label support | Realistic shift | Independent evaluation | Supported student/export | Source competence and recovery |
|---|---|---|---|---|---|---|
| SGD | **Met:** public JSON, CC BY-SA 4.0 | **Met for inspected examples; unknown** bounded-window coverage | **Unknown:** new service conventions plausible; rename-only shift inadequate | **Met:** dialogue IDs; **unknown** service-specific coverage | **Met:** documented common path below; execution unknown | **Unknown** |
| ShARC | **Met:** official ZIP downloaded; CC BY-SA 3.0 | **Met structurally; unknown quality:** one apparent label contradiction found | **Unknown:** jurisdiction/topic transfer exists as a plausible partition, not a proved degradation | **Met:** tree and URL IDs; one duplicate snippet needs handling | **Met:** same path; competence unknown | **Unknown** |
| LOGEVOL | **Met:** public CC BY 4.0 artifact inspected previously | **Unknown:** template membership may suffice | **Met:** genuine Hadoop versions | **Unknown:** independent runs not recovered | **Met:** label-generation interface only | **Unknown** |
| DABL | **Blocked:** reuse license unverified | **Met for sampled ordering contrasts** | **Unknown:** natural shift absent | **Blocked:** process IDs absent in inspected rows | **Met:** substitute interface, not paper checkpoint | **Unknown** |
| Clinical writing flags | **Blocked:** suitable public longitudinal writing/episode corpus not verified | **Blocked:** wearable/typing findings do not validate text inference | **Unknown:** personalization/temporal drift needs within-person evidence | **Blocked:** independent episode coverage unverified | Interface is possible; clinical validity is not | **Unknown** |

### Common model and platform feasibility

A concrete compatibility witness is **Qwen3-1.7B**, listed in the installed [Distil catalog](/Users/rezabanazadeh/.agents/skills/distil-cli/references/model-catalog.md) and the repository's [hackathon guide](/Users/rezabanazadeh/Projects/hackathons/deepmind-hackathon/hackathon/.claude/skills/distil-hackathon/SKILL.md). Its [base model card](https://huggingface.co/Qwen/Qwen3-1.7B) declares Apache-2.0. This is not a checkpoint choice or evidence of task competence. The catalog contains other eligible small students.

Use the supported `question-answering` interface for a serialized evidence input and a compact JSON/label/string target; use deterministic external scoring wherever possible. [Distil deployment documentation](/Users/rezabanazadeh/.agents/skills/distil-cli/references/deployment.md) describes exported LoRA adapters, separately obtained base weights, and vLLM serving. The hackathon guide additionally documents adapter merging and llama.cpp conversion/quantization for a laptop. Neither route was executed here. Verify the selected student's actual artifact, prompt/JSON/thinking settings, license and runtime before commitment; do not inherit the guide's estimated timings as measured performance.

Arbitrary published checkpoints and sequential continuation from a prior adapter are **not assumed supported**. If the eligible base lacks useful source competence, first resolve the continuation path. Comparing independent source-only and source-plus-target trainings is a different experimental design and must be named accordingly. A teacher may expand a small training seed, but synthetic examples do not create independent evaluation coverage.

## Develop: the two surviving designs and their alternatives

### 1. SGD: local service-request state tracker

**Hypothesized user story:** a service operator reviews the assistant's interpreted request before taking an action. The model updates a small structured state from conversational evidence; the demo need not book, pay, or submit anything.

Google releases more than 20,000 conversations over 20 domains, collected through simulator outlines and human utterance writing, with official annotations and scorers. The [SGD-X paper](https://arxiv.org/abs/2110.06800) studies human-written schema variations and robustness of state trackers, including generative models. Preserve annotated state and dialogue grouping; substituting a Distil student and compact windows is a methodology adaptation, not replication of published model scores. [Dataset and provenance](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue)

The prior audit inspected [training shard 001](https://raw.githubusercontent.com/google-research-datasets/dstc8-schema-guided-dialogue/master/train/dialogues_001.json): 128 dialogues and 1,233 user frames. Its actual examples demonstrate why the current utterance alone is insufficient:

| Training example | Evidence, paraphrased | Released state change |
|---|---|---|
| `1_00003`, user turn 6 | Accepts the preceding P.f. Chang's suggestion. | Restaurant becomes P.f. Chang's. |
| `1_00084`, user turn 6 | The same acceptance phrase follows a different suggestion. | Restaurant becomes 54 Mint Ristorante Italiano. |
| `1_00010`, user turn 4 | Accepts after discussion of unavailable live music; the name appeared earlier. | Restaurant becomes Mimi's Cafe. |

**Adaptation story to test:** source service A → an existing service B with different slot conventions, normalization and conversation patterns → measured loss → training-only B examples, optionally teacher-expanded → recovery on untouched B dialogues, with A retention measured. Audit original services before choosing them. SGD-X is useful as a robustness diagnostic, but a known key rename can be solved with a deterministic adapter; that alone is not the product story.

**Alternatives:** explicit slot/confirmation rules are credible for narrow interactions; a local prompted model supplied with a short schema and training-only examples is the minimum useful comparison; a larger local/cloud model can also solve the task. Tuning may make a small model more consistent with repeated local conventions and a compact schema. None of those advantages is established until measured.

**Input contract:** prior state, service/schema identifier, bounded recent dialogue; output full state or a delta reconstructed before scoring. Current/future gold frames and system action annotations must not enter the input. A past gold state is acceptable only if reported as teacher-forced turn evaluation; predicted-state rollouts need a separate accumulated-error score. Score official joint goal accuracy, slot metrics and invalid output counts.

### 2. ShARC: local clarification assistant over a rule snapshot

**Hypothesized user story:** a desk assistant sees a short rule and an incomplete request; it generates the next missing question or a bounded answer for review. Historical public-policy examples are benchmark fixtures, **not current eligibility advice**. A later internal-policy product would require its own current approved rules and evaluation.

The [original paper](https://arxiv.org/abs/1809.01494) combines real rule text and crowdsourced questions/scenarios, includes rule-based and learned baselines, and explicitly studies follow-up question generation. Its seq2seq precedent supports a generative task, not source competence for our student. Preserve conversational rule interpretation and the original decisions; a new source/target partition and Distil model are adaptations.

The [official data documentation](https://sharc-data.github.io/data.html) declares CC BY-SA 3.0 and allows only `snippet`, `question`, `scenario`, and `history` as model evidence. `answer`, `evidence`, and negative-example flags must stay out. Preserve `tree_id` for grouping: the [Hugging Face loader](https://huggingface.co/datasets/UCLNLP/sharc/raw/main/sharc.py) removes it, so parse original JSON instead of silently losing provenance.

**Actual archive inspection:** [official ZIP](https://sharc-data.github.io/data/sharc1-official.zip), downloaded without authentication, contains these counts. Only training examples were inspected semantically; dev/test checks below used grouping/duplicate metadata.

| Split | Rows | Distinct trees | Distinct source URLs |
|---|---:|---:|---:|
| Train | 21,890 | 628 | 181 |
| Dev | 2,270 | 69 | 24 |
| Test | 8,276 | 251 | 59 |

Train shares no tree IDs or URLs with dev/test, but one exact snippet appears in both train and test. A leakage audit must include snippet similarity and all branches, not just row IDs. In training, `gov.uk` supplies 13,600 rows/95 URLs; `benefits.gov` 4,530/49; Australian human services 2,299/22. These are possible domain partitions, not evidence of thousands of independent policies.

**Representative examples and a warning:** the official viewer's winter-fuel example changes from a residence question to `No` when history establishes residence in an excluded country; denying that one residence leads to another question. In downloaded training row `000dde16ceeb640a60a0afbe46277daa457df299`, a student-visa rule requires both an offer and sufficient funds; history says offer yes, funds no, and the label is `No`. Conversely, row `0017dbba4c512f7cb9c8df2d44b68ddcfed41775` appears inconsistent: its financing rule requires lacking internal resources, history says resources are available, yet the eligibility label is `Yes`. Do not quietly relabel it or claim a corpus-wide error rate from this example.

**Adaptation story to test:** one rule family/jurisdiction → another existing family with different terminology and clause structures → measured degradation → target-family training seed/expansion → recovery on distinct target URLs. Supply the current rule paragraph each time: memorizing changing policies is an unsafe design and unnecessary for this experiment. This relaxes the brief's original motivation of internalizing all domain background; specialization would teach interpretation and question conventions while the rule remains explicit. No real temporal policy-update pairs were verified, so do not present jurisdiction transfer as a before/after law change.

**Alternatives:** structured decision trees plus a form may be better for a fixed policy; local in-context interpretation is credible; a bigger/external model is a viable benchmark. A generative SLM earns its role only if it reliably handles varied scenarios and asks useful missing questions. Retain decision accuracy by class and question-generation scoring. A single reference question may not be the only valid next question: report reference overlap separately from reviewed semantic usefulness; teacher agreement is not authoritative legal correctness.

## The mental-health concept: promising motivation, different evidence bar

An opt-in personal assistant could help someone assemble their own observations for reflection or a clinician conversation. A claim that writing changes detect mania/depression requires much stronger evidence. [NIMH](https://www.nimh.nih.gov/health/publications/bipolar-disorder) describes distinct manic, hypomanic, depressive and mixed presentations and longitudinal clinical assessment. Do not collapse them into “positive/negative mood” or infer a disorder from sentiment.

The Fitbit study analyzed **54 people**, **990 two-week windows**, using separate PHQ-8 and ASRM symptom thresholds. Its chronological test had 156 windows, with 59 depression-positive and only 15 (hypo)mania-positive windows. These are not counts of independent episodes. It used wearables, not writing; its data-availability statement says sharing was not yet possible. The reported personalization method is therefore relevant methodological inspiration but not an accessible text-SLM training set. [Full study and availability statement](https://pmc.ncbi.nlm.nih.gov/articles/PMC13552231/)

BiAffect's analyzed sample had **nine participants**, with weekly clinician-administered ratings. It captured keystroke timing and related metadata; most actual character content was deliberately not collected. Large keystroke counts do not make nine people a large independent clinical sample, and its correlations do not validate a generative writing detector. [Original study](https://www.jmir.org/2018/7/e241/)

[DAIC-WOZ](https://dcapswoz.ict.usc.edu/) offers 189 interview sessions, but requires a signed application and limits distribution to academic/nonprofit researchers because of consent constraints. It is not a verified longitudinal everyday-writing corpus. Depresjon is another tempting substitution: its [dataset catalog](https://datasetcatalog.nlm.nih.gov/dataset?q=0002042471) describes activity recordings from 23 depressed patients and 32 controls with research/education restrictions; the owner endpoint failed to load in this audit. Activity labels cannot stand in for text-change or mania labels. No suitable unrestricted longitudinal writing dataset was established in this bounded review; this is not a claim none exists.

**What clinical feasibility would actually require:** consented writing tied to repeated symptom assessments and identifiable episodes; enough people and episodes in each intended state; onset/horizon definitions; chronological within-person splits for personalization and person-disjoint tests for new-user claims; no windows crossing train/test episode boundaries; separate false alerts per person-time, missed episodes and warning lead time. A model that recognizes a contemporaneous symptom window has not necessarily predicted an episode early. False alarms can alarm users; misses can falsely reassure. A generic anomaly flag does not remove the need to validate its intended health meaning.

**A nonclinical pivot is feasible as a product sketch, but changes the claim:** summarize user-entered check-ins, preserve their own labels, show observed writing/check-in differences, and invite the user to annotate meaning. Never label those differences as diagnosed episodes or promise early warning. Explicit consent, pause/delete controls, and no automatic third-party sharing fit the use case. Local inference protects the inference path; uploading personal journals to Distil for cloud training or to a teacher is a separate data flow requiring explicit permission and appropriate handling. Public/synthetic training avoids uploading a real user's journal, but teacher-generated labels cannot establish clinical validity. Personal preference or summary-quality evaluation would replace the requested clinical recovery demonstration.

**Disposition:** do not spend this hackathon trying to rescue the clinical claim with social-media labels, cross-sectional interviews, sensor proxies, or invented episodes. Keep this as a later research/product direction if the user values it independently of the current benchmark requirements.

## Deliver: smallest audits, stop conditions, and storyboards

These are proposed next actions, not authorization for training or a claim tests passed. Time boxes are planning estimates.

### First action: a two-hour SGD data feasibility gate

1. Inventory original service/dialogue coverage. Choose at most one source/target service pair using semantics and training/development availability, not test failures. Count independent dialogues, not turns. Keep every original dialogue and derived schema variant in one partition.
2. Inspect 50 training/development transitions spanning confirmation, correction, negation and reference resolution. Try prior state plus four recent turns, expanding deterministically if needed. Mark unsupported targets and define exclusions before final holdout inspection. Confirm at least ten contextual cases where the latest user utterance alone is insufficient.
3. Require enough separate target dialogues for a small adaptation seed, development and at least 100 untouched holdout dialogues; this is a pragmatic demo floor, not a statistical guarantee. If unavailable, report the count and stop this pair. Validate scorer reconstruction and scan inputs for annotation leakage.
4. Produce a one-page result: source/target service rationale, group counts, ten real input/target fixtures, compact-context coverage, proposed score policy, and GO/NO-GO for **baseline feasibility**, not for training success.

**Stop:** insufficient context even with a reasonable bound, inadequate independent holdout, rename-only achievement, or no credible service difference. Do not keep searching new service pairs indefinitely. If this data gate passes, the next separately authorized experiment measures one eligible base with a reasonable fixed prompt and a small training-only few-shot variant on development data. Freeze useful-source quality, meaningful degradation and worthwhile recovery thresholds before final testing. If source competence or degradation is absent, do not manufacture it; report that the preferred narrative failed.

**Storyboard before integration:** replay a labeled historical conversation; show request state and the evidence behind a proposed update; switch to the audited target service; show baseline and adapted outputs on the same replay, including a genuine remaining error; display the four-cell source/target, before/after aggregate evaluation. Unavailable model and invalid JSON produce an explicit status; uncertain interpretation remains for human review rather than an invented confidence score. Fixtures are marked as mock until replaced by recorded or live model outputs.

### Fallback only: a ninety-minute ShARC quality gate

Audit 30 training rows across at least ten source URLs, balancing decisions, follow-up questions, negative conditions and nonempty scenarios. Require at least 27 to be unambiguously supported by allowed inputs and manually review every observed contradiction. This is a triage threshold, not a clinical/legal quality claim. Inventory eligible target URL groups and near duplicates; require at least 20 untouched target URLs for a modest holdout before claiming domain generalization. Freeze grouping and keep all branches together. Stop if ambiguity/label contradictions exceed the gate, independent target coverage is too small, or the usable task reduces to direct string matching. Do not repair the test labels with the teacher and then use them to certify the student.

If the gate passes, test source competence and target degradation with the same baseline policy as SGD. Rules, in-context examples and tuning can coexist. If the base already performs adequately, that is a valid result, not a reason to damage the prompt or obscure the rules.

**Storyboard:** a historical rule card and incomplete scenario appear; the assistant asks a needed question; the answer changes the decision; switching policy family demonstrates the adaptation comparison. The rule and original evidence remain visible, and the output is a benchmark interpretation for review. Show decision errors, invalid output and unresolved questions alongside aggregate scores. No live eligibility determination is implied.

### Shared experiment and implementation boundary

Before any integration, fix a replaceable interface: `input_id`, evidence, schema/version → validated prediction, model identity and execution status. Train/teacher-expand only from training groups after the split is frozen. Evaluate the same supported student before/after on identical untouched source and target sets; preserve failures and regressions. A fixed external scorer should emit GO, NO-GO, INCONCLUSIVE or INVALID RUN under the brief's predeclared policy. Independently test the exported local artifact rather than assuming cloud scores survive conversion. No latency or memory benchmark is required, and none is claimed.

The strongest next move is the **SGD data gate**, with ShARC as a single conditional fallback. LOGEVOL still needs incident provenance and a training-only template baseline; DABL still needs license/grouping resolution. Neither deserves more open-ended searching before the primary gate is settled.

## Audit provenance

Research read the installed research and Distil skills as references; it did not enter a paid platform workflow. The ShARC ZIP is temporarily stored at `/tmp/double-diamond-audit/sharc1-official.zip`, SHA-256 `72dca3f4f3ba73b1d796b40e952a80d53cd2011ef90b2168b8bcaa818f5edd1e`. It was read as JSON via the standard ZIP library; no remote dataset loader or archive code was executed. Counts above were computed locally, not copied from a secondary summary. Earlier SGD/LOGEVOL/DABL samples and hashes remain documented in the contextual follow-up. No person was contacted and no real person's mental state was inferred.
