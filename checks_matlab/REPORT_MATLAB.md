# Corrected analyses, run in MATLAB R2024b (14 December 2026)

Follow-up to `checks/REPORT.md`. No existing script or .mat file was changed. New scripts (`_v2`), tables, logs and figures are in `checks_matlab/`.
Python is used only where the project already uses it: FOOOF, called from MATLAB.

## Step 0. Software

MATLAB R2024b Update 9 (`/home/acatalano/Matlab/bin/matlab`, not on the system path), FieldTrip 20250106 and EEGLAB 2026.0.0 all load.

## A. Normalisation constant m

The grasp TFR was recomputed in MATLAB for all 31 people and equals the saved one (largest difference 0).

![A1_m_ratio](figs/A1_m_ratio.png)

- **What the plot shows:** for each person, the grasp constant divided by the one used for movement and exit.
- **What changed:** the ratio is 0.855-1.173 in residents (mean 0.969) and 0.916-1.145 in experts (mean 1.003).
- **What it means for the deck:** grasp was not on the same scale as movement and exit; residents' grasp was mostly inflated.

### Table A. Cluster tests (two-sided, neighbour distance 1)

| group | comparison | band | before: ch, p (one-sided) | after: ch, p (1000 perm.) | p (10000 perm.) | below .05/6 |
|---|---|---|---|---|---|---|
| Residents | movement minus grasp | Theta | 4, 0.031 | 13, 0.008 | 0.0084 | no |
| Residents | movement minus grasp | Alpha | 8, 0.008 | 9, 0.026 | 0.0218 | no |
| Residents | movement minus grasp | Beta | 0, none | 22, 0.01 | 0.0036 | yes |
| Residents | movement minus exit | Theta | 13, 0.004 | 13, 0.006 | 0.0084 | no |
| Residents | movement minus exit | Alpha | 0, none | 0, none | none | no |
| Residents | movement minus exit | Beta | 3, 0.023 | 3, 0.048 | 0.0416 | no |
| Experts | movement minus grasp | Theta | 0, none | 0, none | none | no |
| Experts | movement minus grasp | Alpha | 0, none | 0, none | none | no |
| Experts | movement minus grasp | Beta | 18, 0.001 | 15, 0.006 | 0.0054 | yes |
| Experts | movement minus exit | Theta | 0, none | 0, none | none | no |
| Experts | movement minus exit | Alpha | 0, none | 0, none | none | no |
| Experts | movement minus exit | Beta | 13, 0.003 | 13, 0.006 | 0.0044 | yes |

**Agreement with the audit (Python, one-tailed):** channel counts agree exactly (residents theta 13, alpha 9, beta 22; experts beta 15). p-values agree in size; they differ by permutation noise (audit, doubled: .011, .023, .003, .006).

**Bonferroni .05/6 (10000 permutations):** residents keep beta movement-grasp; experts keep both beta results. Residents' two theta results (.0084) sit on the line (.0083): call them borderline. Alpha (.022) and beta movement-exit (.042) do not survive.

**Your `_sharedM` residents run used `neighbourdist = 2`** (the original, the experts script and the deck use 1). It gave theta .014 (15 ch), alpha .024 (14 ch), beta .004 (22 ch); movement-exit theta .006 (14 ch), beta .058 (4 ch). The table above uses 1.

![A2_Residents_Theta](figs/A2_Residents_Theta.png)

- **What the plot shows:** residents, theta: cluster t-maps before (top) and after (bottom).
- **What changed:** movement-grasp grows from 4 to 13 channels; movement-exit keeps 13.
- **What it means for the deck:** the claim holds; call it low-frequency power.

![A2_Residents_Alpha](figs/A2_Residents_Alpha.png)

- **What the plot shows:** residents, alpha: cluster t-maps before (top) and after (bottom).
- **What changed:** movement-grasp 8 to 9 channels; no movement-exit cluster.
- **What it means for the deck:** the claim holds uncorrected only.

![A2_Residents_Beta](figs/A2_Residents_Beta.png)

- **What the plot shows:** residents, beta: cluster t-maps before (top) and after (bottom).
- **What changed:** a 22-channel movement-grasp cluster appears; movement-exit keeps 3 channels, p .048.
- **What it means for the deck:** slides 26, 27 and 29 are wrong where they say there is no beta cluster.

![A2_Experts_Theta](figs/A2_Experts_Theta.png)

- **What the plot shows:** experts, theta: cluster t-maps before (top) and after (bottom).
- **What changed:** nothing: no cluster before or after.
- **What it means for the deck:** no change.

![A2_Experts_Alpha](figs/A2_Experts_Alpha.png)

- **What the plot shows:** experts, alpha: cluster t-maps before (top) and after (bottom).
- **What changed:** nothing: no cluster before or after.
- **What it means for the deck:** no change.

![A2_Experts_Beta](figs/A2_Experts_Beta.png)

- **What the plot shows:** experts, beta: cluster t-maps before (top) and after (bottom).
- **What changed:** movement-grasp 18 to 15 channels; both p = .006 two-sided.
- **What it means for the deck:** the result holds; update the p-values on slides 24, 25, 29.

### Topographies with the corrected grasp

![A3_topography_Residents](figs/A3_topography_Residents.png)

- **What the plot shows:** residents: mean power at grasp (old and corrected), movement and exit, one scale per band.
- **What changed:** only the grasp row differs, slightly; the spatial pattern is the same.
- **What it means for the deck:** the visual reading on slide 23 stands; replace the grasp column on slides 21-22.

![A3_topography_Experts](figs/A3_topography_Experts.png)

- **What the plot shows:** experts: mean power at grasp (old and corrected), movement and exit, one scale per band.
- **What changed:** only the grasp row differs, slightly; the spatial pattern is the same.
- **What it means for the deck:** the visual reading on slide 23 stands; replace the grasp column on slides 21-22.

## B. Frequency resolution

![B1_hann_response](figs/B1_hann_response.png)

- **What the plot shows:** how much a pure 10 Hz rhythm registers at other frequencies with the 0.2 s window.
- **What changed:** nothing in the data; the noise bandwidth is 7.7 Hz and the -3 dB width 7.4 Hz.
- **What it means for the deck:** neighbouring bands share signal.

![B2_band_leakage](figs/B2_band_leakage.png)

| band | <4 Hz | 4-8 | 8-15 | 15-25 | >25 |
|---|---|---|---|---|---|
| theta | 46% | 40% | 14% | 0% | 0% |
| alpha | 6% | 25% | 59% | 10% | 0% |
| beta | 0% | 0% | 15% | 75% | 10% |

- **What the plot shows:** where each band's power comes from, assuming power falls as 1/f.
- **What changed:** same numbers as the audit.
- **What it means for the deck:** "theta" from the TFR should read "low-frequency power".

![B3_theta_peak](figs/B3_theta_peak.png)

- **What the plot shows:** share of repetitions in which FOOOF finds a theta peak at all.
- **What changed:** same counts as the audit: 35% and 57% (residents), 34% and 58% (experts), Motor and Frontal.
- **What it means for the deck:** "the theta peak does not fall" (slide 15) needs rewording: most Motor repetitions have no theta peak.

## C. Averaging rule

![C1_Residents_vs_grasp](figs/C1_Residents_vs_grasp.png)

![C1_Experts_vs_grasp](figs/C1_Experts_vs_grasp.png)

![C1_Experts_vs_exit](figs/C1_Experts_vs_exit.png)

| group | region band | column | reference | n | mean of dB | Holm | ratio of means | Holm |
|---|---|---|---|---|---|---|---|---|
| Residents | Motor alpha | Sc5 | grasp | 21 | 0.55 | 0.037 | 0.41 | 0.302 |
| Residents | Motor alpha | Sc6 | grasp | 19 | 0.57 | 0.034 | 0.46 | 0.302 |
| Residents | Frontal alpha | Sc4 | grasp | 19 | 0.65 | 0.022 | 0.53 | 0.122 |
| Experts | Frontal beta | all 20 reps | exit | 10 | 0.42 | 0.047 | 0.37 | 0.047 |

- **What the plot shows:** every cell computed both ways; stars mark Holm p < .05.
- **What changed:** residents: 3 significant cells with mean of dB, 0 with ratio of mean powers. Experts: Frontal beta vs exit (p = .047) with both.
- **What it means for the deck:** the three resident cells on slide 5 depend on the averaging rule; decide which rule you report.

## D. Per-resident slopes

![D1_slopes](figs/D1_slopes.png)

- **What the plot shows:** each resident's change in movement modulation per repetition within a scene, sorted, with SE.
- **What changed:** nothing: 616 repetitions, as in your mixed model.
- **What it means for the deck:** slopes lie around zero with no separate groups; the "no coupling" reading stands.

## First vs last repetition inside each scenario (your run of the corrected script)

![exit](../DataStructures/Figures_IR_ClusterFirstLast_avgref_perScenario/IR_ClusterFirstLast_exit_perScenario_avgref.png)

- **What the plot shows:** residents, needle exit, last minus first repetition of each scenario.
- **What changed:** one cluster in 48 tests: theta, scenario 1, 4 channels, one-sided p = .009.
- **What it means for the deck:** no evidence of a practice change; the earlier theta/alpha drop compared scenario 1 with scenario 6.

## Deck slides

| slide | old claim | new result | status |
|---|---|---|---|
| 5 | 3 resident cells pass Holm | same with mean of dB; 0 with ratio of means | needs your decision |
| 6-13 | movement vs exit, scenes, brain-behaviour | not affected by these fixes | unchanged |
| 15 | theta peak does not fall | theta peak exists in about 1/3 of Motor repetitions | changed (wording) |
| 17-18 | theta results | 46% of TFR "theta" may be below 4 Hz (these slides use raw band power) | changed (wording) |
| 21-22 | topographies | grasp row recomputed; same pattern | changed (figure) |
| 24-25 | experts beta p = .001 and .003 | p = .006 and .006 (15 and 13 ch); offset caveat resolved | changed (still significant) |
| 26 | residents theta .031, alpha .008, no beta; exit theta .004, beta .023 | theta .008, alpha .026, beta .010 (22 ch); exit theta .006, beta .048 | changed |
| 27 | offset would raise all bands; there is no beta cluster | there is a beta cluster | changed |
| 29 | summary of cluster results | as slides 24-27; no correction over 6 tests | needs your decision (correction) |
| 30 | test practice to match the earlier theta drop | that drop was across scenarios; within scenario 1 of 48 | changed |
