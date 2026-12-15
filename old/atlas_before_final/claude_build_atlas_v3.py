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
OUT = ROOT + 'EEG_atlas_v3.pptx'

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



# =====================================================================================
# 0  OPENING
# =====================================================================================
dark('Intuitive EEG: analysis atlas, version 3',
     'Every analysis step: why we did it, how the code does it, which subjects, which assumptions, what it produced, '
     'and which script and figure to open. Motor and Frontal regions, outliers removed at 3 SD, one y scale per figure',
     notes='Built 2026-12-04 after IR22 and IR25 were re-cleaned and the residents pipeline, the ROI measures, the tests and the FOOOF/peak files were rerun. '
           'The statistics on the slides were computed in Python from the saved result files with the same 3 SD rule as the MATLAB scripts; '
           'check them against the MATLAB console before they go into a paper. Paths are relative to /home/acatalano/Desktop/Intuitive.')

s = content('How to use this deck', 'One block per analysis, always in the same order')
card(s, 0.6, 1.5, 3.9, 4.9, 'Every analysis block', [
    'Why: the question it answers',
    'How: the calculation, with the code lines (file:line)',
    'Subjects: who is in, who is left out and why',
    'Results: figures + numbers, corrected vs uncorrected',
    'Footer: figure folder · script that made it'])
card(s, 4.72, 1.5, 3.9, 4.9, 'Sections', [
    '1 Data preparation (re-cleaning, events, epochs, coverage)',
    '2 Time-frequency and ROI measures (regions, outliers, scenarios, suture points)',
    '3 Residents: learning (first vs last, trial x point, clusters)',
    '4 Experts, Task 2',
    '5 Spectral peaks (FOOOF)',
    '6 Timing confounds',
    '7 What holds, not refreshed, next steps, script index'])
card(s, 8.84, 1.5, 3.9, 4.9, 'Where things are', [
    'Data: IR_Task/ERDS_avgref/ (residents), IE_Task/Task2/ (experts)',
    'Results (.mat, .csv) and figures: DataStructures/',
    'New in this version: Figures_atlas_v2/ (check figures), the trial x point test and the exclusion lists',
    '"p" = uncorrected; "Holm" = corrected within the family named on the slide'])


s = content('Scope', 'What changed since version 1, and what was removed')
card(s, 0.6, 1.5, 6.0, 5.3, 'Decisions applied to every analysis', [
    'Two regions only: Motor = left and right joined (channels 15 20 10 13 19 9), Frontal (4 5 6). Visual removed.',
    'Subjects more than 3 SD from the group mean are removed, per band (claude_drop_outliers.m, same rule in every script).',
    'One common y scale for all panels of a figure (claude_same_ylim.m).',
    'Experts and residents are never plotted or tested against each other: they do different tasks.',
    'Removed: successful vs unsuccessful repetitions, residents merged across scenarios, experts per suture point, left/right motor separately.'], size=13)
card(s, 6.8, 1.5, 5.93, 5.3, 'What was rerun on 4 December', [
    'IR22 and IR25 re-cleaned (IR25: O2 and Oz still bad, see Region choice).',
    'TFR, ROI measures, first-vs-last tests, cluster tests, FOOOF per slot, whole-repetition peaks and peaks per suture point.',
    'New analyses: trial x suture point per scenario, experts first 3 vs last 3, who is left out and why.',
    ('Not rerun: phase locking, gap spectra, FOOOF vs duration, per-scenario paired-test CSV. They are listed in section 7 with what to rerun.', {'bullet': True, 'size': 13, 'color': WARN})], size=13)
footer(s, 'Scripts: Task12_Exp_ERD_ERS_ROI.m · claude_Task_Res_ERDERS_ROI.m · claude_Res_Modulation_FirstLast_plot.m · claude_figs.m · claude_Report_ERDERS_figs.m')

s = content('Study design', 'Two groups, the same suture task, different amounts of practice')
table(s, 0.6, 1.5, 7.6, [
    ['', 'Experts (IE)', 'Residents (IR)'],
    ['Subjects in the files', '10: IE01-05, IE07-11', '20: IR02, IR05-IR14, IR16-IR19, IR21-IR25'],
    ['Analysed (beta / alpha)', '10 / 10', '19 / 20 (IR04 no data, IR14 beta outlier)'],
    ['Task', 'Task 2: scenario 4 x 20 reps; Task 1: 6 scenarios x 1', '6 scenarios x up to 10 reps'],
    ['Suture points', '4 per repetition', '4 per repetition'],
    ['Slots per subject', '80 = 20 x 4', '240 = 6 x 10 x 4'],
    ['Move-on rule', '-', '3 successful reps (score >= 75 %)'],
    ['Slots with data', '94 % (68-80 of 80)', '37 % (4-157 of 240)'],
], colw=[1.9, 2.7, 3.0], size=12, rowh=0.46)
card(s, 8.5, 1.5, 4.23, 3.4, 'Events locked to', [
    'GRASP (ERD): last grasp start before the needle entry',
    'EXIT (ERS): validated needle exit',
    'Times are seconds from the "go" marker MS<sc>_<rep>, not from the simulation start S (~30 s earlier)'])
card(s, 8.5, 5.05, 4.23, 1.75, 'Why so many empty resident slots', [
    'Residents stop a scenario after 3 successes, skip reps, or lose events at data boundaries; empty slots stay NaN'])
footer(s, 'Behaviour: DataStructures/GraspERD_Times_IR.mat, ExitERS_Times_IR.mat (21 rows incl. IR04) · experts: *_IE_T2.mat')

s = content('Pipeline', 'From the cleaned recording to a number, residents')
steps = [
    ('1 Clean', 'filter + ICA (same code as experts), average reference', '<subj>_afterICA.set'),
    ('2 Events', 'claude_Task_events_Residents_v2.m', '_graspERD_events / _exitERS_events.set'),
    ('3 Epochs', 'claude_Task_Res_EpochsERDERS.m', '_epochs.set'),
    ('4 FieldTrip', 'Task_Res_convert2Fieldtrip_ERDS_claude.m', '_FT.mat (240-slot grid)'),
    ('5 TFR', 'Task_Res_TFR_claude.m', 'IR_norm_grasp/exit.mat'),
    ('6 Measures', 'claude_Task_Res_ERDERS_ROI.m, FOOOF, peaks', 'DataStructures/*_avgref.mat'),
    ('7 Tests, figures', 'first-last, trial x point, clusters, ...', 'DataStructures/Figures_*'),
]
for i, (a, b, c) in enumerate(steps):
    y = 1.45 + i * 0.77
    rect(s, 0.6, y, 12.13, 0.66)
    tb(s, 0.75, y + 0.05, 2.0, 0.56, [a], size=15, bold=True, color=TEAL, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 2.8, y + 0.05, 5.6, 0.56, [b], size=13, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 8.5, y + 0.05, 4.1, 0.56, [c], size=12, color=MUTED, font=MONO, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 'Experts went through the same steps earlier (Task2_TFR_Experts.m, Task2_fooof.m, ...); their files are in IE_Task/Task2/')


s = content('Rules used everywhere', 'Assumptions shared by all analyses')
card(s, 0.6, 1.5, 6.0, 5.3, 'Data conventions', [
    'Slot = (scenario-1)*40 + (rep-1)*4 + point; slot k is the same trial in every resident',
    'Empty slots stay NaN: never interpolated or replaced',
    'Residents are matched by name (behaviour files have 21 rows incl. IR04, EEG files 20)',
    'Every subject counts once in group statistics (subject means first)',
    'ROIs by channel index: Motor = C4 CP2 FC2 + C3 CP1 FC1 [15 20 10 13 19 9], ERD/ERS computed on the 6-channel mean; Frontal = F3 Fz F4 [4 5 6]',
    'Bands: Alpha 8-15 Hz, Beta 15-25 Hz (clusters also Theta 4-8, Gamma 25-35)'])
card(s, 6.73, 1.5, 6.0, 5.3, 'Analysis conventions', [
    'Windows: ERD grasp-locked -0.5..1.0 s (epoch -0.8..1.5); ERS exit-locked -2.0..0 s (epoch -2.5..0.5)',
    'Power normalised per subject: (pow - mean)/mean, one mean over all trials, channels, frequencies and times. No pre-event baseline (the waits between trials are full of movement artefacts)',
    'Outliers: a subject whose mean modulation is > 3 SD from the group mean is removed for that band, in every ROI and metric',
    'Tests: Shapiro-Wilk, then paired t or Wilcoxon; Holm within each family stated on the slide; Greenhouse-Geisser in repeated-measures ANOVAs',
    'Exit epochs end at +0.5 s: the post-exit rebound itself is not observable'])

# =====================================================================================
# 1  DATA PREPARATION
# =====================================================================================
dark('1 Data preparation', 'Re-cleaning, events, epochs, the slot grid, and how much data each resident has')

s = content('1 Data preparation', 'Re-cleaning IR02, IR05-IR09 (26 Nov) and IR22, IR25 (4 Dec)',
            foot='Check snippet run in MATLAB on the afterICA sets · claude_IR22_IR25_filter.m · claude_O2_diagnostic.m · new files copied ERDS -> ERDS_avgref')
card(s, 0.6, 1.5, 6.0, 2.2, 'Why', [
    'IR02, IR05-IR09: filtered wrongly in the first preprocessing; raw data received again, filtered, ICA with the same code as the experts',
    'IR22, IR25: noisy channels showed after ICA; recleaned on 4 December',
    'Everything downstream was recomputed for all 20 residents together'])
card(s, 0.6, 3.85, 6.0, 2.95, 'How it was checked', [
    'Same reference: mean |channel-mean| / SD = 0-0.05 in old and new residents (average reference)',
    'Same format: 32 channels, 250 Hz; power above 50 Hz ~ 0 (filter applied)',
    'Events .fdt size equals the new afterICA size: events come from the new data',
    'Old outputs moved to old/ (MANIFEST + RESTORE.sh)'])
card(s, 6.73, 1.5, 6.0, 5.3, 'Result', [
    ('Old and new residents share reference, filter, channel order and pipeline', {'bold': True, 'size': 14, 'space': 10}),
    'Data folder used by every analysis: IR_Task/ERDS_avgref/; the original IR_Task/ERDS/ was never modified',
    'IR22: occipital electrodes now normal',
    ('IR25: O2 and Oz were not removed before ICA (the ICA history shows only TP9, CP5, Fp2 removed), so they are still bad. IR09 (O2, Oz) and IR13 (O1, O2) are bad too. They inflate the global normalisation of those residents; not corrected', {'size': 12, 'color': WARN}),
    ('Subjects: all 20 residents; IR04 has no usable data', {'bold': True, 'color': TEAL, 'space': 4})])

s = content('1 Data preparation', 'Events: which repetitions get grasp and exit markers',
            foot='claude_Task_events_Residents_v2.m · log DataStructures/EventInsertion_Log_IR_avgref.mat')
card(s, 0.6, 1.5, 5.6, 2.0, 'Why', [
    'The EEG is one continuous recording; behaviour gives grasp and exit times in seconds from the go',
    'Markers must sit on the right repetition, or every later number is wrong'])
card(s, 0.6, 3.65, 5.6, 3.15, 'How', [
    'Grasp_S#_T#_P#: last grasp start before needle entry',
    'Ext_S#_T#_P#: validated needle exit',
    'Two datasets per resident (grasp, exit), each with only its own events',
    'A repetition gets events only if all 4 checks pass (right)'])
card(s, 6.35, 1.5, 6.38, 3.1, 'claude_Task_events_Residents_v2.m: header + line 61', [
    '% 1) valid in the behavioural output (skip list -> NaN)',
    '% 2) both MS and ME exist in the EEG',
    '%    (no fallback to S: ~30 s before the real start)',
    '% 3) EEG duration (ME-MS) agrees with RepDur',
    '%    within DUR_TOL (renumbering after skipped reps)',
    '% 4) no event outside MS-ME (alignment check)',
    'DUR_TOL = 5;  % s'], code=True, size=12)
card(s, 6.35, 4.75, 6.38, 2.05, 'Assumption', [
    'A repetition is all-or-nothing: grasp and exit datasets always use the same repetitions',
    'Ran on all 20 residents together (no per-subject merge logs)'])

s = content('1 Data preparation', 'Epochs and the 240-slot grid',
            foot='claude_Task_Res_EpochsERDERS.m · Task_Res_convert2Fieldtrip_ERDS_claude.m · log Epoching_Log_IR_avgref.mat')
card(s, 0.6, 1.5, 5.6, 2.3, 'Why', [
    'Epochs long enough for a 0.2 s TFR window at the edges of the analysis windows',
    'A fixed grid so that trial k is the same scenario / repetition / point in every resident'])
card(s, 0.6, 3.95, 5.6, 2.85, 'How', [
    'Grasp epoch -0.8..1.5 s, exit epoch -2.5..0.5 s (pop_epoch)',
    'Epochs touching a boundary (removed data) are rejected and logged, never silently lost',
    'FieldTrip conversion pads missing slots with NaN; trialinfo = [scenario rep point valid]'])
card(s, 6.35, 1.5, 6.38, 2.5, 'claude_Task_Res_EpochsERDERS.m:30-33, 62', [
    "cond(1).win = [-0.8 1.5];   % graspERD",
    "cond(2).win = [-2.5 0.5];   % exitERS",
    "EEG_ep = pop_epoch(EEG, lockTypes, cond(c).win, ...);"], code=True, size=12)
card(s, 6.35, 4.15, 6.38, 2.65, 'Task_Res_convert2Fieldtrip_ERDS_claude.m (header)', [
    '% 6 scenarios x 10 reps x 4 points = 240 slots',
    '% slot = (scenario-1)*40 + (rep-1)*4 + point',
    '% slots with no epoch are NaN-padded, flagged invalid',
    '% data.trialinfo = [scenario rep point valid]'], code=True, size=12)

s = content('1 Data preparation', 'How much data each resident contributes',
            foot='Slots with a modulation value (beta, Motor) from ERD_ERS_Modulation_IR_ROI_bands_avgref.mat, rerun 4 December')
res = ['IR02', 'IR05', 'IR06', 'IR07', 'IR08', 'IR09', 'IR10', 'IR11', 'IR12', 'IR13', 'IR14', 'IR16', 'IR17', 'IR18', 'IR19', 'IR21', 'IR22', 'IR23', 'IR24', 'IR25']
slots = [130, 135, 40, 12, 129, 16, 152, 115, 128, 4, 12, 79, 67, 136, 157, 96, 102, 133, 111, 127]
cd = CategoryChartData(); cd.categories = res; cd.add_series('Slots with a modulation value (of 240)', slots)
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.45), Inches(8.3), Inches(5.4), cd)
ch = gf.chart; ch.has_legend = False; ch.has_title = True
ch.chart_title.text_frame.text = 'Slots with a modulation value per resident (of 240)'
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
ch.chart_title.text_frame.paragraphs[0].runs[0].font.name = BODY
pl = ch.plots[0]; pl.gap_width = 40; pl.has_data_labels = True
pl.data_labels.font.size = Pt(9); pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ser = pl.series[0]
for i, v in enumerate(slots):
    pt = ser.points[i]; pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = WARN if v < 41 else TEAL
ch.category_axis.tick_labels.font.size = Pt(10); ch.value_axis.tick_labels.font.size = Pt(10)
ch.value_axis.has_major_gridlines = True
ch.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xD9, 0xDE, 0xE4)
card(s, 9.1, 1.45, 3.63, 5.4, 'What it means', [
    'Orange = 40 slots or fewer: IR13 (4), IR07 (12), IR14 (12), IR09 (16), IR06 (40)',
    'They fall out of the tests that need two usable repetitions per scenario (see "Who is left out", section 3)',
    'Experts: 68-80 of 80 slots each'])


# =====================================================================================
# 2  TFR AND ROI MEASURES
# =====================================================================================
dark('2 Time-frequency and ROI measures', 'Normalised power, ERD, ERS and modulation per region and slot')

s = content('2 Time-frequency', 'Time-frequency power and its normalisation',
            foot='Task_Res_TFR_claude.m -> IR_Task/ERDS_avgref/IR_norm_grasp.mat, IR_norm_exit.mat (cells, by subject name) + *_IR_allSbj.mat')
card(s, 0.6, 1.5, 5.6, 2.15, 'Why', [
    'Alpha and beta power change around movement (ERD at grasp, rebound/ERS around exit)',
    'Power must be comparable across residents with different overall amplitude'])
card(s, 0.6, 3.8, 5.6, 3.0, 'How and assumption', [
    'Hann-tapered sliding window 0.2 s, 2-40 Hz in 0.5 Hz steps, 0.05 s time steps, all 240 slots kept',
    'Each resident divided by ONE mean (all slots, channels, frequencies, times)',
    'No pre-event baseline: inside a trial it contains the previous movement; the waits between trials and scenarios are full of movement artefacts (the subject relaxes)',
    'Values are therefore relative to the person\'s own overall power: ERD around -0.88 means beta is ~12 % of the all-frequency mean, not 88 % desynchronisation'])
card(s, 6.35, 1.5, 6.38, 2.6, 'Task_Res_TFR_claude.m:35-39, 64', [
    "cfg.taper     = 'hann';",
    "cfg.pad       = 'nextpow2';",
    "cfg.foi       = 2:0.5:40;",
    "cfg.method    = 'mtmconvol';",
    "cfg.t_ftimwin = 0.2 * ones(size(cfg.foi));",
    "",
    "pow_norm = (P - nanmean(P,[1 2 3 4])) ./ nanmean(P,[1 2 3 4]);"], code=True, size=12)
card(s, 6.35, 4.25, 6.38, 2.55, 'Subjects and checks', [
    'All 20 residents in one run (hard-coded list, IR04 not in it)',
    'Experts: same settings and normalisation (Task2_norm_*_allExp.mat), so the groups are processed identically',
    'Within-person changes (first vs last, scenario, point) are only rescaled by the constant, not distorted'])

s = content('2 ROI measures', 'ERD, ERS and modulation: definitions',
            foot='claude_Task_Res_ERDERS_ROI.m -> DataStructures/ERD_ERS_Modulation_IR_ROI_bands_avgref.mat (+ _Last3_avgref.mat)')
card(s, 0.6, 1.5, 5.6, 2.0, 'Why', [
    'One number per slot, ROI and band, with the same definitions as the experts (Task12_Exp_ERD_ERS_ROI.m)'])
card(s, 0.6, 3.65, 5.6, 3.15, 'How', [
    'ROI mean of the band power over time',
    'ERD = minimum in the grasp window -0.5..1.0 s',
    'ERS = maximum in the exit window -2.0..0 s',
    'Modulation = |ERS - ERD|, only where both exist in the same slot',
    'Last3 file: the same values for the 3 successful reps that let the resident move on (last3_successful_residents.csv)'])
card(s, 6.35, 1.5, 6.38, 3.3, 'claude_Task_Res_ERDERS_ROI.m:66-73, 133-145', [
    "ROI.Motor   = [15, 20, 10, 13, 19, 9];  % L+R joined",
    "ROI.Frontal = [4,  5,  6];",
    "BANDS(1) = Beta 15-25;  BANDS(2) = Alpha 8-15;",
    "ERD = min(mean(roi(bs:be, tERD), 1));",
    "ERS = max(mean(roi(bs:be, tERS), 1));",
    "Mod = abs(ERS - ERD);"], code=True, size=12)
card(s, 6.35, 4.95, 6.38, 1.85, 'Assumptions', [
    'Min/max picks the extreme of a noisy time course: it is biased away from zero in short or noisy slots',
    'Output keeps the 21-row behavioural order (IR04 = NaN)',
    'Motor ERD/ERS come from the 6-channel mean, not from the average of the old left and right values; Visual is no longer computed'])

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


s = content('Reading the measures', 'ERD is at a floor, so modulation is ERS plus a constant')
pic(s, A2 + 'F2_metric_check.png', 0.5, 1.4, 12.3, 3.9)
card(s, 0.6, 5.4, 6.0, 1.45, 'What it means', [
    'ERD (minimum of ROI power over time, normalised by the mean over everything) sits at -0.83 to -0.92 in beta, with a slot-to-slot SD of 0.03-0.07.',
    'Correlation of modulation with ERS: 0.99-0.999 in every group, ROI and band.'], size=12)
card(s, 6.8, 5.4, 5.93, 1.45, 'Consequence', [
    'Every "modulation" result is an ERS result. ERD carries no information as computed, because the minimum over time of one slot\'s noisy power is always a small fraction of the mean.',
    'No normalisation change proposed here.'], size=12)
footer(s, 'Beta, Motor, residents and Task-2 experts after outlier removal · figure: Figures_atlas_v2/F2_metric_check.png')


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



# =====================================================================================
# 3  RESIDENTS: LEARNING
# =====================================================================================
dark('3 Residents: learning', 'Does the EEG change between the first and the last repetition of a scenario?')

s = content('3 First vs last (ROI)', 'First vs last trial per scenario: method',
            foot='claude_Res_Modulation_FirstLast_plot.m (sections 3-6: selection and who is left out; 12: tests; 12b: trial x point) · claude_res_trial_by_point.m')
card(s, 0.6, 1.5, 5.6, 2.0, 'Why', [
    'If practice changes motor preparation, the modulation should differ between the first and the last attempt of a scenario'])
card(s, 0.6, 3.65, 5.6, 3.15, 'How', [
    'Performed list = performance struct minus the skip list',
    'First / last = earliest / latest usable repetition (mean of its 4 points); at least 2 usable repetitions needed',
    'Shapiro-Wilk on the differences, then paired t or Wilcoxon; Holm over the 6 scenarios per band and region',
    'Trial x suture point test: first and last must have all 4 points (claude_res_trial_by_point.m)'])
card(s, 6.35, 1.5, 6.38, 2.5, 'claude_Res_Modulation_FirstLast_plot.m (12b) and claude_drop_outliers.m', [
    "REMOVE_OUTLIERS = true;   % > 3 SD from the group mean",
    "[R, isOutR] = claude_drop_outliers(R, 'residents first/last', R.subjects);",
    "TP_MODE = 'complete';  % first/last = earliest/latest rep with all 4 points",
    "tp = claude_res_trial_by_point(Mod6, performed, subjects, isOut, b, ...);"], code=True, size=11)
card(s, 6.35, 4.15, 6.38, 2.65, 'Subjects and assumptions', [
    '14-16 residents per scenario; who is left out and why: two slides below',
    'A trial without a value is not replaced: that resident leaves that comparison',
    'IR04 has no data, IR14 is a beta outlier (3.9 SD): removed everywhere in beta',
    'A pooled-over-scenarios test still exists in the script and merges scenarios; to be removed'])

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



s = content('Residents · learning', 'First vs last trial and suture point, per scenario: beta and alpha')
card(s, 0.6, 1.35, 6.0, 2.45, 'What is tested', [
    'Question: does the modulation change from the first to the last trial of a scenario (practice), and does it depend on the suture point?',
    'Model: two-way repeated-measures ANOVA, Trial (first, last) x Suture point (4), one per scenario, region and band (2 bands x 2 regions x 6 scenarios = 24 ANOVAs, 36 effects per band). Greenhouse-Geisser for the 4-level factor. Holm over the 36 effects of each band.',
    'Reading: Trial significant = practice effect. Point significant = the modulation depends on the suture point.'], size=11)
card(s, 6.8, 1.35, 5.93, 2.45, 'Which trials and which residents', [
    'First = earliest repetition with all 4 suture points, last = latest repetition with all 4 points (at least 2 such repetitions needed). Skipped and not-performed repetitions never count.',
    'The 3 SD outlier rule is applied first (beta: IR14; alpha: nobody).',
    '14-16 residents per scenario, the same in both bands. Who is left out and why: next two slides.'], size=11)
table(s, 0.6, 3.95, 12.1, [
    ['Region', 'Scenario (n)', 'Beta: trial', 'Beta: point', 'Alpha: trial', 'Alpha: point'],
    ['Motor', '1 (16) / 2 (15) / 3 (15)', 'p = 0.31 / 0.72 / 0.99', 'p = 0.099 / 0.017 / 0.146', 'p = 0.56 / 0.15 / 0.98', 'p = 0.31 / 0.31 / 0.73'],
    ['Motor', '4 (15) / 5 (15) / 6 (14)', 'p = 0.33 / 0.98 / 0.51', 'p = 0.45 / 0.13 / 0.40', 'p = 0.58 / 0.16 / 0.79', 'p = 0.11 / 0.17 / 0.68'],
    ['Frontal', '1 (16) / 2 (15) / 3 (15)', 'p = 0.10 / 0.76 / 0.13', 'p = 0.033 / 0.0001 / 0.40', 'p = 0.37 / 0.74 / 0.12', 'p = 0.63 / 0.18 / 0.21'],
    ['Frontal', '4 (15) / 5 (15) / 6 (14)', 'p = 0.049 / 0.92 / 0.35', 'p = 0.80 / 0.58 / 0.94', 'p = 0.47 / 0.39 / 0.87', 'p = 0.44 / 0.40 / 0.37'],
], colw=[1.0, 2.6, 2.2, 2.3, 2.0, 2.0], size=10, rowh=0.34)
card(s, 0.6, 5.75, 12.1, 1.15, None, [
    'Beta: no practice effect (Frontal scenario 4, p = 0.049, does not survive Holm); a point effect in Frontal scenario 2 (p = 0.0001, Holm 0.005); Motor Sc2 (0.017) and Frontal Sc1 (0.033) do not survive; no interaction (smallest p = 0.19). Alpha: nothing at all, smallest raw p = 0.106 (Holm 1.0) in any effect, interaction included. Taking the first repetition even with fewer than 4 points (mixed model, beta) gives the same conclusion.'], size=11)
footer(s, 'Python recomputation of claude_res_trial_by_point.m (run it in MATLAB: section 12b now loops over beta and alpha and prints the same table and the exclusions)')

s = content('Residents · learning', 'Why some residents have so few usable repetitions')
table(s, 0.6, 1.4, 12.1, [
    ['Resident', 'Reps with behaviour', 'Skip list', 'No grasp file', 'No MS/ME marker', 'Duration mismatch', 'Kept, < 4 points', 'Usable (4 points)'],
    ['IR06', '26', '1', ('8', WARN), '-', ('7', WARN), '-', '10'],
    ['IR07', '19', '3', ('13', WARN), '-', '-', '-', ('3', WARN)],
    ['IR09', '10', '-', ('6', WARN), '-', '-', '-', ('4', WARN)],
    ['IR13', '13', '-', ('12', WARN), '-', '-', '-', ('1', WARN)],
    ['IR12', '35', '-', '-', '-', '-', '9', '26'],
    ['IR17', '21', '-', '-', ('4', WARN), '-', '1', '16'],
    ['IR24', '33', '1', '-', '1', '1', '8', '22'],
], colw=[1.1, 1.8, 1.1, 1.6, 1.8, 1.8, 1.5, 1.4], size=11, rowh=0.38)
card(s, 0.6, 4.5, 6.0, 2.35, 'What happened', [
    'IR06, IR07, IR09, IR13: most of their repetitions have needle times but no hand-tracking (grasp) file in GraspData_Res. Without it no grasp event can be placed, so there is no ERD and no modulation. I cannot tell from the files why the tracking is missing (not recorded or not exported): this needs the raw behaviour folders.',
    'IR06 also has 7 repetitions whose EEG duration (ME-MS) does not match the behavioural duration, so the events were not placed.'], size=10)
card(s, 6.8, 4.5, 5.93, 2.35, 'Boundary events and the others', [
    'IR17 (4) and IR24 (1): the EEG has no go/end marker (MS/ME) for those repetitions.',
    'Boundaries (removed data) only cost single points: 2 exit points of IR12 and 3 of IR24 (ERS window), and 13 grasp points of IR12, IR17 and IR24 whose grasp epoch contained a boundary (checked in the events files). Those repetitions stay, but with 3 points or fewer.',
    'Not performed = no needle entry times: the resident had moved on after 3 successes or never did the repetition.'], size=10)
footer(s, 'GraspERD_Times_IR.mat (RepStatus), EventInsertion_Log_IR_avgref.mat, ERD_ERS_Modulation_IR_ROI_bands_avgref.mat · claude_res_missing_reasons.m prints this table and the point-level reasons')

s = content('Residents · learning', 'Every repetition of those residents, and where it was lost')
pic(s, A2 + 'F5_missing_reasons.png', 0.4, 1.3, 9.0, 5.6)
card(s, 9.5, 1.4, 3.25, 5.4, 'How to read it', [
    'Rows = scenario, columns = repetition. Grey: not performed (no entry times).',
    'Residents stop a scenario after 3 successes, which is why most grids stop at repetition 3.',
    'Orange = the large loss of IR06, IR07, IR09, IR13 (no grasp file).',
    'Green repetitions in IR06, IR12, IR17, IR24 are the ones that enter the tests.',
    'Per scenario they need two green repetitions to enter first vs last.'], size=10)
footer(s, 'Figures_atlas_v2/F5_missing_reasons.png · claude_res_missing_reasons.m draws the same figure in MATLAB (Figures_IR_FirstLast/IR_missing_reasons.png)')

s = content('Residents · successful repetitions', 'Only the three successful repetitions: beta, by scenario',
            foot='DataStructures/Figures_IR_ERDERS_avgref_Last3/IR_Last3_Beta_1_newFilt.png · claude_Task_Res_ERDERS_ROI.m, part 2')
pic(s, L3 + 'IR_Last3_Beta_1_newFilt.png', 0.5, 1.35, 7.6, 5.55)
card(s, 8.3, 1.45, 4.43, 5.3, 'Reading', [
    'Same measures, restricted to the three repetitions that let the resident move on (grey lines = single residents).',
    'Modulation Motor 0.85-1.12 and Frontal 1.4-1.6 over the six scenarios: no trend.',
    'The shape matches the all-repetitions figure, so the 3-success restriction does not change the picture.',
    'No test was run on this subset.'], size=12)

s = content('Residents · successful repetitions', 'Only the three successful repetitions: alpha, by scenario',
            foot='DataStructures/Figures_IR_ERDERS_avgref_Last3/IR_Last3_Alpha_1_newFilt.png · claude_Task_Res_ERDERS_ROI.m, part 2')
pic(s, L3 + 'IR_Last3_Alpha_1_newFilt.png', 0.5, 1.35, 7.6, 5.55)
card(s, 8.3, 1.45, 4.43, 5.3, 'Reading', [
    'Modulation Motor 2.5-3.0 and Frontal 3.9-5.1 over the six scenarios: no trend, the same picture as with all repetitions.',
    'ERD is flat near -0.75 to -0.85, so modulation follows ERS.',
    ('Frontal scenario 5: one resident reaches 13 in ERS and modulation and pulls the mean up. Alpha has no outlier at 3 SD at subject level, so this resident stays in.', {'size': 11, 'color': WARN}),
    'No test was run on this subset.'], size=12)

s = content('Residents · successful repetitions', 'Three successful repetitions: beta and alpha by suture point',
            foot='DataStructures/Figures_IR_ERDERS_avgref_Last3/IR_Last3_Beta_2_newFilt.png, IR_Last3_Alpha_2_newFilt.png (mean over scenarios)')
pic(s, L3 + 'IR_Last3_Beta_2_newFilt.png', 0.3, 1.3, 6.4, 4.4)
pic(s, L3 + 'IR_Last3_Alpha_2_newFilt.png', 6.65, 1.3, 6.4, 4.4)
card(s, 0.6, 5.8, 12.1, 1.1, None, [
    'Beta: Motor modulation 1.0 -> 1.1 and Frontal 1.4 -> 1.5 from point 1 to 4. Alpha: Motor 2.5 -> 2.8-3.0 and Frontal 3.9 -> 4.5-4.7. The same slight rise with the suture point as in the all-repetitions analysis (point order is confounded with time in the repetition). No test was run on this subset.'], size=11)

s = content('3 First vs last (scalp)', 'Cluster permutation test: method',
            foot='Task_Res_ClusterFirstLast.m -> DataStructures/Task_ClusterFirstLast_Residents_avgref.mat · reference logic: Task_Res_ClusterBased.m')
card(s, 0.6, 1.5, 5.6, 2.0, 'Why', [
    'ROI tests can miss effects elsewhere on the scalp; clusters test all channels and control the family-wise error'])
card(s, 0.6, 3.65, 5.6, 3.15, 'How', [
    'From IR_norm_*.mat: per resident the FIRST and the LAST repetition with data (all its points)',
    'ft_freqdescriptives per resident -> ft_freqgrandaverage (keepindividual) -> mean over the window',
    'Paired t (depsamplesT), maxsum clusters, >= 2 neighbouring channels, 1000 permutations, alpha 0.05, two-sided',
    'Neighbours: distance 1 on the unit sphere = 5-10 per channel (mean 8)'])
card(s, 6.35, 1.5, 6.38, 3.25, 'Task_Res_ClusterFirstLast.m:41-44, 88-119', [
    "hasData = any(~isnan(P(:,:,:)), [2 3]);",
    "repData = find(any(reshape(hasData,4,[]),1));",
    "firstSlots = (repData(1)-1)*4 + (1:4);",
    "lastSlots  = (repData(end)-1)*4 + (1:4);",
    "cfg.statistic = 'ft_statfun_depsamplesT';",
    "cfg.clusterstatistic = 'maxsum'; cfg.minnbchan = 2;",
    "cfg.numrandomization = 1000;",
    "stat = ft_freqstatistics(cfg, GA_last, GA_first);"], code=True, size=12)
card(s, 6.35, 4.9, 6.38, 1.9, 'Subjects and assumptions', [
    'All 20 residents (no 3 SD rule) and all 32 channels; windows grasp -0.5..1.0 s, exit -2.0..0 s; Theta, Alpha, Beta, Gamma',
    'First/last are over the whole session (across scenarios), not within a scenario'])

s = content('Residents · space', 'Cluster tests, last minus first repetition: only the exit epoch')
pic(s, FG + 'fig5_clusters.png', 0.3, 1.35, 8.6, 4.5)
card(s, 9.0, 1.45, 3.73, 5.3, 'Reading', [
    'All 32 channels, FieldTrip cluster test, 1000 permutations.',
    'Black dots mark channels of a cluster at p < 0.05.',
    'Exit theta: a widespread decrease. Exit alpha: a frontal decrease.',
    'No cluster in the grasp epoch, in beta or in gamma.',
    ('This test still uses every resident, with no 3 SD rule and with the Visual channels in. The frontal alpha decrease points the opposite way to the non-significant rise of frontal alpha modulation in the first-vs-last test; the two measures differ and this is not reconciled.', {'bullet': True, 'size': 11, 'color': WARN})], size=11)
footer(s, 'DataStructures/Figures_claude_figs/fig5_clusters.png · Task_Res_ClusterFirstLast.m (recomputed 4 December)')



# =====================================================================================
# 4  EXPERTS
# =====================================================================================
dark('4 Experts, Task 2', 'Twenty repetitions of one scenario: is there a learning curve?')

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


s = content('Overview', 'Motor region, beta: ERS and modulation for every design')
pic(s, FG + 'fig2_learning.png', 0.4, 1.3, 12.5, 5.2)
card(s, 0.6, 6.1, 12.1, 0.8, None, [
    'Experts Task 1 (six scenarios once, 8 experts with all six): Friedman p = 0.40 (beta Motor), 0.062 (alpha Motor), no scenario effect. Experts Task 2 as on the previous slide. Residents as in section 2. Each group is on its own panels.'], size=11)
footer(s, 'DataStructures/Figures_claude_figs/fig2_learning.png · claude_figs.m')



# =====================================================================================
# 5  SPECTRAL PEAKS
# =====================================================================================
dark('5 Spectral peaks (FOOOF)', 'Peak frequency, peak power and the 1/f exponent, per slot, per repetition and per suture point')

s = content('5 FOOOF per slot', 'FOOOF on every slot: method',
            foot='Task_Res_FOOOF.m -> Task_FOOOF_Residents_avgref.mat · Task_Res_FOOOF_Analysis.m -> Figures_IR_FOOOF_avgref/ · experts Task2_fooof.m')
card(s, 0.6, 1.5, 4.2, 2.35, 'Why', [
    'Normalised power mixes oscillations and the 1/f background; FOOOF separates them',
    'Gives peak frequency (cf), peak height (pow) and the aperiodic exponent'])
card(s, 0.6, 4.0, 4.2, 2.8, 'How', [
    'ROI spectrum of each slot from the RAW epochs (normalised TFR can be negative)',
    'Windows as ERD/ERS; FOOOF 4-35 Hz, fixed aperiodic',
    'Alpha / beta peak = highest peak with centre in 8-15 / 15-25 Hz; fits with R^2 < 0.8 dropped'])
card(s, 4.95, 1.5, 3.9, 2.35, 'Task_Res_FOOOF.m:40-42', [
    "fs = struct('peak_width_limits',[1 12],",
    "  'max_n_peaks',4,'min_peak_height',0.05,",
    "  'peak_threshold',2.0,",
    "  'aperiodic_mode','fixed');",
    "freq_range = [4 35];"], code=True, size=11)
card(s, 4.95, 4.0, 3.9, 2.8, 'Assumption: selection', [
    'cf AND pow exist only when FOOOF finds a peak: ~40-65 % of slots',
    'The exponent uses all slots',
    'Not random: peaks are found where there is more power'])
card(s, 9.0, 1.5, 3.73, 5.3, 'Status', [
    'Task_Res_FOOOF.m rerun on 4 December (all 20 residents, ERDS_avgref)',
    'Still run on the left and right motor ROIs separately; the Motor figures merge the two spectra afterwards',
    ('The peak-found rates of version 1 (40-65 % of slots) were not recomputed', {'color': WARN})], size=12)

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


s = content('Spectral peaks · suture point', 'Peak frequency by suture point: residents and experts')
pic(s, DS + 'Figures_Peaks_PerPoint/Summary/P1_peak_vs_point.png', 0.5, 1.3, 8.0, 5.45)
card(s, 8.7, 1.4, 4.1, 5.35, 'What is tested and what it shows', [
    'One spectrum per suture point and window (grasp -0.5..1.0 s, exit -2..0 s), motor channels, FOOOF on each; the peak is the highest one inside alpha (8-15 Hz) or beta (15-25 Hz); none found = no value.',
    'Residents: mean of the 3 successful repetitions of each scenario. Experts: Task 1 single repetition; Task 2 mean of the first 3 and of the last 3 repetitions.',
    'Alpha peak about 10-11 Hz and beta peak about 19-20 Hz at all four points in every group: no systematic shift with the point.',
    ('Experts of Task 2 have only 5-10 subjects with a peak per cell, so their curves are noisy (exit beta dips at point 2 in both the first 3 and the last 3). No statistical test was run on these.', {'size': 11, 'color': WARN})], size=11)
footer(s, 'Figures_Peaks_PerPoint/Summary/P1_peak_vs_point.png · claude_Peaks_PerPoint.m, refreshed 4 December (spectra and FOOOF caches recomputed)')



# =====================================================================================
# 6  TIMING CONFOUNDS
# =====================================================================================
dark('6 Timing confounds', 'Are the ERD and ERS windows contaminated by neighbouring events?')

s = content('6 Gap timing', 'How close in time are grasp, entry and exit?',
            foot='DataStructures/Figures_Gap_Timing/ · claude_Gap_Timing.m -> GapTable.mat (behaviour only, no EEG: not affected by the re-cleaning)')
pic(s, 'Figures_Gap_Timing/Gap1_distributions.png', 0.6, 1.4, 7.4, 5.5)
card(s, 8.2, 1.4, 4.53, 5.5, 'Why and how', [
    'Windows were set once; fast sutures could put another event inside them',
    'EE = exit - entry (needle passage). EE < 2 s: the entry movement sits inside the ERS window -2..0 s',
    'GE = exit - grasp < 3 s: ERD and ERS windows of the same point overlap',
    'TR = next grasp - exit < 2 s: ERS of one point touches ERD of the next',
    'Experts (Task 2) and residents, ECDFs on log time with the window limits'])


# =====================================================================================
# 7  WHAT HOLDS
# =====================================================================================
dark('7 What holds', 'Results, what was not refreshed, next steps and the script index')

s = content('Summary', 'What holds, what does not')
table(s, 0.6, 1.4, 12.1, [
    ['Finding', 'Evidence', 'Status'],
    ['Modulation is ERS in disguise', 'ERD at a floor in beta (slot SD 0.03-0.07), r(modulation, ERS) >= 0.99 everywhere', ('solid, changes how results are read', GOOD)],
    ['No learning in residents (first vs last)', 'smallest Holm p = 0.42 over 24 tests', ('no effect found', MUTED)],
    ['No scenario effect in residents', 'Friedman p 0.09-0.37', ('no effect found', MUTED)],
    ['Modulation rises across suture points', 'Frontal beta p = 0.001 (Holm 0.007), Frontal alpha 0.005 (0.038); Motor weaker', ('present, confounded with time in the repetition', WARN)],
    ['No learning curve in experts (20 reps)', 'first 3 vs last 4 p = 0.10-0.49; no repetition trend', ('no effect found', MUTED)],
    ['Frontal modulation > Motor', '1.44 vs 1.04 (residents beta), 1.81 vs 1.20 (experts T2); all p <= 0.003', ('present everywhere; global-mean normalisation, not a functional claim', WARN)],
    ['Exit-epoch theta and alpha clusters (last vs first)', 'theta widespread, alpha frontal, decreases in residents', ('corrected by the cluster test; 3 SD rule not applied there', WARN)],
    ['Trial x suture point, residents (beta, alpha)', 'beta: no trial effect, point effect in Frontal Sc2 (Holm 0.005); alpha: nothing (smallest p 0.106)', ('no practice effect in either band', MUTED)],
    ['Experts first 3 vs last 3 (beta)', 'Motor Wilcoxon p = 0.375, Frontal t p = 0.108; rmANOVA nothing', ('no effect found', MUTED)],
], colw=[3.5, 5.6, 3.0], size=11, rowh=0.52)
footer(s, 'Frontal vs Motor: paired across subjects, n = 19-20 residents, n = 10 experts')



s = content('7 Not refreshed', 'Analyses of version 1 that were not recomputed after the 4 December re-clean')
table(s, 0.6, 1.5, 12.1, [
    ['Analysis', 'Last run', 'What changed since', 'Script to rerun'],
    ['Phase locking (PLV) vs scenario', '26 Nov', 'IR22/IR25 re-cleaned; four old ROIs, left and right motor separate', 'Task_Res_PhaseShift.m'],
    ['Gap spectra (short vs long needle passage)', '26 Nov', 'IR_norm_*.mat rebuilt on 4 Dec', 'claude_Gap_Spectra.m'],
    ['FOOOF vs duration (mixed model)', '26-28 Nov', 'FOOOF file rebuilt on 4 Dec', 'claude_FOOOF_duration_mixed.m'],
    ['Per-scenario paired tests CSV (144 tests)', '26 Nov', 'superseded by the 2-region tests in section 3', 'Task_Res_ttest_FirstLast_claude.m'],
    ['Scalp topographies', '26 Nov', 'script claude_Res_Topographies.m deleted; maps showed the broken occipital electrodes', '-'],
    ['Whole-repetition peak figures', '4 Dec 15:07', 'figures older than the spectra file (15:24); not used in this atlas', 'claude_Res_AlphaBetaPeak_wholeRep.m'],
], colw=[3.4, 1.4, 4.6, 2.7], size=11, rowh=0.55)
card(s, 0.6, 5.5, 12.1, 1.3, 'Why they are not in the atlas', [
    'Their numbers belong to the old data and the four-region definition. Showing them next to the new results would mix two data versions. Run the script, check the file date, and they can be added with the same block format.'], size=12)
footer(s, 'Dates from the result files in DataStructures/')

s = content('Next steps', 'Open issues, in the order I would close them')
card(s, 0.6, 1.5, 6.0, 5.3, 'Before this goes anywhere', [
    'Remove O2 and Oz from IR25 before ICA and rerun it; the same for IR09 (O2, Oz) and IR13 (O1, O2) in the normalisation.',
    'Make the FOOOF scripts (Task_Res_FOOOF.m, Task2_fooof.m) produce one joined Motor region; rerun the whole-repetition peak script so its figures match its spectra file.',
    'Add the 3 SD rule to the cluster tests, or decide it stays off there.',
    'Run claude_res_trial_by_point.m and the experts tests in MATLAB and check the console against the numbers in sections 3 and 4.',
    'Rerun the analyses listed under "Not refreshed" or drop them.'], size=13)
card(s, 6.8, 1.5, 5.93, 5.3, 'Decisions for you and your supervisor', [
    'ERD as computed carries no information. Keep reporting ERD and modulation, or report ERS alone?',
    'Point-order effect in residents: report it with the time-in-repetition caveat, or drop it?',
    'The first-vs-last scripts still contain a pooled-over-scenarios test, which merges scenarios; remove it?',
    'Experts heatmaps (repetition x suture point) still show the point dimension.'], size=13)
footer(s, 'Superseded decks: EEG_residents_analysis_atlas.pptx/.odp (version 1, four regions) and EEG_atlas_v2.pptx/.odp are unchanged')



s = content('Appendix', 'Script index: what to run, in order')
table(s, 0.6, 1.4, 12.13, [
    ['#', 'Script', 'Output', 'Figures'],
    ['1', 'claude_Task_events_Residents_v2.m', '*_events.set, EventInsertion_Log_IR_avgref.mat', '-'],
    ['2', 'claude_Task_Res_EpochsERDERS.m', '*_epochs.set, Epoching_Log_IR_avgref.mat', '-'],
    ['3', 'Task_Res_convert2Fieldtrip_ERDS_claude.m', '*_FT.mat', '-'],
    ['4', 'Task_Res_TFR_claude.m', 'IR_norm_grasp/exit.mat, *_IR_allSbj.mat', '-'],
    ['5', 'claude_Task_Res_ERDERS_ROI.m  |  Task12_Exp_ERD_ERS_ROI.m (Task 1 and Task 2 blocks)', 'ERD_ERS_Modulation_*_ROI_bands*.mat', 'Figures_IR_ERDERS_avgref(_Last3)'],
    ['6', 'claude_Res_Modulation_FirstLast_plot.m (+ claude_res_trial_by_point.m, claude_res_missing_reasons.m)', 'console: tests, exclusions and reasons', 'Figures_IR_FirstLast'],
    ['7', 'Task_Res_ClusterFirstLast.m', 'Task_ClusterFirstLast_Residents_avgref.mat', 'Figures_IR_ClusterFirstLast_avgref'],
    ['8', 'claude_Report_ERDERS_figs.m, claude_figs.m', '-', 'Figures_Report_ERDERS, Figures_claude_figs'],
    ['9', 'Task_Res_FOOOF.m -> Task_Res_FOOOF_Analysis.m', 'Task_FOOOF_Residents_avgref.mat (+ _long.csv)', 'Figures_IR_FOOOF_avgref'],
    ['10', 'claude_Res_AlphaBetaPeak_wholeRep.m (USE_SAVED = false)', 'IR_AlphaBetaPeak_wholeRep_avgref.mat', 'Figures_IR_Peaks'],
    ['11', 'claude_Peaks_PerPoint.m (both USE_SAVED_* = false)', 'Peaks_PerPoint_spectra/fooof.mat', 'Figures_Peaks_PerPoint'],
    ['12', 'claude_Gap_Timing.m', 'GapTable.mat', 'Figures_Gap_Timing'],
    ['13', 'claude_IR22_IR25_filter.m, claude_O2_diagnostic.m', '-', 'checks on the re-cleaned residents'],
], colw=[0.45, 5.6, 3.7, 2.38], size=10, rowh=0.4)
tb(s, 6.0, 0.62, 6.73, 0.4, ['Steps 1-4 write to IR_Task/ERDS_avgref/; the rest to DataStructures/'], size=11, color=MUTED, margin=0, align=PP_ALIGN.RIGHT)

prs.save(OUT)
print('saved', OUT, len(prs.slides._sldIdLst), 'slides')

