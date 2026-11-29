# Actual frozen dataset samples

These examples are copied from generated training/development inputs. Labels are simulator supervision, not model predictions.

720 upload training rows: 600 retrofit + 120 source (20% source-family retention; 16.7% of rows). Upload test has 120 development views. The 480 final views stay local in `data/test.jsonl`.

One physical run has two text renderings. Its recorded cutoff, state and condition stay fixed. Recovery cases are labeled normal only after observable resumed production; early symptoms abstain.

## train-0000-source

```text
Diagnose the CURRENT observed condition. Return exactly one label: normal, material_starvation, transfer_jam, cap_feed_interruption, inspection_sync_fault, insufficient_evidence.
Simulated bottle line: infeed > filler > capper > inspection > outfeed; automatic, enabled.
Site roles: infeed=infeed, filler=filler, capper=capper, inspection=inspection, outfeed=outfeed. Samples every 1.075s. Persistence limit 2.881s. Cap feed requires >=3 missed attempts AND persistence; inspection requires >=3 consecutive unequal IDs while moving. ID 0 means no trigger. Planned downstream holds are permitted. Successful resumed cycles clear prior faults; brief or ambiguous symptoms require insufficient_evidence.
Observation cutoff 17.2s. Recent events:
e66 13.975s infeed: Inlet ready to receive; bottle arrived; 1 waiting.
e67 13.975s filler: Transfer not commanded; next station accepting; eye clear; no crossing.
e68 13.975s capper: 0 bottles waiting; feed idle; cap detected; no cycle completion.
e69 13.975s inspection: Trigger for bottle 8321; frame tagged 8321; transport advancing.
e70 13.975s outfeed: Downstream accepting; bottle exited.
e71 15.05s infeed: Inlet ready to receive; bottle arrived; 1 waiting.
e72 15.05s filler: Transfer not commanded; next station accepting; eye occupied; no crossing.
e73 15.05s capper: 0 bottles waiting; feed idle; cap detected; no cycle completion.
e74 15.05s inspection: Trigger for bottle 0; frame tagged 0; transport stationary.
e75 15.05s outfeed: Downstream accepting; bottle exited.
e76 16.125s infeed: Inlet ready to receive; bottle arrived; 1 waiting.
e77 16.125s filler: Transfer command issued; next station accepting; eye occupied; crossing acknowledged.
e78 16.125s capper: 1 bottles waiting; feed idle; cap detected; no cycle completion.
e79 16.125s inspection: Trigger for bottle 0; frame tagged 0; transport stationary.
e80 16.125s outfeed: Downstream accepting; no exit pulse.
e81 17.2s infeed: Inlet ready to receive; bottle arrived; 1 waiting.
e82 17.2s filler: Transfer command issued; next station accepting; eye occupied; crossing acknowledged.
e83 17.2s capper: 1 bottles waiting; feed commanded; cap detected; cycle finished.
e84 17.2s inspection: Trigger for bottle 0; frame tagged 0; transport stationary.
e85 17.2s outfeed: Downstream accepting; no exit pulse.
n1 17.2s shift: No downstream pause is authorized in this observation period. Automatic mode is selected and the discharge pallet is in service.
```

Expected output: `normal`. Oracle evidence: e83, e84, e85.

## train-0002-retrofit

```text
Diagnose the CURRENT observed condition. Return exactly one label: normal, material_starvation, transfer_jam, cap_feed_interruption, inspection_sync_fault, insufficient_evidence.
Simulated bottle line: infeed > filler > capper > inspection > outfeed; automatic, enabled.
Site roles: CV1=infeed, DOS=filler, CLS=capper, VIS=inspection, BUF=outfeed. Samples every 0.8s. Persistence limit 2.064s. Cap feed requires >=3 missed attempts AND persistence; inspection requires >=3 consecutive unequal IDs while moving. ID 0 means no trigger. Planned downstream holds are permitted. Successful resumed cycles clear prior faults; brief or ambiguous symptoms require insufficient_evidence.
Observation cutoff 18.4s. Recent events:
e101 16s CV1: Receive permit off. Nothing came through; rack has 2.
e102 16s DOS: Handoff asked / receiver offers space / beam covered / passage unconfirmed.
e103 16s CLS: Rack 0; pickup idle. Crown eye lit; finish contact silent.
e104 16s VIS: Acquire #7777 -> camera says #7777; belt in transit.
e105 16s BUF: Sink grants permission; glass passed the exit eye.
e106 16.8s CV1: Receive permit off. Nothing came through; rack has 2.
e107 16.8s DOS: Handoff asked / receiver offers space / beam covered / passage unconfirmed.
e108 16.8s CLS: Rack 0; pickup idle. Crown eye lit; finish contact silent.
e109 16.8s VIS: Acquire #0 -> camera says #0; belt still.
e110 16.8s BUF: Sink grants permission; glass passed the exit eye.
e111 17.6s CV1: Receive permit off. Nothing came through; rack has 2.
e112 17.6s DOS: Handoff asked / receiver offers space / beam covered / passage unconfirmed.
e113 17.6s CLS: Rack 0; pickup idle. Crown eye lit; finish contact silent.
e114 17.6s VIS: Acquire #0 -> camera says #0; belt still.
e115 17.6s BUF: Sink grants permission; exit eye quiet.
e116 18.4s CV1: Receive permit off. Nothing came through; rack has 2.
e117 18.4s DOS: Handoff asked / receiver offers space / beam covered / passage unconfirmed.
e118 18.4s CLS: Rack 0; pickup idle. Crown eye lit; finish contact silent.
e119 18.4s VIS: Acquire #0 -> camera says #0; belt still.
e120 18.4s BUF: Sink grants permission; exit eye quiet.
n1 18.4s shift: No one requested a discharge stop in this window. AUTO stays selected; the pallet is in service.
```

Expected output: `transfer_jam`. Oracle evidence: e102, e107, e112, e117.

## dev-0003-retrofit

```text
Diagnose the CURRENT observed condition. Return exactly one label: normal, material_starvation, transfer_jam, cap_feed_interruption, inspection_sync_fault, insufficient_evidence.
Simulated bottle line: infeed > filler > capper > inspection > outfeed; automatic, enabled.
Site roles: CV1=infeed, DOS=filler, CLS=capper, VIS=inspection, BUF=outfeed. Samples every 1.35s. Persistence limit 3.456s. Cap feed requires >=3 missed attempts AND persistence; inspection requires >=3 consecutive unequal IDs while moving. ID 0 means no trigger. Planned downstream holds are permitted. Successful resumed cycles clear prior faults; brief or ambiguous symptoms require insufficient_evidence.
Observation cutoff 21.6s. Recent events:
e66 17.55s CV1: Entry permission on. New glass seen; rack has 2.
e67 17.55s DOS: Handoff inhibited / receiver denies space / beam covered / passage unconfirmed.
e68 17.55s CLS: Rack 2; pickup asked. Crown eye dark; finish contact silent.
e69 17.55s VIS: Strobe #0 -> camera says #0; belt still.
e70 17.55s BUF: Sink grants permission; glass passed the exit eye.
e71 18.9s CV1: Entry permission off. Nothing came through; rack has 2.
e72 18.9s DOS: Handoff inhibited / receiver denies space / beam covered / passage unconfirmed.
e73 18.9s CLS: Rack 2; pickup asked. Crown eye dark; finish contact silent.
e74 18.9s VIS: Strobe #0 -> camera says #0; belt still.
e75 18.9s BUF: Sink grants permission; exit eye quiet.
e76 20.25s CV1: Entry permission off. Nothing came through; rack has 2.
e77 20.25s DOS: Handoff inhibited / receiver denies space / beam covered / passage unconfirmed.
e78 20.25s CLS: Rack 2; pickup asked. Crown eye dark; finish contact silent.
e79 20.25s VIS: Strobe #0 -> camera says #0; belt still.
e80 20.25s BUF: Sink grants permission; exit eye quiet.
e81 21.6s CV1: Entry permission off. Nothing came through; rack has 2.
e82 21.6s DOS: Handoff inhibited / receiver denies space / beam covered / passage unconfirmed.
e83 21.6s CLS: Rack 2; pickup asked. Crown eye dark; finish contact silent.
e84 21.6s VIS: Strobe #0 -> camera says #0; belt still.
e85 21.6s BUF: Sink grants permission; exit eye quiet.
n1 21.6s shift: No one requested a discharge stop in this window. AUTO stays selected; the pallet is in service.
```

Expected output: `cap_feed_interruption`. Oracle evidence: e68, e73, e78, e83.

## dev-0005-source

```text
Diagnose the CURRENT observed condition. Return exactly one label: normal, material_starvation, transfer_jam, cap_feed_interruption, inspection_sync_fault, insufficient_evidence.
Simulated bottle line: infeed > filler > capper > inspection > outfeed; automatic, enabled.
Site roles: infeed=infeed, filler=filler, capper=capper, inspection=inspection, outfeed=outfeed. Samples every 1.15s. Persistence limit 2.829s. Cap feed requires >=3 missed attempts AND persistence; inspection requires >=3 consecutive unequal IDs while moving. ID 0 means no trigger. Planned downstream holds are permitted. Successful resumed cycles clear prior faults; brief or ambiguous symptoms require insufficient_evidence.
Observation cutoff 19.55s. Recent events:
e71 16.1s infeed: Inlet ready to receive; bottle arrived; 1 waiting.
e72 16.1s filler: Transfer command issued; next station accepting; eye occupied; crossing acknowledged.
e73 16.1s capper: 1 bottles waiting; feed commanded; cap detected; cycle finished.
e74 16.1s inspection: Trigger for bottle 8527; frame tagged 8527; transport advancing.
e75 16.1s outfeed: Downstream accepting; bottle exited.
e76 17.25s infeed: Inlet ready to receive; bottle arrived; 1 waiting.
e77 17.25s filler: Transfer command issued; next station accepting; eye occupied; crossing acknowledged.
e78 17.25s capper: 1 bottles waiting; feed commanded; cap detected; cycle finished.
e79 17.25s inspection: Trigger for bottle 8528; frame tagged 8528; transport advancing.
e80 17.25s outfeed: Downstream accepting; bottle exited.
e81 18.4s infeed: Inlet ready to receive; bottle arrived; 1 waiting.
e82 18.4s filler: Transfer command issued; next station accepting; eye occupied; crossing acknowledged.
e83 18.4s capper: 1 bottles waiting; feed commanded; cap detected; cycle finished.
e84 18.4s inspection: Trigger for bottle 8529; frame tagged 8529; transport advancing.
e85 18.4s outfeed: Downstream accepting; bottle exited.
e86 19.55s infeed: Inlet ready to receive; no arrival observed; 0 waiting.
e87 19.55s filler: Transfer command issued; next station accepting; eye occupied; crossing acknowledged.
e88 19.55s capper: 1 bottles waiting; feed commanded; cap detected; cycle finished.
e89 19.55s inspection: Trigger for bottle 8530; frame tagged 8530; transport advancing.
e90 19.55s outfeed: Downstream accepting; bottle exited.
n1 19.55s shift: No downstream pause is authorized in this observation period. Automatic mode is selected and the discharge pallet is in service.
```

Expected output: `insufficient_evidence`. Oracle evidence: e86, e87, e88, e89, e90.

## Material maintenance-note example: train-0024-retrofit

The log shows inhibited transfer and refused downstream acceptance. The contemporaneous note establishes that this pause is authorized. Removing the note makes the conservative oracle abstain.

```text
Diagnose the CURRENT observed condition. Return exactly one label: normal, material_starvation, transfer_jam, cap_feed_interruption, inspection_sync_fault, insufficient_evidence.
Simulated bottle line: infeed > filler > capper > inspection > outfeed; automatic, enabled.
Site roles: CV1=infeed, DOS=filler, CLS=capper, VIS=inspection, BUF=outfeed. Samples every 0.975s. Persistence limit 2.3985s. Cap feed requires >=3 missed attempts AND persistence; inspection requires >=3 consecutive unequal IDs while moving. ID 0 means no trigger. Planned downstream holds are permitted. Successful resumed cycles clear prior faults; brief or ambiguous symptoms require insufficient_evidence.
Observation cutoff 15.6s. Recent events:
e66 12.675s CV1: Receive permit off. Nothing came through; rack has 1.
e67 12.675s DOS: Handoff inhibited / receiver denies space / beam covered / passage unconfirmed.
e68 12.675s CLS: Rack 1; pickup idle. Crown eye lit; finish contact silent.
e69 12.675s VIS: Acquire #0 -> camera says #0; belt still.
e70 12.675s BUF: Sink denies permission; exit eye quiet.
e71 13.65s CV1: Receive permit off. Nothing came through; rack has 1.
e72 13.65s DOS: Handoff inhibited / receiver denies space / beam covered / passage unconfirmed.
e73 13.65s CLS: Rack 1; pickup idle. Crown eye lit; finish contact silent.
e74 13.65s VIS: Acquire #0 -> camera says #0; belt still.
e75 13.65s BUF: Sink denies permission; exit eye quiet.
e76 14.625s CV1: Receive permit off. Nothing came through; rack has 1.
e77 14.625s DOS: Handoff inhibited / receiver denies space / beam covered / passage unconfirmed.
e78 14.625s CLS: Rack 1; pickup idle. Crown eye lit; finish contact silent.
e79 14.625s VIS: Acquire #0 -> camera says #0; belt still.
e80 14.625s BUF: Sink denies permission; exit eye quiet.
e81 15.6s CV1: Receive permit off. Nothing came through; rack has 1.
e82 15.6s DOS: Handoff inhibited / receiver denies space / beam covered / passage unconfirmed.
e83 15.6s CLS: Rack 1; pickup idle. Crown eye lit; finish contact silent.
e84 15.6s VIS: Acquire #0 -> camera says #0; belt still.
e85 15.6s BUF: Sink denies permission; exit eye quiet.
n1 15.6s shift: I approved the discharge stop for the pallet swap. Leave AUTO selected while the crew changes the pallet.
```

Expected output: `normal`. Essential evidence includes `n1`.
