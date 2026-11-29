# Factory Observatory: visual polish references

Reviewed 29 November 2026. Research only; no frontend, simulator, training, or evaluation changes were made for this note.

The current factory is a strong foundation. Keep its five-station isometric composition, mechanical detail, restrained mint/amber palette, and evidence-driven playback. The next improvement should make the evidence and model comparison feel as deliberate as the factory. Training, deployment, and independent evaluation remain the main workstream.

## Current baseline

Reviewed `apps/factory-observatory/src/scene.ts`, `main.ts`, `style.css`, and the [current factory screenshot](../../experiments/factory-diagnostics/qa/factory-preview.png). The screenshot is a scene crop, so observations about the other panels come from the implementation rather than a full-screen visual inspection.

- The scene already uses ACES tone mapping, soft shadows, fog, a key light, colored fill lights, differentiated materials, orbit controls, and DOM station labels. It does not need a renderer replacement or a new visual concept.
- Many useful labels and metadata are only 8–11px, with low-contrast blue-gray text. Several equally weighted borders and small uppercase labels compete with the important evidence.
- `renderFeed()` replaces the entire feed with `innerHTML`; playback invokes it on each elapsed second. Every `.feed-item` therefore restarts its `arrive` animation, including old evidence. This is a presentation issue, not a simulation issue.
- Predictions already distinguish unavailable, running, and returned results in text. Stronger visual state treatment can use those existing states without inventing progress or confidence.

## Five references, with verification boundaries

The patterns below are design interpretations and proposed adaptations. Award and technology claims are stated separately. Live sites can change after an award; use the award gallery for the historical version. Links point to original owners or award records; no third-party assets were copied into the app.

| Reference | Verified status and technology | Open a visual example | Relevant pattern and adaptation | Effort / risk estimate |
|---|---|---|---|---|
| **Oryzo AI — Lusion** | Awwwards **Site of the Day, 13 April 2026**, with a Developer Award section; its listing explicitly tags **Three.js and WebGL**. The studio also reports SOTM, but the SOTD is the directly verified award used here. [Award listing](https://www.awwwards.com/sites/oryzo-ai), [creator case study](https://lusion.co/projects/oryzo_ai/). | [Live project](https://oryzo.ai/), [award screenshot](https://assets.awwwards.com/awards/submissions/2026/03/69c13924e48ba991856936.png), [intro interaction clip](https://www.awwwards.com/inspiration/intro-interaction-oryzo-ai). | Product-centered composition and quiet supporting UI. Lusion describes deliberately limiting type families and colors so detailed 3D carries the presentation. Apply this to the factory: make the scene and diagnosis the focal points; reduce decorative competition in labels and panels. Keep industrial materials distinct rather than adding effects everywhere. [Creator's design explanation](https://blog.lusion.co/oryzo-bts-part-3-7-website-ux-ui-and-illustrations). | 30–60 min for type/color restraint; low risk. Scroll choreography and full-screen transitions would be high effort and are outside this scope. |
| **Bruno Simon Portfolio — 2019 version** | Awwwards **Site of the Day, 11 November 2019**, with a Developer Award section. The award record explicitly lists **Three.js**. The current website also confirms Three.js, but is a newer version and must not be represented as the exact 2019 award winner. [Historical award](https://www.awwwards.com/sites/bruno-simon-portfolio), [current creator site and stack explanation](https://www.bruno-simon.com/). | [Historical screenshot](https://assets.awwwards.com/awards/sites_of_the_day/2019/11/bruno-simon-portfolio.jpg), [award gallery and interaction videos](https://www.awwwards.com/sites/bruno-simon-portfolio), [current interactive site](https://www.bruno-simon.com/). | A coherent miniature world with immediately identifiable interactive objects. Adapt the visual consistency and interaction discoverability: unify station-label geometry, hover/focus/selected states, and camera-reset affordance. Retain the existing factory camera and machinery. The portfolio's driving controls and physics are irrelevant to this application. | 30–45 min for labels and controls; low risk. No new navigation mechanic. |
| **Active Theory v5** | Awwwards **Site of the Day, 29 September 2019**, with a Developer Award section. **WebGL** is explicitly listed; the homepage element also lists GLSL. **Three.js was not verified** and should not be attributed. [Award listing](https://www.awwwards.com/sites/active-theory-v5), [homepage record](https://www.awwwards.com/inspiration/active-theory-v5-homepage). | [Historical screenshot](https://assets.awwwards.com/awards/sites_of_the_day/2019/10/1.jpg), [homepage video](https://www.awwwards.com/inspiration/active-theory-v5-homepage), [creator's current site](https://activetheory.net/). | Restrained interface over atmospheric real-time environments. Adapt only the separation between lit subjects and a quieter background: soften the floor grid, establish a clear neutral key light, and reserve colored illumination for accents. This is an art-direction reference, not evidence that its renderer should be adopted. | 30–60 min to tune existing values; low risk with side-by-side screenshots. A new postprocessing stack would add performance risk and is unnecessary. |
| **NVIDIA + Microsoft Azure operations digital twin** | First-party industrial reference; **no design award claim**. NVIDIA documents an embedded Omniverse viewport beside Power BI analytics. This is **OpenUSD/Omniverse**, not verified Three.js. [Technical case study](https://developer.nvidia.com/blog/connect-real-time-iot-data-to-digital-twins-for-3d-remote-monitoring/). | [Case study with workflow video](https://developer.nvidia.com/blog/connect-real-time-iot-data-to-digital-twins-for-3d-remote-monitoring/), [NVIDIA digital-twin examples](https://www.nvidia.com/en-us/glossary/digital-twin/). | The relevant lesson is spatial context beside operational evidence. Preserve the factory/evidence split and make selected-station filtering obvious in both places. Show observation time and source consistently; keep inference results visually separate from observed machine state. This is a visual/workflow analogy, not a recommendation to migrate infrastructure. | 30–45 min for selection and provenance presentation; low risk if existing filtering is reused. |
| **Linear application UI refresh** | First-party product-design reference; **no award or Three.js claim**. Linear describes aligning chrome, improving hierarchy, reducing visual noise, and stress-testing the redesign across views. [Design account](https://linear.app/now/how-we-redesigned-the-linear-ui). | [Before/concept/after screenshots and alignment examples](https://linear.app/now/how-we-redesigned-the-linear-ui). | The strongest reference for the data panels: consistent spacing, a small set of surface elevations, readable text, and precise row alignment. Adapt to dataset statistics, the event stream, model cards, and evaluation tables. Use identical geometry for base and tuned results so color does not imply measured superiority before evaluation. | 45–90 min for a focused CSS pass; low risk. Avoid changing tabs or information architecture. |

## Three recommended changes, in order

These are approximate implementation budgets, not measured timings. They can be separate, small patches after the model workflow is safely progressing.

### 1. Make evidence and results easier to scan

**Scope:** `style.css`, with minimal markup changes only where needed. Budget: 45–60 min.

- Establish three clear text levels: primary values/headings, readable evidence body, and secondary metadata. Start with 13–14px evidence body, 11–12px metadata, and 12px control text; verify the result at 100% zoom rather than shrinking text to fit.
- Give timestamps, latency, counts, and evaluation cells tabular numerals. Keep the existing font family and use monospace only for technical identifiers and time.
- Align card headers, metric values, row padding, and borders. Use subtle surface contrast for grouping, with fewer prominent internal borders.
- Keep base and tuned model cards geometrically equal. Distinguish model identity using a small accent; reserve success treatment for an actual completed result, not an assumption about quality.
- Preserve the existing `—` pending values and textual evaluation verdict. Never add placeholder percentages or simulated scores.

**Acceptance:** At desktop and narrow widths, event text and source metadata are readable without zooming; model names, states, output, and latency scan in the same order. Pending and unavailable data remain unambiguous. This primarily adapts Linear's hierarchy and Oryzo's restraint.

### 2. Animate meaningful state changes once

**Scope:** `main.ts` presentation state and `style.css`; leave event timing, bottle paths, station logic, and model requests intact. Budget: 45–75 min.

- Preserve existing feed nodes or track event IDs so an arrival transition is applied only to newly visible events. Repainting unchanged history should not look like fresh evidence. Reset the bookkeeping on episode/filter changes and backward seeks.
- Use a short opacity/translation transition for a genuinely new row and a subtle persistent tint or icon for attention. Honor reduced-motion preferences.
- Map existing model states to explicit badges: awaiting, running, result returned, unavailable. Use a small indeterminate running indicator only while a request is active; do not imply a known completion percentage.
- Give selected station labels and the filtered-feed header the same visual accent. Keep the selected state visible without requiring movement or color alone.
- Reset `#compare-caption` in `chooseEpisode()` so a previous episode's cutoff cannot remain beside a new observation. This is a small adjacent usability fix identified during the parent task's UI check.

**Acceptance:** A stationary history row does not reanimate each second; pause/seek/filter/replay still show exactly the same evidence; unavailable inference never looks complete. This adapts interaction clarity from Bruno Simon and the evidence/context relationship in the NVIDIA example.

### 3. Calibrate the existing factory materials and lighting

**Scope:** constants/material values in `scene.ts`; no new rendering dependency. Budget: 30–45 min.

- Compare the current lighting against a slightly quieter ambient fill and a clearer neutral key. Keep enough fill that mechanical parts remain readable.
- Increase roughness separation between painted housings, structural steel, and the floor. The goal is readable material identity at the existing camera distance, not extra geometry or photographic realism.
- Reduce floor-grid contrast enough that machinery and station labels dominate. Keep the floor, safety marks, and silhouette that make the factory understandable.
- Retain mint for running/selection and amber for attention. Preserve the state meanings already derived from observable events.
- Keep the camera, orbit limits, exposure pipeline, fog, shadow resolution, and animation behavior as the starting point. Change a small number of visual values, compare screenshots, and retain only demonstrable improvements.

**Acceptance:** All five stations and bottles remain legible at the default view; attention is visible without washing out materials; readability does not depend on moving the camera. Check the same source and retrofit episodes before and after. No new postprocessing pass or physics change is justified by this research.

## What to keep and defer

Keep the current Simulation / Dataset / Evaluation structure, side-by-side evidence, source/retrofit switching, fixed input cutoff, separate hidden truth, and honest pending/error states. Preserve the new continuous bottle paths and the original simulation semantics. These already support the demonstration's scientific claim.

Defer cinematic camera tours, scroll-driven scenes, particle backgrounds, heavy bloom, custom shaders, large new 3D assets, audio, and renderer migration. They do not make the current model comparison easier to assess. A polished operational demonstration should let the user follow **observation → diagnosis → independent evaluation** without waiting for spectacle.

For a later implementation pass, run the existing frontend build, inspect representative full-page screenshots at desktop and narrow widths, and manually exercise playback, seek, station filtering, episode change, comparison, and pending/unavailable/completed evaluation states. No tests were run for this research-only document.

## Source limitations

Award galleries and creator materials provide linked visual references; this review did not execute every historical interactive site or benchmark their performance. Some Awwwards fetches timed out; Igloo and Lusion Labs were excluded from the final shortlist rather than assigning unverified details. The NVIDIA article's linked GitHub repository returned 404 at review time, so the recommendations rely on the accessible first-party article and do not claim its sample implementation was inspected. No award-site image, font, code, model, or other asset is proposed for reuse.
