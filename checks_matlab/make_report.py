# Writes REPORT_MATLAB.md from the MATLAB tables and figures in this folder.
import csv, os
here = os.path.dirname(os.path.abspath(__file__))
def rd(n): return list(csv.DictReader(open(os.path.join(here, n))))
def md(head, rows): return '| ' + ' | '.join(head) + ' |\n|' + '---|' * len(head) + '\n' + ''.join('| ' + ' | '.join(str(v) for v in r) + ' |\n' for r in rows)
def img(n): return f'![{n}](figs/{n}.png)\n\n'
def read(shows, changed, means): return f'- **What the plot shows:** {shows}\n- **What changed:** {changed}\n- **What it means for the deck:** {means}\n\n'
def p(v): return 'none' if float(v) == 1 else f'{float(v):.4f}'.rstrip('0')

A = rd('tableA_clusters.csv'); C = rd('tableC_averaging.csv'); M = rd('m_grasp.csv')
o = ['# Corrected analyses, run in MATLAB R2024b (14 December 2026)\n\n',
'Follow-up to `checks/REPORT.md`. No existing script or .mat file was changed. New scripts (`_v2`), tables, logs and figures are in `checks_matlab/`.\n',
'Python is used only where the project already uses it: FOOOF, called from MATLAB.\n\n## Step 0. Software\n\n',
'MATLAB R2024b Update 9 (`/home/acatalano/Matlab/bin/matlab`, not on the system path), FieldTrip 20250106 and EEGLAB 2026.0.0 all load.\n\n',
'## A. Normalisation constant m\n\n',
f'The grasp TFR was recomputed in MATLAB for all {len(M)} people and equals the saved one (largest difference {max(float(r["max_diff"]) for r in M):g}).\n\n',
img('A1_m_ratio'),
read('for each person, the grasp constant divided by the one used for movement and exit.', 'the ratio is 0.855-1.173 in residents (mean 0.969) and 0.916-1.145 in experts (mean 1.003).', 'grasp was not on the same scale as movement and exit; residents\' grasp was mostly inflated.'),
'### Table A. Cluster tests (two-sided, neighbour distance 1)\n\n',
md(['group', 'comparison', 'band', 'before: ch, p (one-sided)', 'after: ch, p (1000 perm.)', 'p (10000 perm.)', 'below .05/6'],
   [[r['group'], r['comparison'], r['band'], f"{r['old_nch']}, {p(r['old_p_onesided'])}", f"{r['new_nch']}, {p(r['new_p_1000'])}", p(r['new_p_10000']),
     'yes' if r['bonf_10000'] == '1' else 'no'] for r in A]),
'\n**Agreement with the audit (Python, one-tailed):** channel counts agree exactly (residents theta 13, alpha 9, beta 22; experts beta 15). ',
'p-values agree in size; they differ by permutation noise (audit, doubled: .011, .023, .003, .006).\n\n',
'**Bonferroni .05/6 (10000 permutations):** residents keep beta movement-grasp; experts keep both beta results. Residents\' two theta results (.0084) sit on the line (.0083): call them borderline. Alpha (.022) and beta movement-exit (.042) do not survive.\n\n',
'**Your `_sharedM` residents run used `neighbourdist = 2`** (the original, the experts script and the deck use 1). It gave theta .014 (15 ch), alpha .024 (14 ch), beta .004 (22 ch); movement-exit theta .006 (14 ch), beta .058 (4 ch). The table above uses 1.\n\n']
for g in ['Residents', 'Experts']:
    for b in ['Theta', 'Alpha', 'Beta']:
        o.append(img(f'A2_{g}_{b}'))
        sh = f'{g.lower()}, {b.lower()}: cluster t-maps before (top) and after (bottom).'
        if g == 'Residents':
            ch = {'Theta': 'movement-grasp grows from 4 to 13 channels; movement-exit keeps 13.', 'Alpha': 'movement-grasp 8 to 9 channels; no movement-exit cluster.', 'Beta': 'a 22-channel movement-grasp cluster appears; movement-exit keeps 3 channels, p .048.'}[b]
            me = {'Theta': 'the claim holds; call it low-frequency power.', 'Alpha': 'the claim holds uncorrected only.', 'Beta': 'slides 26, 27 and 29 are wrong where they say there is no beta cluster.'}[b]
        else:
            ch = {'Theta': 'nothing: no cluster before or after.', 'Alpha': 'nothing: no cluster before or after.', 'Beta': 'movement-grasp 18 to 15 channels; both p = .006 two-sided.'}[b]
            me = {'Theta': 'no change.', 'Alpha': 'no change.', 'Beta': 'the result holds; update the p-values on slides 24, 25, 29.'}[b]
        o.append(read(sh, ch, me))
o.append('### Topographies with the corrected grasp\n\n')
for g in ['Residents', 'Experts']:
    o.append(img(f'A3_topography_{g}'))
    o.append(read(f'{g.lower()}: mean power at grasp (old and corrected), movement and exit, one scale per band.', 'only the grasp row differs, slightly; the spatial pattern is the same.', 'the visual reading on slide 23 stands; replace the grasp column on slides 21-22.'))
o += ['## B. Frequency resolution\n\n', img('B1_hann_response'),
read('how much a pure 10 Hz rhythm registers at other frequencies with the 0.2 s window.', 'nothing in the data; the noise bandwidth is 7.7 Hz and the -3 dB width 7.4 Hz.', 'neighbouring bands share signal.'),
img('B2_band_leakage'),
md(['band', '<4 Hz', '4-8', '8-15', '15-25', '>25'], [['theta', '46%', '40%', '14%', '0%', '0%'], ['alpha', '6%', '25%', '59%', '10%', '0%'], ['beta', '0%', '0%', '15%', '75%', '10%']]), '\n',
read('where each band\'s power comes from, assuming power falls as 1/f.', 'same numbers as the audit.', '"theta" from the TFR should read "low-frequency power".'),
img('B3_theta_peak'),
read('share of repetitions in which FOOOF finds a theta peak at all.', 'same counts as the audit: 35% and 57% (residents), 34% and 58% (experts), Motor and Frontal.', '"the theta peak does not fall" (slide 15) needs rewording: most Motor repetitions have no theta peak.'),
'## C. Averaging rule\n\n']
for n in ['C1_Residents_vs_grasp', 'C1_Experts_vs_grasp', 'C1_Experts_vs_exit']: o.append(img(n))
o.append(md(['group', 'region band', 'column', 'reference', 'n', 'mean of dB', 'Holm', 'ratio of means', 'Holm'],
    [[r['group'], r['roi_band'], r['column'], r['reference'], r['n'], f"{float(r['dB_meanlog']):.2f}", f"{float(r['holm_meanlog']):.3f}", f"{float(r['dB_ratio']):.2f}", f"{float(r['holm_ratio']):.3f}"]
     for r in C if float(r['holm_meanlog']) < .05 or float(r['holm_ratio']) < .05]) + '\n')
o.append(read('every cell computed both ways; stars mark Holm p < .05.', 'residents: 3 significant cells with mean of dB, 0 with ratio of mean powers. Experts: Frontal beta vs exit (p = .047) with both.', 'the three resident cells on slide 5 depend on the averaging rule; decide which rule you report.'))
o += ['## D. Per-resident slopes\n\n', img('D1_slopes'),
read('each resident\'s change in movement modulation per repetition within a scene, sorted, with SE.', 'nothing: 616 repetitions, as in your mixed model.', 'slopes lie around zero with no separate groups; the "no coupling" reading stands.'),
'## First vs last repetition inside each scenario (your run of the corrected script)\n\n',
'![exit](../DataStructures/Figures_IR_ClusterFirstLast_avgref_perScenario/IR_ClusterFirstLast_exit_perScenario_avgref.png)\n\n',
read('residents, needle exit, last minus first repetition of each scenario.', 'one cluster in 48 tests: theta, scenario 1, 4 channels, one-sided p = .009.', 'no evidence of a practice change; the earlier theta/alpha drop compared scenario 1 with scenario 6.'),
'## Deck slides\n\n',
md(['slide', 'old claim', 'new result', 'status'], [
['5', '3 resident cells pass Holm', 'same with mean of dB; 0 with ratio of means', 'needs your decision'],
['6-13', 'movement vs exit, scenes, brain-behaviour', 'not affected by these fixes', 'unchanged'],
['15', 'theta peak does not fall', 'theta peak exists in about 1/3 of Motor repetitions', 'changed (wording)'],
['17-18', 'theta results', '46% of TFR "theta" may be below 4 Hz (these slides use raw band power)', 'changed (wording)'],
['21-22', 'topographies', 'grasp row recomputed; same pattern', 'changed (figure)'],
['24-25', 'experts beta p = .001 and .003', 'p = .006 and .006 (15 and 13 ch); offset caveat resolved', 'changed (still significant)'],
['26', 'residents theta .031, alpha .008, no beta; exit theta .004, beta .023', 'theta .008, alpha .026, beta .010 (22 ch); exit theta .006, beta .048', 'changed'],
['27', 'offset would raise all bands; there is no beta cluster', 'there is a beta cluster', 'changed'],
['29', 'summary of cluster results', 'as slides 24-27; no correction over 6 tests', 'needs your decision (correction)'],
['30', 'test practice to match the earlier theta drop', 'that drop was across scenarios; within scenario 1 of 48', 'changed'],
])]
open(os.path.join(here, 'REPORT_MATLAB.md'), 'w').write(''.join(o))
print('ok')
