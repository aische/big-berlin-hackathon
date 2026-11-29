# Factory simulation evidence for log-anomaly specialization

Checked 2026-11-28. Scope: primary sources for executable manufacturing simulators, fault/anomaly labels, released event/text logs, and published detection or classification evaluations. No simulator or training was executed.

**Finding:** I did not verify an exact all-in-one match combining an openly licensed factory simulator, released natural-language machine logs, fault labels, and a published BERT/SLM fine-tuning evaluation. The strongest useful alternatives below meet different portions of the requirement. A synthetic factory specialization project is feasible, but its fine-tuning result would be our experiment, not a reproduction of an already established factory-language-model benchmark.

| Resource | What is actually available | Main limitation for text-log fine-tuning |
|---|---|---|
| DSE + Smart Mixing Cell / CALYPSO | Executable Python/SimPy event simulator; manufacturing extension; failure/warning/event logs; published causal-inference evaluation on a related DSE scenario | Generic dependability scenario and factory scenario are different; no verified small-transformer evaluation or ready normal/anomaly classification dataset |
| MIDAS | Public simulated ice-cream-factory sensor dataset, anomaly labels, experimental code, published detection/classification baselines | Numeric sensor records; underlying complete simulator release not verified |
| Fluid Mixing Anomaly Benchmark | Real plant data, OpenModelica simulation model, control code, six unsupervised model evaluations | Time series, not natural-language logs |
| Fischertechnik DQI event log | Real physical smart-factory XES log with controlled sensor-data corruptions and CSV change logs | Dataset and corruption workflow, not executable virtual factory; data-quality anomalies rather than equipment failures |
| Collatr Factory Simulator | Public simulator source with scenario ground truth, state/fault events, CSV/Parquet outputs and evaluation CLI | License not verified; no peer-reviewed detector results verified; mostly telemetry |

## 1. DSE, Smart Mixing Cell, and CALYPSO: closest event-simulation building blocks

[DSE](https://github.com/stefanomarrone/dse) is a GPL-3.0 Python discrete-event simulation framework using SimPy, NumPy, and SciPy. Configured systems produce simulation logs and quantitative metrics. Logging can include failures, warnings, or every simulation event. Its default example is railway signaling, not a factory. The repository documents executable entry points and replication logs.

The same author's [Smart Mixing Cell simulator](https://github.com/stefanomarrone/smcsim) is explicitly a flexible manufacturing system model built on DSE. It includes `core`, `robot`, and `replication` folders; the replication package contains `.ini` inputs and `.log` outputs. Its README gives `python3 batch_robot.py ./replication/` and `python3 test_robot.py inifilename logfile`, states that logs contain simulation events and final metrics, and states GPL v3 licensing. It also labels the repository under construction and lists old dependencies (SimPy 3.0.13, NumPy 1.18.4, SciPy 1.4.1). I did not verify an ML anomaly-classification evaluation for this manufacturing model.

The peer-reviewed [CALYPSO paper, *Inferring failure processes via causality analysis: from event logs to predictive fault trees*](https://doi.org/10.1016/j.ress.2026.112242) uses an extended DSE scenario. It combines component state-change events with sensor time series, injecting 16 failure modes into a ten-component hierarchy. It reports 425 fault/recovery process instances and over one million mixed records. Its evaluation concerns inference of causal fault-tree relationships, not BERT classification. See the [author-hosted paper](https://documentserver.uhasselt.be/bitstream/1942/48381/1/1-s2.0-S095183202600058X-main.pdf), [cited simulator branch](https://github.com/stefanomarrone/dse/tree/dse4calypso), and [CALYPSO code](https://github.com/robidfz/CALYPSO).

**Availability caveat:** DSE and Smart Mixing Cell root pages were inspected. The cited `dse4calypso` branch could not be fetched by the browser tool; the CALYPSO root exposes analysis/evaluation code but no README or license in the visible listing. I therefore did not independently verify a complete downloadable CALYPSO dataset or its reuse license. Do not merge the CALYPSO evaluation and the Smart Mixing Cell factory model into a claim that one factory-log benchmark has both.

**Project use, inferred:** Smart Mixing Cell is the clearest openly licensed starting point for generating manufacturing event sequences. Add a separate fault-injection manifest and derive labels from simulator state. A labeled classification corpus and small-model baseline still need to be built and evaluated.

## 2. MIDAS: strongest published simulation-derived detection/classification benchmark

[MIDAS](https://github.com/vujicictijana/MIDAS) releases `Dataset` and `Experiments` folders under a repository GPL-3.0 license. The experiment notebooks cover logistic regression, decision tree, random forest, and multilayer perceptron, with 500/100/400 runs for training/validation/test.

The [2023 IEEE Access paper](https://pure.port.ac.uk/ws/portalfiles/portal/111016523/A_modular_ice_cream_factory_dataset.pdf) describes six simulated ice-cream-processing modules. The released dataset consists of 1,000 CSV runs and 36,124,859 instances. Model inputs are 54 binary/numeric parameters; the `Anomaly` output is normal, freeze, ramp, or step. Additional metadata includes the affected sensor and its true value. The best reported anomaly-detection global accuracy is 82.36% for MLP. The simulator can extract sensor/actuator, network, and MQTT message logs, but the released benchmark evaluated here is sensor data. The paper's simulator implementation uses C# and Windows graphical components; its release statement covers the dataset and experiment code, not a verified complete executable simulator.

**Project fit:** Good for a factory anomaly-classification experiment with authentic published baselines. Text serialization would create a new representation and would not make it a native text-log benchmark. Keep anomaly metadata and true sensor values out of model inputs to avoid leakage.

## 3. Fluid Mixing Anomaly Benchmark: actual released OpenModelica model

The authors' [Fluid Mixing Anomaly Benchmark repository](https://github.com/MalteRamonat/fluid-mixing-anomaly-benchmark) links its paper, *A Fluid Mixing Benchmark for Anomaly Detection in CPS with Real & Simulated Data*. It provides real plant datasets, control code, simulation material, documentation, and evaluation results for six unsupervised anomaly-detection models. Its folders include `Simulation_Model_Control`, `simulation`, `data`, and `results/Comparison`; GitHub reports CC-BY-4.0 licensing. Instructions identify OpenModelica 1.22.1 and a simulation API configuration.

**Project fit:** Stronger than suggesting generic OpenModelica alone: an actual plant model and evaluation package exist. The released task is multivariate time-series anomaly detection. I did not verify published text-log or BERT fine-tuning experiments, nor execute the simulator to establish runtime compatibility.

## 4. Fischertechnik: genuine event-log data with controlled corruptions

[An IoT-Enriched Event Log for Smart Factories with Injected Data Quality Issues](https://zenodo.org/records/15487019) is an 82.8 MB CC-BY-4.0 archive containing an XES log recorded in a physical smart factory. Three artificial data-quality problems affect sensor data: missing values, missing sensors, and time shifts. CSV change logs document modifications, enabling comparison against the original clean dataset. The record links a [research publication](https://doi.org/10.1007/978-3-031-63646-2_16) and [Java software repository](https://gitlab.rlp.net/procake/publications/procake-data-quality-issues); both linked resources were inaccessible through the browsing tool during this check, so their executable coverage and evaluation metrics were not verified.

**Project fit:** Useful when event-sequence structure and realistic factory context matter. The physical Fischertechnik model is not a downloadable factory simulation. These are data-quality defects, not labeled mechanical breakdowns or a natural-language machine-log benchmark.

## 5. Collatr Factory Simulator: practical generation/evaluation scaffold, weaker evidence

[Collatr Factory Simulator](https://github.com/doublygood/collatr-factory-simulator) exposes source for industrial signal generation with Modbus, OPC-UA, and MQTT. Its documented batch output includes `signals.csv` (`timestamp, signal_id, value, quality`), wide Parquet, and `ground_truth.jsonl` containing scenario timing/severity. `machine_state` and `fault_code` are event-driven signals. The evaluation CLI compares detector outputs with scenario ground truth, including precision, recall, F1, latency, and multi-seed runs. Standard scenarios cover normal operation, heavy anomalies, and long-term degradation.

**Limits:** No license was visible in the inspected root/README, and no peer-reviewed publication was verified. README values such as F1=0.70 appear under **Example Output**, so they must not be presented as a measured benchmark result. Source is public, but do not call reuse rights or end-to-end reproducibility verified. The primary data is telemetry plus discrete state events, rather than rich language logs.

## Recommendation for the proposed research path

Use an established public software-log benchmark to validate the general log-anomaly model first. For factory specialization, decide explicitly between:

1. **Text/event direction:** investigate Smart Mixing Cell/DSE as an openly licensed generator; construct a separately labeled corpus and evaluate the proposed small-transformer adaptation. This retains the desired event-log problem but needs new benchmark engineering.
2. **Published factory classification direction:** use MIDAS or the Fluid Mixing package and accept a sensor/time-series task. Compare against their baselines before claiming a language model adds value.

For any new synthetic corpus, split by complete simulation runs and held-out configurations/fault parameters rather than random rows. Keep the injection manifest, labels, scenario names, and post-failure diagnosis fields separate from the input. Evaluate event-sequence and timestamp baselines alongside a text encoder: simple simulator vocabulary can make language-model claims misleading. These are proposed experimental controls, not results established by the sources above.
