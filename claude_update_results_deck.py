# Adds the 14-December considerations to EEG_results_deck.pptx: banners on affected slides + new slides at the end.
# Reads the backup in old/ so it can be run again. All figures are the MATLAB ones.
from pptx import Presentation
import csv, os, shutil

ROOT = '/home/acatalano/Desktop/Intuitive/'
src = open(ROOT + 'claude_build_atlas_v3.py').read()
exec(src.split('# 0  OPENING')[0])

DECK = ROOT + 'EEG_results_deck.pptx'
BACK = ROOT + 'old/EEG_results_deck_before_checks.pptx'
if not os.path.exists(BACK):
    shutil.copy2(DECK, BACK)
prs = Presentation(BACK)
BLANK = prs.slide_layouts[6]
F = ROOT + 'checks_matlab/figs/'
FL = ROOT + 'DataStructures/Figures_IR_ClusterFirstLast_avgref_perScenario/'
first = len(prs.slides) + 1                       # number of the first new slide
n = lambda k: first + k - 1                       # k-th new slide (1 = divider)

banners = {
    5:  f'Check (14 Dec): the 3 starred cells depend on the averaging rule, see slide {n(10)}',
    15: f'Check (14 Dec): most Motor repetitions have no theta peak, see slide {n(9)}',
    17: f'Check (14 Dec): read "theta" as low-frequency power, see slide {n(8)}',
    18: f'Check (14 Dec): read "theta" as low-frequency power, see slide {n(8)}',
    21: f'Check (14 Dec): grasp column used another normalisation constant, corrected maps on slide {n(7)}',
    22: f'Check (14 Dec): grasp column used another normalisation constant, corrected maps on slide {n(7)}',
    24: f'OUTDATED p-values (one-sided, grasp not corrected): see slides {n(4)} and {n(6)}',
    25: f'OUTDATED: the normalisation caveat is now fixed, see slides {n(3)}-{n(6)}',
    26: f'OUTDATED: residents do have a beta cluster, see slides {n(4)}-{n(5)}',
    27: f'OUTDATED: the offset argument is wrong, see slides {n(3)}-{n(5)}',
    29: f'Cluster lines are outdated, see slide {n(13)}',
    30: f'The "earlier theta drop" compared scenario 1 with scenario 6, see slide {n(12)}',
}
for k, text in banners.items():
    tb(prs.slides[k - 1], 0.6, 0.04, 12.1, 0.28, [text], size=12, color=WARN, bold=True)

dark('New considerations (14 December)',
     'What the checks changed, with the script and file each point comes from. Full report: checks_matlab/REPORT_MATLAB.md')

# 1 sources
s = content('Where they come from', 'Six considerations and their sources')
table(s, 0.6, 1.5, 12.1, [
    ['Consideration', 'How it came up', 'Script (checks_matlab/)', 'Slide'],
    ['Grasp used another normalisation constant', 'audit check 1 (checks/REPORT.md)', 'claude_A0_check_m_v2.m, *_Cluster_*_v2.m', f'{n(3)}-{n(7)}'],
    ['Cluster p-values were one-sided', 'audit check 8: cfg.correcttail not set', '*_Cluster_*_v2.m', f'{n(4)}'],
    ['0.2 s window mixes neighbouring bands', 'audit check 2', 'claude_B_resolution_v2.m', f'{n(8)}-{n(9)}'],
    ['Averaging rule changes what is significant', 'audit check 6', 'claude_C_averaging_v2.m', f'{n(10)}'],
    ['Do residents split into groups?', 'audit check 7', 'claude_D_slopes_v2.m', f'{n(11)}'],
    ['First vs last was across scenarios', 'your remark on the atlas', 'Task_Res_ClusterFirstLast.m (now per scenario)', f'{n(12)}'],
], colw=[4.0, 3.5, 3.6, 1.0], size=12, rowh=0.55)

# 2 (n3) normalisation
s = content('Normalisation · check 1', 'Grasp was not on the same scale as movement and exit',
            'claude_A0_check_m_v2.m: recomputed grasp TFR equals the saved one exactly, for all 31 people')
pic(s, F + 'A1_m_ratio.png', 0.6, 1.4, 8.6, 5.4)
card(s, 9.4, 1.5, 3.35, 5.2, 'What it means', [
    'Grasp was normalised with the mean of its own TFR; movement and exit with a shared one',
    'Residents: ratio 0.86-1.17, mean 0.97, so grasp was mostly inflated',
    'This hid movement > grasp',
    'Fix: (grasp + 1) x m_grasp / m_shared - 1'], size=13)

# 3 (n4) table
s = content('Cluster tests · corrected', 'One normalisation constant, two-sided p',
            'claude_Res/Exp_Cluster_MoveGraspExit_v2.m and claude_A_figures_v2.m · cluster distance 1, 1000 permutations, 10000 as a stability check')
rows = [['Group', 'Comparison', 'Band', 'Before (one-sided)', 'Now, 1000 perm.', '10000 perm.', 'Below .05/6']]
for r in csv.DictReader(open(ROOT + 'checks_matlab/tableA_clusters.csv')):
    fmt = lambda p, c: 'none' if float(p) == 1 else f'{float(p):.4f} ({c} ch)'
    if float(r['old_p_onesided']) == 1 and float(r['new_p_1000']) == 1:
        continue
    rows.append([r['group'], r['comparison'], r['band'], fmt(r['old_p_onesided'], r['old_nch']), fmt(r['new_p_1000'], r['new_nch']),
                 f"{float(r['new_p_10000']):.4f}", 'yes' if r['bonf_10000'] == '1' else 'no'])
table(s, 0.6, 1.5, 12.1, rows, colw=[1.4, 2.7, 0.9, 2.1, 2.1, 1.4, 1.5], size=12, rowh=0.42)
tb(s, 0.6, 5.2, 12.1, 1.5, [
    'Comparisons not listed had no cluster before or after. Residents\' theta (.0084) sits on the .05/6 line (.0083): borderline.',
    'Your _sharedM residents run used neighbour distance 2 instead of 1: theta .014, alpha .024, beta .004; movement minus exit theta .006, beta .058. Keep distance 1 unless you choose otherwise.'], size=13)

# 4 (n5) residents maps
s = content('Residents · before and after', 'Cluster maps: theta, alpha, beta', 'claude_A_figures_v2.m · top row before, bottom row after · large circles = cluster channels')
for i, b in enumerate(['Theta', 'Alpha', 'Beta']):
    pic(s, F + f'A2_Residents_{b}.png', 0.3 + 4.25 * i, 1.4, 4.2, 4.6)
tb(s, 0.6, 6.15, 12.1, 0.7, ['Movement vs grasp: theta grows from 4 to 13 channels, alpha stays frontal, beta appears on 22 channels. Movement vs exit: almost unchanged.'], size=13)

# 5 (n6) experts maps
s = content('Experts · before and after', 'Cluster maps: theta, alpha, beta', 'claude_A_figures_v2.m · top row before, bottom row after · large circles = cluster channels')
for i, b in enumerate(['Theta', 'Alpha', 'Beta']):
    pic(s, F + f'A2_Experts_{b}.png', 0.3 + 4.25 * i, 1.4, 4.2, 4.6)
tb(s, 0.6, 6.15, 12.1, 0.7, ['Theta and alpha: no cluster before or after, for movement vs grasp and vs exit. Beta holds: p .001 (18 ch) becomes .006 (15 ch) vs grasp; .003 becomes .006 (13 ch) vs exit. Both survive .05/6.'], size=13)

# 6 (n7) topographies
s = content('Topographies · corrected', 'Same spatial pattern after the fix', 'claude_A_figures_v2.m · figs/A3_topography_*.png · first row = grasp as before, second row = corrected')
pic(s, F + 'A3_topography_Residents.png', 0.6, 1.3, 6.0, 5.65)
pic(s, F + 'A3_topography_Experts.png', 6.75, 1.3, 6.0, 5.65)

# 7 (n8) resolution
s = content('Frequency resolution · check 2', 'The 0.2 s window cannot separate theta from alpha', 'claude_B_resolution_v2.m (real mtmconvol settings)')
pic(s, F + 'B1_hann_response.png', 0.4, 1.4, 6.3, 3.9)
pic(s, F + 'B2_band_leakage.png', 6.85, 1.4, 6.1, 3.9)
tb(s, 0.6, 5.55, 12.1, 1.3, [
    'About 46% of what is called theta can come from below 4 Hz and 14% from alpha (assuming power falls as 1/f).',
    'Concerns the TFR results (cluster tests, topographies). Say "low-frequency power", or use longer windows if theta has to be separated.'], size=14)

# 8 (n9) theta peak
s = content('Theta peak · check 2', 'A theta peak exists in only part of the repetitions', 'claude_B_resolution_v2.m · FOOOF on the saved movement-window spectra (2 s Welch)')
pic(s, F + 'B3_theta_peak.png', 0.6, 1.4, 7.6, 5.4)
card(s, 8.5, 1.5, 4.25, 5.2, 'What it means', [
    'Motor: peak in about 1 repetition in 3, in both groups',
    'So "raw theta falls but the theta peak does not" is too strong',
    'Safer: "1/f-corrected theta-band power does not change"'], size=14)

# 9 (n10) averaging
s = content('Averaging rule · check 6', 'Residents\' 3 significant cells depend on how points are averaged', 'claude_C_averaging_v2.m · checks_matlab/tableC_averaging.csv · successful repetitions only')
pic(s, F + 'C1_Residents_vs_grasp.png', 0.6, 1.35, 12.1, 3.9)
tb(s, 0.6, 5.4, 12.1, 1.5, [
    'Mean of dB per point (used now): 3 cells pass Holm over 48 tests. 10*log10 of the ratio of mean powers: 0 cells. All 24 cells stay positive either way.',
    'Experts: Frontal beta vs exit passes with both (p = .047).',
    'Decide which rule you report, and say it on the slide.'], size=14)

# 10 (n11) slopes
s = content('Residents one by one · check 7', 'Slopes over practice sit around zero, without subgroups', 'claude_D_slopes_v2.m · same 616 repetitions as the brain-behaviour mixed model')
pic(s, F + 'D1_slopes.png', 0.6, 1.35, 12.1, 5.55)

# 11 (n12) first vs last per scenario
s = content('Residents · practice inside each scenario', 'First vs last repetition: 1 cluster in 48 tests', 'Task_Res_ClusterFirstLast.m (per scenario) · needle exit; grasp had no cluster')
pic(s, FL + 'IR_ClusterFirstLast_exit_perScenario_avgref.png', 0.6, 1.35, 8.8, 5.55)
card(s, 9.55, 1.5, 3.2, 5.2, 'What it means', [
    'Only theta in scenario 1: 4 channels, one-sided p = .009',
    'With 48 tests this is not evidence of a practice change',
    'The earlier theta/alpha drop compared scenario 1 with scenario 6',
    'N = 21 (20 in scenario 3)'], size=13)

# 12 (n13) summary
s = content('Summary after the checks', 'What to say now, and what you still have to decide')
card(s, 0.6, 1.5, 6.0, 5.3, 'What to say', [
    'Residents: more beta (22 ch) in movement than at grasp; more low-frequency and alpha power too (weaker)',
    'Residents: less low-frequency power in movement than at exit (borderline after .05/6)',
    'Experts: more beta in movement than at grasp and at exit',
    'These compare moments of a stitch: activation, not learning',
    'No clear practice effect in residents within scenario'], size=14)
card(s, 6.8, 1.5, 5.95, 5.3, 'Your decisions', [
    'Correct over the 6 cluster tests per group (.05/6) or not',
    'Averaging rule for the movement-window cells',
    'Neighbour distance: 1 (as before) or 2 (your last run)',
    'Call the TFR band "low-frequency" or change the window length',
    'Replace the old slides 21-27 with the new ones, or keep both'], size=14)

prs.save(DECK)
print('slides:', first - 1, '->', len(prs.slides))
