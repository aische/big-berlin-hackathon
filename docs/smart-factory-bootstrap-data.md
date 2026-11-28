# Smart-factory bootstrap: data and small time-series models

Research date: 2026-11-28. Primary sources only. This evaluates starting points, not a selected project. Model cards and download links were inspected; weights and datasets were not downloaded or benchmarked. No applicable AGENTS.md was found in this directory tree.

## Recommendation

For a credible **advance-failure prediction** prototype, start with C-MAPSS remaining useful life (RUL), or XJTU-SY if a bearing demonstration matters more than setup speed. For a **small language model** prototype, use maintenance records and industrial knowledge questions to demonstrate triage, information extraction, or action recommendation. Those are different targets. A combined prototype can let a numerical model produce evidence and a language model interpret it, but its reported results must keep prediction and recommendation separate.

The following eight resource groups cover the strongest practical options. Suitability and suggested experiments below are our assessments, not claims of validated factory deployment.

## 1. NASA C-MAPSS, with IMS bearings as a physical-data alternative

NASA's current PCoE page provides four C-MAPSS degradation subsets spanning operating conditions and fault modes, with sensor channels describing fault evolution. It also links the University of Cincinnati IMS bearing experiments. The page supplies citations and download links for both. C-MAPSS is simulated engine degradation; it is useful for a reproducible RUL demonstration but is not evidence of transfer to a factory. [NASA PCoE repository](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/)

- [C-MAPSS archive linked by NASA](https://phm-datasets.s3.amazonaws.com/NASA/6.+Turbofan+Engine+Degradation+Simulation+Data+Set.zip)
- [IMS archive linked by NASA](https://phm-datasets.s3.amazonaws.com/NASA/4.+Bearings.zip)
- Original C-MAPSS reference: Saxena et al., *Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation* (PHM 2008); the original NASA listing identifies it as run-to-failure data. [NASA DASHlink entry](https://c3.ndc.nasa.gov/dashlink/resources/139/)

**Availability/licensing caveat:** the PCoE page publishes the above links; archive retrieval was not tested. No explicit per-dataset redistribution license was established from that page. A separate NASA page says the C-MAPSS **simulator software** is unavailable; do not generalize that notice to the PCoE benchmark archive. [Separate simulator listing](https://data.nasa.gov/dataset/c-mapss-aircraft-engine-simulator-data)

**Suggested experiment:** train a simple regression baseline on sensor-window features; hold out entire engines; evaluate RUL error and a declared advance-warning horizon. Keep this baseline even if adding a foundation model.

## 2. XJTU-SY: real bearing run-to-failure records

The original authors release complete run-to-failure data for **15 rolling-element bearings** from accelerated degradation experiments. Their repository links downloads through the author website, Google Drive, Dropbox, MediaFire, MEGA, and Baidu. Reference: Wang et al., *A Hybrid Prognostics Approach for Estimating Remaining Useful Life of Rolling Element Bearings*, IEEE Transactions on Reliability 69(1), 2020. [Author repository](https://github.com/WangBiaoXJTU/xjtu-sy-bearing-datasets), [paper DOI](https://doi.org/10.1109/TR.2018.2882682)

**Fit:** a more tangible bearing-health demonstration than simulated turbofans. **Limits:** only 15 bearings and accelerated laboratory degradation, so many signal windows do not mean many independent assets. Split by bearing, not random neighboring windows. The authors explicitly permit use for validating prognostics algorithms and request citation; a standard permissive commercial redistribution license was not found. [Original release terms](https://raw.githubusercontent.com/WangBiaoXJTU/xjtu-sy-bearing-datasets/master/README.md)

## 3. Loghub + LogBERT: log anomaly detection

Loghub includes labeled HDFS and BGL logs, among other software-system datasets. HDFS_v1 is about 1.47 GiB; BGL about 709 MiB. The maintainers describe access as free for research or academic work, so do not assume unrestricted commercial data rights. These are software-system logs, not factory machine logs. [Loghub](https://github.com/logpai/loghub)

LogBERT learns normal log-sequence patterns with self-supervised tasks and detects deviations. Its original implementation includes parsing, sequence construction, training, and prediction for HDFS/BGL/Thunderbird, under MIT. The documented environment is old: Python 3.8 and PyTorch 1.9. Treat it as reproducible research code, not a verified downloadable pretrained factory checkpoint. [LogBERT paper](https://arxiv.org/abs/2103.04475), [official implementation](https://github.com/HelenGuohx/logbert)

**Fit:** best if the demo is explicitly “learn normal events and flag unusual sequences.” **Limit:** anomaly-detection scores do not establish that alerts arrive before a future physical failure. For advance prediction, construct a future-event target and exclude failure-time messages from the input.

## 4. MaintNet: maintenance language, rather than sensor prognosis

MaintNet supplies aviation, automotive, and facility-maintenance logbooks plus text-processing resources for nonstandard spelling, abbreviations, and clustering. It is a good source for problem-to-action examples and local jargon. [Original COLING 2020 paper](https://aclanthology.org/2020.coling-demos.2/)

The companion paper lists problem/action fields, opened/closed dates, and work-order identifiers; these are maintenance records, not an established sensor history joined to future physical failures. A repair description can reveal the answer if accidentally included as a feature. [NLP Tools for Predictive Maintenance Records in MaintNet](https://aclanthology.org/2020.aacl-demo.5.pdf)

**Availability/licensing caveat:** the original [aviation dataset page](https://people.rit.edu/fa3019/technical/aircraft.html) could not be accessed with the research browser. A current original download and explicit dataset license were not verified. The paper's phrase “open-source” should not substitute for reviewing the actual data terms. Use a verified available release before committing the hackathon to this dependency.

## 5. IBM AssetOpsBench + FailureSensorIQ: operational reasoning and knowledge

AssetOpsBench connects sensor observations, failure knowledge, time-series analysis, and maintenance workflows. Its original study has **141 scenarios**, including 99 single-agent and 42 multi-agent tasks; the evolving repository is larger, so pin a version for reproducibility. [IBM repository](https://github.com/IBM/AssetOpsBench), [paper](https://arxiv.org/abs/2506.03828)

FailureSensorIQ is multiple-choice QA about sensor/failure relationships, constructed from industrial knowledge including non-textual information in ISO documents; its paper also provides an LLM-based feature-selection pipeline. This can test whether a model knows which sensor is relevant to a failure mode, not whether it predicts a failure from historical readings. [FailureSensorIQ paper](https://arxiv.org/abs/2506.03278)

Both official dataset cards declare **Apache-2.0**, with accessible JSON resources: [AssetOpsBench data](https://huggingface.co/datasets/ibm-research/AssetOpsBench), [FailureSensorIQ data](https://huggingface.co/datasets/ibm-research/FailureSensorIQ). These are the cleanest starting points here for an industrial decision/QA demonstration with explicit published licensing. A benchmark score is not an operational failure-prevention result.

## 6. Chronos-Bolt / Chronos-2: small numerical forecasters

Open weights include **Chronos-Bolt Tiny 9M**, Mini 21M, Small 48M, and Base 205M; **Chronos-2 is 120M**. The repository additionally lists a 28M `autogluon/chronos-2-small`, whose separate card was not accessible during this check. [Official repository and size table](https://github.com/amazon-science/chronos-forecasting)

Bolt predicts future quantiles directly and is suitable for quick univariate sensor/health-indicator forecasts. Chronos-2 supports multivariate targets and past/future covariates, making operating conditions easier to represent. Both verified Amazon model cards declare **Apache-2.0** and provide local inference examples. [Bolt Tiny weights](https://huggingface.co/amazon/chronos-bolt-tiny), [Chronos-2 weights](https://huggingface.co/amazon/chronos-2), [Chronos-2 report](https://arxiv.org/abs/2510.15821)

**Fit:** use Bolt Tiny as the cheap pretrained baseline; use Chronos-2 when multichannel/covariate modeling is central. **Limit:** forecast quantiles are not calibrated failure probabilities or RUL estimates. Forecasting a signal threshold crossing requires a defensible threshold and separate validation against failure outcomes. These models consume numerical time series, even where their architecture descends from T5.

## 7. MOMENT: reusable representations and reconstruction

MOMENT offers small/base/large open checkpoints and tutorials for reconstruction, anomaly detection, classification, embeddings, and forecasting. The small model card declares **MIT**. Its ICML 2024 paper evaluates transfer across several time-series tasks. [Small weights](https://huggingface.co/AutonLab/MOMENT-1-small), [paper](https://arxiv.org/abs/2402.03885), [official code/tutorials](https://github.com/moment-timeseries-foundation-model/moment)

**Critical implementation detail:** the current source explicitly warns that only its reconstruction head is pretrained; classification and forecasting heads need fine-tuning. Simply loading `task_name="forecasting"` is not a ready trained forecasting head. [Source implementation](https://github.com/moment-timeseries-foundation-model/moment/blob/main/momentfm/models/moment.py)

**Fit:** frozen embeddings plus a small supervised health/RUL head, or reconstruction-based anomaly detection. **Limit:** reconstruction error is evidence of unusual input, not automatically evidence of future failure; evaluate that mapping separately.

## 8. TimesFM 2.5: an additional Google forecasting baseline

TimesFM 2.5 uses **200M parameters**, supports context up to 16k and an optional 30M quantile head, with published local inference and LoRA fine-tuning examples. Code and weights through 2.5 remain **Apache-2.0**. The current repository distinguishes this from **TimesFM 3.0**, whose downloaded weights are restricted to noncommercial, nonproduction use; commercial service access is governed separately. [Official repository and license notice](https://github.com/google-research/timesfm), [original ICML 2024 paper](https://arxiv.org/abs/2310.10688)

**Fit:** a second forecasting baseline if Google alignment or long context matters. Pin 2.5 explicitly when the intended downstream story requires permissive self-hosted weights. As with Chronos, it forecasts numeric series; it does not supply an industrial failure decision by itself.

## Minimum evaluation to make the demo honest

These are proposed evaluation choices, not results from the resources above:

1. Choose one outcome: current anomaly, fault category, RUL, failure within a fixed horizon, or recommended next action. Name it accurately in the UI.
2. Split entire assets/sites before generating windows. Keep future measurements, repair outcomes, and post-failure messages out of prediction inputs.
3. For true prognosis, report lead time, missed failures, and false alerts per asset-time, as well as RUL error or discrimination. Evaluate at a useful warning horizon rather than only at failure.
4. Compare rules/feature-based regression or classification, a pretrained numerical model, and the proposed adapted model on the same held-out assets. If using language, also compare retrieval/prompting with fine-tuning.
5. Present any synthetic plant notes attached to sensor data as synthetic. None of these resources establishes a shared, aligned dataset of real factory sensor histories, free-text logs, maintenance decisions, and subsequent outcomes.

For a hackathon, the lowest-risk story is **a locally adapted maintenance-triage model** with an independently scored numerical risk signal. A claim that per-factory fine-tuning predicts failures better requires factory-specific outcome data and held-out evidence that the public resources alone cannot provide.
