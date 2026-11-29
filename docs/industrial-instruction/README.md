# Industrial-Instruction research

Research for the Distil Labs manufacturing hackathon track. The user accepts training the paper's supported base through Distil; continuing the authors' exact trained checkpoint is not required.

## Files

- [paper.pdf](paper.pdf): unchanged original arXiv PDF, version **2608.22817v1**, 29 pages.
- [paper.md](paper.md): full-text agent-readable conversion from the same arXiv HTML version, including sections, tables, equations, appendices, references, and linked figures. This is not a summary.
- [feasibility.md](feasibility.md): our source-linked Distil compatibility assessment and proposed mutation/training/evaluation experiment.

Start with the feasibility note for project decisions and use the full text for exact claims. Consult the PDF for charts, layout-dependent tables, and formulas. The original authors' statements and our recommendations are kept in separate files.

## Provenance

- Title: *Industrial-Instruction: An End-to-End Framework for Building Instruction-Tuning and Benchmark Datasets from Industrial Technical Reports*
- Authors: Parsa Bakhtiari, Hassan Bashiri, Alireza Khalilipour, Masoud Nasiripour, Moharram Challenger
- Published: 24 August 2026; retrieved: 28 November 2026
- [arXiv record](https://arxiv.org/abs/2608.22817v1)
- [Original PDF URL](https://arxiv.org/pdf/2608.22817v1)
- [HTML conversion source](https://arxiv.org/html/2608.22817v1)
- Paper license: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), per source HTML. Dataset and model licenses are separate; see the feasibility note.
- PDF SHA-256: `5793f7032dc22d760910dd46b36255f30861a59d6f3d92e3fa5826a2b343122d`

## Conversion and checks

Converted the article body using Beautiful Soup and markdownify; excluded webpage navigation, retained source references, converted MathML's source TeX to Markdown math, and resolved links to their original URLs. The source contains 29 headings and 18 tables. Figure images are linked, not embedded locally; the original PDF contains them for offline inspection. Conversion does not correct the paper's factual or editorial inconsistencies.

Verified the PDF signature, 29-page count, first-page rendering, and nonempty extraction from every PDF page; checked Markdown coverage of sections, tables, appendices and references. No model was trained and no reported result was reproduced.

## Related research

- [FailureSensorIQ feasibility](../failuresensoriq-distil-feasibility.md)
- [Alternative paper candidates](../distil-compatible-paper-candidates-evidence.md)
- [Original SysDiagBench availability](../sysdiagbench-asset-availability.md)

## Hackathon experiment

The executable Distil experiment, frozen split, spending guard and automated verdict are in [experiments/industrial-instruction](../../experiments/industrial-instruction/README.md). See [actual train/dev samples](../../experiments/industrial-instruction/SAMPLES.md) and the [run log](../../experiments/industrial-instruction/log.md). The completed first run improved frozen-subset exact match from 43.5% to 66.0% (+22.5 percentage points), net cost $0.42. See [results and limitations](../../experiments/industrial-instruction/RESULTS.md); this is a single-run benchmark demo result, not a paper reproduction or production validation.
