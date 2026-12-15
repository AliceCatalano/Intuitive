# Audit of the EEG analysis scripts (14 Dec 2026)

Read-only. No existing script or `.mat` file was changed. All numbers come from Python on your saved files (no MATLAB here);
the replicas were first checked against your own outputs (grasp TFR, cluster t-maps and p-values, deck Holm p, slope table).
Run any script with `python checkX.py` from `checks/` (needs numpy, scipy, h5py, scikit-learn, fooof). Logs and new result files are in `checks/out/`.

## 1. Normalisation constant m: **PROBLEM** (changes a residents conclusion)
Run: `check1a_m.py`, `check1b_cluster.py`.

The grasp m was **not saved** anywhere. I recomputed the grasp TFR from `*_graspERD_FT.mat`; it equals the saved normalised TFR
(99.9th percentile relative difference about 5e-7), so m is exact. The shared m is `m` in `Topo_TFR/`.

Residents: ratio grasp/shared mean 0.969, range 0.855 (IR10) to 1.173 (IR13). Experts: mean 1.003, range 0.916 to 1.145.

| subject | m grasp | m exit/movement | grasp / shared |
|---|---|---|---|
| IR02 | 1.0904 | 1.1824 | 0.922 |
| IR04 | 1.7748 | 1.8110 | 0.980 |
| IR05 | 1.6200 | 1.7572 | 0.922 |
| IR06 | 0.7184 | 0.7422 | 0.968 |
| IR07 | 1.5155 | 1.5153 | 1.000 |
| IR08 | 2.0602 | 2.1293 | 0.968 |
| IR09 | 3.2509 | 3.5206 | 0.923 |
| IR10 | 2.0901 | 2.4445 | 0.855 |
| IR11 | 1.2875 | 1.2913 | 0.997 |
| IR12 | 2.0552 | 2.2139 | 0.928 |
| IR13 | 1.6584 | 1.4144 | 1.173 |
| IR14 | 0.8527 | 0.8753 | 0.974 |
| IR16 | 1.2068 | 1.2791 | 0.943 |
| IR17 | 0.9121 | 0.8870 | 1.028 |
| IR18 | 1.3268 | 1.2614 | 1.052 |
| IR19 | 1.1748 | 1.2432 | 0.945 |
| IR21 | 2.5416 | 2.8125 | 0.904 |
| IR22 | 1.9077 | 2.0814 | 0.917 |
| IR23 | 0.4776 | 0.4910 | 0.973 |
| IR24 | 1.8202 | 1.9253 | 0.945 |
| IR25 | 4.3738 | 4.2578 | 1.027 |
| IE01 | 1.4140 | 1.3938 | 1.014 |
| IE02 | 2.2423 | 2.3142 | 0.969 |
| IE03 | 0.6174 | 0.6161 | 1.002 |
| IE04 | 0.5727 | 0.5604 | 1.022 |
| IE05 | 0.9578 | 0.9883 | 0.969 |
| IE07 | 0.9549 | 0.9523 | 1.003 |
| IE08 | 1.1500 | 1.1185 | 1.028 |
| IE09 | 1.9576 | 2.0275 | 0.966 |
| IE10 | 1.4166 | 1.5466 | 0.916 |
| IE11 | 1.7446 | 1.5235 | 1.145 |

Cluster test, movement vs grasp, grasp re-expressed with the shared m (`(x+1)*m_grasp/m_shared - 1`).
p is one-tailed per cluster, as FieldTrip reports it with your settings (see check 8). Residents: 100 000 sign flips; experts: all 1024.

| group | band | saved result | with shared m | two-tailed (p x 2), shared m |
|---|---|---|---|---|
| residents | theta | 4 ch, p=.031 | **13 ch, p=.005** | .011 |
| residents | alpha | 8 ch, p=.008 | 9 ch, p=.012 | .023 |
| residents | beta | **no cluster** | **22 ch, p=.001** | .003 |
| experts | theta | none | none | - |
| experts | alpha | none | none | - |
| experts | beta | 18 ch, p=.001 | 15 ch, p=.003 | .006 |

All clusters that existed survive. **Residents gain a widespread beta cluster** (movement > grasp). Movement vs exit is unaffected.
Channel lists: `out/check1_clusters_renormalised.csv`; subject values: `out/check1_values_<group>.npz`.
The grasp column of the topography figures has the same mismatch. The ROI movement-window results use raw power, so they are not affected.

## 2. Frequency resolution: **PROBLEM** for TFR bands; FOOOF script OK
Run: `check2_freq.py`.

| TFR | pad | grid | bins theta / alpha / beta |
|---|---|---|---|
| grasp (saved) | 1024 | 0.244 Hz | 7 / 15 / 20 |
| exit epoch | 512 | 0.488 Hz | 8 / 13 / 21 |
| movement epoch | 2048 | 0.122 Hz | 8 / 14 / 20 |

77 frequencies, 1.95 to 40.04 Hz, at most 0.24 Hz from nominal. Padding is `nextpow2`, taper symmetric Hann, no extra smoothing.
`claude_Topo_activation_norm.m` applies the exit axis to the movement TFR too (difference of 0.25 Hz at most, negligible).

**The real resolution is worse than 5 Hz**: a 0.2 s Hann window has a -3 dB width of 7.4 Hz (noise bandwidth 7.7 Hz, first zero at +/-9.9 Hz).
A pure 10 Hz rhythm gives theta 60% of what it gives alpha. Share of each band's power by true frequency, for an assumed 1/f input of 1-45 Hz:

| analysis band | below 4 Hz | 4-8 | 8-15 | 15-25 | above 25 |
|---|---|---|---|---|---|
| theta | 46% | 40% | 14% | 0% | 0% |
| alpha | 6% | 25% | 59% | 10% | 0% |
| beta | 0% | 0% | 15% | 75% | 9% |

(The shares depend on the assumed spectrum and your filtering; flat and 1/f^1.5 inputs are in `out/check2.log`.)
So "theta" and "alpha" from the TFR are overlapping low-frequency measures, not separate rhythms.

`claude_ThetaAperiodic.m` does **not** use this TFR: it computes its own Welch spectrum (2 s window, 0.5 Hz grid), with 10 points below 8 Hz
in the fit range (8 inside 4-8). It can resolve theta. A theta peak (centre 4-8 Hz) is found per repetition in:

| group | Motor | Frontal |
|---|---|---|
| residents (618 reps) | 218 (35%) | 350 (57%) |
| experts (165 reps) | 56 (34%) | 95 (58%) |

"Flat theta" is therefore a band average of the 1/f-corrected spectrum, not the height of a theta peak.

## 3. Band definitions: **PROBLEM** (inconsistent, does not change the deck)
Run: grep over all `.m` and `.py`.

| definition | where |
|---|---|
| alpha 8-15, `[lo, hi)` | the `claude_*` movement-window, topography, theta, phase-locked and FOOOF peak scripts (everything in the deck) |
| alpha 8-15, both edges included (15 Hz counted in alpha and beta) | `claude_Task_Res_ERDERS_ROI.m`, `Task12_Exp_ERD_ERS_ROI.m`, `Task_Res_ClusterFirstLast.m`, `Task_Exp_ClusterFirstLast.m`, `claude_Exp_T2_Topographies.m`, `claude_Gap_Spectra.m` |
| alpha **8-14** | `Task_Res_ClusterBased.m`, `Task__Exp_ClusterBased.m`, `Training_Clusterbased.m`, `Task1_fft_Exp.m`, `Task2Exp_spectral_analysis.m` (peak label), `RestingState*` scripts, `Correlation_RestBehav_Residents.m`, `old/` |

Comparisons between the deck and the older ERD/ERS or resting-state results are not like for like.

## 4. Reference windows: **OK**
Run: `check456.py`.

| | residents | experts |
|---|---|---|
| used points | 1051 | 532 |
| min gap, grasp window to movement window | 0.044 s | 0.025 s |
| median gap | 3.81 s | 3.21 s |
| used points with grasp window overlapping movement | 0 | 0 |
| points excluded because it would overlap (grasp->exit < 5 s, successful / all) | 181 | 208 |
| used points with gap < 0.2 s (TFR half-windows can share data) | 21 | 17 |

The movement window ends exactly where the exit window starts. With the 0.2 s TFR window the two share about 0.15 s of data.

## 5. Point selection: **OK**
Run: `check456.py`.

| | residents | experts |
|---|---|---|
| points with grasp and exit times (raw matrices) | 1273 | 776 |
| of these grasp->exit >= 5 s / < 5 s | 1092 / 181 | 568 / 208 |
| with all three spectra | 1224 | 730 |
| used | **1051** | **532** |
| dropped as too short (with spectra) | **173** | **198** |
| >= 5 s but lost because a window is missing | 41 | 36 |

The bold numbers match the deck. Grasp->exit in the saved files equals the raw matrices.
CSV: 21 residents, same set as the data; 126 cells = 19 NR + 107 with exactly 3 repetitions, none out of range. No NR cell has a used point and
every other cell has at least one. Some cells carry symbols (†, ‡, §, * x4) that the scripts strip; I could not find their meaning, please check them.

## 6. Averaging: **PROBLEM** (residents' significant cells depend on it)
Run: `check456.py`.

Subject mean over points per scene is taken before group statistics: yes, in all scripts.
The dB value is **a mean of log ratios**: each point is `10*log10(mean movement power / mean reference power)` (means over time and frequency),
then the dB values are averaged over points. It is not the ratio of mean powers over points.

| | dB per point, then mean (script, deck) | ratio of mean powers per scene |
|---|---|---|
| residents, vs grasp positive cells | 24/24, 0.23 to 0.88 dB | 24/24, 0.02 to 0.81 dB |
| residents, Holm < .05 (48 tests) | **3** (p .022, .037, .034) | **0** |
| experts, Holm < .05 (24 tests) | Frontal beta vs exit, p=.047 | same, p=.047 |

Neither rule is wrong, but the three residents' cells are not robust to the choice.
Elsewhere: cluster/topography average linear normalised power; theta step averages power then takes the log; phase-locked step averages log power.

## 7. Per-person practice slopes: **OK** (no subgroups with opposite trends)
Run: `check7_slopes.py`; values in `out/check7_slopes.csv` (21 residents x 8 outcomes, slope and SE).

The mean, SD and n+/n- equal your MATLAB printout for all 8 outcomes.

| outcome | AIC 1 comp | AIC 2 comp (equal var) | reading | slopes beyond 1.96 SE (+/-) | Q test p |
|---|---|---|---|---|---|
| Motor alpha grasp | -34.3 | -30.6 | 1 | 0/1 | .42 |
| Motor alpha exit | -35.7 | -33.4 | 1 | 0/1 | .09 |
| Motor beta grasp | -42.0 | -38.3 | 1 | 1/2 | .005 |
| Motor beta exit | -56.9 | -54.9 | 1 | 1/1 | .47 |
| Frontal alpha grasp | -36.6 | -36.9 | 2 (difference 0.3) | 1/1 | .24 |
| Frontal alpha exit | -34.7 | -37.2 | 2: 19 near zero + 2 high | 0/0 | .63 |
| Frontal beta grasp | -18.8 | -22.1 | 2: 20 near zero + 1 (IR17, +0.47) | 2/2 | .005 |
| Frontal beta exit | -45.8 | -43.1 | 1 | 0/0 | .67 |

With 21 values from a single normal, AIC still picks 2 components 16% of the time, so these three are not evidence of subgroups.
Motor and Frontal beta vs grasp vary between residents more than their SEs predict (uncorrected): individual differences, not two camps.

## 8. Statistics bookkeeping: family sizes and outliers **OK**; cluster p-values **PROBLEM**
Run: `check8_stats.py`, `check1b_cluster.py`.

- Holm families in the code: 48 (residents, scenes), 24 (experts; Step 1 residents; Step 2; each Step 3 table), 16 (Step 1 experts), 8 (scene and first/last blocks). They match the deck.
- 3 SD rule: nobody is removed in any movement-window, Step 3, raw band power (Step 2) or topography/cluster value. I did not test the FOOOF measures.
- For experts (n=10) the largest possible z is 2.85, so the rule can never remove anyone.
- The cluster, theta and phase-locked scripts do not apply the rule (the topography script does). It would have removed nobody.
- **The cluster tests are not two-sided as the deck says.** `cfg.correcttail` is not set, FieldTrip's default is `'no'`, so each p is for one tail
  against alpha .05. Doubled: residents theta vs grasp .062 in the saved result (not significant; .011 with the shared m); theta vs exit .007;
  beta vs exit .041; experts beta .002 and .006.
- No correction across the 6 cluster tests per group (3 bands x 2 comparisons).

## Problems, ordered by how much they could change a conclusion in the deck

1. **Grasp and movement/exit use different m** (slides 25-27, 29). "Residents: no beta cluster" is wrong once one m is used: 22 channels, p=.001.
   Slide 27's argument that an offset would raise all bands does not hold: the mismatch differs per subject, and in residents grasp is inflated
   on average, which hides movement > grasp.
2. **The 0.2 s TFR cannot separate theta from alpha** (slides 20-27, and the movement-window alpha on slides 5-12). "Frontal theta" means
   low-frequency power, much of it possibly below 4 Hz.
3. **The averaging rule decides the residents' 3 significant cells** (slides 5, 29): 3 with mean of dB, 0 with ratio of mean powers.
4. **Cluster p-values are one-tailed** (slides 24-29, "two-sided"), and there is no correction over the 6 tests.
5. **Theta wording** (slides 15, 29): "the theta peak does not fall" refers to 1/f-corrected band power; a theta peak exists in only about a third of Motor repetitions.
6. Alpha 8-14 vs 8-15 and inclusive edges in the older scripts: matters only when comparing with older figures.
7. "3 SD rule, no subject removed" is true, but it cannot act for the experts.

Suggested next step for 1 and 4: in the two cluster scripts, re-express grasp with the shared m and set `cfg.correcttail = 'prob'`,
then run them in MATLAB to confirm the numbers above, and redraw the topographies with the same grasp correction.
