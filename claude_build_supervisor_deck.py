# Supervisor update: EEG cluster features and performance. Same visual style as the analysis atlas.
# Figures are the MATLAB ones only (some are cropped to one row); result numbers are read from the tableJ / K / L csv files.
# Run with: /home/acatalano/.venvs/heroes-atlas/bin/python claude_build_supervisor_deck.py
import csv
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.ns import qn

ROOT = '/home/acatalano/Desktop/Intuitive/'
CM = ROOT + 'checks_matlab/'
FIG = CM + 'figs/'
OUT = ROOT + 'EEG_supervisor_update_v2.pptx'

NAVY = RGBColor(0x1E, 0x2A, 0x38); TEAL = RGBColor(0x0E, 0x7C, 0x7B)
CARD = RGBColor(0xEE, 0xF2, 0xF5); TXT = RGBColor(0x1F, 0x29, 0x37); MUTED = RGBColor(0x5B, 0x65, 0x73)
WHITE = RGBColor(0xFF, 0xFF, 0xFF); ICE = RGBColor(0xC9, 0xD6, 0xE3); HILITE = RGBColor(0xFD, 0xF0, 0xD5)
HEAD, BODY = 'Cambria', 'Calibri'

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


# ------------------------------------------------------------------ layout helpers
def tb(slide, x, y, w, h, paras, size=14, color=TXT, font=BODY, bold=False, anchor=MSO_ANCHOR.TOP):
    """paras: list of str | (str, opts); opts: bullet, bold, color, size, space"""
    s = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
        setattr(tf, m, 0)
    for i, para in enumerate(paras):
        opts = {}
        if isinstance(para, tuple):
            para, opts = para
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = para
        r.font.name = font
        r.font.size = Pt(opts.get('size', size))
        r.font.bold = opts.get('bold', bold)
        r.font.color.rgb = opts.get('color', color)
        p.space_after = Pt(opts.get('space', 5))
        if opts.get('bullet'):
            pPr = p._p.get_or_add_pPr()
            pPr.set('marL', str(Inches(0.2)))
            pPr.set('indent', str(-Inches(0.17)))
            pPr.append(pPr.makeelement(qn('a:buChar'), {'char': '•'}))


def card(slide, x, y, w, h, head, items, size=14):
    """grey rounded box with a teal heading; items are bullets unless given as (text, opts)"""
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = CARD
    s.line.fill.background()
    s.shadow.inherit = False
    s.adjustments[0] = 0.04
    paras = [(head, {'bold': True, 'color': TEAL, 'size': 13, 'space': 8})]
    for it in items:
        paras.append(it if isinstance(it, tuple) else (it, {'bullet': True}))
    tb(slide, x + 0.18, y + 0.14, w - 0.34, h - 0.24, paras, size=size)


def content(kicker, title, foot=None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb(s, 0.6, 0.32, 12, 0.3, [kicker], size=12, color=TEAL, bold=True)
    size = 26 if len(title) <= 62 else (22 if len(title) <= 76 else 20)
    tb(s, 0.6, 0.62, 12.1, 0.6, [title], size=size, font=HEAD, bold=True)
    if foot:
        tb(s, 0.6, 7.08, 12.1, 0.25, [foot], size=10, color=MUTED)
    return s


def dark(title, sub):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = NAVY
    tb(s, 0.9, 2.4, 11.5, 1.2, [title], size=36, color=WHITE, font=HEAD, bold=True, anchor=MSO_ANCHOR.BOTTOM)
    tb(s, 0.9, 3.85, 11.5, 1.5, [sub], size=17, color=ICE)


def table(slide, x, y, widths, rows, size=12, rowh=0.32, mark=()):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y),
                                   Inches(sum(widths)), Inches(rowh * len(rows)))
    t = shape.table
    for j, w in enumerate(widths):
        t.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(rowh)
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.text = str(value)
            p = cell.text_frame.paragraphs[0]
            p.font.name = BODY
            p.font.size = Pt(size)
            p.font.bold = i == 0 or i in mark
            p.font.color.rgb = WHITE if i == 0 else TXT
            cell.fill.solid()
            cell.fill.fore_color.rgb = NAVY if i == 0 else (HILITE if i in mark else (CARD if i % 2 else WHITE))


def pic(slide, path, x, y, w, h, crop_top=0.0, crop_bottom=0.0):
    """MATLAB figure fitted in the box; crop_top / crop_bottom = fraction of the image hidden"""
    with Image.open(path) as im:
        ratio = im.width / (im.height * (1 - crop_top - crop_bottom))
    width, height = (w, w / ratio) if w / ratio <= h else (h * ratio, h)
    p = slide.shapes.add_picture(path, Inches(x + (w - width) / 2), Inches(y + (h - height) / 2),
                                 Inches(width), Inches(height))
    p.crop_top, p.crop_bottom = crop_top, crop_bottom


# ------------------------------------------------------------------ data
def read(name):
    with open(CM + name) as f:
        return list(csv.DictReader(f))


def fp(p):
    p = float(p)
    return '<.001' if p < 0.001 else '%.3f' % p


def num(v):
    return '%.3g' % float(v)


J = read('tableJ_block_tests.csv')
K = read('tableK_correlations.csv')
V = read('tableK_subject_values.csv')
L = read('tableL_mixed.csv')
REPS = read('tableL_repetitions.csv')
ATT = read('tableL_attempts.csv')
RES = sorted({r['subject'] for r in REPS if r['subject'].startswith('IR')})
EXP = ['IE01', 'IE02', 'IE03', 'IE04', 'IE05', 'IE07', 'IE08', 'IE09', 'IE10', 'IE11']

main = [r for r in L if r['model'] in ('split', 'passed')]
assert len(main) == 36 and len(K) == 144 and len(RES) == 21
assert not [r for r in main if float(r['p_holm']) < 0.05]
assert not [r for r in K if r['p'] != 'NaN' and float(r['p_holm']) < 0.05]
assert len(ATT) == 404

NAMES = {('Residents', 'betaGrasp'): 'beta, movement vs grasp', ('Residents', 'thetaExit'): '4-8 Hz, movement vs exit',
         ('Experts', 'betaGrasp'): 'beta, movement vs grasp', ('Experts', 'betaExit'): 'beta, movement vs exit'}
MIXED = 'claude_Mixed_Cluster.m'
CORR = 'claude_Corr_Training.m'

# ================================================================== opening
dark('Is the EEG of the significant clusters related to performance?',
     'Surgical suturing: 21 residents (IR) and 10 experts (IE, Task 2). Every step, how and why it was done, '
     'who is included, what each test assumes, and what came out.')

s = content('SUMMARY', 'We found no relation that survives correction')
card(s, 0.6, 1.45, 6.0, 2.55, 'THE QUESTION', [
    'Is the EEG contrast found by the cluster tests related to completion time, path length, accuracy, performance score (PS) or the attempts needed to move on?',
    'Residents and experts are analysed separately and never compared.'], 15)
card(s, 6.75, 1.45, 6.0, 2.55, 'THE ANSWER', [
    'Mixed models: 36 main tests, smallest corrected p = .11.',
    'Correlations: 144, smallest corrected p = .18.',
    '4 of the 36 model tests have uncorrected p < .05 (about 2 expected by chance). All 4 compare subjects; none is within a subject.'], 15)
card(s, 0.6, 4.2, 6.0, 2.5, 'ONE LEAD, NOT A RESULT', [
    'Experts with more beta in movement than at exit tended to have a lower PS and a longer path.',
    'It appears in the models and in the correlations (the same data seen twice), and needs new data.'], 15)
card(s, 6.75, 4.2, 6.0, 2.5, 'WHAT IT DOES NOT MEAN', [
    'It does not show that EEG and performance are unrelated.',
    'With 21 and 10 subjects only fairly strong differences between people can be detected.'], 15)

s = content('ROADMAP', 'Three analyses, from broad features to the clusters')
table(s, 0.6, 1.5, [2.9, 3.1, 3.7, 2.45], [
    ['Step', 'EEG used', 'Question', 'Outcome'],
    ['Starting point: cluster tests', 'all 32 channels', 'do grasp, movement and exit differ?', 'four clusters'],
    ['1. Models on region averages', 'motor and frontal channels', 'does EEG add to what explains behaviour?', 'nothing survives'],
    ['2. Correlations', 'the four clusters', 'change, starting level, average level', 'nothing survives'],
    ['3. Mixed models (main result)', 'the four clusters', 'within a person, between people, attempts needed', 'nothing survives']], 14, 0.55)
card(s, 0.6, 4.6, 12.15, 1.9, 'HOW TO READ THE STEPS', [
    'Step 3 is the model designed for the question, so it carries the conclusion.',
    'Steps 2 and 3 use the same recordings: agreement between them is not an independent confirmation.'], 15)

# ================================================================== starting point
dark('Starting point: the cluster tests', 'Where the four EEG features come from')

s = content('CLUSTER TESTS · METHOD', 'Which channels differ between the three moments of a stitch?',
            'claude_Res_Cluster_MoveGraspExit_v2.m, claude_Exp_Cluster_MoveGraspExit_v2.m')
card(s, 0.6, 1.45, 4.0, 5.35, 'HOW', [
    'Grasp: 1 s around the last grasp before the needle entry.',
    'Movement: 4 s ending 0.5 s before the exit.',
    'Exit: 1 s around the needle exit.',
    'Band power per subject and channel; paired t-test at every channel: movement vs grasp, movement vs exit.',
    'Neighbouring channels that pass are joined into a cluster; its summed t is compared with random relabelling of the two moments.'])
card(s, 4.72, 1.45, 4.0, 5.35, 'WHO AND HOW MUCH', [
    'Residents: all 21, successful repetitions, 1048 stitches.',
    'Experts: all 10, all 20 repetitions of Task 2, 531 stitches.',
    'Residents: 100 000 permutations. Experts: all 1024 possible, so p is exact.',
    'A cluster is kept if p < .05 / 6 (3 bands x 2 comparisons).'])
card(s, 8.84, 1.45, 3.91, 5.35, 'WHY, AND ASSUMPTIONS', [
    'Why: tests 32 channels at once without choosing them beforehand.',
    'Assumes: if the two moments did not differ, their labels could be swapped within a subject.',
    'The result is about the cluster as a whole, not each single channel.',
    'Performance is not used, so the choice of channels does not favour a relation with it.'])

for group, fig, reading in (
        ('Residents', 'Res', ['Beta vs grasp: higher in movement, 20 channels, p = .003.',
                              '4-8 Hz vs exit: LOWER in movement, 13 channels, p = .004.',
                              'Other clusters do not pass .05 / 6.']),
        ('Experts', 'Exp', ['Beta vs grasp: higher in movement, 14 channels, p = .002.',
                            'Beta vs exit: higher in movement, 12 channels, p = .004.',
                            'No 4-8 Hz or alpha cluster.'])):
    s = content('CLUSTER TESTS · ' + group.upper(), group + ': movement vs grasp (top) and movement vs exit (bottom)',
                'claude_%s_Cluster_MoveGraspExit_v2.m · black dots = channels of a cluster' % fig)
    pic(s, FIG + fig + '_Cluster_MoveGraspExit_v2.png', 0.5, 1.4, 8.8, 5.55)
    card(s, 9.45, 1.55, 3.3, 5.1, 'READING', reading, 15)

s = content('EEG FEATURES', 'One number per cluster and repetition')
table(s, 0.6, 1.45, [1.7, 1.6, 4.9, 1.3, 1.3], [
    ['Group', 'Name', 'Feature', 'Channels', 'Cluster p'],
    ['Residents', 'betaGrasp', 'beta power, movement / grasp (dB)', '20', '.003'],
    ['Residents', 'thetaExit', '4-8 Hz power, movement / exit (dB)', '13', '.004'],
    ['Experts', 'betaGrasp', 'beta power, movement / grasp (dB)', '14', '.002'],
    ['Experts', 'betaExit', 'beta power, movement / exit (dB)', '12', '.004']], 14, 0.4)
card(s, 0.6, 3.75, 6.0, 3.0, 'HOW IT IS COMPUTED', [
    'Mean power over the channels of the cluster, for each window of each stitch.',
    'dB = 10 x log10(movement / other window), per stitch.',
    'Repetition value = mean of its stitches.',
    'Above 0: more power during the movement.'])
card(s, 6.75, 3.75, 6.0, 3.0, 'WHY A RATIO WITHIN THE STITCH', [
    'The overall signal strength of a person cancels out, so people can be compared.',
    'It is the same contrast that defined the cluster.',
    'No further normalisation is applied to it afterwards.'])

# ================================================================== data
dark('Data', 'Who is included, what is measured, and which rules decide what enters an analysis')

n_reps = {i: sum(r['subject'] == i for r in REPS) for i in RES + EXP}
# the expert rows of the repetition table are not saved in tableL_repetitions.csv: 165 in total (log_mixed.txt)
done = {r['subject']: r['x_behaviour'] for r in V if r['question'] == 'B start'}
never = {i: 0 for i in RES}
last = {}
for r in ATT:
    last[(r['subject'], r['Scene'])] = max(last.get((r['subject'], r['Scene']), 0), float(r['passed']))
for (subject, scene), passed in last.items():
    never[subject] += int(passed == 0)

s = content('SUBJECTS', 'Two groups, analysed separately')
table(s, 0.6, 1.45, [2.8, 4.7, 4.65], [
    ['', 'Residents (IR)', 'Experts (IE)'],
    ['Subjects', '21: IR02, IR04-IR14, IR16-IR19, IR21-IR25', '10: IE01-IE05, IE07-IE11'],
    ['Task analysed', 'six scenarios of increasing difficulty', 'Task 2: one scenario'],
    ['Repetitions', 'until 3 successes in a row, at most 10', '20'],
    ['Stitches per repetition', '4', '4'],
    ['Repetitions with usable EEG', '616', '165'],
    ['Attempts-needed model', 'yes: 404 attempts, 125 scenarios', 'no: there is no passing rule']], 14, 0.45)
card(s, 0.6, 5.0, 12.15, 1.75, 'WHY NO COMPARISON BETWEEN THE GROUPS', [
    'They perform different tasks with a different number of repetitions, so a difference between them could come from the task and not from expertise.'], 15)

s = content('SUBJECTS · RESIDENTS', 'How much each resident contributes', 'tableL_repetitions.csv, tableL_attempts.csv, tableK_subject_values.csv')
rows = [[i, done.get(i, ''), n_reps[i], never[i]] for i in RES]
for x, part in ((0.6, rows[:11]), (5.02, rows[11:])):
    table(s, x, 1.45, [0.85, 1.1, 0.95, 1.35], [['Subject', 'Reps done', 'With EEG', 'Never passed']] + part, 12, 0.4)
card(s, 9.45, 1.45, 3.3, 5.0, 'READING', [
    'Reps done: all repetitions over the six scenarios.',
    'With EEG: repetitions with at least 2 usable stitches.',
    'Never passed: scenarios without 3 successes in a row (among those in the attempts model).',
    'IR18 scenario 1 is not in the attempts model: no EEG in its first 2 repetitions.',
    'Subjects with more repetitions weigh more in the estimate of the within-person slope.'])

s = content('DATA RULES', 'What enters an analysis, and why')
table(s, 0.6, 1.45, [2.3, 4.65, 5.2], [
    ['Rule', 'What is done', 'Why'],
    ['Stitch', 'used if grasp to exit lasts at least 5 s', 'the three windows then never overlap'],
    ['Repetition', 'used if it has at least 2 usable stitches', 'one stitch alone is too noisy'],
    ['Success', 'all repetitions, successful or not', 'the differences in performance are what we study'],
    ['Skip list', 'a repetition that failed for a technical reason is skipped; the next one counts as first', 'it was not a real attempt'],
    ['"First 2" repetitions', 'if performed but the EEG is lost, no later one is taken instead', 'by then the resident has already practised'],
    ['Averaging', 'behaviour and EEG averaged over the same repetitions', 'otherwise they describe different trials'],
    ['Outliers', 'subject mean of an EEG feature beyond 3 SD of the group', 'one person should not drive a relation']], 13, 0.55)
card(s, 0.6, 6.05, 12.15, 0.85, 'NOTE ON OUTLIERS', [
    ('With 10 experts no value can exceed 3 SD, so the rule never removes an expert. In the mixed models no resident was removed either.', {})], 13)

s = content('OUTCOMES', 'What "performance" means here')
table(s, 0.6, 1.45, [2.2, 4.4, 2.6, 2.95], [
    ['Outcome', 'Definition', 'Source', 'Better is'],
    ['Completion time', 'seconds to complete the repetition', 'our computed matrices', 'lower'],
    ['Path length', 'length of the needle path', 'our computed matrices', 'lower'],
    ['Accuracy score', 'distance of the performed entry points from the target', 'metrics files', 'higher'],
    ['PS', 'total simulator score, includes its own time', 'metrics files', 'higher'],
    ['Attempts needed', 'repetitions until 3 successes in a row (PS >= 75)', 'last3_successful_residents.csv', 'fewer']], 14, 0.45)
card(s, 0.6, 4.55, 6.0, 2.25, 'WHY THESE', [
    'Time is taken from the computed matrices because the simulator clock is unreliable.',
    'Time and path stay in their own units (not logged), so slopes can be read directly.'])
card(s, 6.75, 4.55, 6.0, 2.25, 'TIME AS A COVARIATE', [
    'Path: yes. A longer suture gives more time to move.',
    'Accuracy: no. It only measures where the needle entered.',
    'PS: no. Time is already part of it.'])

s = content('STATISTICS', 'Why a corrected p-value is shown next to each p')
card(s, 0.6, 1.45, 4.0, 5.3, 'THE PROBLEM', [
    'At p < .05, about 1 test in 20 passes by chance when nothing is there.',
    'With 36 model tests about 2 are expected; with 144 correlations about 7.'], 15)
card(s, 4.72, 1.45, 4.0, 5.3, 'HOLM CORRECTION', [
    'The smallest p is multiplied by the number of tests, the next by one less, and so on.',
    'Keeps the chance of any false positive in a family below 5 %.',
    'No assumption about how the tests relate to each other; strict when they are related, as path, accuracy and PS are.'], 15)
card(s, 8.84, 1.45, 3.91, 5.3, 'THE FAMILIES', [
    'Models: one per group. Residents 20 tests (16 within/between + 4 attempts), experts 16.',
    'Correlations: one per group and question (8 to 40 tests).',
    'The "simple" and "with PS" model versions are extra views and are not corrected.'], 15)

# ================================================================== step 1
dark('Step 1: models on region averages', 'The earlier analysis, before moving to the clusters')

s = content('STEP 1 · METHOD', 'Do four regional EEG features add anything to explain behaviour?',
            'claude_Behaviour_EEG_metrics_v3.m')
card(s, 0.6, 1.45, 4.0, 5.3, 'EEG AND BEHAVIOUR', [
    'Beta movement - grasp (motor, frontal), low-frequency movement - exit (frontal), flat alpha (motor).',
    'One row per repetition; stitch time has one row per stitch.',
    'Time, path, accuracy, total score, stitch time.'])
card(s, 4.72, 1.45, 4.0, 5.3, 'MODEL AND TEST', [
    'Mixed model with scenario and repetition; time as covariate for path, accuracy and total score.',
    'The four EEG features are added together and the model with them is compared with the model without (likelihood-ratio test, 4 df).',
    'Holm over the five outcomes of each dataset.'])
card(s, 8.84, 1.45, 3.91, 5.3, 'WHO, AND ASSUMPTIONS', [
    '21 residents; 10 experts, Task 2 and Task 1.',
    'Assumes linear relations, roughly normal errors with constant spread, and independent subjects.',
    'Also checked by leaving one subject out and predicting it.',
    'In this earlier version completion time was also a covariate for accuracy and total score (not so in step 3).'])

rows = [['Dataset', 'Outcome', 'Rows', 'Subjects', 'chi2 (4 df)', 'p', 'corr. p']]
for r in J:
    if r['window_s'] == '4' and 'Task 1' not in r['dataset']:
        rows.append([r['dataset'], r['outcome'], r['n_rows'], r['n_subj'], '%.2f' % float(r['chi2']), fp(r['p_block']), '%.2f' % float(r['p_holm'])])
s = content('STEP 1 · RESULT', 'The regional EEG features did not add to the explanation', 'tableJ_block_tests.csv, 4 s movement window')
table(s, 0.6, 1.45, [1.8, 2.2, 0.8, 0.9, 1.2, 0.8, 0.9], rows, 12, 0.38)
card(s, 9.45, 1.45, 3.3, 4.4, 'READING', [
    'No outcome passes, not even uncorrected.',
    'Experts Task 1 and a 2 s window give the same conclusion.',
    'Next question: would the channels that actually differ between moments do better?'])

s = content('STEP 1 · SLOPES', 'Each regional feature on its own: slopes around zero', 'claude_Behaviour_EEG_metrics_v3.m · 95 % intervals, not corrected')
pic(s, FIG + 'J_slopes.png', 0.5, 1.45, 12.3, 4.3)
card(s, 0.6, 5.85, 12.15, 1.05, 'READING', ['4 of 120 within-person slopes have p < .05, fewer than the 6 expected by chance.'])

# ================================================================== step 2
dark('Step 2: correlations', 'The simplest view: one point per subject')

s = content('STEP 2 · METHOD', 'Spearman correlations, one value per subject', CORR)
card(s, 0.6, 1.45, 4.0, 5.35, 'HOW', [
    'Same structure as your resting-state script.',
    'EEG: grasp, movement, exit power and the contrast, in each cluster.',
    'Behaviour: time, path, accuracy, PS; residents also total repetitions.',
    'One point per subject, so each person counts once.'])
card(s, 4.72, 1.45, 4.0, 5.35, 'WHY SPEARMAN', [
    'It uses ranks: it asks whether higher EEG goes with higher (or lower) behaviour, without requiring a straight line.',
    'One extreme value cannot dominate it.',
    'Suits small groups where normality cannot be judged.'])
card(s, 8.84, 1.45, 3.91, 5.35, 'ASSUMPTIONS AND LIMITS', [
    'Subjects are independent.',
    'The relation goes in one direction (monotonic).',
    'Ignores scenario and repetition differences within a person.',
    'The line drawn in the figures is a visual guide; r and p come from ranks.'])

s = content('STEP 2 · QUESTIONS', 'Three questions, and who is in each', CORR)
table(s, 0.6, 1.45, [3.0, 3.9, 2.6, 2.65], [
    ['Question', 'Values used', 'Residents (n)', 'Experts (n)'],
    ['A. Do EEG and behaviour change together?', 'res: first rep of scenario 6 - first of scenario 1; exp: last - first', '20 (19 where one outlier)', '10'],
    ['B. Does the starting EEG go with total repetitions?', 'first 2 repetitions of every scenario, averaged', '21', 'not applicable'],
    ['C. Do people with more of the feature perform differently?', 'mean over all usable repetitions', '21', '10']], 13, 0.75)
card(s, 0.6, 4.75, 6.0, 2.1, 'WHO IS LEFT OUT IN A', [
    'IR18: no EEG in the first 2 repetitions of scenario 1 or 6.',
    'Outliers (3 SD): IR13 for beta vs grasp (grasp, movement, exit), IR23 for 4-8 Hz movement.',
    'B: IR18 scenario 1 is missing; the other five are averaged.'], 13)
card(s, 6.75, 4.75, 6.0, 2.1, '"FIRST" REPETITION IN A', [
    'Usually repetition 1.',
    'Repetition 2 where 1 was on the skip list or had no EEG: scenario 1 of IR02, IR04, IR08, IR12, IR13, IR23, IR24, IR25; scenario 6 of IR07.'], 13)

sig = sorted([r for r in K if r['p'] != 'NaN' and float(r['p']) < 0.05], key=lambda r: float(r['p']))
rows = [['Group', 'Question', 'Cluster', 'EEG', 'Behaviour', 'n', 'r', 'p', 'corr. p']]
for r in sig:
    rows.append([r['group'], r['question'], r['cluster'], r['eeg'], r['behaviour'], r['n'], '%.2f' % float(r['r']), fp(r['p']), '%.2f' % float(r['p_holm'])])
s = content('STEP 2 · RESULT', '%d of %d correlations reach p < .05; none survives correction' % (len(sig), len(K)), 'tableK_correlations.csv')
table(s, 0.6, 1.45, [1.25, 1.2, 3.6, 1.05, 1.85, 0.55, 0.8, 0.85, 1.0], rows, 13, 0.4)
card(s, 0.6, 4.3, 6.0, 2.3, 'HOW TO READ r', [
    'r from -1 to +1: 0 = no ordering in common; the sign gives the direction.',
    'A positive r with path means more EEG goes with a longer (worse) path.'])
card(s, 6.75, 4.3, 6.0, 2.3, 'READING', [
    'About 7 of 144 would pass by chance.',
    'Path, accuracy and PS are related, so the three expert rows are close to one finding, not three.'])

s = content('STEP 2 · EXPERTS', 'The one lead: beta, movement vs exit, average level (contrast)', CORR + ' · contrast row of the figure; 10 experts')
pic(s, FIG + 'K_Experts_C_level_Beta_movement_vs_exit.png', 0.5, 1.45, 12.3, 2.9, crop_top=0.766)
card(s, 0.6, 4.6, 6.0, 2.3, 'WHAT THE POINTS SHOW', [
    'Experts with more beta in movement than at exit: longer path (r = .82), lower accuracy (r = -.83), lower PS (r = -.78).',
    'Time: no clear ordering (r = .44).'])
card(s, 6.75, 4.6, 6.0, 2.3, 'WHY IT IS ONLY A LEAD', [
    'Corrected p = .18 to .35.',
    '10 people: moving two of them can change r a lot.',
    'Found by searching among 144 tests; to be tested again on new data.'])

s = content('STEP 2 · RESIDENTS', 'Residents: 4-8 Hz cluster, average level (contrast)', CORR + ' · contrast row of the figure; 21 residents')
pic(s, FIG + 'K_Residents_C_level_Theta_4_8_Hz_movement_vs_exit.png', 0.5, 1.45, 12.3, 2.9, crop_top=0.766)
card(s, 0.6, 4.6, 12.15, 2.1, 'READING', [
    'Only path reaches p < .05 (r = -.44, p = .047), and after correction p = 1.0.',
    'The points are widely scattered around the line: knowing the EEG of a resident says very little about their behaviour.'], 15)

# ================================================================== step 3
dark('Step 3: mixed models', 'The main analysis: every repetition is used, and each person is compared with themselves and with the others')

s = content('STEP 3 · WHY', 'Why a mixed model and not only correlations')
card(s, 0.6, 1.45, 4.0, 5.3, 'THE DATA ARE NESTED', [
    'Each resident gives 14 to 41 repetitions, over six scenarios.',
    'Repetitions of one person resemble each other, so they are not independent observations.'], 15)
card(s, 4.72, 1.45, 4.0, 5.3, 'WHAT A MIXED MODEL ADDS', [
    'Uses all repetitions while knowing which person each comes from.',
    'Gives each person their own baseline (and slope).',
    'Removes scenario difficulty and the trend over repetitions before looking at the EEG.'], 15)
card(s, 8.84, 1.45, 3.91, 5.3, 'TWO QUESTIONS SEPARATED', [
    'Within: when a person has more of the feature than usual, do they perform differently?',
    'Between: do people with more of the feature perform differently from others?',
    'The answers can differ, even in sign.'], 15)

s = content('STEP 3 · THE MODEL', 'outcome ~ EEG_within + EEG_between + Scene + Rep + (1 + EEG_within | subject)', MIXED)
table(s, 0.6, 1.45, [2.7, 3.8, 5.65], [
    ['Term', 'What it is', 'What it does'],
    ['EEG_within', "repetition value minus the subject's mean", 'the within-person relation'],
    ['EEG_between', "the subject's mean", 'the between-person relation'],
    ['Scene', 'scenario 1-6 (residents only)', 'each scenario has its own level'],
    ['Rep', 'repetition number', 'removes a steady trend with practice or fatigue'],
    ['(1 | subject)', 'random intercept', 'each person can be generally faster or slower'],
    ['(EEG_within | subject)', 'random slope', 'the EEG relation may differ between people'],
    ['time_within, time_between', 'completion time, path model only', 'a longer suture gives a longer path']], 13, 0.4)
card(s, 0.6, 4.9, 6.0, 1.9, 'WHO AND HOW MANY MODELS', [
    'One model per group, feature and outcome (16 per group).',
    'Residents 611 to 614 repetitions, experts 162 to 165 (a missing score or time drops the row).'], 13)
card(s, 6.75, 4.9, 6.0, 1.9, 'ALSO RUN', [
    'A simple version without the split: outcome ~ EEG + Scene + Rep + (1 | subject).',
    'Intercept only where the random slope could not be estimated: residents accuracy, experts time and path (all betaGrasp).'], 13)

betas = [float(r['betaGrasp']) for r in REPS if r['subject'] == 'IR02' and r['betaGrasp'] not in ('NaN', '')]
mean02 = sum(betas) / len(betas)
rows = [['Repetition', 'betaGrasp (dB)', '= between (mean of IR02)', '+ within']]
for r in [r for r in REPS if r['subject'] == 'IR02' and r['Scene'] == '6']:
    v = float(r['betaGrasp'])
    rows.append([r['Rep'], '%.2f' % v, '%.2f' % mean02, '%+.2f' % (v - mean02)])
s = content('STEP 3 · WITHIN AND BETWEEN', 'A real example: IR02, scenario 6', 'tableL_repetitions.csv')
table(s, 0.6, 1.45, [1.6, 2.0, 2.8, 1.4], rows, 14, 0.42)
card(s, 8.7, 1.45, 4.05, 4.6, 'READING', [
    'The mean is over all %d usable repetitions of IR02.' % len(betas),
    'Repetition 3 is far above IR02\'s usual value: that is what the within term sees.',
    'The between term is the same number for every repetition of IR02.',
    'The two parts add back to the original value: nothing is normalised a second time.'], 15)

s = content('STEP 3 · ASSUMPTIONS', 'What the model assumes, and whether it was checked')
table(s, 0.6, 1.45, [4.6, 4.45, 3.1], [
    ['Assumption', 'What it means here', 'Checked?'],
    ['Linear relation', '1 more dB shifts the outcome by the same amount everywhere', 'by eye on the raw data plots'],
    ['Errors normal, same spread', 'the misses of the model look alike for short and long values', 'time and path only: not fully met'],
    ['Person effects normal', 'baselines and slopes are bell-shaped across people', 'no'],
    ['Trend linear and shared', 'each repetition adds the same change, in every scenario', 'no'],
    ['Repetitions independent given the person', 'no extra likeness of repetitions within one scenario', 'no; not modelled'],
    ['Missing data unrelated to the outcome', 'repetitions without EEG are not special ones', 'no']], 13, 0.55)
card(s, 0.6, 5.5, 12.15, 1.3, 'HOW THE p-VALUES ARE OBTAINED', [
    'Linear models: fitted by REML, with Satterthwaite degrees of freedom, which account for the small number of subjects. The logistic model (attempts) is fitted by the Laplace method.'])

for group, n in (('Residents', 21), ('Experts', 10)):
    s = content('STEP 3 · %s · ALL SLOPES' % group.upper(), group + ': a slope whose interval crosses zero shows no clear relation',
                MIXED + ' · dot = slope in SD units, line = 95 %% interval, n = %d, not corrected' % n)
    pic(s, FIG + 'L_%s_slopes.png' % group, 0.5, 1.4, 9.1, 5.6)
    if group == 'Residents':
        items = ['Within (left): all eight intervals include zero, and all slopes are smaller than 0.1 SD.',
                 'Between (right): only accuracy with betaGrasp excludes zero (p = .023, corrected .44).']
    else:
        items = ['Within (left): all eight intervals include zero.',
                 'Between (right): PS and path with betaExit exclude zero (p = .007 and .026; corrected .11 and .39).',
                 'Between intervals are wide: only 10 people.']
    card(s, 9.75, 1.55, 3.0, 5.2, 'READING', items)

    s = content('STEP 3 · %s · WITHIN' % group.upper(), group + ': the same person at different repetitions',
                MIXED + ' · raw data, not adjusted for scenario, repetition or time')
    pic(s, FIG + 'L_%s_within.png' % group, 0.5, 1.35, 12.3, 4.75)
    card(s, 0.6, 6.2, 12.15, 0.8, 'HOW TO READ', [('Dot = repetition, line = one subject. Lines tilting both ways inside a round cloud = no relation shared by the subjects.', {})], 13)

    s = content('STEP 3 · %s · BETWEEN' % group.upper(), group + ': one dot per person',
                MIXED + ' · raw data: not adjusted, so it can differ from the model slope')
    pic(s, FIG + 'L_%s_between.png' % group, 0.5, 1.35, 12.3, 4.75)
    card(s, 0.6, 6.2, 12.15, 0.8, 'HOW TO READ', [(
        'Mean of all repetitions of each person. Widely scattered dots: the line is poorly determined.' if group == 'Residents'
        else 'betaExit row: path and PS follow the line more closely (the lead of step 2). 10 dots only.', {})], 13)

    rows = [['Outcome', 'Feature', 'Within: slope (95 % CI)', 'p', 'corr. p', 'Between: slope (95 % CI)', 'p', 'corr. p']]
    mark = []
    for outcome in ('time', 'path', 'accuracy', 'PS'):
        for feat in [f for g, f in NAMES if g == group]:
            line = [outcome, NAMES[(group, feat)]]
            for term in ('within', 'between'):
                r = [x for x in main if (x['group'], x['outcome'], x['feature'], x['term']) == (group, outcome, feat, term)][0]
                line += ['%s (%s, %s)' % (num(r['b']), num(r['lo']), num(r['hi'])), fp(r['p']), '%.2f' % float(r['p_holm'])]
                if float(r['p']) < 0.05:
                    mark.append(len(rows))
                if r['random_part'] == 'INTERCEPT ONLY' and '*' not in line[0]:
                    line[0] += ' *'
            rows.append(line)
    s = content('STEP 3 · %s · NUMBERS' % group.upper(), group + ': mixed model results', 'tableL_mixed.csv')
    table(s, 0.6, 1.45, [1.25, 2.35, 2.45, 0.7, 0.75, 2.45, 0.7, 0.75], rows, 12, 0.42, mark)
    card(s, 0.6, 5.6, 12.15, 1.25, 'HOW TO READ', [
        'Slope = change of the outcome per 1 dB (time in s; accuracy and PS in points). Coloured = uncorrected p < .05. * = intercept only.',
        'Example: experts, PS, betaExit, between = -25: per 1 dB more, PS is 25 points lower; the experts span only about 0.6 dB.'
        if group == 'Experts' else
        'Example: residents, accuracy, betaGrasp, between = -9: a resident 1 dB higher than another scores 9 accuracy points less.'], 13)

s = content('STEP 3 · MODEL CHECK', 'Are the errors of the time and path models well behaved?', MIXED + ' · first feature (betaGrasp)')
pic(s, FIG + 'L_Residents_errors.png', 0.5, 1.4, 5.0, 4.0)
pic(s, FIG + 'L_Experts_errors.png', 5.6, 1.4, 5.0, 4.0)
tb(s, 0.6, 5.45, 4.8, 0.3, ['Residents'], size=13, color=TEAL, bold=True)
tb(s, 5.7, 5.45, 4.8, 0.3, ['Experts'], size=13, color=TEAL, bold=True)
card(s, 10.75, 1.45, 2.0, 4.0, 'READING', [('Good: bell shape around 0, same spread from left to right.', {}),
                                        ('Seen: long right tail; errors grow with the predicted value.', {})], 13)
card(s, 0.6, 5.85, 12.15, 1.05, 'CONSEQUENCE', ['Read the time and path p-values with caution. A version with logged values has not been run.'])

# ================================================================== attempts
dark('Attempts needed to move on', 'Residents only: does the EEG at the start of a scenario say how quickly it will be passed?')

s = content('ATTEMPTS · THE RULE', 'A real example: IR02, scenario 6', 'PS from the metrics files; EEG from tableL_repetitions.csv')
table(s, 0.6, 1.45, [1.3, 0.9, 1.1, 1.0, 1.4, 1.8, 0.95], [
    ['Repetition', 'PS', 'PS >= 75', 'In a row', 'passed', 'betaGrasp (dB)', 'Time (s)'],
    ['1', '78.0', 'yes', '1', '-', '0.69', '81'],
    ['2', '64.7', 'no', '0', '-', '1.44', '176'],
    ['3', '79.4', 'yes', '1', '0', '2.83', '67'],
    ['4', '73.3', 'no', '0', '0', '0.32', '70'],
    ['5', '80.2', 'yes', '1', '0', '0.78', '85'],
    ['6', '79.8', 'yes', '2', '0', 'no usable EEG', '-'],
    ['7', '79.4', 'yes', '3', '1', 'no usable EEG', '-']], 14, 0.42)
card(s, 9.45, 1.45, 3.3, 5.3, 'WHAT THE MODEL GETS', [
    'One row for each of attempts 3 to 7 (nobody can pass before 3).',
    'passed = 0, 0, 0, 0, 1.',
    'Every row carries the values of repetitions 1 and 2: betaGrasp 1.07 dB, PS 71.3.',
    'A scenario never passed has 0 in every row: it stays in, and no number is invented.'])

s = content('ATTEMPTS · THE MODEL', 'A logistic mixed model on the chance of passing at each attempt', MIXED)
tb(s, 0.6, 1.4, 12.1, 0.8, ['1)  passed ~ Attempt + Scene + EEG_within + EEG_between + (1 | subject)',
                            '2)  passed ~ Attempt + Scene + PS_within + PS_between + EEG_within + EEG_between + (1 | subject)'],
   size=16, color=TEAL, bold=True)
card(s, 0.6, 2.45, 4.0, 4.35, 'WHY THIS WAY', [
    'The outcome is yes / no, so a logistic model.',
    'EEG from repetitions 1-2 comes before anyone can have passed, so it cannot be a result of passing.',
    'Scenarios never passed are kept, without inventing a number of attempts.'])
card(s, 4.72, 2.45, 4.0, 4.35, 'WHO AND HOW TO READ', [
    '21 residents, 125 scenarios, 404 attempts, 107 passes.',
    'Slope > 0: passing sooner. Slope < 0: passing later.',
    'Version 1: do people or scenarios starting with more of the feature pass sooner?',
    'Version 2: the same, among those who started with a similar PS.'])
card(s, 8.84, 2.45, 3.91, 4.35, 'ASSUMPTIONS', [
    'The log-odds of passing change linearly with each term.',
    'Attempts of a person are independent once person, scenario and attempt number are known.',
    'The model does not use how many successes are already in a row.',
    'Random intercept only.'])

s = content('ATTEMPTS · DATA', 'Starting EEG against the number of attempts', MIXED + ' · one dot per resident and scenario')
pic(s, FIG + 'L_Residents_attempts.png', 0.5, 1.4, 9.3, 5.6)
card(s, 9.95, 1.55, 2.8, 5.2, 'READING', [
    'Filled = passed; open = never passed.',
    'At every value of the EEG there are both fast and slow scenarios.',
    'Scenario difficulty and the person are not removed in this plot; the model does that.'])

rows = [['Feature', 'Term', 'Without PS: slope (95 % CI)', 'p', 'corr. p', 'With PS: slope (95 % CI)', 'p']]
mark = []
for feat in ('betaGrasp', 'thetaExit'):
    for term in ('within', 'between'):
        a = [x for x in L if (x['model'], x['feature'], x['term']) == ('passed', feat, term)][0]
        b = [x for x in L if (x['model'], x['feature'], x['term']) == ('passed + PS', feat, term)][0]
        if float(a['p']) < 0.05:
            mark.append(len(rows))
        rows.append([NAMES[('Residents', feat)], term, '%s (%s, %s)' % (num(a['b']), num(a['lo']), num(a['hi'])), fp(a['p']),
                     '%.2f' % float(a['p_holm']), '%s (%s, %s)' % (num(b['b']), num(b['lo']), num(b['hi'])), fp(b['p'])])
s = content('ATTEMPTS · RESULT', 'Both versions of the model', 'tableL_mixed.csv · slopes are log-odds of passing per 1 dB; version 2 is not corrected')
table(s, 0.6, 1.45, [2.6, 1.1, 3.05, 0.75, 0.9, 3.0, 0.75], rows, 13, 0.45, mark)
card(s, 0.6, 4.0, 4.0, 2.8, 'WITHOUT PS', ['Residents with more beta in movement than at grasp had a lower chance of passing at each attempt (p = .020; corrected .40).'], 15)
card(s, 4.72, 4.0, 4.0, 2.8, 'WITH STARTING PS', ['The slope goes from -1.11 to -0.86 and its interval now includes zero (p = .089).'], 15)
card(s, 8.84, 4.0, 3.91, 2.8, 'MEANING', ['Part of what beta suggested was already visible in how well they started. Whether anything remains cannot be said with 21 residents.'], 15)

# ================================================================== conclusions
dark('Conclusions', 'What can be said, what cannot, and what to do next')

s = content('CONCLUSIONS', 'What these results can and cannot say')
card(s, 0.6, 1.45, 4.0, 5.3, 'CAN SAY', [
    'With the cluster contrasts we found no relation with performance that survives correction.',
    'No within-person relation appears, not even before correction.'], 15)
card(s, 4.72, 1.45, 4.0, 5.3, 'CANNOT SAY', [
    'That EEG and performance are unrelated.',
    'Between people, only strong relations are reliably found: r of about 0.6 with 21 residents, about 0.8 with 10 experts (80 % power, one test, uncorrected; approximate calculation).'], 15)
card(s, 8.84, 1.45, 3.91, 5.3, 'LIMITS', [
    'The expert pattern was found among many tests.',
    'Time and path errors are not well behaved on the raw scale.',
    '0.2 s spectral windows cannot separate 4-8 Hz from its neighbours, so it is not called theta in a strict sense.',
    'Several model assumptions were not checked.'], 15)

s = content('NEXT STEPS · TO DISCUSS', 'Three possible directions')
card(s, 0.6, 1.45, 4.0, 4.0, 'CHECK', ['Repeat the time and path models on logged values, and check the remaining assumptions.'], 16)
card(s, 4.72, 1.45, 4.0, 4.0, 'TEST THE LEAD', ['Fix the expert hypothesis (beta, movement vs exit; PS and path) before new data, and test only that.'], 16)
card(s, 8.84, 1.45, 3.91, 4.0, 'CLOSE', ['Report the result as null for these features.'], 16)

# ================================================================== appendix
dark('Appendix: the other correlation figures', 'Rows = grasp, movement, exit, contrast. Columns = behaviour. One dot per subject.')

for group, question, cluster, name in (
        ('Residents', 'A change', 'Beta, movement vs grasp', 'Residents_A_change_Beta_movement_vs_grasp'),
        ('Residents', 'A change', 'Theta (4-8 Hz), movement vs exit', 'Residents_A_change_Theta_4_8_Hz_movement_vs_exit'),
        ('Residents', 'B start', 'Beta, movement vs grasp', 'Residents_B_start_Beta_movement_vs_grasp'),
        ('Residents', 'B start', 'Theta (4-8 Hz), movement vs exit', 'Residents_B_start_Theta_4_8_Hz_movement_vs_exit'),
        ('Residents', 'C level', 'Beta, movement vs grasp', 'Residents_C_level_Beta_movement_vs_grasp'),
        ('Experts', 'A change', 'Beta, movement vs grasp', 'Experts_A_change_Beta_movement_vs_grasp'),
        ('Experts', 'A change', 'Beta, movement vs exit', 'Experts_A_change_Beta_movement_vs_exit'),
        ('Experts', 'C level', 'Beta, movement vs grasp', 'Experts_C_level_Beta_movement_vs_grasp')):
    R = [r for r in K if (r['group'], r['question'], r['cluster']) == (group, question, cluster) and r['p'] != 'NaN']
    best = min(R, key=lambda r: float(r['p']))
    ns = sorted({int(r['n']) for r in R})
    s = content('APPENDIX · %s · %s' % (group.upper(), question.upper()), cluster, CORR)
    pic(s, FIG + 'K_' + name + '.png', 0.5, 1.4, 9.3, 5.6)
    card(s, 9.95, 1.55, 2.8, 5.2, 'READING', [
        'Subjects: %s.' % ' to '.join(str(v) for v in ns),
        'Tests: %d, %d with p < .05.' % (len(R), sum(float(r['p']) < 0.05 for r in R)),
        'Smallest p: %s (%s, %s; r = %.2f), corrected %.2f.' % (fp(best['p']), best['eeg'], best['behaviour'], float(best['r']), float(best['p_holm']))])

prs.save(OUT)
print('saved', OUT, len(prs.slides), 'slides')
