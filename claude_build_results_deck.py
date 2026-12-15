"""Results deck: movement-window analyses + the three 'reset' steps. Tables only plus figures made by the MATLAB scripts."""
src = open('/home/acatalano/Desktop/Intuitive/claude_build_atlas_v3.py').read()
exec(src.split('# =====================================================================================\n# 0  OPENING')[0])
MW = DS + 'Figures_%s_MovementWindow_end_4s/'
def fig(slide, path, x, y, w, h):
    if os.path.exists(path): pic(slide, path, x, y, w, h)
    else: tb(slide, x, y, w, 0.5, ['figure missing: ' + os.path.basename(path)], size=12, color=WARN, bold=True)

# ---------------- title
dark('Surgical suturing EEG: what the repetition-level analyses show',
     'Movement-window modulation, brain-behaviour mixed models, theta / aperiodic (FOOOF), phase-locked practice, scalp topographies and cluster tests of grasp, movement and exit. Residents (IR, 21) and experts (IE, 10, Task 2). Motor and Frontal, alpha 8-15 and beta 15-25 Hz (theta only where stated). Groups never compared with each other.')

# ---------------- rules
s = content('Scope', 'Rules applied to every test')
card(s, 0.6, 1.5, 6.0, 5.2, 'Fixed decisions', [
    'Two regions: Motor (channels 15 20 10 13 19 9), Frontal (4 5 6)',
    'Alpha 8-15, beta 15-25 Hz; theta 4-8 Hz only in steps 2 and 3',
    'No baseline normalisation; modulation = 10*log10(movement power / reference power), computed scene by scene',
    'Outliers: > 3 SD from the group mean per band (none found in any movement-window test)',
    'Wilcoxon signed-rank vs 0 (needs n >= 6), Holm correction within each family',
    'No direct experts-vs-residents comparison'], size=13)
card(s, 6.8, 1.5, 5.95, 5.2, 'Windows and point selection', [
    'Movement window = 4 s ending 0.5 s before the needle exit; reference windows = grasp +/- 0.5 s and exit +/- 0.5 s',
    'A suture point is used only if grasp -> exit >= 5 s and all three windows are valid',
    'Spectrum: FieldTrip mtmconvol, 0.2 s Hann, 2-40 Hz',
    'Subject mean per scene, then group statistics',
    ('Successful vs all repetitions is stated on every slide. Residents: successful = 3 last successes per scene (last3_successful_residents.csv). Experts: no success criterion, all 20 repetitions.', {'bold': True, 'color': WARN, 'size': 13, 'space': 4})], size=13)

# ---------------- overview of analyses
s = content('Overview', 'Every analysis: subjects, repetitions, and why that n', foot='Residents: 21 in the files (IR02, IR04-IR14, IR16-IR19, IR21-IR25). Experts: 10 (IE01-05, IE07-11).')
table(s, 0.4, 1.4, 12.5, [
    ['Analysis', 'Group', 'Subjects', 'Repetitions', 'Successful / all', 'Why this n'],
    ['Modulation vs 0, per scene', 'Residents', '9-21 per cell', '1051 points (successful)', 'Successful only', 'NR: some residents have no successful repetition in a scene (n = 13 in Sc3, 21 in Sc5)'],
    ['Across the 6 scenes (rmANOVA, Friedman)', 'Residents', '9 (successful), 21 (all)', '107 / 126 resident-scene cells', 'Both shown', 'Complete cases only: 9 residents have a successful repetition in all 6 scenes'],
    ['Across scenes, mixed model', 'Residents', '21', '107 / 126 cells', 'Both shown', 'Uses residents with missing scenes too'],
    ['Modulation vs 0, per repetition block', 'Experts', '10', '532 points', 'All 20 (no criterion)', 'Points with grasp -> exit < 5 s dropped (198 of 730)'],
    ['First 3 vs last 3', 'Experts', '10', 'first 3 / last 3 repetitions', 'All', 'Paired within expert'],
    ['Step 1 brain-behaviour', 'Residents', '21', '616 repetitions (682 had time)', 'ALL', 'Learning curve needs the not-yet-successful repetitions; >= 2 used points'],
    ['Step 1 brain-behaviour', 'Experts', '10', '162 repetitions (194 had time)', 'All', 'Same rules'],
    ['Step 2 theta / aperiodic', 'Residents', '21', '618 repetitions fitted', 'ALL', '>= 2 used points per repetition; median FOOOF R2 0.94'],
    ['Step 2 theta / aperiodic', 'Experts', '10', '165 repetitions fitted', 'All', 'Median FOOOF R2 0.95'],
    ['Step 3 phase-locked', 'Residents', '21', '528 repetitions; 1706 of 2617 points', 'ALL', 'Approach and passage each >= 1 s; no boundary inside'],
    ['Step 3 phase-locked', 'Experts', '10', '131 repetitions; 402 of 776 points', 'All', 'Same rules'],
    ['Topographies and cluster test', 'Residents', '21', '1048 points', 'Successful only', 'Same selection as the movement-window test; 3 of 1051 points lost at the edges of the new epochs'],
    ['Topographies and cluster test', 'Experts', '10', '531 points (of 532)', 'All 20', 'Same rules; paired cluster test needs all 10 experts'],
], colw=[2.7, 1.1, 1.6, 2.4, 1.5, 3.2], size=9, rowh=0.36)
tb(s, 0.4, 6.5, 12.5, 0.5, ['Steps 1-3 use ALL repetitions for residents: an exception to the "successful only" rule, needed because a practice curve cannot be built from the last 3 successes alone.'], size=10, color=WARN, bold=True)

# ---------------- residents points used
pts = '''IR02 9 10 0 11 10 3
IR04 10 12 7 11 12 11
IR05 6 10 0 9 10 10
IR06 9 11 12 12 12 11
IR07 10 11 0 9 7 0
IR08 12 0 0 10 11 12
IR09 8 6 0 11 8 11
IR10 0 0 0 0 9 11
IR11 11 12 10 11 12 11
IR12 8 11 0 8 11 10
IR13 12 12 11 12 11 12
IR14 10 5 0 10 8 8
IR16 11 12 12 12 8 12
IR17 7 5 3 8 6 8
IR18 0 12 11 11 11 12
IR19 9 11 11 0 12 0
IR21 12 12 12 12 12 12
IR22 6 10 8 10 8 10
IR23 12 11 11 10 7 11
IR24 0 4 5 10 10 12
IR25 0 0 6 7 10 7'''.split('\n')
rows = [['Resident', 'Sc1', 'Sc2', 'Sc3', 'Sc4', 'Sc5', 'Sc6']] + [l.split() for l in pts]
s = content('Residents · successful repetitions only', 'Suture points used per resident and scene',
            foot='0 = no successful repetition with all windows (NR) in that scene. Total 1051 points used; 173 dropped for grasp -> exit < 5 s.')
table(s, 0.6, 1.3, 6.2, rows, colw=[1.2] + [0.83] * 6, size=9, rowh=0.235)
card(s, 7.1, 1.4, 5.65, 5.3, 'Why n changes by scene', [
    'A scene is finished after 3 successful repetitions, so the successful-only set is small and uneven',
    'Residents with 0 points in a scene drop out of that scene\'s test: Sc1 n=17, Sc2 18, Sc3 13, Sc4 19, Sc5 21, Sc6 19',
    'Scene 3 is the hardest: most NR (8 residents)',
    'Only 9 residents have points in all 6 scenes, so the across-scene rmANOVA has n = 9',
    'IR10 has no successful repetition before scene 5'], size=13)

# ---------------- residents modulation tables
def modtable(title, foot, data):
    s = content('Residents · successful repetitions only · Wilcoxon vs 0, Holm over 48 tests', title, foot=foot)
    rows = [['ROI band'] + ['Sc%d' % i for i in range(1, 7)]]
    for k, v in data: rows.append([k] + v)
    table(s, 0.6, 1.5, 12.1, rows, colw=[1.9] + [1.7] * 6, size=13, rowh=0.6)
    return s
g = [('Motor alpha', ['0.44 [17] 0.167', '0.48 [18] 0.358', '0.51 [13] 0.103', '0.27 [19] 0.719', '0.55 [21] 0.037*', '0.57 [19] 0.034*']),
     ('Motor beta', ['0.39 [17] 0.189', '0.35 [18] 0.719', '0.23 [13] 1.000', '0.24 [19] 0.837', '0.38 [21] 0.604', '0.29 [19] 0.360']),
     ('Frontal alpha', ['0.55 [17] 0.336', '0.56 [18] 0.303', '0.88 [13] 0.103', '0.65 [19] 0.022*', '0.73 [21] 0.052', '0.73 [19] 0.055']),
     ('Frontal beta', ['0.43 [17] 0.052', '0.24 [18] 0.719', '0.29 [13] 1.000', '0.44 [19] 0.230', '0.48 [21] 0.336', '0.30 [19] 0.527'])]
s = modtable('Movement vs grasp window: positive in all 24 cells, 3 pass Holm', 'cell = mean dB [n residents] Holm p; * Holm < 0.05. Script: claude_Res_MovementWindow.m', g)
e = [('Motor alpha', ['0.18 [17] 1.000', '-0.03 [18] 1.000', '0.15 [13] 1.000', '-0.02 [19] 1.000', '-0.05 [21] 1.000', '0.09 [19] 1.000']),
     ('Motor beta', ['0.28 [17] 0.458', '0.07 [18] 1.000', '0.23 [13] 1.000', '0.08 [19] 1.000', '0.14 [21] 1.000', '0.06 [19] 1.000']),
     ('Frontal alpha', ['0.17 [17] 1.000', '0.11 [18] 1.000', '0.44 [13] 0.719', '0.02 [19] 1.000', '-0.02 [21] 1.000', '-0.01 [19] 1.000']),
     ('Frontal beta', ['0.54 [17] 0.213', '0.21 [18] 1.000', '0.27 [13] 1.000', '0.28 [19] 1.000', '0.14 [21] 1.000', '0.22 [19] 0.678'])]
s = modtable('Movement vs exit window: about 0, nothing passes Holm', 'cell = mean dB [n residents] Holm p. Script: claude_Res_MovementWindow.m', e)

s = content('Residents · figure', 'Modulation per scene (grasp reference)', foot='MATLAB: claude_Res_MovementWindow.m (Figures_IR_MovementWindow_end_4s/MW2_modulation_grasp.png)')
fig(s, (MW % 'IR') + 'MW2_modulation_grasp.png', 0.4, 1.3, 12.5, 5.6)

# ---------------- across scenes
s = content('Residents · difference across the 6 scenes', 'Across the 6 scenes: nothing in any test', foot='Holm over 8 families each. Mixed model: mod ~ Scene + (1 | Resident). Script: claude_Res_MovementWindow.m, blocks 4.1-4.2')
table(s, 0.6, 1.4, 12.1, [
    ['Reference', 'ROI band', 'Successful: n, F, rmANOVA Holm p', 'Successful: mixed F, Holm p (21 residents, 107 obs)', 'ALL reps: n, F, rmANOVA Holm p', 'ALL reps: mixed F, Holm p (21, 126 obs)'],
    ['grasp', 'Motor alpha', '9, 1.20, 1.000', '1.27, 1.000', '21, 1.44, 1.000', '1.51, 1.000'],
    ['grasp', 'Motor beta', '9, 0.72, 1.000', '0.36, 1.000', '21, 1.23, 1.000', '1.29, 1.000'],
    ['grasp', 'Frontal alpha', '9, 1.34, 1.000', '1.06, 1.000', '21, 0.80, 1.000', '0.84, 1.000'],
    ['grasp', 'Frontal beta', '9, 0.78, 1.000', '0.85, 1.000', '21, 0.85, 1.000', '0.89, 1.000'],
    ['exit', 'Motor alpha', '9, 1.43, 1.000', '0.63, 1.000', '21, 1.41, 1.000', '1.48, 1.000'],
    ['exit', 'Motor beta', '9, 2.55, 0.423', '0.96, 1.000', '21, 1.28, 1.000', '1.34, 1.000'],
    ['exit', 'Frontal alpha', '9, 2.86, 0.423', '1.35, 1.000', '21, 1.24, 1.000', '1.30, 1.000'],
    ['exit', 'Frontal beta', '9, 3.05, 0.423', '1.55, 1.000', '21, 1.24, 1.000', '1.14, 1.000'],
], colw=[1.1, 1.6, 2.4, 2.8, 2.2, 2.0], size=11, rowh=0.5)
tb(s, 0.6, 6.1, 12.1, 0.8, ['Friedman Holm p (successful, n = 9): 0.387-1.000 in all 8 families. The "all repetitions" columns use every resident (n = 21), so they are the better-powered check. Frontal beta scene effect from the older first/last analysis (Holm 0.028, mixed 0.0007) does not appear here.'], size=12, color=MUTED)

# ---------------- experts movement window
s = content('Experts · Task 2 · all 20 repetitions, no success criterion', 'Modulation vs 0 (Wilcoxon, Holm over 24 tests), n = 10 experts', foot='cell = mean dB [n] Holm p. 532 points used, 198 dropped for grasp -> exit < 5 s. Script: claude_Exp_MovementWindow.m')
table(s, 0.6, 1.4, 12.1, [
    ['Reference', 'ROI band', 'All 20 reps', 'First 3 reps', 'Last 3 reps'],
    ['grasp', 'Motor alpha', '0.25 [10] 0.594', '0.23 [10] 1.000', '0.27 [10] 1.000'],
    ['grasp', 'Motor beta', '0.29 [10] 0.215', '0.17 [10] 1.000', '0.46 [10] 0.732'],
    ['grasp', 'Frontal alpha', '0.37 [10] 0.260', '0.32 [10] 1.000', '0.44 [10] 1.000'],
    ['grasp', 'Frontal beta', '0.29 [10] 0.215', '0.36 [10] 0.732', '0.40 [10] 1.000'],
    ['exit', 'Motor alpha', '0.15 [10] 1.000', '0.31 [10] 1.000', '0.30 [10] 1.000'],
    ['exit', 'Motor beta', '0.22 [10] 0.215', '0.28 [10] 0.732', '0.29 [10] 0.352'],
    ['exit', 'Frontal alpha', '0.26 [10] 0.465', '0.41 [10] 1.000', '0.41 [10] 1.000'],
    [('exit', None), ('Frontal beta', None), ('0.42 [10] 0.047*', WARN), '0.37 [10] 0.732', '0.58 [10] 0.090'],
], colw=[1.4, 2.1, 2.9, 2.85, 2.85], size=12, rowh=0.5)
tb(s, 0.6, 6.1, 12.1, 0.8, ['Points per expert (all / first 3 / last 3): IE01 48/8/6, IE02 71/11/9, IE03 65/10/11, IE04 47/8/8, IE05 72/11/11, IE07 37/4/5, IE08 34/9/4, IE09 61/12/10, IE10 44/9/5, IE11 53/9/5. The only nominal result (Frontal beta vs exit, Holm 0.047) is fragile.'], size=12, color=MUTED)

s = content('Experts · Task 2 · all repetitions', 'Last 3 minus first 3: no change', foot='n = 10. Paired Wilcoxon and paired t, Holm over 8 families; all Holm p = 1.000. Script: claude_Exp_MovementWindow.m, block 4.1')
table(s, 0.6, 1.5, 7.0, [
    ['Reference', 'ROI band', 'last - first (dB)', 'Holm p'],
    ['grasp', 'Motor alpha', '0.03', '1.000'], ['grasp', 'Motor beta', '0.29', '1.000'],
    ['grasp', 'Frontal alpha', '0.12', '1.000'], ['grasp', 'Frontal beta', '0.05', '1.000'],
    ['exit', 'Motor alpha', '-0.01', '1.000'], ['exit', 'Motor beta', '0.01', '1.000'],
    ['exit', 'Frontal alpha', '0.00', '1.000'], ['exit', 'Frontal beta', '0.21', '1.000'],
], colw=[1.5, 2.0, 2.0, 1.5], size=12, rowh=0.5)
fig(s, (MW % 'IE') + 'MW2_modulation_grasp.png', 7.8, 1.4, 5.1, 2.6)
fig(s, (MW % 'IE') + 'MW2_modulation_exit.png', 7.8, 4.1, 5.1, 2.6)

# ---------------- step 1
def bbslides(grp, nrows, nobs, nlev, tabs, foot):
    s = content('Step 1 · brain-behaviour mixed models · ALL repetitions', '%s: no coupling with speed%s or repetition number' % (grp, ', score' if grp == 'Residents' else ''), foot=foot)
    hdr = ['ROI band, reference'] + tabs[0]
    rows = [hdr] + tabs[1]
    table(s, 0.6, 1.45, 8.3, rows, colw=[2.5] + [5.8 / len(tabs[0])] * len(tabs[0]), size=11, rowh=0.44)
    card(s, 9.1, 1.45, 3.65, 5.3, 'Details', [
        '%s; %s' % (nrows, nobs), nlev,
        'Models: A speed (zTime = log time vs own mean in scene), %sC practice (zRep)' % ('B score (zScore), ' if grp == 'Residents' else ''),
        'Random intercept + random slope per person; falls back to intercept if no convergence',
        'ALL Holm p = 1.000 (over %d tests)' % (24 if grp == 'Residents' else 16)], size=12)
    return s
bbslides('Residents', '616 repetitions from 21 residents', 'time known for 682 repetitions', 'All repetitions (successful or not)',
         (['A speed', 'B score', 'C practice'], [
          ['Motor alpha, grasp', '+0.023', '+0.001', '-0.021'], ['Motor alpha, exit', '-0.046', '+0.005', '-0.000'],
          ['Motor beta, grasp', '+0.116', '-0.003', '-0.004'], ['Motor beta, exit', '-0.040', '+0.000', '-0.004'],
          ['Frontal alpha, grasp', '-0.080', '+0.002', '-0.027'], ['Frontal alpha, exit', '-0.010', '-0.003', '-0.006'],
          ['Frontal beta, grasp', '+0.175', '-0.005', '-0.002'], ['Frontal beta, exit', '+0.016', '-0.004', '-0.002']]),
         'slope = dB per unit (A: 0.1 log-time, B: score point, C: repetition). Per-person slopes split 7-14 positive vs negative, sign test p >= 0.19 (not corrected).')
bbslides('Experts', '162 repetitions from 10 experts', 'time known for 194 repetitions', 'All 20 repetitions',
         (['A speed', 'C practice'], [
          ['Motor alpha, grasp', '+0.194', '+0.010'], ['Motor alpha, exit', '+0.103', '-0.007'],
          ['Motor beta, grasp', '+0.069', '+0.013'], ['Motor beta, exit', '-0.088', '+0.005'],
          ['Frontal alpha, grasp', '+0.278', '+0.000'], ['Frontal alpha, exit', '+0.266', '-0.013'],
          ['Frontal beta, grasp', '+0.163', '+0.001'], ['Frontal beta, exit', '+0.056', '+0.000']]),
         'No score model for experts (no score). Per-person slopes split 3-7 positive vs negative, sign test p >= 0.34 (not corrected). The 5 s minimum shortens the speed range.')
s = content('Step 1 · figure', 'Per-person slopes (grey dot = one person, colour = mean +/- SEM)', foot='MATLAB: claude_BrainBehaviour_mixed.m  (Figures_IR_BrainBehaviour, Figures_IE_BrainBehaviour)')
fig(s, DS + 'Figures_IR_BrainBehaviour/BB2_practice_slopes.png', 0.3, 1.3, 6.3, 5.6)
fig(s, DS + 'Figures_IE_BrainBehaviour/BB2_practice_slopes.png', 6.75, 1.3, 6.3, 5.6)

# ---------------- step 2
s = content('Step 2 · theta and aperiodic (FOOOF) · ALL repetitions', 'Residents: no practice effect in any of the 6 measures', foot='618 repetitions from 21 residents, >= 2 points per repetition, median R2 0.94. FOOOF 3-35 Hz, width 1-12 Hz, 4 peaks, fixed. Script: claude_ThetaAperiodic.m')
table(s, 0.6, 1.4, 12.1, [
    ['Model / ROI', 'exponent', 'offset', 'raw theta', 'flat theta', 'flat alpha', 'flat beta'],
    ['C practice, Motor', '-0.006', '-0.007', '-0.003', '+0.000', '+0.001', '+0.001'],
    ['C practice, Frontal', '-0.002', '-0.003', '-0.003', '-0.000', '+0.001', '+0.002'],
    ['D session, Motor', '-0.004', '-0.004', '-0.002', '+0.000', '+0.007', '+0.004'],
    ['D session, Frontal', '-0.008', '-0.009', '+0.000', '+0.002', '+0.003', '+0.000'],
], colw=[2.8, 1.5, 1.5, 1.6, 1.6, 1.55, 1.55], size=13, rowh=0.6)
tb(s, 0.6, 4.6, 12.1, 1.5, ['All Holm p = 1.000 (Holm over 24 tests: 2 models x 2 ROI x 6 measures).', 'C = slope per repetition within scene (Scene fixed); D = slope per 10 repetitions across the session. Mixed model with random intercept and slope per resident.'], size=13, color=MUTED)
s = content('Step 2 · theta and aperiodic (FOOOF) · all 20 repetitions', 'Experts: raw Motor theta falls, but the theta peak does not', foot='165 repetitions from 10 experts, median R2 0.95. Slope per repetition (C) or per 10 repetitions (D); Holm p over 24 tests. Script: claude_ThetaAperiodic.m')
W_ = WARN
table(s, 0.6, 1.4, 12.1, [
    ['Model / ROI', 'exponent', 'offset', 'raw theta', 'flat theta', 'flat alpha', 'flat beta'],
    ['C practice, Motor', '-0.005 p=0.583', '-0.008 p=0.171', ('-0.004 p=0.002*', W_), '-0.001 p=1.000', '+0.001 p=1.000', '+0.001 p=0.303'],
    ['C practice, Frontal', '-0.007 p=0.290', '-0.010 p=0.103', '-0.004 p=0.634', '+0.001 p=1.000', '+0.001 p=1.000', '+0.001 p=0.780'],
    ['D session, Motor', '-0.059 p=0.692', '-0.089 p=0.204', ('-0.050 p=0.003*', W_), '-0.007 p=1.000', '+0.017 p=1.000', '+0.018 p=0.289'],
    ['D session, Frontal', '-0.075 p=0.338', '-0.115 p=0.138', '-0.048 p=0.634', '+0.004 p=1.000', '+0.014 p=1.000', '+0.017 p=0.717'],
], colw=[2.1, 1.7, 1.7, 1.7, 1.65, 1.65, 1.6], size=11, rowh=0.6)
card(s, 0.6, 4.6, 12.1, 2.1, 'Reading', [
    'Raw theta falls but the 1/f-corrected theta does not: the spectrum shifts lower as a whole, it is not a change in a theta rhythm',
    'Offset and exponent also drift down (not significant). Possible causes: arousal / effort, electrode contact, less movement artefact as experts speed up. The data cannot separate them'], size=13)
s = content('Step 2 · figure', 'Spectra and slopes', foot='MATLAB: claude_ThetaAperiodic.m')
fig(s, DS + 'Figures_IR_ThetaAperiodic/TA2_slopes.png', 0.3, 1.3, 6.3, 5.6)
fig(s, DS + 'Figures_IE_ThetaAperiodic/TA2_slopes.png', 6.75, 1.3, 6.3, 5.6)

# ---------------- step 3
def pl(grp, foot, rawC, rawD, note):
    s = content('Step 3 · phase-locked to the needle entry · ALL repetitions', grp, foot=foot)
    rows = [['Phase / ROI', 'C theta', 'C alpha', 'C beta', 'D theta', 'D alpha', 'D beta']]
    for k, c, d in zip(['approach Motor', 'approach Frontal', 'entry Motor', 'entry Frontal', 'passage Motor', 'passage Frontal', 'exit Motor', 'exit Frontal'], rawC, rawD):
        rows.append([k] + c + d)
    table(s, 0.6, 1.4, 12.1, rows, colw=[2.3] + [1.633] * 6, size=11, rowh=0.42)
    tb(s, 0.6, 5.3, 12.1, 1.6, [note], size=12, color=MUTED)
    return s
Cr = [['+0.000','-0.002','+0.002'],['-0.007 (p=.19)','-0.003','+0.000'],['-0.005','-0.000','-0.001'],['-0.006','+0.001','-0.003'],['-0.002','+0.001','+0.001'],['+0.001','+0.001','-0.001'],['-0.004','+0.002','+0.002'],['-0.002','+0.006','-0.003']]
Dr = [['-0.019 (p=.63)','-0.000','-0.005'],[('-0.030 p=0.012*', WARN),'+0.002','-0.004'],['-0.012','-0.003','+0.004'],['-0.017','-0.002','-0.007'],['-0.011','+0.011','+0.005'],['-0.011','+0.002','+0.005'],['-0.012','+0.019 (p=.44)','+0.008'],['-0.017','+0.021 (p=.58)','+0.011']]
pl('Residents: one raw test passes, not specific to a phase', '528 repetitions from 21 residents; 1706 of 2617 points used. RAW log10 band power; Holm over 24 tests per table; unlisted p = 1.000. Script: claude_PhaseLocked_practice.m', Cr, Dr,
   'Raw frontal theta in the approach phase falls across the session (Holm 0.012). Theta falls in every phase, so it is a general drift. REL (phase minus the mean of the 4 phases): smallest Holm p = 0.219, so the approach phase is not special. Points need grasp -> entry >= 2 s and entry -> exit >= 2 s.')
Ce = [['-0.001','-0.000','+0.001'],['+0.001','-0.000','+0.000'],['-0.004','+0.003','-0.001'],['-0.005','-0.002','-0.002'],['-0.004 (p=.16)','-0.001','-0.000'],['-0.003','-0.002','-0.001'],['-0.003','+0.003','+0.001'],['-0.005','+0.003','-0.001']]
De = [['-0.013','-0.007','+0.006'],['+0.014','-0.005','+0.005'],['-0.046','+0.030','-0.019'],['-0.064','-0.023','-0.016'],['-0.053 (p=.12)','-0.022','-0.004'],['-0.045','-0.028','-0.007'],['-0.032','+0.035','+0.008'],['-0.064','+0.035','-0.015']]
pl('Experts: nothing passes', '131 repetitions from 10 experts; 402 of 776 points used. RAW log10 band power; Holm over 24 tests per table; unlisted p = 1.000. Script: claude_PhaseLocked_practice.m', Ce, De,
   'Smallest Holm p = 0.119 (Motor theta in the passage phase, D). Theta falls in nearly every phase: the same broadband drift as in step 2, not phase-specific. REL: all Holm p = 1.000.')
s = content('Step 3 · figure', 'Slopes per phase (RAW)', foot='MATLAB: claude_PhaseLocked_practice.m')
fig(s, DS + 'Figures_IR_PhaseLocked/PL1_slopes_raw.png', 0.3, 1.3, 6.3, 5.6)
fig(s, DS + 'Figures_IE_PhaseLocked/PL1_slopes_raw.png', 6.75, 1.3, 6.3, 5.6)


# ---------------- topographies and cluster tests
TP = DS + 'Figures_%s_Topo/'
s = content('Topographies', 'Where is the activation in the three moments? Method',
            foot='MATLAB: claude_Topo_activation_norm.m. Saved: DataStructures/Topo_TFR/ (one TFR file per subject), Topo_norm_<GROUP>.mat (band values per slot and channel)')
card(s, 0.6, 1.5, 6.0, 5.3, 'Windows and data sources', [
    'Grasp [grasp -0.5, +0.5 s]: read from the normalised grasp TFR already saved (IR_norm_grasp.mat, Task2_norm_grasp_allExp.mat)',
    'Exit [exit -0.5, +0.5 s]: new epoch -0.7 to +0.7 s cut from the exit events dataset, TFR as in the pipeline (hann, 0.2 s, 2-40 Hz)',
    'Movement [exit -4.5, exit -0.5 s]: new epoch -4.7 to +0.7 s (the exit event must be inside to find the slot), TFR over -4.5 to -0.55 s',
    'Total-power normalisation (pow - m) / m, one m per subject for the exit and movement epochs; the grasp TFR keeps its own saved m',
    'Band = mean over its frequencies, after the normalisation: theta 4-8, alpha 8-15, beta 15-25 Hz'], size=12)
card(s, 6.8, 1.5, 5.95, 5.3, 'Subjects, repetitions, scale', [
    'Residents: 21, SUCCESSFUL repetitions only, 1048 points (value = mean over points per scene, then over scenes)',
    'Experts (Task 2): 10, ALL 20 repetitions, 531 points',
    'A point needs the three windows valid and grasp -> exit >= 5 s; 3 SD rule per band (no subject removed)',
    'Map = mean over subjects per channel; topoplot, jet; one colour scale per band, shared by grasp, movement and exit',
    'The TFRs are saved, so bands, windows or figures can be changed without recomputing'], size=12)

s = content('Topographies · experts', 'Experts: grasp, movement, exit (n = 10, all 20 reps)', foot='MATLAB: claude_Topo_activation_norm.m (GROUP = IE): Figures_IE_Topo/Topo_norm_IE.png')
fig(s, TP % 'IE' + 'Topo_norm_IE.png', 2.6, 1.25, 8.1, 5.7)
s = content('Topographies · residents', 'Residents: grasp, movement, exit (n = 21, successful reps)', foot='MATLAB: claude_Topo_activation_norm.m (GROUP = IR): Figures_IR_Topo/Topo_norm_IR.png')
fig(s, TP % 'IR' + 'Topo_norm_IR.png', 2.6, 1.25, 8.1, 5.7)
s = content('Topographies · visual comparison only', 'What can and cannot be read from the maps')
card(s, 0.6, 1.5, 6.0, 5.2, 'What is visible', [
    'Experts: centro-midline hot spot in theta and alpha, high power over the back of the head in alpha and beta, low power over the right centro-parietal area',
    'Residents: same kind of pattern, with the posterior alpha and beta hot spot shifted to the right-posterior side and a central theta hot spot',
    'In both groups grasp, movement and exit look practically the same: the spatial pattern does not change from one moment to the next',
    'Each group is shown on its own; the groups are not compared with each other'], size=12)
card(s, 6.8, 1.5, 5.95, 5.2, 'Limits (no statistics on these maps)', [
    'The maps are only a visual comparison: no test was applied, so a visible or invisible difference between moments says nothing about significance',
    'The fixed spatial pattern (each subject normalised by one overall mean, not per channel) hides small differences between moments',
    'One colour scale per band: size is comparable between moments of a band, not between bands',
    'The differences between moments are tested channel by channel in the cluster tests on the next slides'], size=12)

s = content('Experts · cluster test', 'Movement vs grasp / exit: beta higher in movement',
            foot='MATLAB: claude_Exp_Cluster_MoveGraspExit.m. n = 10 experts, all 20 repetitions, 531 points. Paired t, cluster over neighbouring channels (distance 1, >= 2), clusteralpha 0.05, maxsum, 1000 permutations, two-sided')
fig(s, TP % 'IE' + 'Exp_Cluster_MoveGraspExit.png', 0.3, 1.3, 7.8, 5.6)
table(s, 8.3, 1.5, 4.5, [
    ['Comparison', 'Band', 'Cluster p', 'max t'],
    ['Movement vs grasp', 'Theta', 'none', '2.90'],
    ['', 'Alpha', 'none', '3.86'],
    [('', None), ('Beta', None), ('0.001', WARN), ('6.14', None)],
    ['Movement vs exit', 'Theta', 'none', '3.51'],
    ['', 'Alpha', 'none', '2.30'],
    [('', None), ('Beta', None), ('0.003', WARN), ('5.27', None)],
], colw=[1.7, 0.8, 1.0, 1.0], size=11, rowh=0.42)
tb(s, 8.3, 4.6, 4.5, 2.3, ['Beta power is higher in the 4 s movement window than in the grasp window (widespread, 0.001) and than in the exit window (frontal and right posterior, 0.003). Theta and alpha: no cluster. Positive t = movement > other.'], size=12, color=MUTED)

s = content('Experts · cluster test', 'How far to trust the beta result')
card(s, 0.6, 1.5, 6.0, 5.2, 'Movement vs exit: the cleaner comparison', [
    'Movement and exit come from the same TFR and share one normalisation constant m',
    'Beta is higher in movement than exit (p = 0.003), frontal and right posterior channels',
    'Theta and alpha: no cluster'], size=13)
card(s, 6.8, 1.5, 5.95, 5.2, 'Movement vs grasp: needs care', [
    'The grasp TFR is normalised with its own saved m, the other two with a shared m: a uniform offset between the columns is possible',
    'The beta effect is widespread (almost all channels positive), which is what an offset would also produce; the absence of a theta cluster argues against an offset alone',
    'The 4 s window averages a longer time than the 1 s windows',
    'Only 10 experts'], size=13)


s = content('Residents · cluster test', 'Movement vs grasp / exit: frontal theta, alpha; beta',
            foot='MATLAB: claude_Res_Cluster_MoveGraspExit.m. n = 21 residents, SUCCESSFUL repetitions only, 1048 points. Same test settings as for the experts (paired t, cluster, 1000 permutations, two-sided)')
fig(s, TP % 'IR' + 'Res_Cluster_MoveGraspExit.png', 0.3, 1.3, 7.8, 5.6)
table(s, 8.3, 1.5, 4.5, [
    ['Comparison', 'Band', 'Cluster p', 'Channels'],
    ['Movement vs grasp', 'Theta', ('0.031', WARN), '4, movement >'],
    ['', 'Alpha', ('0.008', WARN), '8, movement >'],
    ['', 'Beta', 'none', '-'],
    ['Movement vs exit', 'Theta', ('0.004', WARN), '13, movement <'],
    ['', 'Alpha', 'none', '-'],
    ['', 'Beta', ('0.023', WARN), '3, movement >'],
], colw=[1.6, 0.8, 0.9, 1.2], size=11, rowh=0.42)
tb(s, 8.3, 4.6, 4.5, 2.3, ['Positive t = more power in the movement window. Movement vs grasp: frontal theta and alpha higher in movement; no beta cluster. Movement vs exit: theta LOWER in movement over frontal, central and left channels; beta higher over a few right-central channels.'], size=12, color=MUTED)

s = content('Residents · cluster test', 'How far to trust the residents result')
card(s, 0.6, 1.5, 6.0, 5.2, 'Movement vs exit: the cleaner comparison', [
    'Movement and exit share one normalisation constant m',
    'Theta is lower in movement than in exit (13 channels, p = 0.004); beta is higher in 3 right-central channels (p = 0.023)',
    'Alpha: no cluster'], size=13)
card(s, 6.8, 1.5, 5.95, 5.2, 'Movement vs grasp: needs care', [
    'The grasp TFR keeps its own saved m, so a uniform offset between grasp and the other two is possible',
    'An offset would give positive t in all bands and over the whole scalp; here the clusters are frontal (theta, alpha) and there is no beta cluster, so an offset alone does not explain them',
    'Successful repetitions only: n = 21 residents, 1048 points',
    'Frontal theta and alpha higher in movement than in grasp; the maps do not show where the movement itself comes from'], size=13)

# ---------------- behaviour + summary
s = content('Behaviour', 'Execution time falls in both groups, accuracy does not')
card(s, 0.6, 1.5, 12.1, 2.2, None, ['Experts: about 104 s down to about 55 s by repetition 4; about 36% drop between first 3 and last 3 repetitions', 'Residents: about 120 s down to 94 s', 'Accuracy / score: no change in either group'], size=15)
s = content('Summary', 'What we found and what we did not')
card(s, 0.6, 1.4, 6.0, 5.4, 'Found', [
    'Residents: modulation vs grasp positive in all 24 cells (0.2-0.9 dB); 3 cells pass Holm (Motor alpha Sc5, Sc6; Frontal alpha Sc4)',
    'Experts: only nominal result is Frontal beta vs exit over all 20 reps (Holm 0.047), fragile',
    'Experts: Motor raw theta falls over repetitions (Holm 0.002 / 0.003) while the theta peak does not: broadband shift',
    'Residents: raw frontal theta in approach falls over the session (Holm 0.012); not phase-specific',
    'Experts, cluster test: beta power is higher in the movement window than in grasp (p = 0.001) and than in exit (p = 0.003); no theta or alpha cluster',
    'Residents, cluster test: frontal theta (0.031) and alpha (0.008) higher in movement than in grasp; theta lower in movement than in exit (0.004), beta higher in 3 right-central channels (0.023)'], size=11)
card(s, 6.75, 1.4, 6.0, 5.4, 'Not found', [
    'No scene effect in residents (rmANOVA, Friedman, mixed model; successful and all repetitions)',
    'No first-vs-last change in experts',
    'No coupling of movement-window modulation with speed, score or repetition (all Holm p = 1.0, both groups)',
    'No practice effect in the aperiodic measures in residents',
    'No phase-locked practice effect in either group',
    'Topographies (visual comparison, no test): grasp, movement and exit look the same in both groups; the scalp pattern is fixed per recording',
    'Caveat: Steps 1-3 use ALL repetitions; the 5 s and 2 s minima remove many points; session position is confounded with fatigue'], size=12)
s = content('Open', 'Possible next analyses')
card(s, 0.6, 1.5, 12.1, 4.5, None, ['Cluster test of practice (first 3 vs last 3 repetitions) in the movement window, to match the earlier theta drop', 'Check the frontal theta fall in the whole-repetition spectrum', 'Do residents with bigger performance gains drift more?', 'Rest EEG before and after the task (no fatigue confound from movement)', 'Left / right motor split (channels [15 20 10] are right, [13 19 9] left)', 'Compare these numbers cell by cell with the earlier ERD/ERS plots'], size=16)

prs.save('/home/acatalano/Desktop/Intuitive/EEG_results_deck.pptx')
print('saved', len(prs.slides._sldIdLst), 'slides')
