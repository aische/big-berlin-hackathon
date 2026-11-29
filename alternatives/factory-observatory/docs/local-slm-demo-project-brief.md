# Local generative SLM demo: requirements and workflow

Agreed direction: 29 November 2026. This brief records the project requirements before selecting the next domain, dataset, or model. Research shortlists are options, not selection decisions.

## Objective

Build a hackathon demonstration of a local, specialized generative small language model that interprets short operational evidence and produces a bounded, useful prediction. Use Distil Labs to adapt the model, measure its quality on held-out data, and connect it to a demo designed around the use case.

The working hypothesis is that fine-tuning can teach domain background and task conventions so each request needs only a compact task definition and the relevant current evidence, rather than a long domain manual. The model still needs the evidence required to make the prediction. Improvement is a hypothesis to test, not an outcome to manufacture.

## Requirements and preferences

| Area | Requirement |
|---|---|
| Deployment | A credible reason for inference on-device or on-premises: limited hardware, offline operation, privacy, unreliable connectivity, or frequent local decisions. Training can happen on Distil's platform. |
| Model | A generative SLM supported by Distil Labs, with a verified path to obtaining and running the trained model locally. Verify model license, export, runtime, and event eligibility before committing to it. |
| Task | Short operational inputs, such as individual events or bounded log windows, mapped to a defined output such as a condition, event category, or fault classification. Labels must be supported by the inputs and require meaningful contextual, temporal, or relational interpretation beyond a direct keyword, regex, or string lookup. |
| Data | Accessible, usable data and a defensible evaluation target. Prefer real observations and expert or experimentally established labels. Synthetic data are acceptable with explicit provenance and limitations. |
| Methodology | Prefer a paper with a relevant, reproducible experimental setup. Adapt its useful principles; distinguish the adaptation from reproducing its exact benchmark, model, or training recipe. |
| Platform | Distil Labs is the chosen training track. Use a supported task interface and student; a generative model can emit compact labels or structured JSON. |
| Evaluation | Compare the same supported base model before and after adaptation on the same frozen, unseen test set. Report actual performance, failures, and an automated verdict. |
| Demo | Design the user scenario and interaction first; build against a stable inference interface, then connect the selected model. Recorded evidence may be replayed as a stream, with that provenance visible. |

Manufacturing is a possible domain, not a requirement. Neither a particular dataset nor a model size has been selected by this brief. Continuing the motivating paper's exact checkpoint is not required; using a supported base model is acceptable.

Lower latency and smaller hardware requirements motivate the scenario. Hardware benchmarking is outside the required hackathon scope. Do not describe resource advantages as measured results. Local deployment alone does not establish that an SLM is superior to a larger model or a conventional classifier.

## Preferred experiment: realistic shift and adaptation

The preferred narrative is **source competence → realistic deployment shift → measured degradation → adaptation through Distil → held-out recovery**. A paper-backed model and public benchmark are ideal starting points. This is a selection preference, not permission to manufacture the expected result.

1. Establish that the chosen model performs usefully on the original task. A paper's score for another checkpoint is not a measured baseline for our student. If the supported base needs source-domain training first, treat that as a separate, explicit stage and verify that Distil supports the required continuation path before choosing the experiment.
2. Define a realistic target deployment and a deterministic or otherwise auditable dataset transformation. Possible motivations include a firmware/log-format change, site terminology, a changed service configuration, or a different equipment arrangement. Each transformation must have an operational explanation; arbitrary obfuscation is not enough.
3. Measure the same model on the original and shifted held-out inputs. The shift must preserve enough observable evidence to solve the task. For label-preserving shifts, validate that the original target remains correct. For changes to physical behavior, topology, or task meaning, derive new targets from a trusted simulator, experiment, or reviewed annotation rather than copying old labels.
4. Adapt using only shifted training data, with development data for bounded choices. Evaluate on shifted test incidents never used for adaptation. Keep original incidents and all derived versions together when splitting, so source training cannot expose a shifted test incident.
5. Re-evaluate on original data to show whether specialization causes regressions. Keep the comparison visible even if target performance is the main goal.

The minimum comparison has four cells:

| Model | Original held-out data | Shifted held-out data |
|---|---|---|
| Before target adaptation | Source competence | Effect of the deployment shift |
| After target adaptation | Retained source quality / regressions | Adaptation gain and remaining errors |

Freeze useful-source-quality, meaningful-drop, and target-recovery criteria before final test inspection. Select transformations using operational rationale and training/development evidence, not final test failures. If no drop occurs, the shift hypothesis is not demonstrated; if adaptation does not help, recovery is not demonstrated. Report either outcome honestly. A separate ordinary fine-tuning gain does not establish the full shift-and-recovery narrative.

**Shortcut rejection:** exclude a task whose target is generated directly from an exposed severity word or can be reproduced by a simple string rule. The Janus evaluation-label recipe based on `ERROR`/`FATAL` is rejected on this basis. Assess other datasets on their actual allowed inputs and targets. Context-sensitive tasks may still admit strong state-machine or statistical solutions; we are not claiming that all rule-based methods are impossible or that an SLM is uniquely necessary.

**Illustrative selection test, not a chosen dataset:** can superficially similar event messages lead to different labels because preceding recovery events or relevant component relationships differ? If so, verify that the released labels and permitted input windows actually capture that distinction. Merely removing an obvious keyword does not create valid contextual supervision.

## Workflow and decision gates

### 1. Choose a use case that fits the requirements

Define the operator, deployment setting, incoming evidence, useful prediction, and the action the interface supports. State why local inference is valuable and why the selected evidence is sufficient. Avoid inventing a need for an SLM when a label merely copies an explicit field.

Review candidate domains and datasets against this brief before selecting one. Prefer a narrow scenario that can be demonstrated honestly within the hackathon.

**Gate:** a concrete user story, accessible candidate data, and a plausible supported local-model path.

### 2. Design the demo before integrating the model

Storyboard one end-to-end scenario: an event arrives, the system shows the relevant evidence, the model returns a prediction, and the interface displays a useful result. Define normal, uncertain, invalid-output, and unavailable-model behavior as appropriate to the task.

Specify a replaceable inference interface: an input identifier and evidence in; a validated prediction, model identity, and execution status out. Finalize the label vocabulary and domain-specific schema after dataset inspection. Do not assume model-generated confidence is calibrated.

Build the interface using recorded fixtures or clearly marked mock responses. This allows visual and interaction work before model availability. A simulated environment is a presentation layer, not evidence of successful deployment in the real world. Never count mock outputs as model evaluation results.

**Gate:** a reviewable storyboard and inference contract that can accept baseline and tuned outputs without redesigning the demo.

### 3. Verify the data and adapt the methodology

Inspect real records, label definitions, license and access conditions, class coverage, independent incidents, and source provenance. Prefer a relevant paper's split and evaluation principles where they fit the new task. Record which elements are retained, changed, or unavailable.

Check for shortcuts: labels included in the input, filenames encoding the answer, severity keywords used to generate labels, duplicated templates, or incident-level labels incorrectly assigned to every short window. Reject candidates where a trivial rule is an adequate solution to the intended task; do not hide that finding or create artificial difficulty to rescue the candidate.

Freeze train, development, and test partitions before model-based selection. Group by incident, session, machine, template, or time as the available metadata and deployment question justify. Keep near duplicates and all mutations of an original example in the same partition. Do not claim stronger separation than the metadata supports.

Prefer original labels. If generating synthetic examples or mutations, document their source and validation, keep generated training examples separate from held-out evidence, and verify that transformations preserve the target. Synthetic tests demonstrate performance on the generator's distribution, not automatically on real operations.

**Gate:** an auditable dataset version, defensible split, fixed output definition, and illustrative training/development examples.

### 4. Establish the baseline and freeze the evaluation policy

Select a supported generative student based on task fit, local deployment feasibility, and event constraints. Evaluate the untuned base with a reasonable fixed task prompt and, when useful, training-only few-shot examples. Use development data to choose prompts and training settings; preserve the test for final comparison.

Freeze the primary metric, minimum useful quality, minimum worthwhile gain, output-validity requirement, and any critical error limits before inspecting final test results. For the preferred shift experiment, also freeze source-quality and degradation criteria. Use class-aware metrics and raw counts when labels are imbalanced; accuracy alone may be misleading. Run an inexpensive relevant keyword/regex check to substantiate the shortcut screen, without making a broad benchmark suite mandatory.

The baseline may already be good. Report that result; do not select test examples or alter labels to force failure. A larger-model comparison and latency/memory benchmarks are optional, not prerequisites.

**Gate:** reproducible baseline configuration and a written, task-specific verdict policy.

### 5. Adapt through Distil Labs

Train only on the training partition. Use the development partition for bounded iteration. Start with a small, platform-supported run; use QLoRA or another supported efficient recipe where appropriate to the platform and chosen methodology. Local QLoRA rehearsal is not a required preliminary step.

Distinguish supervised fine-tuning on existing labels from teacher-generated knowledge distillation. If a teacher generates training targets, document that step; do not imply it happened when training uses only existing annotations.

Verify pricing and remaining authorized budget before submitting jobs. The earlier first-experiment allowance does not imply unlimited new runs. Capture configuration, data hashes, job status, and actual spend. Do not promise provisioning time from training compute time alone.

**Gate:** a completed, identifiable trained artifact or an explicit platform/budget blocker.

### 6. Evaluate and produce an automated verdict

Run baseline and tuned inference on identical frozen test inputs. For the preferred shift experiment, evaluate all four original/shifted and before/after combinations above. Validate output format, align predictions with examples, and calculate the agreed metrics. Save per-example predictions, aggregate results, and representative improvements, remaining errors, and regressions. Compare actual paired outputs before claiming that a particular example was fixed.

The automated report must distinguish:

- **GO:** the predefined quality, improvement, and validity criteria are met for this demo task.
- **NO-GO:** a valid experiment does not meet those criteria.
- **INCONCLUSIVE:** a predefined uncertainty or evidence-coverage condition prevents a defensible decision.
- **INVALID RUN:** leakage, split violations, missing predictions, or execution/scoring problems invalidate the comparison.

A GO demonstrates the stated adaptation result. It does not establish production readiness, root-cause capability beyond the labels, or superiority over every alternative. If test results guide further changes, record that reuse and use a fresh final holdout for a new confirmatory claim.

**Gate:** a reproducible verdict with evidence and a clear explanation of what it establishes.

### 7. Connect the model and complete the demonstration

Load the trained artifact through the agreed local inference adapter and connect it to the existing interface. Verify actual local inference and an end-to-end replay. If integration is unavailable, explicitly label any recorded model outputs and report the local integration gap; do not present cached results as live inference.

Show the task, evidence, baseline-versus-tuned results, and representative predictions in the demo. Visually distinguish demonstration examples from aggregate held-out evaluation. Explain the local deployment rationale without unsupported performance claims.

**Done:** the demo works through the declared inference path, the evaluation verdict is available, and the data, model, methodology, and limitations are documented.

## Automation and communication

Automate data checks, split verification, export, bounded training submission, result collection, scoring, and report generation where supported. A failed stage should produce an actionable status rather than silently retrying paid jobs or switching datasets. Keep artifacts sufficient to resume without duplicating submissions.

Share concrete samples alongside decisions: proposed inputs and targets, training/development examples, the split rationale, and later paired model outputs. Keep the user informed about decisions that change the task or demo narrative.

The immediate next step is to assess research candidates against this brief. This document authorizes no domain selection, new paid training run, or claim that the previous industrial document-QA experiment validates a new log-based scenario.
