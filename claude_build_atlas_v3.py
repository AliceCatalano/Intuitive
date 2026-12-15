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


def stale_note(slide, result_file):
    """warns on the slide while a result file is older than the ROI measures; disappears after rerun + rebuild"""
    if os.path.getmtime(DS + result_file) < os.path.getmtime(DS + 'ERD_ERS_Modulation_IR_ROI_bands_avgref.mat'):
        tb(slide, 0.6, 6.72, 12.1, 0.3, ['PENDING RERUN: this result was computed before the last 45 repetitions were added'], size=11, color=WARN, bold=True)



# =====================================================================================
# 0  OPENING
# =====================================================================================
dark('Intuitive EEG: analysis atlas, version 3',
     'Every analysis step: why we did it, how the code does it, which subjects, which assumptions, what it produced, '
     'and which script and figure to open. Motor and Frontal regions, outliers removed at 3 SD, one y scale per figure',
     notes='Built 2026-12-07. '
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
    '7 What holds, next steps, script index'])
card(s, 8.84, 1.5, 3.9, 4.9, 'Where things are', [
    'Data: IR_Task/ERDS_avgref/ (residents), IE_Task/Task2/ (experts)',
    'Results (.mat, .csv) and figures: DataStructures/',
    'Every figure is made by the MATLAB scripts',
    '"p" = uncorrected; "Holm" = corrected within the family named on the slide'])


s = content('Scope', 'Decisions applied, and the data they apply to')
card(s, 0.6, 1.5, 6.0, 5.3, 'Decisions applied to every analysis', [
    'Two regions only: Motor = left and right joined (channels 15 20 10 13 19 9), Frontal (4 5 6). No Visual region.',
    'Subjects more than 3 SD from the group mean are removed, per band (claude_drop_outliers.m).',
    'One common y scale for all panels of a figure (claude_same_ylim.m).',
    'Experts and residents are never plotted or tested against each other: they do different tasks.',
    'Not analysed: successful vs unsuccessful repetitions, residents merged across scenarios, experts per suture point, left/right motor separately.'], size=13)
card(s, 6.8, 1.5, 5.93, 5.3, 'Resident data', [
    '21 residents, 689 recorded repetitions',
    '581 with all 4 suture points, 55 with 1-3 points',
    '29 on the skip list, 15 without MS/ME marker, 9 with a duration mismatch',
    'Details per resident in section 3'], size=14)
footer(s, 'Scripts: claude_Task_Res_ERDERS_ROI.m · Task12_Exp_ERD_ERS_ROI.m · claude_Res_Modulation_FirstLast_plot.m')

s = content('Study design', 'Two groups, the same suture task, different amounts of practice')
table(s, 0.6, 1.5, 7.6, [
    ['', 'Experts (IE)', 'Residents (IR)'],
    ['Subjects in the files', '10: IE01-05, IE07-11', '21: IR02, IR04-IR14, IR16-IR19, IR21-IR25'],
    ['Analysed (beta / alpha)', '10 / 10', '20 / 21 (IR14 is a beta outlier)'],
    ['Task', 'Task 2: scenario 4 x 20 reps; Task 1: 6 scenarios x 1', '6 scenarios x up to 10 reps'],
    ['Suture points', '4 per repetition', '4 per repetition'],
    ['Slots per subject', '80 = 20 x 4', '240 = 6 x 10 x 4'],
    ['Move-on rule', '-', '3 successful reps (score >= 75 %)'],
    ['Slots with data', '92 % (67-80 of 80)', '49 % (67-157 of 240)'],
], colw=[1.9, 2.7, 3.0], size=12, rowh=0.46)
card(s, 8.5, 1.5, 4.23, 3.4, 'Events locked to', [
    'GRASP (ERD): last grasp start before the needle entry',
    'EXIT (ERS): validated needle exit',
    'Times are seconds from the "go" marker MS<sc>_<rep>, not from the simulation start S (~30 s earlier)'])
card(s, 8.5, 5.05, 4.23, 1.75, 'Why so many empty resident slots', [
    'Residents stop a scenario after 3 successes, skip reps, or lose events at data boundaries; empty slots stay NaN'])
footer(s, 'Behaviour: DataStructures/GraspERD_Times_IR.mat, ExitERS_Times_IR.mat · experts: *_IE_T2.mat')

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
    'Residents are matched by name (21 in behaviour and EEG files)',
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

s = content('1 Data preparation', 'Cleaning and reference of the residents',
            foot='claude_IR04_events.m · claude_IR22_IR25_filter.m · claude_O2_diagnostic.m · data folder IR_Task/ERDS_avgref/')
card(s, 0.6, 1.5, 6.0, 2.6, 'Particular cases', [
    'IR02, IR05-IR09: raw data filtered again, ICA with the same code as the experts',
    'IR22, IR25: re-cleaned because of noisy channels',
    'IR04: events restored on the filtered data, cleaned and ICA; Fp1, Fp2, P7 removed, then interpolated to 32 channels and left out of the average reference'])
card(s, 0.6, 4.25, 6.0, 2.55, 'Common format', [
    '32 channels, 250 Hz, average reference',
    'Every analysis reads IR_Task/ERDS_avgref/; the original IR_Task/ERDS/ is not modified'])
card(s, 6.73, 1.5, 6.0, 5.3, 'Result', [
    ('All 21 residents share reference, channel order and pipeline', {'bold': True, 'size': 14, 'space': 10}),
    ('IR25: O2 and Oz were not removed before ICA (only TP9, CP5, Fp2 were), so they are still bad. IR09 (O2, Oz) and IR13 (O1, O2) are bad too. They inflate the global normalisation of those residents; not corrected', {'size': 12, 'color': WARN})])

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
    'IR06: EEG markers are shifted by one from Sc3 rep 7 to Sc6 rep 4; mapped back with MARKER_MAP (Sc3 rep 6 has no marker)'])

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
            foot='Slots with a modulation value (beta, Motor) from ERD_ERS_Modulation_IR_ROI_bands_avgref.mat')
res = ['IR02', 'IR04', 'IR05', 'IR06', 'IR07', 'IR08', 'IR09', 'IR10', 'IR11', 'IR12', 'IR13', 'IR14', 'IR16', 'IR17', 'IR18', 'IR19', 'IR21', 'IR22', 'IR23', 'IR24', 'IR25']
slots = [130, 112, 131, 116, 126, 129, 110, 155, 115, 128, 107, 106, 79, 67, 135, 157, 104, 102, 133, 111, 127]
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
    pt.format.fill.fore_color.rgb = WARN if v < 100 else TEAL
ch.category_axis.tick_labels.font.size = Pt(10); ch.value_axis.tick_labels.font.size = Pt(10)
ch.value_axis.has_major_gridlines = True
ch.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xD9, 0xDE, 0xE4)
card(s, 9.1, 1.45, 3.63, 5.4, 'What it means', [
    'Every resident has between 67 and 157 of 240 slots (mean 49 %)',
    'Orange = fewer than 100: IR16 (79), IR17 (67)',
    'The grid allows 10 repetitions per scenario; residents move on after 3 successes, so a full grid is not expected',
    'Experts, Task 2: 67-80 of 80 slots each'])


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
    'Values are therefore relative to the person\'s own overall power: ERD around -0.88 means beta is ~12 % of the all-frequency mean, not 88 % desynchronisation'], size=11)
card(s, 6.35, 1.5, 6.38, 2.6, 'Task_Res_TFR_claude.m:35-39, 64', [
    "cfg.taper     = 'hann';",
    "cfg.pad       = 'nextpow2';",
    "cfg.foi       = 2:0.5:40;",
    "cfg.method    = 'mtmconvol';",
    "cfg.t_ftimwin = 0.2 * ones(size(cfg.foi));",
    "",
    "pow_norm = (P - nanmean(P,[1 2 3 4])) ./ nanmean(P,[1 2 3 4]);"], code=True, size=12)
card(s, 6.35, 4.25, 6.38, 2.55, 'Subjects and checks', [
    'All 21 residents in one run',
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
    'Output follows the 21-resident order of the behaviour files',
    'Motor ERD/ERS come from the 6-channel mean, not from the average of the old left and right values; Visual is no longer computed'], size=11)

s = content('Region choice', 'Visual region removed: three residents have a broken occipital electrode')
card(s, 0.6, 1.45, 12.13, 4.0, 'What the data show', [
    'IR09, IR13 and IR25: one or two occipital electrodes have exit-window beta of 2.0-8.7 where typical channels sit near -0.5; their raw SD is 2.5-4.7 times the median channel.',
    'IR25: O2 and Oz were never removed before ICA.',
    'IR21 Oz is high with a normal SD: likely rhythmic.',
    'Excluding the broken electrodes would leave one electrode for three residents, a different one each time.',
    'Decision: Visual dropped from all analyses.'], size=12)
card(s, 0.6, 5.65, 12.13, 1.1, None, [
    ('The broken electrodes still inflate the global mean used for normalisation in those residents, which shrinks their motor and frontal values. Not corrected.', {'size': 12, 'color': WARN})])
footer(s, 'Data: IR_Task/ERDS_avgref/IR_norm_exit.mat (beta 15-25 Hz, window -2..0 s before exit)')


s = content('Reading the measures', 'ERD is at a floor, so modulation is ERS plus a constant')
card(s, 0.6, 1.5, 6.0, 3.0, 'What it means', [
    'ERD (minimum of ROI power over time, normalised by the mean over everything) sits at -0.83 to -0.92 in beta, with a slot-to-slot SD of 0.04-0.08.',
    'Correlation of modulation with ERS: 0.99-0.999 in every group, ROI and band.'], size=12)
card(s, 6.8, 1.5, 5.93, 3.0, 'Consequence', [
    'Every "modulation" result is an ERS result. ERD carries no information as computed, because the minimum over time of one slot\'s noisy power is always a small fraction of the mean.',
    'No normalisation change proposed here.'], size=12)
footer(s, 'Beta, Motor, residents and Task-2 experts after outlier removal')


s = content('Sample', 'Who is in each analysis')
table(s, 0.6, 1.5, 12.1, [
    ['Group', 'In the files', 'Analysed (beta / alpha)', 'Removed', 'Why'],
    ['Residents', '21 (IR02 ... IR25)', '20 / 21', 'IR14 (beta only)', 'mean modulation 4.89, 4.0 SD from the group mean'],
    ['Experts Task 2', '10 (IE01-05, IE07-11)', '10 / 10', 'none', 'largest deviation 2.2 SD'],
    ['Experts Task 1', '10', '10 / 10', 'none', 'largest deviation 1.7 SD'],
], colw=[1.9, 2.3, 2.4, 2.1, 3.4], size=13, rowh=0.55)
card(s, 0.6, 4.55, 6.0, 2.2, 'Within the tests', [
    'First vs last per scenario: 19-20 residents in beta, 20-21 in alpha (reasons in section 3)',
    'Experts Task 1 scenario test: 8 of 10 experts have all six scenarios'], size=13)
card(s, 6.8, 4.55, 5.93, 2.2, 'Reading the rule', [
    'With n subjects the largest possible z is (n-1)/sqrt(n): 4.2 for 20 residents, but never above 3 for 10 experts. The rule can only flag residents.'], size=13)
footer(s, 'Computed from DataStructures/ERD_ERS_Modulation_IR_ROI_bands_avgref.mat and the two expert files, same rule as claude_drop_outliers.m')


s = content('Residents · across scenarios', 'Beta: modulation is flat across the six scenarios')
pic(s, RES + 'IR_Beta_by_scenario.png', 0.5, 1.35, 7.6, 5.55)
card(s, 8.3, 1.45, 4.43, 5.3, 'Numbers', [
    'Modulation, Motor: 0.96-1.15 across scenarios; Frontal: 1.39-1.62.',
    'Friedman across scenarios (subject means, 20 residents): Motor chi2 = 10.4, p = 0.065; Frontal chi2 = 10.7, p = 0.057.',
    'Alpha: p = 0.31 (Motor) and 0.68 (Frontal).',
    'Result: averaged over all repetitions, no significant difference between scenarios; Frontal beta is close (scenario 4 highest).',
    ('Limit: each scenario mean averages as many repetitions as the resident needed (3 to 10), so scenario difficulty and amount of practice cannot be separated here.', {'bullet': True, 'size': 12, 'color': WARN})], size=12)
footer(s, 'DataStructures/Figures_IR_ERDERS_avgref/ · claude_Task_Res_ERDERS_ROI.m · mean ± SD across residents, n >= 3 per point')

s = content('Residents · across scenarios', 'Alpha: same picture, larger values and larger spread')
pic(s, RES + 'IR_Alpha_by_scenario.png', 0.5, 1.35, 7.6, 5.55)
card(s, 8.3, 1.45, 4.43, 5.3, 'Numbers', [
    'Modulation, Motor: 2.7-3.1; Frontal: 4.2-4.8.',
    'No scenario effect: Friedman p = 0.31 (Motor), 0.68 (Frontal), 21 residents.',
    'The alpha ERD is the least rigid (-0.73 Motor), but modulation still tracks ERS (r = 0.99).'], size=12)
footer(s, 'DataStructures/Figures_IR_ERDERS_avgref/IR_Alpha_by_scenario.png')


s = content('Residents · within a repetition', 'Modulation rises from suture point 1 to suture point 4')
pic(s, RES + 'IR_Beta_by_suture_point.png', 0.3, 1.35, 3.85, 5.4)
pic(s, RES + 'IR_Alpha_by_suture_point.png', 4.15, 1.35, 3.85, 5.4)
table(s, 8.1, 1.5, 4.63, [
    ['Band · region', 'n', 'Pt4 > Pt1', 'Friedman p', 'Holm'],
    ['Beta · Motor', '20', '15 of 20', '0.024', '0.15'],
    ['Beta · Frontal', '20', '20 of 20', '0.0003', '0.002'],
    ['Alpha · Motor', '21', '15 of 21', '0.15', '0.46'],
    ['Alpha · Frontal', '21', '17 of 21', '0.0085', '0.060'],
], colw=[1.5, 0.45, 0.95, 0.95, 0.78], size=11, rowh=0.42)
card(s, 8.1, 3.8, 4.63, 2.95, 'Reading', [
    'Pt4 > Pt1: residents whose modulation at point 4 is above point 1.',
    'Result: Frontal beta modulation is higher at point 4 than at point 1 (all 20 residents), also after correcting for the 8 tests.',
    ('Limit: point 4 always comes after point 1, so the data cannot say whether the cause is the stitch itself or the time spent in the repetition.', {'bullet': True, 'size': 11, 'color': WARN})], size=11)
footer(s, 'Subject means over scenarios and repetitions · Figures_IR_ERDERS_avgref/IR_*_by_suture_point.png')



# =====================================================================================
# 3  RESIDENTS: LEARNING
# =====================================================================================
dark('3 Residents: learning', 'Does the EEG change between the first and the last repetition of a scenario?')

s = content('3 First vs last (ROI)', 'First vs last trial per scenario: method',
            foot='claude_Res_Modulation_FirstLast_plot.m (sections 3-6: selection and who is left out; 12: paired tests; 13: ANOVA) · claude_residents_rm2way.m')
card(s, 0.6, 1.5, 5.6, 2.0, 'Why', [
    'If practice changes motor preparation, the modulation should differ between the first and the last attempt of a scenario'])
card(s, 0.6, 3.65, 5.6, 3.15, 'How', [
    'Performed list = performance struct minus the skip list',
    'First / last = earliest / latest usable repetition (mean of its 4 points); at least 2 usable repetitions needed',
    'Shapiro-Wilk on the differences, then paired t or Wilcoxon; Holm over the 6 scenarios per band and region',
    'Then the Scenario x Repetition ANOVA on the same first and last trials'])
card(s, 6.35, 1.5, 6.38, 2.5, 'claude_Res_Modulation_FirstLast_plot.m (13) and claude_drop_outliers.m', [
    "REMOVE_OUTLIERS = true;   % > 3 SD from the group mean",
    "[R, isOutR] = claude_drop_outliers(R, 'residents first/last', R.subjects);",
    "resA = claude_residents_rm2way(Tl, label, axA);  % Scenario x first/last"], code=True, size=11)
card(s, 6.35, 4.15, 6.38, 2.65, 'Subjects and assumptions', [
    '19-20 residents per scenario in beta, 20-21 in alpha; who is left out and why: below',
    'A trial without a value is not replaced: that resident leaves that comparison',
    'IR14 is a beta outlier (4.0 SD): removed everywhere in beta',
    'A pooled-over-scenarios test still exists in the script and merges scenarios; to be removed'])

s = content('Residents · learning', 'First vs last repetition of each scenario: no change')
pic(s, FL + 'IR_modulation_avgref_firstlast_summary_Beta.png', 0.4, 1.35, 6.3, 4.4)
pic(s, FL + 'IR_modulation_avgref_firstlast_summary_Alpha.png', 6.65, 1.35, 6.3, 4.4)
card(s, 0.6, 5.85, 12.1, 0.95, None, [
    'Light = first valid repetition, dark = last (mean ± SD, one dot per resident). Differences are within ±0.15 in beta Motor, with no consistent direction. In beta, scenario 4 is the only one where the last repetition is clearly higher.'], size=12)
footer(s, 'DataStructures/Figures_IR_FirstLast/ · claude_Res_Modulation_FirstLast_plot.m')

s = content('Residents · learning', 'The paired tests: nothing survives correction')
table(s, 0.6, 1.5, 12.1, [
    ['Band · region', 'Largest first-to-last change', 'n', 'p (Wilcoxon)', 'Holm, 6 scenarios'],
    ['Beta · Motor', 'Sc4: 1.09 to 1.23 (+0.14)', '20', '0.135', '0.81'],
    ['Beta · Frontal', 'Sc4: 1.50 to 1.79 (+0.29)', '20', '0.040', '0.24'],
    ['Alpha · Motor', 'Sc6: 3.30 to 2.65 (-0.65)', '21', '0.131', '0.66'],
    ['Alpha · Frontal', 'Sc1: 4.99 to 4.36 (-0.63)', '21', '0.205', '1.00'],
], colw=[2.4, 4.4, 0.9, 2.2, 2.2], size=13, rowh=0.55)
card(s, 0.6, 4.5, 6.0, 2.3, 'Reading', [
    'No scenario in any band or region survives correction.',
    'The only nominal effect, Frontal beta in scenario 4 (p = 0.040), is a rise.'], size=13)
card(s, 6.8, 4.5, 5.93, 2.3, 'Test choice', [
    'Shapiro-Wilk on the paired differences: 9 of 28 sets are not normal, so every comparison uses the Wilcoxon signed-rank test.',
    'p values from the MATLAB console; Holm is within each band and region.'], size=12)
footer(s, 'Subject-level paired tests on subject means over the four suture points')



s = content('Residents · learning', 'First vs last: driven by repetition or by scenario?')
card(s, 0.6, 1.35, 6.0, 1.75, 'What is tested', [
    'Two-way repeated-measures ANOVA, Scenario (6) x Repetition (first, last), one per band and region.',
    'First / last = earliest / latest repetition with a value, with any number of suture points (mean of those it has).',
    'Greenhouse-Geisser p when Mauchly is significant; Holm over the 4 band-region tests of each effect.'], size=11)
card(s, 6.8, 1.35, 5.93, 1.75, 'Normality and subjects', [
    'Shapiro-Wilk on the last-minus-first differences: 7 of 24 band-region-scenario sets are not normal, so the single-scenario comparisons are also given with Wilcoxon (previous slide).',
    'n = 19 in beta (without IR14, IR17), 20 in alpha (without IR17).'], size=11)
table(s, 0.6, 3.3, 12.1, [
    ['Band · region', 'n', 'Scenario: F, p (Holm)', 'Repetition (first vs last): F, p (Holm)', 'Scenario x Repetition: F, p (Holm)'],
    ['Beta · Motor', '19', '1.97, 0.091 (0.27)', '0.33, 0.57 (1.00)', '1.30, 0.27 (0.34)'],
    ['Beta · Frontal', '19', ('3.43, 0.007 (0.028)', GOOD), '4.68, 0.044 (0.18)', '1.68, 0.15 (0.34)'],
    ['Alpha · Motor', '20', '1.14, 0.34 (0.45)', '0.20, 0.66 (1.00)', '2.44, 0.066 (0.26)'],
    ['Alpha · Frontal', '20', '1.47, 0.23 (0.45)', '0.01, 0.94 (1.00)', '1.83, 0.11 (0.34)'],
], colw=[2.0, 0.6, 2.8, 3.5, 3.2], size=12, rowh=0.42)
card(s, 0.6, 5.6, 12.1, 1.25, 'Answer', [
    'The difference is not driven by the repetition: first vs last survives correction in no band or region.',
    'The only effect that survives is the scenario, in Frontal beta (no single pair of scenarios differs after Holm). No interaction.',
    'Mixed model on all available data (keeps IR17): same picture; scenario in Frontal beta p = 0.0007 (Holm 0.003), nothing for repetition.'], size=11)
footer(s, 'claude_Res_Modulation_FirstLast_plot.m section 13 (claude_residents_rm2way.m); and section 14 (mixed model); values match the MATLAB console')

s = content('Residents · learning', 'The same ANOVA, as plotted by MATLAB: beta and alpha')
pic(s, FL + 'IR_modulation_avgref_rmANOVA_Beta.png', 0.3, 1.35, 6.35, 5.3)
pic(s, FL + 'IR_modulation_avgref_rmANOVA_Alpha.png', 6.7, 1.35, 6.35, 5.3)
footer(s, 'Figures_IR_FirstLast/IR_modulation_avgref_rmANOVA_*.png · residents with all 6 scenarios x first/last')

s = content('Residents · who is left out', 'Left out of each test and why: beta and alpha')
table(s, 0.6, 1.4, 12.1, [
    ['Test', 'Beta: left out', 'Alpha: left out'],
    ['First vs last, scenarios 1, 2, 4, 5, 6', 'IR14  (n = 20)', 'nobody  (n = 21)'],
    ['First vs last, scenario 3', 'IR14, IR17  (n = 19)', 'IR17  (n = 20)'],
    ['ANOVA Scenario x Repetition (needs all 6 scenarios)', 'IR14, IR17  (n = 19)', 'IR17  (n = 20)'],
], colw=[5.3, 3.4, 3.4], size=13, rowh=0.5)
card(s, 0.6, 3.9, 12.1, 2.4, 'Why', [
    'IR14, beta only: outlier. Mean modulation 4.89, 4.0 SD from the group mean. IR14 is in every alpha test.',
    'IR17: in scenario 3, repetitions 1 and 3 have no MS/ME marker in the EEG, so only repetition 2 is left and there is no first/last pair. The ANOVA needs all six scenarios, so IR17 leaves it altogether.'], size=13)
footer(s, 'A first/last pair needs 2 repetitions with a value · claude_Res_Modulation_FirstLast_plot.m')

s = content('Residents · data lost', 'What happened to the 689 recorded repetitions')
_rows = [['Resident', 'Reps', 'Skip list', 'No MS/ME', 'Duration', '< 4 points', 'Usable']]
for _l in '''02 34 0 1 0 2 31;04 29 1 0 0 0 28;05 36 1 0 1 4 30;06 31 1 1 0 0 29;07 36 3 0 1 2 30;08 37 3 0 1 2 31;09 28 0 0 0 2 26;10 46 2 0 4 5 35;11 29 0 0 0 1 28;12 35 0 0 0 9 26;13 28 0 1 0 1 26;14 30 2 0 1 2 25;16 21 0 1 0 1 19;17 21 0 4 0 1 16;18 39 3 2 0 1 33;19 43 0 1 0 9 33;21 29 2 1 0 0 26;22 28 2 0 0 2 24;23 38 3 1 0 2 32;24 33 1 1 1 8 22;25 38 5 1 0 1 31'''.split(';'):
    _v = _l.split(); _rows.append(['IR' + _v[0]] + [x if x != '0' else '-' for x in _v[1:]])
_rows.append(['Total', '689', '29', '15', '9', '55', '581'])
table(s, 0.6, 1.3, 6.4, _rows, colw=[1.2, 0.7, 0.9, 0.95, 0.9, 0.95, 0.8], size=9, rowh=0.235)
card(s, 7.2, 1.3, 5.53, 2.9, 'Repetitions with no value (Sc.rep)', [
    'Skip list (29): marked S/X in the annotation sheet.',
    'No MS/ME marker (15): IR02 1.1; IR06 3.6; IR13 1.1; IR16 5.3; IR17 1.2, 1.3, 3.1, 3.3; IR18 1.2, 1.3; IR19 6.3; IR21 3.1; IR23 5.2; IR24 1.1; IR25 1.3.',
    'Duration mismatch (9), EEG longer than the robot recording by: IR05 1.6 (17 s); IR07 2.1 (7 s); IR08 1.1 (61 s); IR10 1.3, 1.6 (8 s), 3.6 (7 s), 3.8 (6 s); IR14 2.6 (15 s); IR24 5.4 (38 s). Tolerance 5 s.',
    'No behaviour recording (not in the 689): IR02 6.6, 6.7 (empty files); IR05 2.6 (no folder).'], size=10)
card(s, 7.2, 4.35, 5.53, 2.5, 'Missing points inside kept repetitions (64)', [
    '35: grasp epoch rejected, removed data inside it (Epoching_Log).',
    '15: removed data inside the ERS window before the exit.',
    '9: no grasp start found before the needle entry.',
    '5: no valid needle exit.'], size=11)
footer(s, 'GraspERD_Times_IR.mat, EventInsertion_Log_IR_avgref.mat, Epoching_Log_IR_avgref.mat · claude_res_missing_reasons.m')

s = content('Residents · data lost', 'Every repetition of every resident')
pic(s, FL + 'IR_missing_reasons.png', 0.4, 1.3, 12.5, 5.4)
stale_note(s, 'Figures_IR_FirstLast/IR_missing_reasons.png')
footer(s, 'Residents stop a scenario after 3 successes, which is why most grids end early · Figures_IR_FirstLast/IR_missing_reasons.png')

s = content('Residents · successful repetitions', 'Only the three successful repetitions: beta, by scenario',
            foot='DataStructures/Figures_IR_ERDERS_avgref_Last3/IR_Last3_Beta_1_newFilt.png · claude_Task_Res_ERDERS_ROI.m, part 2')
pic(s, L3 + 'IR_Last3_Beta_1_newFilt.png', 0.5, 1.35, 7.6, 5.55)
card(s, 8.3, 1.45, 4.43, 5.3, 'Reading', [
    'Same measures, restricted to the three repetitions that let the resident move on (grey lines = single residents).',
    'Modulation Motor 0.89-1.13 and Frontal 1.39-1.69 over the six scenarios: no trend.',
    'The shape matches the all-repetitions figure.',
    'No test was run on this subset.'], size=12)

s = content('Residents · successful repetitions', 'Only the three successful repetitions: alpha, by scenario',
            foot='DataStructures/Figures_IR_ERDERS_avgref_Last3/IR_Last3_Alpha_1_newFilt.png · claude_Task_Res_ERDERS_ROI.m, part 2')
pic(s, L3 + 'IR_Last3_Alpha_1_newFilt.png', 0.5, 1.35, 7.6, 5.55)
card(s, 8.3, 1.45, 4.43, 5.3, 'Reading', [
    'Modulation Motor 2.7-3.1 and Frontal 4.2-4.8 over the six scenarios: no trend, the same picture as with all repetitions.',
    'ERD is flat near -0.69 to -0.84, so modulation follows ERS.',
    ('Frontal scenario 5: one resident reaches about 13 in ERS and modulation and pulls the mean up. Alpha has no outlier at 3 SD at subject level, so this resident stays in.', {'size': 11, 'color': WARN}),
    'No test was run on this subset.'], size=12)

s = content('Residents · successful repetitions', 'Three successful repetitions: beta and alpha by suture point',
            foot='DataStructures/Figures_IR_ERDERS_avgref_Last3/IR_Last3_Beta_2_newFilt.png, IR_Last3_Alpha_2_newFilt.png (mean over scenarios)')
pic(s, L3 + 'IR_Last3_Beta_2_newFilt.png', 0.3, 1.3, 6.4, 4.4)
pic(s, L3 + 'IR_Last3_Alpha_2_newFilt.png', 6.65, 1.3, 6.4, 4.4)
card(s, 0.6, 5.8, 12.1, 1.1, None, [
    'Beta: Motor modulation 1.02 -> 1.15 and Frontal 1.40 -> 1.57 from point 1 to 4. Alpha: Motor 2.7 -> 3.0 and Frontal 4.1 -> 4.5. The same slight rise with the suture point as in the all-repetitions analysis (point order is confounded with time in the repetition). No test was run on this subset.'], size=11)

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
    'All 21 residents (no 3 SD rule) and all 32 channels; windows grasp -0.5..1.0 s, exit -2.0..0 s; Theta, Alpha, Beta, Gamma',
    'First/last are over the whole session (across scenarios), not within a scenario'])

s = content('Residents · space', 'Cluster tests, last minus first repetition: only the exit epoch')
pic(s, FG + 'fig5_clusters.png', 0.3, 1.35, 8.6, 4.5)
if os.path.getmtime(FG + 'fig5_clusters.png') < os.path.getmtime(DS + 'Task_ClusterFirstLast_Residents_avgref.mat'):
    tb(s, 0.6, 6.0, 8.2, 0.5, ['PENDING: run claude_figs.m, this figure is older than the last cluster test'], size=12, color=WARN, bold=True)
card(s, 9.0, 1.45, 3.73, 5.3, 'Reading', [
    'FieldTrip cluster test, 1000 permutations; large dots = channels of a cluster at p < 0.05.',
    'Residents (first vs last repetition of the session): theta lower on 21 channels, alpha lower frontally.',
    'Experts (first 3 vs last 3, Figures_Exp_ClusterFirstLast/): theta lower fronto-centrally. With 1 vs 1 repetition: nothing.',
    'No cluster in the grasp epoch, in beta or in gamma.',
    ('No 3 SD rule here and occipital channels are in. Groups did different tasks: sizes are not compared.', {'bullet': True, 'size': 11, 'color': WARN})], size=11)
footer(s, 'Task_Res_ClusterFirstLast.m, Task_Exp_ClusterFirstLast.m · figure: Figures_claude_figs/fig5_clusters.png')



# =====================================================================================
# 4  EXPERTS
# =====================================================================================
dark('4 Experts, Task 2', 'Twenty repetitions of one scenario: is there a learning curve?')

s = content('Experts · Task 2', 'Twenty repetitions of one scenario: no learning curve')
pic(s, DS + 'Figures_Report_ERDERS/IE_Beta_by_repetition.png', 0.4, 1.35, 6.35, 3.35)
pic(s, DS + 'Figures_Report_ERDERS/IE_Alpha_by_repetition.png', 6.6, 1.35, 6.35, 3.35)
table(s, 0.6, 4.8, 12.1, [
    ['Band · region', 'First 3 reps', 'Last 4 reps', 'p (paired t)', 'Mean rank corr. repetition-modulation', 'p'],
    ['Beta · Motor', '1.22', '1.17', '0.49', '-0.06 (7 of 10 negative)', '0.40'],
    ['Beta · Frontal', '1.86', '1.70', '0.12', '-0.07 (6 of 10)', '0.31'],
    ['Alpha · Motor', '3.25', '2.79', '0.17', '-0.13 (5 of 10)', '0.20'],
    ['Alpha · Frontal', '4.99', '4.39', '0.10', '-0.12 (7 of 10)', '0.14'],
], colw=[2.0, 1.5, 1.5, 1.6, 4.3, 1.2], size=12, rowh=0.38)
footer(s, 'Subject means over the four points · same y scale in all panels · figures: Figures_Report_ERDERS/IE_*_by_repetition.png')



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
    'cf AND pow exist only when FOOOF finds a peak',
    'The exponent uses all slots',
    'Not random: peaks are found where there is more power'])
card(s, 9.0, 1.5, 3.73, 5.3, 'Subjects', [
    'All 21 residents (ERDS_avgref)',
    'Run on the left and right motor ROIs separately; the Motor figures merge the two spectra afterwards'], size=12)

s = content('Residents · spectral peaks', 'Aperiodic-corrected spectra and dominant peak frequency')
pic(s, FG + 'fig7_spectraCorrected_residents.png', 0.3, 1.35, 6.4, 3.4)
pic(s, FG + 'fig4_peakhist.png', 6.6, 1.35, 6.4, 3.4)
card(s, 0.6, 4.88, 6.0, 1.78, 'Reading', [
    'All 21 residents. Alpha peaks sit near 8-13 Hz in both regions and both epochs; a second hump at 20-25 Hz is visible in both.',
    'One resident (yellow-green line) has a 24 Hz peak in every panel.'], size=12)
card(s, 6.8, 4.88, 5.93, 1.78, 'Method', [
    'Spectra from the raw epochs, FOOOF fit 4-35 Hz, curve = spectrum minus the 1/f fit.',
    ('FOOOF is run on the left and right motor ROIs separately: Motor here is the mean of the two spectra, and in the histogram the left and right peaks are pooled, so each slot counts twice.', {'size': 11, 'color': WARN})], size=12)
stale_note(s, 'Task_FOOOF_Residents_avgref.mat')
footer(s, 'DataStructures/Figures_claude_figs/fig7_*.png, fig4_peakhist.png · Task_Res_FOOOF.m, claude_figs.m')


s = content('Spectral peaks · suture point', 'Peak frequency by suture point: residents and experts')
pic(s, DS + 'Figures_Peaks_PerPoint/Summary/P1_peak_vs_point.png', 0.5, 1.3, 8.0, 5.45)
card(s, 8.7, 1.4, 4.1, 5.35, 'What is shown', [
    'One spectrum per suture point and window (grasp -0.5..1.0 s, exit -2..0 s), motor channels, FOOOF on each; the peak is the highest one inside alpha (8-15 Hz) or beta (15-25 Hz); none found = no value.',
    'Residents (21): mean of the 3 successful repetitions of each scenario. Experts: Task 1 single repetition; Task 2 mean of the first 3 and of the last 3 repetitions.',
    'Residents and Task-1 experts: alpha about 10-11 Hz and beta about 19-20 Hz at all four points, no shift with the point.',
    ('Experts of Task 2 have only 5-10 subjects with a peak per cell, so their curves are noisy (exit beta dips at point 2). No statistical test was run on these.', {'size': 11, 'color': WARN})], size=11)
footer(s, 'Figures_Peaks_PerPoint/Summary/P1_peak_vs_point.png · claude_Peaks_PerPoint.m')

s = content('Spectral peaks · whole repetition', 'Residents: peak frequency in the first vs the last repetition')
pic(s, DS + 'Figures_IR_Peaks/IR_peak_firstlast_avgref.png', 0.3, 1.3, 8.6, 5.45)
card(s, 9.1, 1.45, 3.63, 4.9, 'What is shown', [
    'One spectrum per repetition (whole repetition), joined Motor region; peak = highest FOOOF peak inside the band.',
    'Mean over scenarios, one line per resident, black = mean ± SD.',
    'Mean alpha peak about 10.4 Hz (first) and 10.7 Hz (last), beta about 20 Hz in both. No statistical test.'], size=13)
stale_note(s, 'IR_AlphaBetaPeak_wholeRep_avgref.mat')
footer(s, 'Figures_IR_Peaks/IR_peak_firstlast_avgref.png · claude_Res_AlphaBetaPeak_wholeRep.m')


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
dark('7 What holds', 'Results, next steps and the script index')

s = content('Summary', 'What holds, what does not')
table(s, 0.6, 1.4, 12.1, [
    ['Finding', 'Evidence', 'Status'],
    ['Modulation is ERS in disguise', 'ERD at a floor in beta (slot SD 0.04-0.08), r(modulation, ERS) >= 0.99 everywhere', ('solid, changes how results are read', GOOD)],
    ['No learning in residents (first vs last)', 'smallest Holm p = 0.24 (Wilcoxon, per scenario)', ('no effect found', MUTED)],
    ['Scenario means over all repetitions', 'Friedman p 0.057-0.68', ('no effect found', MUTED)],
    ['Modulation rises across suture points', 'Frontal beta p = 0.0003 (Holm 0.002); Frontal alpha 0.0085 (0.060), Motor beta 0.024 (0.15)', ('Frontal beta; confounded with time in the repetition', WARN)],
    ['ANOVA Scenario x first/last', 'repetition: no effect survives; scenario: Frontal beta p = 0.007 (Holm 0.028), mixed model 0.0007', ('scenario effect in Frontal beta, no practice effect', GOOD)],
    ['No learning curve in experts (20 reps)', 'first 3 vs last 4 p = 0.10-0.49; no repetition trend', ('no effect found', MUTED)],
    ['Experts first 3 vs last 3 (beta)', 'Motor Wilcoxon p = 0.375, Frontal t p = 0.108; rmANOVA nothing', ('no effect found', MUTED)],
    ['Frontal modulation > Motor', '1.45 vs 1.06 (residents beta), 1.81 vs 1.20 (experts T2); all p <= 0.001', ('present everywhere; global-mean normalisation, not a functional claim', WARN)],
    ['Exit-epoch clusters (late vs early)', 'theta lower: residents widespread (p = 0.001), experts fronto-central (0.019); residents frontal alpha (0.009)', ('corrected by the cluster test; no 3 SD rule there', WARN)],
], colw=[3.5, 5.6, 3.0], size=11, rowh=0.52)
footer(s, 'Frontal vs Motor: paired across subjects, n = 20-21 residents, n = 10 experts')





s = content('Next steps', 'Open issues, in the order I would close them')
card(s, 0.6, 1.5, 6.0, 5.3, 'Before this goes anywhere', [
    'Remove O2 and Oz from IR25 before ICA and rerun it; handle IR09 (O2, Oz) and IR13 (O1, O2) in the normalisation.',
    'Make the FOOOF scripts produce one joined Motor region.',
    'Add the 3 SD rule to the cluster tests, or decide it stays off there.',
    'Check the numbers of sections 3 and 4 against the MATLAB console.',
    '9 repetitions have an EEG duration longer than the robot recording: find out whether ME was written automatically; if so they can be recovered by counting back from ME.'], size=13)
card(s, 6.8, 1.5, 5.93, 5.3, 'Decisions for you and your supervisor', [
    'ERD as computed carries no information. Keep reporting ERD and modulation, or report ERS alone?',
    'Point-order effect in residents: report it with the time-in-repetition caveat, or drop it?',
    'The first-vs-last script still contains a pooled-over-scenarios test, which merges scenarios; remove it?',
    'Experts heatmaps (repetition x suture point) still show the point dimension.'], size=13)



s = content('Appendix', 'Script index: what to run, in order')
table(s, 0.6, 1.4, 12.13, [
    ['#', 'Script', 'Output', 'Figures'],
    ['1', 'pythonCodes/claude_bag_to_csv.py, graspDetector_Residents.py (then copy to GraspData_Res/)', 'needle / joint CSVs, grasp_IR_*.mat', '-'],
    ['2', 'claude_update_NeedleTimes_IR.m, Fix_NeedlePassageTimes.m', 'NeedlePassageTimes_IR.mat', '-'],
    ['3', 'claude_ERDgrasp_Times_Res.m, claude_ExitERS_Times_Res.m', 'GraspERD_Times_IR.mat, ExitERS_Times_IR.mat', '-'],
    ['4', 'claude_Task_events_Residents_v2.m, claude_Task_Res_EpochsERDERS.m', '*_events.set, *_epochs.set, logs', '-'],
    ['5', 'Task_Res_convert2Fieldtrip_ERDS_claude.m, Task_Res_TFR_claude.m', '*_FT.mat, IR_norm_grasp/exit.mat', '-'],
    ['6', 'claude_Task_Res_ERDERS_ROI.m  |  Task12_Exp_ERD_ERS_ROI.m (experts)', 'ERD_ERS_Modulation_*_ROI_bands*.mat', 'Figures_IR_ERDERS_avgref(_Last3)'],
    ['7', 'claude_Res_Modulation_FirstLast_plot.m, claude_res_missing_reasons.m', 'console: tests, exclusions, reasons', 'Figures_IR_FirstLast'],
    ['8', 'Task_Res_ClusterFirstLast.m', 'Task_ClusterFirstLast_Residents_avgref.mat', 'Figures_IR_ClusterFirstLast_avgref'],
    ['9', 'Task_Res_FOOOF.m -> Task_Res_FOOOF_Analysis.m', 'Task_FOOOF_Residents_avgref.mat', 'Figures_IR_FOOOF_avgref'],
    ['10', 'claude_Res_AlphaBetaPeak_wholeRep.m (USE_SAVED = false)', 'IR_AlphaBetaPeak_wholeRep_avgref.mat', 'Figures_IR_Peaks'],
    ['11', 'claude_Peaks_PerPoint.m (both USE_SAVED_* = false)', 'Peaks_PerPoint_spectra/fooof.mat', 'Figures_Peaks_PerPoint'],
    ['12', 'claude_Report_ERDERS_figs.m, claude_figs.m', '-', 'Figures_Report_ERDERS, Figures_claude_figs'],
    ['13', 'claude_Gap_Timing.m', 'GapTable.mat', 'Figures_Gap_Timing'],
], colw=[0.45, 5.9, 3.5, 2.28], size=10, rowh=0.38)

prs.save(OUT)
print('saved', OUT, len(prs.slides._sldIdLst), 'slides')

