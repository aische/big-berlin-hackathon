# Concrete samples

These are real rows from the frozen train and development splits. Answers below are dataset references, not model predictions. Full source excerpts are supplied in the actual input. No final test samples are used for tuning.

## train example 1

When the receiver detects a stable light reception state under optical synchronization with all beam channels receiving light, which indicator will display a green light to confirm stable operation?
Options:
A. Interlock indicator
B. Digital indicator
C. Function setting indicator
D. Stable light reception indicator
E. Frequency indicator

Reference answer: **D**.

## train example 2

Which of the following failure modes should be considered when integrating a PIR motion sensor into safety-critical systems such as traffic signals or burglar alarms?
Options:
A. Short-circuiting
B. Open-circuiting
C. Temperature rises
D. Mechanical vibration
E. Overvoltage surge

Reference answer: **A,B,C**.

## dev example 1

Which combination of switch settings on the AFP0RA21 in FP0-A21 mode enables the 14-bit mode with input and output ranges defined by user program memory WY?
Options:
A. Switch No.1: ON, No.2: ON, No.3: OFF, No.4: OFF
B. Switch No.1: ON, No.2: OFF, No.3: ON, No.4: OFF
C. Switch No.1: OFF, No.2: OFF, No.3: ON, No.4: ON
D. Switch No.1: ON, No.2: ON, No.3: ON, No.4: ON
E. Switch No.1: OFF, No.2: ON, No.3: OFF, No.4: ON

Reference answer: **D**.

## dev example 2

When designing a low-power motion detection system using a digital output PIR sensor, which of the following design considerations is most critical to prevent false alarms during operation?
Options:
A. Operating the sensor at the maximum supply voltage of 7V DC for improved sensitivity
B. Using a high-current output configuration to drive multiple downstream devices directly
C. Reducing the circuit stability time (t_wu) below 10 seconds to speed up system startup
D. Limiting the output current to no more than 100μA by selecting an appropriate pull-down resistor
E. Maximizing the output voltage to ensure long signal transmission distance

Reference answer: **D**.

## Actual option mapping for training example 1

Original letter → displayed letter: C → A, E → B, B → C, D → D, A → E.

The content and reference answer are remapped together. This mutation tests robustness to option ordering without changing engineering facts.

## Verdict examples

- Base 40%, tuned 50%, valid output 100%: GO for the demo threshold.
- Base 40%, tuned 45%, valid output 100%: NO_GO because tuned accuracy is below the 50% floor.
- Base 50%, tuned 55%, valid output 100%: INCONCLUSIVE because improvement is below 10 percentage points.
- Missing predictions, changed frozen files or unresolved score mismatch: INVALID_RUN.

None is an observed model result.

## Actual tuned-model examples after evaluation

**Correct:** “Which starting components have a base resistance of 4.7 Ω at 25°C?” Tuned answer: **B,E**, the two PTC starting devices. Reference: **B,E**.

**Incorrect:** “Which component detects and interrupts excessive compressor startup current?” Tuned answer: **C,E**, overload protector plus current relay. Reference: **C**, overload protector only.

These are tuned-model examples, not proven before/after fixes: the platform provides no base per-row predictions. Aggregate base accuracy was 43.5%, tuned 66.0%.
