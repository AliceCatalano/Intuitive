# Atlas v5 = atlas v3 (unchanged slides) + a section "How the analysis evolved" after slide 2.
# v3 is only read. Figures are the MATLAB ones.
from pptx import Presentation

ROOT = '/home/acatalano/Desktop/Intuitive/'

# reuse the layout helpers of the v3 builder (everything above its first slide)
src = open(ROOT + 'claude_build_atlas_v3.py').read()
exec(src.split('# 0  OPENING')[0])

prs = Presentation(ROOT + 'EEG_atlas_v3.pptx')
BLANK = prs.slide_layouts[6]
n_old = len(prs.slides)

# title slide
for sh in prs.slides[0].shapes:
    if sh.has_text_frame and 'version 3' in sh.text_frame.text:
        for p in sh.text_frame.paragraphs:
            for r in p.runs:
                r.text = r.text.replace('version 3', 'version 5')


def phase(kicker, title, asked, did, found, led, foot):
    s = content(kicker, title, foot)
    card(s, 0.6, 1.5, 6.0, 1.75, 'What you wanted to know', asked, size=13)
    card(s, 0.6, 3.4, 6.0, 3.45, 'What was done', did, size=13)
    card(s, 6.75, 1.5, 6.0, 3.35, 'What came out', found, size=13)
    card(s, 6.75, 5.0, 6.0, 1.85, 'Why the analysis moved on', led, size=13)
    return s


# ---------------------------------------------------------------- divider
dark('How the analysis evolved',
     'June to 14 December 2026: the questions, what was done for each, what came out, and what replaced it. '
     'Slides after this section are the atlas as it stood on 7 December.')

# ---------------------------------------------------------------- where you are
s = content('Start here', 'Where the analysis stands today (14 December)')
card(s, 0.6, 1.5, 6.0, 2.6, 'The story you are testing', [
    'Experts are at their plateau: established knowledge',
    'Residents are still adapting: markers of learning',
    'The groups do different tasks, so they are never tested against each other'], size=14)
card(s, 0.6, 4.25, 6.0, 2.6, 'Why you moved to scalp activation', [
    'Modulation did not appear to describe the learning process in this task',
    'So: can the activation on the scalp tell us more?',
    'First step: where is theta, alpha, beta at grasp, movement and exit, and do the moments differ?'], size=14)
card(s, 6.75, 1.5, 6.0, 5.35, 'What currently holds', [
    'Movement vs grasp: residents more beta (p = .010; .004 with 10,000 permutations), theta (.008) and alpha (.026)',
    'Movement vs grasp: experts more beta (.006)',
    'Movement vs exit: residents less theta (.006) and a little more beta (.048); experts more beta (.006)',
    'With .05/6 only the beta results clearly survive (residents vs grasp, both expert ones)',
    'These compare moments of a stitch, not early with late practice',
    'Residents first vs last inside each scenario: 1 cluster in 48 tests, not evidence of change',
    '"Theta" here means low-frequency power: the 0.2 s window cannot separate it'], size=14)

# ---------------------------------------------------------------- the current storyline
s = content('Current storyline', 'From modulation to scalp activation')
card(s, 0.6, 1.5, 4.0, 5.35, '1 The problem', [
    'Modulation was meant to describe learning',
    'It did not appear to do so in this task',
    'So the question became whether the scalp activation tells more'], size=15)
card(s, 4.75, 1.5, 4.0, 5.35, '2 Residents', [
    'One topography figure: mean of all the scenes',
    'Rows: grasp, movement, exit',
    'Columns: theta, alpha, beta',
    'Successful repetitions only, 21 residents',
    'Cluster test added afterwards, same comparisons as the experts'], size=15)
card(s, 8.9, 1.5, 3.85, 5.35, '3 Experts', [
    'Same figure, mean of the 20 repetitions, 10 experts',
    'Cluster test per band (theta, alpha, beta)',
    'Movement vs grasp',
    'Movement vs exit',
    'Only stitches with grasp to exit >= 5 s (both groups)'], size=15)

FV = ROOT + 'checks_matlab/figs/'
for g in ['Residents', 'Experts']:
    s = content('Current storyline · %s' % g.lower(), 'Activation at grasp, movement and exit',
                'checks_matlab/claude_A4_activation_v2.m · corrected grasp · one colour scale per band · visual comparison, tests on the cluster slides')
    pic(s, FV + 'A4_activation_%s.png' % g, 0.6, 1.3, 12.1, 5.65)

# ---------------------------------------------------------------- timeline
s = content('Timeline', 'Nine phases, and what pushed each one into the next')
table(s, 0.6, 1.5, 12.1, [
    ['Phase', 'Dates (2026)', 'Main question', 'What ended it'],
    ['0  Your own scripts', 'Jun - 10 Nov', 'Resting state, expert ERD/ERS, behaviour correlations', 'Resident task data still to be analysed'],
    ['1  Both groups, first look', '11 - 12 Nov', 'What does ERD, ERS, modulation look like?', 'Resident pipeline and rules not yet trusted'],
    ['2  Rebuild and first tests', '11 - 17 Nov', 'Does ERS change with practice or with speed?', 'Effects weak or absent'],
    ['3  Look elsewhere', '18 - 23 Nov', 'Scalp, spectral peaks, event timing', 'A right-occipital hot spot exposed data problems'],
    ['4  Repair the data', '19 - 28 Nov', 'Were all residents preprocessed alike?', 'Everything had to be rerun'],
    ['5  Clean-up and atlas', '3 - 7 Dec', 'Fixed rules, recovered repetitions, one reference document', 'Practice still not visible in modulation'],
    ['6  Movement window', '9 - 10 Dec', 'Is the effect in the movement itself, between grasp and exit?', 'Modulation did not describe learning'],
    ['7  Activation maps', '11 Dec', 'Where is the activation in the three moments?', 'Needed a check of the numbers'],
    ['8  Audit', '14 Dec', 'Are the numbers right?', 'Cluster test corrected and rerun'],
], colw=[2.6, 1.5, 4.5, 3.5], size=12, rowh=0.46)

# ---------------------------------------------------------------- phases
phase('Phases 0 and 1 · June to 12 November', 'Starting point: describe both groups',
      ['What does the EEG look like in experts and in residents during suturing?',
       'Can the two groups be compared?'],
      ['Your scripts: resting state (EO1, EO2), expert epoching, TFR, ERD/ERS, behaviour correlations',
       'ERD = minimum power in the grasp window, ERS = maximum in the exit window, modulation = |ERS - ERD|',
       'First FOOOF tries, phase shift, expert cluster test',
       'Briefing on how to compare experts with residents; first report and slide deck'],
      ['Descriptive figures for both groups',
       'Phase analyses showed nothing of interest',
       'The "dominant" spectral peak was unstable (jumps between alpha and beta)'],
      ['You did not trust the old resident scripts, so the resident pipeline was rebuilt',
       'Later you fixed that the groups are not compared directly'],
      'Decks: EEG_suturing_report.pptx · Experts_vs_Residents_Briefing.md')

phase('Phase 2 · 11 to 17 November', 'Does ERS change with practice, or only because people get faster?',
      ['Experts (Task 2, 20 repetitions): does ERS fall over repetitions, and is it an effect of time?',
       'Residents: first vs last repetition; successful vs unsuccessful'],
      ['New resident scripts: times, events, epochs, ROI values',
       'Experts: ERS and timing per repetition, mixed model, first vs last, correlation with completion time',
       'Residents: rule changed to "earliest usable vs latest usable repetition"; repeated-measures ANOVA; Wilcoxon for all if one set is not normal'],
      ['Experts clearly get faster: about 102 s to 67 s per repetition',
       'ERS decrease weak: only alpha in left motor in the mixed model (p = .003); nothing after correction in first vs last',
       'Residents: modulation flat from first to last repetition'],
      ['Little change in ROI values, so the search moved to the scalp, the spectrum and the timing of events'],
      'Scripts: claude_comparisons_ERDS.m · claude_Res_Modulation_FirstLast_plot.m')

phase('Phase 3 · 18 to 23 November', 'Looking elsewhere: scalp, spectrum, timing',
      ['Is there a change somewhere the ROI averages miss?',
       'Do the peak frequencies move with practice?',
       'Do fast stitches contaminate the windows?'],
      ['Topographies (first, last, good and bad trials), expert clusters first 3 vs last 3',
       'Beta power across repetitions; peak frequency per repetition with FOOOF (replaced the hand-made peak finder)',
       'Gap timing between grasp, entry and exit; spectra of fast passages'],
      ['First, last, good and bad maps looked almost the same',
       'Peak frequency stayed within about 1 Hz',
       'No visible contamination around the entry in fast passages',
       'A hot spot at O2 came from a few residents'],
      ['The hot spot led to checking preprocessing: IR02 and IR05-IR09 had not been filtered'],
      'Atlas sections 5 and 6 · open point: exit epochs end at +0.5 s, so the later beta rebound is not observable')

phase('Phase 4 · 19 to 28 November', 'Repairing the resident data',
      ['Were all residents preprocessed in the same way as the experts?'],
      ['Raw data requested, filtered, ICA applied, events added again',
       'Average reference for all residents, as for the experts',
       'All resident steps rerun; old outputs moved to old/',
       'Residents first vs last as a cluster test (FieldTrip)',
       'First atlas and a long report deck; normalisation kept without a pre-event baseline (waits between trials are full of movement artefacts)'],
      ['Right-occipital spot still there after the average reference',
       'Residents cluster test showed lower theta at exit, but it compared scenario 1 with scenario 6: not a valid first vs last'],
      ['Bad occipital channels and uneven rules still needed a decision'],
      'Decks: EEG_residents_analysis_atlas.pptx, EEG_IE_IR_analysis_report.pptx')

phase('Phase 5 · 3 to 7 December', 'Fixed rules, recovered data, one atlas',
      ['What can be said once the rules are the same everywhere?',
       'Why are so many resident repetitions missing?'],
      ['IR22 and IR25 re-cleaned; Visual region dropped; left and right Motor joined',
       '3 SD outlier rule; one y scale per figure',
       'Missing grasp files rebuilt from the recordings; IR04 back in; 45 repetitions added',
       'Atlas v2 and v3; short story deck (experts at plateau, residents adapting)'],
      ['No first vs last effect in residents or experts after correction',
       'Frontal beta: scenario effect (Holm .028) and rise from suture point 1 to 4 (Holm .002)',
       'ERD sits at a floor, so modulation is really ERS',
       'Exit clusters: theta down in experts; the residents one is invalid (across scenarios)'],
      ['Minimum and maximum of noisy power were a weak measure',
       'You asked for a longer window that holds the movement'],
      'Atlas v3 · EEG_story_deck.pptx')

phase('Phase 6 · 9 to 10 December', 'A new measure: the movement window',
      ['What happens in the movement itself, between grasp and exit?',
       'Does it differ between scenarios, or go with speed, score or practice?'],
      ['4 s window ending 0.5 s before exit, against grasp and exit (±0.5 s); stitch used only if grasp to exit >= 5 s',
       'Mean power in dB, scene by scene (replaces min, max and |ERS - ERD|)',
       'Residents: successful repetitions; all repetitions as a second version',
       'Step 1 brain-behaviour mixed models, step 2 theta and 1/f (FOOOF), step 3 phases around needle entry'],
      ['Residents: movement above grasp in all 24 cells, 3 pass Holm; about equal to exit',
       'No difference between the 6 scenes; no coupling with speed, score or repetition',
       'Experts: Motor raw theta falls over repetitions while the theta peak does not',
       'Phase-locked: one raw test, not specific to a phase'],
      ['Modulation did not appear to describe the learning process, so: does the scalp activation tell more?'],
      'claude_Res/Exp_MovementWindow.m · claude_BrainBehaviour_mixed.m · claude_ThetaAperiodic.m · claude_PhaseLocked_practice.m')

phase('Phases 7 and 8 · 11 and 14 December', 'Activation maps, then an audit',
      ['Where is theta, alpha, beta activity at grasp, movement and exit, and do the moments differ?',
       'Are the numbers right?'],
      ['New TFR per subject saved; topographies with one normalisation; cluster test movement vs grasp and vs exit; results deck',
       'Audit of 8 points (checks/REPORT.md)',
       'Cluster scripts rerun with one normalisation constant and two-sided p-values'],
      ['Maps of the three moments look alike; the tests find differences the eye does not',
       'Audit: grasp used another constant; p-values were one-tailed; theta and alpha overlap in frequency',
       'After the fix residents gain a beta cluster against grasp; the other findings remain'],
      ['Maps redrawn and results deck updated (slides 31-43)', 'Next question: does activation change with practice?'],
      'EEG_results_deck.pptx · checks_matlab/*_v2.m')

# ---------------------------------------------------------------- new cluster results
s = content('Latest results · 14 December', 'Cluster tests after the fix (two-sided p)',
            'checks_matlab/claude_Res/Exp_Cluster_MoveGraspExit_v2.m · neighbour distance 1, 1000 permutations · no correction across the 6 tests per group')
table(s, 0.6, 1.45, 12.1, [
    ['Comparison', 'Band', 'Residents before (one-sided)', 'Residents now', 'Experts now'],
    ['Movement vs grasp', 'Theta', '.031 (4 ch)', '.008 (13 ch)', 'none'],
    ['Movement vs grasp', 'Alpha', '.008 (8 ch)', '.026 (9 ch)', 'none'],
    ['Movement vs grasp', 'Beta', 'none', '.010 (22 ch)', '.006 (15 ch)'],
    ['Movement vs exit', 'Theta (movement lower)', '.004 (13 ch)', '.006 (13 ch)', 'none'],
    ['Movement vs exit', 'Alpha', 'none', 'none', 'none'],
    ['Movement vs exit', 'Beta', '.023 (3 ch)', '.048 (3 ch)', '.006 (13 ch)'],
], colw=[2.6, 2.6, 2.2, 2.7, 2.0], size=12, rowh=0.32)
tb(s, 0.6, 3.75, 6.0, 0.3, ['Residents'], size=13, bold=True, color=TEAL)
tb(s, 6.75, 3.75, 6.0, 0.3, ['Experts'], size=13, bold=True, color=TEAL)
pic(s, ROOT + 'checks_matlab/figs/Res_Cluster_MoveGraspExit_v2.png', 0.6, 4.05, 6.0, 2.9)
pic(s, ROOT + 'checks_matlab/figs/Exp_Cluster_MoveGraspExit_v2.png', 6.75, 4.05, 6.0, 2.9)

# ---------------------------------------------------------------- storylines
s = content('Storylines', 'Every idea you followed, and where it ended')
table(s, 0.6, 1.45, 12.1, [
    ['Idea', 'How it was tested', 'Outcome', 'Status'],
    ['Experts: ERS falls with practice', 'mixed model, first vs last (16 Nov)', 'weak, nothing after correction', 'not supported'],
    ['Experts are at a plateau', 'first 3 vs last 3, rmANOVA (4-10 Dec)', 'no change in modulation', 'consistent, but absence of a test result'],
    ['Residents: modulation changes with practice', 'first vs last, ANOVA, mixed model', 'no repetition effect', 'not supported'],
    ['Residents differ across scenarios', 'Friedman, rmANOVA, mixed model', 'Frontal beta with min/max; gone with movement window', 'depends on the measure'],
    ['Practice shows in the spectrum at exit', 'cluster test first vs last', 'experts: theta falls; residents: 1 cluster in 48', 'not supported in residents'],
    ['Peak frequency shifts', 'FOOOF per repetition and point', 'stable', 'not supported'],
    ['EEG goes with speed or score', 'correlations, mixed models', 'no coupling', 'not supported'],
    ['Theta / 1/f marks learning', 'FOOOF slopes over practice', 'experts: broadband drift only', 'not specific'],
    ['One phase around needle entry learns', 'phase-locked windows', 'drift in every phase', 'not supported'],
    ['Movement differs from grasp and exit', 'cluster test (11-14 Dec)', 'beta, theta, alpha clusters', 'holds: activation, not learning'],
], colw=[3.5, 3.0, 3.3, 2.3], size=11, rowh=0.42)
tb(s, 0.6, 6.25, 12.1, 0.6, ['Residents first vs last cluster test (Task_Res_ClusterFirstLast.m): it took the first and last repetition of the whole session, '
                             'so scenario 1 against scenario 6 in all 21 residents. Redone inside each scenario on 14 Dec: only theta in scenario 1 (4 channels, one-sided p = .009).'],
   size=12, color=WARN, bold=True)

# ---------------------------------------------------------------- definitions
s = content('Definitions', 'Same words, different definitions: do not mix these numbers')
table(s, 0.6, 1.5, 12.1, [
    ['', 'Until 7 December (atlas v3)', 'From 9 December (results deck)'],
    ['"Modulation"', '|ERS - ERD|: max at exit minus min at grasp', '10·log10(movement power / grasp or exit power)'],
    ['Windows', 'grasp -0.5..1.0 s, exit -2..0 s', 'grasp ±0.5 s, exit ±0.5 s, movement 4 s'],
    ['Stitches used', 'every slot with a value', 'only grasp to exit >= 5 s'],
    ['Repetitions, residents', 'mostly all; first/last for learning', 'successful only; all reps for steps 1-3'],
    ['Regions', 'Motor, Frontal (Visual until 4 Dec)', 'Motor, Frontal; maps and clusters use all channels'],
    ['Bands', 'alpha 8-15, beta 15-25', 'same; theta 4-8 added'],
    ['Outliers', '3 SD per band (from 4 Dec)', 'same; removes nobody; cluster tests do not use it'],
    ['Normalisation', 'one mean per subject, no baseline', 'same; grasp constant made equal on 14 Dec (cluster tests)'],
], colw=[2.5, 4.6, 5.0], size=12, rowh=0.46)

# ---------------------------------------------------------------- trust
s = content('Before you present', 'What to use, what is replaced, what is still open')
card(s, 0.6, 1.5, 3.9, 5.35, 'Use', [
    'Cluster results on the "Latest results" slide',
    'EEG_results_deck.pptx slides 31-43',
    'Coverage, events and missing repetitions (atlas sections 1 and 3)',
    'Brain-behaviour, step 2 and step 3 (results deck)',
    'Experts first 3 vs last 3 exit cluster (two-sided p = .038)'], size=13)
card(s, 4.72, 1.5, 3.9, 5.35, 'Replaced or outdated', [
    'Results deck slides 24-27 (old cluster results)',
    'Residents first vs last clusters across the session (scenario 1 vs 6)',
    'The _sharedM residents run (neighbour distance 2)',
    'Min/max ERD, ERS and modulation as the main measure',
    'Anything with the Visual region, or from before 7 December'], size=13)
card(s, 8.84, 1.5, 3.9, 5.35, 'Still open', [
    'Activation says nothing about learning yet: no early vs late test in the movement window',
    'Correct over the 6 cluster tests or not',
    'Averaging rule: residents 3 cells pass with mean of dB, 0 with ratio of means',
    '0.2 s window: theta and alpha overlap',
    'Broken occipital channels still enter the normalisation'], size=13)

# warning on the v3 slides that show the residents first-vs-last clusters
for i in range(n_old):
    words = ' '.join(sh.text_frame.text for sh in prs.slides[i].shapes if sh.has_text_frame)
    words += ' '.join(c.text for sh in prs.slides[i].shapes if sh.has_table for r in sh.table.rows for c in r.cells)
    if 'last minus first repetition' in words or 'Exit-epoch clusters' in words:
        tb(prs.slides[i], 0.6, 0.05, 12.1, 0.3, ['NOT VALID for residents: first and last repetition are from different scenarios (1 and 6)'],
           size=12, color=WARN, bold=True)
        print('warning on v3 slide', i + 1)

# move the new slides to sit after slide 2
lst = prs.slides._sldIdLst
ids = list(lst)
for k, el in enumerate(ids[n_old:]):
    lst.remove(el)
    lst.insert(2 + k, el)

prs.save(ROOT + 'EEG_atlas_v5.pptx')
print('old', n_old, 'new', len(prs.slides) - n_old, 'total', len(prs.slides))
