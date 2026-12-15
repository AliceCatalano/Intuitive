from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.oxml.ns import qn
from PIL import Image
import os, copy

ROOT = '/home/acatalano/Desktop/Intuitive/'
DS = ROOT + 'DataStructures/'
OUT = ROOT + 'EEG_atlas_v2.pptx'

NAVY = RGBColor(0x1E, 0x2A, 0x38); TEAL = RGBColor(0x0E, 0x7C, 0x7B)
CARD = RGBColor(0xEE, 0xF2, 0xF5); CODEBG = RGBColor(0xE6, 0xEB, 0xF0)
TXT = RGBColor(0x1F, 0x29, 0x37); MUTED = RGBColor(0x5B, 0x65, 0x73)
WHITE = RGBColor(0xFF, 0xFF, 0xFF); ICE = RGBColor(0xC9, 0xD6, 0xE3)
GOOD = RGBColor(0x0E, 0x7C, 0x7B); WARN = RGBColor(0xB4, 0x53, 0x09)
HEAD, BODY, MONO = 'Cambria', 'Calibri', 'Courier New'

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W = 13.333


def tb(slide, x, y, w, h, paras, size=13, color=TXT, font=BODY, bold=False, anchor=MSO_ANCHOR.TOP, margin=0.05, align=PP_ALIGN.LEFT):
    """paras: list of str | (str, opts) | list-of-runs; opts: bullet, bold, color, size, font, space"""
    s = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = s.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ('margin_left', 'margin_right', 'margin_top', 'margin_bottom'):
        setattr(tf, m, Inches(margin))
    first = True
    for para in paras:
        opts = {}
        if isinstance(para, tuple): para, opts = para
        p = tf.paragraphs[0] if first else tf.add_paragraph(); first = False
        p.alignment = align
        runs = para if isinstance(para, list) else [(para, {})]
        for rt in runs:
            t, ro = (rt, {}) if isinstance(rt, str) else rt
            r = p.add_run(); r.text = t
            f = r.font; f.name = ro.get('font', opts.get('font', font)); f.size = Pt(ro.get('size', opts.get('size', size)))
            f.bold = ro.get('bold', opts.get('bold', bold)); f.color.rgb = ro.get('color', opts.get('color', color))
            f.italic = ro.get('italic', False)
        p.space_after = Pt(opts.get('space', 4))
        if opts.get('bullet'):
            pPr = p._p.get_or_add_pPr(); pPr.set('marL', str(Inches(0.2))); pPr.set('indent', str(-Inches(0.17)))
            bu = pPr.makeelement(qn('a:buChar'), {'char': '•'}); pPr.append(bu)
    return s


def rect(slide, x, y, w, h, fill=CARD, rounded=True):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = fill; s.line.fill.background(); s.shadow.inherit = False
    if rounded: s.adjustments[0] = 0.04
    return s


def card(slide, x, y, w, h, head, items, size=14, code=False):
    rect(slide, x, y, w, h, CODEBG if code else CARD)
    paras = []
    if head: paras.append((head, {'bold': True, 'color': TEAL, 'size': 12, 'font': BODY, 'space': 6}))
    for it in items:
        if code: paras.append((it, {'font': MONO, 'size': size - 1, 'space': 0}))
        elif isinstance(it, tuple): paras.append(it)
        else: paras.append((it, {'bullet': True, 'size': size}))
    tb(slide, x + 0.12, y + 0.08, w - 0.24, h - 0.16, paras, size=size)


def header(slide, kicker, title):
    tb(slide, 0.6, 0.32, 12, 0.3, [kicker], size=11, color=TEAL, bold=True, margin=0)
    tb(slide, 0.6, 0.58, 12.1, 0.7, [title], size=26, color=TXT, font=HEAD, bold=True, margin=0)


def footer(slide, text):
    tb(slide, 0.6, 7.02, 12.1, 0.3, [text], size=10, color=MUTED, margin=0)


def content(kicker, title, foot=None, notes=None):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = WHITE
    header(s, kicker, title)
    if foot: footer(s, foot)
    if notes: s.notes_slide.notes_text_frame.text = notes
    return s


def dark(title, sub, notes=None):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid(); s.background.fill.fore_color.rgb = NAVY
    tb(s, 0.9, 2.6, 11.5, 1.0, [title], size=36, color=WHITE, font=HEAD, bold=True, margin=0)
    tb(s, 0.9, 3.75, 11.5, 1.2, [sub], size=16, color=ICE, margin=0)
    if notes: s.notes_slide.notes_text_frame.text = notes
    return s


def pic(slide, path, x, y, w, h):
    full = path if path.startswith('/') else DS + path
    if not os.path.exists(full):
        raise FileNotFoundError(full)
    iw, ih = Image.open(full).size
    sc = min(w / iw, h / ih); pw, ph = iw * sc, ih * sc
    p = slide.shapes.add_picture(full, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))
    p.name = os.path.basename(full)
    return p


def table(slide, x, y, w, rows, colw=None, size=11, rowh=0.3, head_fill=NAVY):
    nr, nc = len(rows), len(rows[0])
    t = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(rowh * nr)).table
    if colw:
        for i, cw in enumerate(colw): t.columns[i].width = Inches(cw)
    for r in range(nr):
        t.rows[r].height = Inches(rowh)
        for c in range(nc):
            cell = t.cell(r, c); cell.margin_left = cell.margin_right = Inches(0.06)
            cell.margin_top = cell.margin_bottom = Inches(0.02)
            val = rows[r][c]; color = None
            if isinstance(val, tuple): val, color = val
            cell.text = str(val)
            for p in cell.text_frame.paragraphs:
                for rn in p.runs:
                    rn.font.size = Pt(size); rn.font.name = BODY
                    rn.font.bold = (r == 0) or (color is not None)
                    rn.font.color.rgb = WHITE if r == 0 else (color or TXT)
            cell.fill.solid()
            cell.fill.fore_color.rgb = head_fill if r == 0 else (CARD if r % 2 else WHITE)
    return t


A2 = DS + 'Figures_atlas_v2/'
FG = DS + 'Figures_claude_figs/'
RES = DS + 'Figures_IR_ERDERS_avgref/'
FL = DS + 'Figures_IR_FirstLast/'
L3 = DS + 'Figures_IR_ERDERS_avgref_Last3/'

# ---------------------------------------------------------------- 1 title
dark('Intuitive EEG: results atlas, version 2',
     'Motor and Frontal regions · outliers removed at 3 SD · one y scale per figure · experts and residents analysed separately, never compared directly',
     notes='Built 2026-12-04 from the files regenerated after IR22 and IR25 were re-cleaned. Statistics in this deck were recomputed '
           'in Python from the saved result files (ERD_ERS_Modulation_*_ROI_bands.mat) with the same 3 SD rule as the MATLAB scripts; '
           'they are for reading the figures and need to be checked against the MATLAB console output before going into a paper.')

# ---------------------------------------------------------------- 2 what changed
s = content('Scope', 'What this atlas contains, and what was removed')
card(s, 0.6, 1.5, 6.0, 5.2, 'Decisions applied to every figure', [
    'Two regions only: Motor = left and right joined (channels 15 20 10 13 19 9), Frontal (4 5 6). Visual removed.',
    'Subjects more than 3 SD from the group mean are removed, per band (claude_drop_outliers.m).',
    'One common y scale for all panels of a figure.',
    'Experts and residents are never plotted on the same axes: they do different tasks.',
    'Removed analyses: successful vs unsuccessful repetitions, repetitions merged across scenarios for residents, experts per suture point.'], size=13)
card(s, 6.8, 1.5, 5.93, 5.2, 'State of the data behind it', [
    'IR22 re-cleaned: its occipital electrodes are now normal.',
    ('IR25 re-cleaned, but O2 and Oz were not removed before ICA, so they are still bad. Irrelevant now that Visual is out, but they still inflate IR25\'s global normalisation.', {'bullet': True, 'size': 13, 'color': WARN}),
    ('Spectral peak results (FOOOF) and the peak-by-point figures come from files dated 26 November, before the re-cleaning: not refreshed.', {'bullet': True, 'size': 13, 'color': WARN}),
    'ROI measures, tests and cluster tests were recomputed on 4 December.'], size=13)
footer(s, 'Scripts: Task12_Exp_ERD_ERS_ROI.m · claude_Task_Res_ERDERS_ROI.m · claude_Res_Modulation_FirstLast_plot.m · claude_figs.m · claude_Report_ERDERS_figs.m')

# ---------------------------------------------------------------- 3 sample
s = content('Sample', 'Who is in each analysis')
table(s, 0.6, 1.5, 12.1, [
    ['Group', 'In the files', 'Analysed (beta / alpha)', 'Removed', 'Why'],
    ['Residents', '21 (IR02 ... IR25)', '19 / 20', 'IR04 (both bands)', 'no usable slots, all values empty'],
    ['', '', '', 'IR14 (beta only)', 'mean modulation 4.74, 3.9 SD from the group mean'],
    ['Experts Task 2', '10 (IE01-05, IE07-11)', '10 / 10', 'none', 'largest deviation 2.2 SD'],
    ['Experts Task 1', '10', '10 / 10', 'none', 'largest deviation 1.7 SD'],
], colw=[1.9, 2.3, 2.4, 2.1, 3.4], size=13, rowh=0.55)
card(s, 0.6, 4.55, 6.0, 2.2, 'Within the tests', [
    'First vs last per scenario: 15 or 16 residents with at least two valid repetitions in that scenario',
    'Experts Task 1 scenario test: 8 of 10 experts have all six scenarios'], size=13)
card(s, 6.8, 4.55, 5.93, 2.2, 'Reading the rule', [
    'With n subjects the largest possible z is (n-1)/sqrt(n): 4.2 for 20 residents, but never above 3 for 10 experts. The rule can only flag residents.'], size=13)
footer(s, 'Computed from DataStructures/ERD_ERS_Modulation_IR_ROI_bands_avgref.mat and the two expert files, same rule as claude_drop_outliers.m')

# ---------------------------------------------------------------- 4 visual
s = content('Region choice', 'Visual region removed: three residents have a broken occipital electrode')
pic(s, A2 + 'F1_visual_check.png', 0.5, 1.4, 8.1, 4.1)
card(s, 8.8, 1.45, 3.95, 5.3, 'What the data show', [
    'IR09, IR13 and IR25: one or two occipital electrodes have exit-window beta of 3.8-8.7 where typical channels sit near -0.5; their raw SD is also 2.5-4.7 times the median channel.',
    'IR22 is now normal. IR25 is not: O2 and Oz were never removed before ICA.',
    'IR21 Oz is high with a normal SD: likely rhythmic, left in.',
    'Excluding the broken electrodes would leave one electrode for three residents, a different one each time.',
    'Decision: Visual dropped from all analyses.'], size=12)
card(s, 0.6, 5.65, 8.0, 1.1, None, [
    ('The broken electrodes still inflate the global mean used for normalisation in those residents, which shrinks their motor and frontal values. Not corrected yet.', {'size': 12, 'color': WARN})])
footer(s, 'Data: IR_Task/ERDS_avgref/IR_norm_exit.mat (beta 15-25 Hz, window -2..0 s before exit) · afterICA.set channel SD')

# ---------------------------------------------------------------- 5 metrics
s = content('Reading the measures', 'ERD is at a floor, so modulation is ERS plus a constant')
pic(s, A2 + 'F2_metric_check.png', 0.5, 1.4, 12.3, 3.9)
card(s, 0.6, 5.4, 6.0, 1.45, 'What it means', [
    'ERD (minimum of ROI power over time, normalised by the mean over everything) sits at -0.83 to -0.92 in beta, with a slot-to-slot SD of 0.03-0.07.',
    'Correlation of modulation with ERS: 0.99-0.999 in every group, ROI and band.'], size=12)
card(s, 6.8, 5.4, 5.93, 1.45, 'Consequence', [
    'Every "modulation" result is an ERS result. ERD carries no information as computed, because the minimum over time of one slot\'s noisy power is always a small fraction of the mean.',
    'No normalisation change proposed here.'], size=12)
footer(s, 'Beta, Motor, residents and Task-2 experts after outlier removal · figure: Figures_atlas_v2/F2_metric_check.png')

# ---------------------------------------------------------------- 6 residents scenario beta
s = content('Residents · across scenarios', 'Beta: modulation is flat across the six scenarios')
pic(s, RES + 'IR_Beta_by_scenario.png', 0.5, 1.35, 7.6, 5.55)
card(s, 8.3, 1.45, 4.43, 5.3, 'Numbers', [
    'Modulation, Motor: 0.9-1.15 across scenarios; Frontal: 1.3-1.55.',
    'Friedman across scenarios (subject means, 15 residents with all six): Motor chi2 = 9.4, p = 0.094; Frontal chi2 = 9.6, p = 0.089.',
    'Alpha: p = 0.32 (Motor) and 0.37 (Frontal).',
    'Scenario 4 is slightly higher than 3 in both regions, nothing else stands out.',
    ('Each resident has a different number of repetitions per scenario, because of the 3-success rule: scenarios are not matched in practice.', {'bullet': True, 'size': 12, 'color': WARN})], size=12)
footer(s, 'DataStructures/Figures_IR_ERDERS_avgref/ · claude_Task_Res_ERDERS_ROI.m · mean ± SD across residents, n >= 3 per point')

s = content('Residents · across scenarios', 'Alpha: same picture, larger values and larger spread')
pic(s, RES + 'IR_Alpha_by_scenario.png', 0.5, 1.35, 7.6, 5.55)
card(s, 8.3, 1.45, 4.43, 5.3, 'Numbers', [
    'Modulation, Motor: 2.5-2.9; Frontal: 3.9-5.0.',
    'No scenario effect: Friedman p = 0.32 (Motor), 0.37 (Frontal).',
    'The alpha ERD is the least rigid (-0.73 Motor), but modulation still tracks ERS (r = 0.99).'], size=12)
footer(s, 'DataStructures/Figures_IR_ERDERS_avgref/IR_Alpha_by_scenario.png')

# ---------------------------------------------------------------- 8 suture point
s = content('Residents · within a repetition', 'Modulation rises from suture point 1 to suture point 4')
pic(s, A2 + 'F4_res_point.png', 0.5, 1.35, 7.4, 5.4)
table(s, 8.1, 1.5, 4.63, [
    ['Band · region', 'n', 'Pt4 > Pt1', 'Friedman p', 'Holm'],
    ['Beta · Motor', '19', '15 of 19', '0.011', '0.064'],
    ['Beta · Frontal', '19', '18 of 19', '0.001', '0.007'],
    ['Alpha · Motor', '20', '14 of 20', '0.044', '0.22'],
    ['Alpha · Frontal', '20', '17 of 20', '0.005', '0.038'],
], colw=[1.5, 0.45, 0.95, 0.95, 0.78], size=11, rowh=0.42)
card(s, 8.1, 3.8, 4.63, 2.95, 'Reading', [
    'Pt4 > Pt1: residents whose modulation at point 4 is above point 1.',
    'Holm over all eight tests (scenario and point, both bands, both regions): Frontal beta and Frontal alpha survive, Motor beta is at 0.064.',
    ('Point order is confounded with time inside the repetition (fatigue, the epoch lying later in the recording, one step fewer remaining). Not a learning effect.', {'bullet': True, 'size': 11, 'color': WARN})], size=11)
footer(s, 'Subject means over scenarios and repetitions · figures: Figures_atlas_v2/F4_res_point.png, Figures_IR_ERDERS_avgref/IR_*_by_suture_point.png')

# ---------------------------------------------------------------- 9 first last
s = content('Residents · learning', 'First vs last repetition of each scenario: no change')
pic(s, FL + 'IR_modulation_avgref_firstlast_summary_Beta.png', 0.4, 1.35, 6.3, 4.4)
pic(s, FL + 'IR_modulation_avgref_firstlast_summary_Alpha.png', 6.65, 1.35, 6.3, 4.4)
card(s, 0.6, 5.85, 12.1, 0.95, None, [
    'Light = first valid repetition, dark = last (mean ± SD, one dot per resident). Differences are within ±0.15 in beta Motor, with no consistent direction. Scenario 4 is the only one where the last repetition is clearly higher, in both regions.'], size=12)
footer(s, 'DataStructures/Figures_IR_FirstLast/ · claude_Res_Modulation_FirstLast_plot.m')

s = content('Residents · learning', 'The paired tests: nothing survives correction')
table(s, 0.6, 1.5, 12.1, [
    ['Band · region', 'Largest first-to-last change', 'n', 'p (paired t)', 'p (Wilcoxon)', 'Holm, 24 tests'],
    ['Beta · Motor', 'Sc4: 1.09 to 1.24 (+0.15)', '15', '0.299', '0.188', '1.00'],
    ['Beta · Frontal', 'Sc4: 1.43 to 1.77 (+0.34)', '15', '0.018', '0.030', '0.42'],
    ['Alpha · Motor', 'Sc5: 2.56 to 3.15 (+0.60)', '15', '0.128', '0.359', '1.00'],
    ['Alpha · Frontal', 'Sc5: 4.03 to 4.79 (+0.76)', '15', '0.085', '0.169', '1.00'],
], colw=[2.0, 3.6, 0.7, 1.9, 1.9, 2.0], size=13, rowh=0.55)
card(s, 0.6, 4.5, 6.0, 2.3, 'Reading', [
    'Across all 24 tests (4 band-region pairs x 6 scenarios) the smallest corrected p is 0.42.',
    'The only nominal effect, Frontal beta in scenario 4, is a rise, not a drop, and does not survive correction.'], size=13)
card(s, 6.8, 4.5, 5.93, 2.3, 'Caveat', [
    'Statistics recomputed in Python from the saved files: first and last valid repetition per resident and scenario, at least two repetitions needed. The MATLAB script also runs pooled tests, a repeated-measures ANOVA and a mixed model; check those on the console.'], size=12)
footer(s, 'Subject-level paired tests on subject means over the four suture points')


# ---------------------------------------------------------------- 10b residents trial x point
s = content('Residents · learning', 'Beta modulation: first vs last trial and suture point, per scenario')
card(s, 0.6, 1.35, 6.0, 2.5, 'What is tested', [
    'Question: does the beta modulation change from the first to the last trial of a scenario (practice), and does it depend on the suture point?',
    'Model: two-way repeated-measures ANOVA, Trial (first, last) x Suture point (4), one per scenario and region (12 ANOVAs, 36 effects, Holm over the 36). Greenhouse-Geisser for the 4-level factor.',
    'Reading: Trial significant = practice effect. Point significant = the modulation depends on the suture point. Only the point effect = a task-phase effect, not practice.'], size=11)
card(s, 6.8, 1.35, 5.93, 2.5, 'Which trials and which residents', [
    'First = earliest repetition with all 4 suture points, last = latest repetition with all 4 points (at least 2 such repetitions needed).',
    'Skipped repetitions (skip list) and repetitions not performed never count. The 3 SD outlier rule is applied first (beta: IR14).',
    'This gives 14-16 residents per scenario (complete cases in the first and last trial at the same time would give only 10-13). Who is left out: next slide.'], size=11)
table(s, 0.6, 4.0, 12.1, [
    ['Region', 'Scenario (n)', 'Trial (practice)', 'Suture point', 'Trial x point'],
    ['Motor', '1 (16) / 2 (15) / 3 (15)', 'p = 0.31 / 0.72 / 0.99', 'p = 0.099 / 0.017 / 0.146', 'p >= 0.19'],
    ['Motor', '4 (15) / 5 (15) / 6 (14)', 'p = 0.33 / 0.98 / 0.51', 'p = 0.45 / 0.13 / 0.40', 'p >= 0.39'],
    ['Frontal', '1 (16) / 2 (15) / 3 (15)', 'p = 0.10 / 0.76 / 0.13', 'p = 0.033 / 0.0001 / 0.40', 'p >= 0.37'],
    ['Frontal', '4 (15) / 5 (15) / 6 (14)', 'p = 0.049 / 0.92 / 0.35', 'p = 0.80 / 0.58 / 0.94', 'p >= 0.20'],
], colw=[1.2, 3.0, 2.9, 2.9, 2.1], size=11, rowh=0.36)
card(s, 0.6, 5.9, 12.1, 0.95, None, [
    'Result: no practice effect (the only nominal one, Frontal scenario 4, p = 0.049, does not survive Holm). A point effect in Frontal scenario 2 (p = 0.0001, Holm 0.005); Motor scenario 2 (0.017) and Frontal scenario 1 (0.033) do not survive Holm. No interaction. Variant with the first repetition taken even with fewer than 4 points (mixed model): same conclusion.'], size=11)
footer(s, 'Python recomputation of the MATLAB function claude_res_trial_by_point.m (to be run in MATLAB; the console prints the same table and the exclusions)')

# ---------------------------------------------------------------- 10c exclusions
s = content('Residents · learning', 'Who is left out of each scenario, and why')
table(s, 0.6, 1.4, 12.1, [
    ['Resident', 'Reason', 'Scenarios affected'],
    ['IR04', 'no usable repetition at all (all values empty)', 'all six (excluded everywhere)'],
    ['IR14', 'beta outlier: mean modulation 4.74, 3.9 SD above the group mean', 'all six (beta only)'],
    ['IR13', 'no repetition with a value (0 usable)', 'all six (0 usable in Sc1-Sc4 and Sc6, 1 in Sc5)'],
    ['IR09', 'no repetition with a value', 'Sc1, Sc2, Sc4, Sc5, Sc6 (0 usable, except 1 in Sc2)'],
    ['IR07', 'none or only 1 usable repetition (need 2)', 'all six (0 usable in Sc3, Sc5, Sc6; 1 in Sc1, Sc2, Sc4)'],
    ['IR06', 'none or only 1 usable repetition', 'Sc4 (1), Sc5 (0), Sc6 (0)'],
    ['IR24', '3 repetitions have a value but only 1 has all 4 suture points', 'Sc2, Sc3'],
    ['IR12', '3 repetitions have a value but only 1 has all 4 points', 'Sc6'],
    ['IR17', 'only 1 usable repetition', 'Sc3'],
], colw=[1.3, 6.2, 4.6], size=10, rowh=0.32)
card(s, 0.6, 5.3, 12.1, 1.55, 'Reading', [
    'Counts per scenario (beta, same in Motor and Frontal): Sc1 16, Sc2 15, Sc3 15, Sc4 15, Sc5 15, Sc6 14 residents of 21.',
    '"No repetition with a value" = either not performed, in the skip list, or without EEG/needle data; the MATLAB console distinguishes these (performed vs with a value) and prints the same list for every scenario.',
    'Derived from the saved files in Python; the authoritative list is the console output of claude_Res_Modulation_FirstLast_plot.m, section 6 and 12b.'], size=11)
footer(s, 'Selection rule: at least 2 usable repetitions in the scenario; for the trial x point test the first and last must have all 4 suture points')

# ---------------------------------------------------------------- 11 last3
s = content('Residents · successful repetitions', 'Only the three successful repetitions of each scenario')
pic(s, L3 + 'IR_Last3_Beta_1_newFilt.png', 0.5, 1.35, 7.6, 5.55)
card(s, 8.3, 1.45, 4.43, 5.3, 'Reading', [
    'Same measures, restricted to the three repetitions that let the resident move on (grey lines = single residents).',
    'Modulation Motor 0.85-1.12 and Frontal 1.4-1.6 over the six scenarios: no trend.',
    'The shape matches the all-repetitions figure, so the 3-success restriction does not change the picture.',
    'No test was run on this subset.'], size=12)
footer(s, 'DataStructures/Figures_IR_ERDERS_avgref_Last3/ · claude_Task_Res_ERDERS_ROI.m, part 2')

# ---------------------------------------------------------------- 12 experts T2
s = content('Experts · Task 2', 'Twenty repetitions of one scenario: no learning curve')
pic(s, A2 + 'F3_experts_T2_Beta.png', 0.4, 1.35, 6.35, 3.3)
pic(s, A2 + 'F3_experts_T2_Alpha.png', 6.6, 1.35, 6.35, 3.3)
table(s, 0.6, 4.8, 12.1, [
    ['Band · region', 'First 3 reps', 'Last 4 reps', 'p (paired t)', 'Mean rank corr. repetition-modulation', 'p'],
    ['Beta · Motor', '1.22', '1.17', '0.49', '-0.06 (7 of 10 negative)', '0.40'],
    ['Beta · Frontal', '1.86', '1.70', '0.12', '-0.07 (6 of 10)', '0.31'],
    ['Alpha · Motor', '3.25', '2.79', '0.17', '-0.13 (5 of 10)', '0.20'],
    ['Alpha · Frontal', '4.99', '4.39', '0.10', '-0.12 (7 of 10)', '0.14'],
], colw=[2.0, 1.5, 1.5, 1.6, 4.3, 1.2], size=12, rowh=0.38)
footer(s, 'Subject means over the four points · same y scale in all panels · figures: Figures_atlas_v2/F3_experts_T2_*.png, Figures_Report_ERDERS/IE_*_by_repetition.png')


# ---------------------------------------------------------------- 12b experts first 3 vs last 3
s = content('Experts · Task 2', 'Beta modulation, first 3 vs last 3 repetitions')
table(s, 0.6, 1.5, 12.1, [
    ['Region', 'First 3', 'Last 3', 'Shapiro-Wilk on the differences', 'Test chosen', 'p'],
    ['Motor', '1.22', '1.20', 'W = 0.84, p = 0.038: not normal', 'Wilcoxon (paired t: 0.81)', '0.375'],
    ['Frontal', '1.86', '1.69', 'W = 0.93, p = 0.47: normal', 'paired t (Wilcoxon: 0.28)', '0.108'],
], colw=[1.4, 1.2, 1.2, 3.8, 3.2, 1.3], size=13, rowh=0.5)
table(s, 0.6, 3.3, 12.1, [
    ['Repeated-measures ANOVA (Greenhouse-Geisser)', 'Effect', 'F', 'p'],
    ['Motor: period (first/last) x repetition (3)', 'period / repetition / interaction', '0.06 / 1.52 / 1.02', '0.81 / 0.25 / 0.36'],
    ['Frontal: period x repetition', 'period / repetition / interaction', '3.19 / 0.06 / 0.40', '0.11 / 0.86 / 0.62'],
    ['Both regions: period x area (Motor, Frontal)', 'period / area / interaction', '2.61 / 31.8 / 1.04', '0.14 / 0.0003 / 0.33'],
], colw=[4.6, 3.3, 2.4, 1.8], size=12, rowh=0.45)
card(s, 0.6, 5.35, 6.0, 1.45, 'Reading', [
    'No practice effect in the experts\' beta modulation: no period effect, no repetition effect, no interaction. The only significant term is Frontal above Motor.'], size=12)
card(s, 6.8, 5.35, 5.93, 1.45, 'Alpha, for completeness', [
    'Nothing for period in either region. Motor shows a period x repetition interaction (p = 0.046 with Greenhouse-Geisser, uncorrected; not corrected over the ANOVAs).'], size=12)
footer(s, 'Subject means over the four suture points, n = 10 · Python recomputation (Shapiro-Wilk, paired tests, pingouin rm_anova)')

# ---------------------------------------------------------------- 13 overview fig2
s = content('Overview', 'Motor region, beta: ERS and modulation for every design')
pic(s, FG + 'fig2_learning.png', 0.4, 1.3, 12.5, 5.2)
card(s, 0.6, 6.1, 12.1, 0.8, None, [
    'Experts Task 1 (six scenarios once, 8 experts with all six): Friedman p = 0.40 (beta Motor), 0.062 (alpha Motor), no scenario effect. Experts Task 2 as on the previous slide. Residents as on slides 6-9. Each group is on its own panels.'], size=11)
footer(s, 'DataStructures/Figures_claude_figs/fig2_learning.png · claude_figs.m')

# ---------------------------------------------------------------- 14 clusters
s = content('Residents · space', 'Cluster tests, last minus first repetition: only the exit epoch')
pic(s, FG + 'fig5_clusters.png', 0.3, 1.35, 8.6, 4.5)
card(s, 9.0, 1.45, 3.73, 5.3, 'Reading', [
    'All 32 channels, FieldTrip cluster test, 1000 permutations.',
    'Black dots mark channels of a cluster at p < 0.05.',
    'Exit theta: a widespread decrease. Exit alpha: a frontal decrease.',
    'No cluster in the grasp epoch, in beta or in gamma.',
    ('This test still uses every resident, with no 3 SD rule and with the Visual channels in. The frontal alpha decrease points the opposite way to the non-significant rise of frontal alpha modulation in the first-vs-last test; the two measures differ and this is not reconciled.', {'bullet': True, 'size': 11, 'color': WARN})], size=11)
footer(s, 'DataStructures/Figures_claude_figs/fig5_clusters.png · Task_Res_ClusterFirstLast.m (recomputed 4 December)')

# ---------------------------------------------------------------- 15 peaks
s = content('Residents · spectral peaks', 'Aperiodic-corrected spectra and dominant peak frequency')
pic(s, FG + 'fig7_spectraCorrected_residents.png', 0.3, 1.35, 6.4, 3.4)
pic(s, FG + 'fig4_peakhist.png', 6.6, 1.35, 6.4, 3.4)
card(s, 0.6, 4.95, 6.0, 1.85, 'Reading', [
    'Residents, n = 20 (IR04 not in the file). Alpha peaks sit near 8-13 Hz in both regions and both epochs; a second hump at 20-25 Hz is visible in both.',
    'One resident (yellow-green line) still has a 24 Hz peak in every panel after the re-run.'], size=12)
card(s, 6.8, 4.95, 5.93, 1.85, 'Method and refresh', [
    'Spectra from the raw epochs, FOOOF fit 4-35 Hz, curve = spectrum minus the 1/f fit. Refreshed on 4 December after IR22 and IR25 were re-cleaned.',
    ('FOOOF was still run on the left and right motor ROIs separately: Motor here is the mean of the two spectra, and in the histogram the left and right peaks are pooled, so each slot counts twice.', {'size': 11, 'color': WARN})], size=12)
footer(s, 'DataStructures/Figures_claude_figs/fig7_*.png, fig4_peakhist.png · Task_Res_FOOOF.m, claude_figs.m')

# ---------------------------------------------------------------- 15b peaks by point
s = content('Spectral peaks · suture point', 'Peak frequency by suture point: residents and experts')
pic(s, DS + 'Figures_Peaks_PerPoint/Summary/P1_peak_vs_point.png', 0.5, 1.3, 8.0, 5.45)
card(s, 8.7, 1.4, 4.1, 5.35, 'What is tested and what it shows', [
    'One spectrum per suture point and window (grasp -0.5..1.0 s, exit -2..0 s), motor channels, FOOOF on each; the peak is the highest one inside alpha (8-15 Hz) or beta (15-25 Hz); none found = no value.',
    'Residents: mean of the 3 successful repetitions of each scenario. Experts: Task 1 single repetition; Task 2 mean of the first 3 and of the last 3 repetitions.',
    'Alpha peak about 10-11 Hz and beta peak about 19-20 Hz at all four points in every group: no systematic shift with the point.',
    ('Experts of Task 2 have only 5-10 subjects with a peak per cell, so their curves are noisy (exit beta dips at point 2 in both the first 3 and the last 3). No statistical test was run on these.', {'size': 11, 'color': WARN})], size=11)
footer(s, 'Figures_Peaks_PerPoint/Summary/P1_peak_vs_point.png · claude_Peaks_PerPoint.m, refreshed 4 December (spectra and FOOOF caches recomputed)')

# ---------------------------------------------------------------- 16 summary
s = content('Summary', 'What holds, what does not')
table(s, 0.6, 1.4, 12.1, [
    ['Finding', 'Evidence', 'Status'],
    ['Modulation is ERS in disguise', 'ERD at a floor in beta (slot SD 0.03-0.07), r(modulation, ERS) >= 0.99 everywhere', ('solid, changes how results are read', GOOD)],
    ['No learning in residents (first vs last)', 'smallest Holm p = 0.42 over 24 tests', ('no effect found', MUTED)],
    ['No scenario effect in residents', 'Friedman p 0.09-0.37', ('no effect found', MUTED)],
    ['Modulation rises across suture points', 'Frontal beta p = 0.001 (Holm 0.007), Frontal alpha 0.005 (0.038); Motor weaker', ('present, confounded with time in the repetition', WARN)],
    ['No learning curve in experts (20 reps)', 'first 3 vs last 4 p = 0.10-0.49; no repetition trend', ('no effect found', MUTED)],
    ['Frontal modulation > Motor', '1.44 vs 1.04 (residents beta), 1.81 vs 1.20 (experts T2); all p <= 0.003', ('present everywhere; global-mean normalisation, not a functional claim', WARN)],
    ['Exit-epoch theta and alpha clusters (last vs first)', 'significant clusters, residents', ('to be redone with outliers removed', WARN)],
], colw=[3.5, 5.6, 3.0], size=11, rowh=0.62)
footer(s, 'Frontal vs Motor: paired across subjects, n = 19-20 residents, n = 10 experts')

# ---------------------------------------------------------------- 17 open
s = content('Next steps', 'Open issues, in the order I would close them')
card(s, 0.6, 1.5, 6.0, 5.3, 'Before this goes anywhere', [
    'Remove O2 and Oz from IR25 before ICA and rerun it; the same for IR09 (O2, Oz) and IR13 (O1, O2) in the normalisation.',
    'Refresh the FOOOF files (Task_Res_FOOOF.m, Task2_fooof.m) with the two-region definition.',
    'Add the 3 SD rule to the cluster tests, or decide it stays off there.',
    'Check the MATLAB console output (tests, rmANOVA, mixed model) against slides 9-10.'], size=13)
card(s, 6.8, 1.5, 5.93, 5.3, 'Decisions for you and your supervisor', [
    'ERD as computed carries no information. Keep reporting ERD and modulation, or report ERS alone?',
    'Point-order effect in residents: report it with the time-in-repetition caveat, or drop it?',
    'The first-vs-last scripts still contain a pooled-over-scenarios test, which merges scenarios; remove it?',
    'Experts heatmaps (repetition x suture point) still show the point dimension.'], size=13)
footer(s, 'Superseded decks: EEG_residents_analysis_atlas.pptx/.odp (50 slides, four-region version) remain unchanged')

prs.save(OUT)
print('saved', OUT, len(prs.slides._sldIdLst), 'slides')
