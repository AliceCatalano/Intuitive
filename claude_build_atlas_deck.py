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
OUT = ROOT + 'EEG_residents_analysis_atlas.pptx'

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

# =====================================================================================
# 0  OPENING
# =====================================================================================
dark('Intuitive EEG: residents analysis atlas',
     'Every analysis step: why we did it, how the code does it, which subjects, which assumptions, '
     'what it produced, and which script and figure to open',
     notes='Built 2026-11-28 after re-cleaning IR02, IR05-IR09 and rerunning the whole residents pipeline on the '
           'filtered + average-referenced data (IR_Task/ERDS_avgref). Paths are relative to /home/acatalano/Desktop/Intuitive.')

s = content('How to use this deck', 'One block per analysis, always in the same order')
card(s, 0.6, 1.5, 3.9, 4.9, 'Every analysis block', [
    'Why: the question it answers',
    'How: the calculation, with the code lines (file:line)',
    'Subjects and assumptions',
    'Results: figures + numbers, corrected vs uncorrected',
    'Footer: figure folder · script that made it'])
card(s, 4.72, 1.5, 3.9, 4.9, 'Sections', [
    '1 Data preparation (re-cleaning, events, epochs, coverage)',
    '2 Time-frequency and ROI measures',
    '3 Learning: first vs last (ROI tests, clusters)',
    '4 Space and phase (topographies, PLV)',
    '5 Spectral peaks (FOOOF)',
    '6 Timing confounds (gap between events)',
    '7 What holds, assumptions, next steps, script index'])
card(s, 8.84, 1.5, 3.9, 4.9, 'Where things are', [
    'Data: IR_Task/ERDS_avgref/ (residents), IE_Task/Task2/ (experts)',
    'Results (.mat, .csv) and figures: DataStructures/',
    'Superseded files: old/stale_2026-11-26/ (MANIFEST.txt, RESTORE.sh)',
    '"p" = uncorrected; "Holm" = corrected within the family named on the slide'])

s = content('Study design', 'Two groups, the same suture task, different amounts of practice')
table(s, 0.6, 1.5, 7.6, [
    ['', 'Experts (IE)', 'Residents (IR)'],
    ['Subjects analysed', '10: IE01-05, IE07-11', '20: IR02, IR05-14, IR16-19, IR21-25'],
    ['Excluded / absent', 'IE06', 'IR04 excluded; IR15, IR20 do not exist'],
    ['Task', 'Task 2: scenario 4 x 20 reps', '6 scenarios x up to 10 reps'],
    ['Suture points', '4 per repetition', '4 per repetition'],
    ['Slots per subject', '80 = 20 x 4', '240 = 6 x 10 x 4'],
    ['Move-on rule', '-', '3 successful reps (score >= 75 %)'],
    ['Slots with data', '94 % (68-80 of 80)', '38 % (4-162 of 240)'],
], colw=[1.9, 2.6, 3.1], size=12, rowh=0.42)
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
    ('6 Measures', 'claude_Task_Res_ERDERS_ROI.m, FOOOF, PLV', 'DataStructures/*_avgref.mat'),
    ('7 Tests, figures', 'first-last, clusters, topographies, ...', 'DataStructures/Figures_*'),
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
    'ROIs by channel index: MotorLeft [15 20 10] = C4 CP2 FC2; MotorRight [13 19 9] = C3 CP1 FC1; Visual [29 30 31] = O1 Oz O2; Frontal [4 5 6] = F3 Fz F4',
    'Bands: Alpha 8-15 Hz, Beta 15-25 Hz (clusters also Theta 4-8, Gamma 25-35)'])
card(s, 6.73, 1.5, 6.0, 5.3, 'Analysis conventions', [
    'Windows: ERD grasp-locked -0.5..1.0 s (epoch -0.8..1.5); ERS exit-locked -2.0..0 s (epoch -2.5..0.5)',
    'Power normalised per subject: (pow - mean)/mean, one mean over all trials, channels, frequencies and times',
    'No pre-event baseline. Within a trial the task is continuous, so the pre-event power contains the previous movement; the waits between trials and scenarios are no cleaner, the subject relaxes and moves, so the EEG there is full of artefacts',
    'Consequence: within-subject comparisons are valid; between-subject values also carry each person\'s 1/f shape',
    'Corrections: Holm within each family (stated on the slide); cluster permutation for scalp maps',
    'Exit epochs end at +0.5 s: the post-exit rebound itself is not observable'])

# =====================================================================================
# 1  DATA PREPARATION
# =====================================================================================
dark('1 Data preparation', 'Re-cleaning, events, epochs, the slot grid, and how much data each resident has')

s = content('1 Data preparation', 'Re-cleaning IR02, IR05-IR09: why and how it was checked',
            foot='Check snippet run in MATLAB on the afterICA sets · new files copied ERDS -> ERDS_avgref (identical by cmp)')
card(s, 0.6, 1.5, 6.0, 2.2, 'Why', [
    'Six residents had been filtered wrongly in the first preprocessing',
    'Raw data received again, filtered, ICA with the same code as the experts',
    'Everything downstream had to be recomputed for all 20 residents together'])
card(s, 0.6, 3.85, 6.0, 2.95, 'How it was checked', [
    'Same reference: mean |channel-mean| / SD = 0-0.05 in old and new residents (average reference)',
    'Same format: 32 channels, 250 Hz; power above 50 Hz ~ 0 (filter applied)',
    'Events .fdt size equals the new afterICA size: events come from the new data',
    'Old outputs moved to old/stale_2026-11-26/ (178 files, MANIFEST + RESTORE.sh)'])
card(s, 6.73, 1.5, 6.0, 5.3, 'Result', [
    ('Old and new residents now share reference, filter, channel order and pipeline', {'bold': True, 'size': 14, 'space': 10}),
    'Data folder used by every analysis: IR_Task/ERDS_avgref/',
    'The original IR_Task/ERDS/ was never modified',
    'Gap-spectra rerun from IR_norm_*.mat gave numbers identical to the per-subject TFR files: the TFRs of the re-cleaned residents were already built from the corrected data',
    ('Subjects: all 20 residents; IR04 stays excluded', {'bold': True, 'color': TEAL, 'space': 4})])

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
            foot='Numbers: claude_sumry.m (grasp slots, beta MotorLeft ERD) and claude_Res_AlphaBetaPeak_wholeRep.m (repetitions)')
res = ['IR02', 'IR05', 'IR06', 'IR07', 'IR08', 'IR09', 'IR10', 'IR11', 'IR12', 'IR13', 'IR14', 'IR16', 'IR17', 'IR18', 'IR19', 'IR21', 'IR22', 'IR23', 'IR24', 'IR25']
slots = [132, 137, 40, 12, 129, 16, 155, 115, 132, 4, 12, 80, 67, 137, 162, 96, 101, 133, 113, 125]
cd = CategoryChartData(); cd.categories = res; cd.add_series('Grasp slots with data (of 240)', slots)
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.45), Inches(8.3), Inches(5.4), cd)
ch = gf.chart; ch.has_legend = False; ch.has_title = True
ch.chart_title.text_frame.text = 'Grasp slots with data per resident (of 240)'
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
    'They add little to grasp analyses and drop out of tests that need >= 3 slots per class',
    'Repetitions with an exit value: 10 (IR09) to 42 (IR19) of 60',
    'Usable trials fall from 363 in scenario 1 to 258 in scenario 6',
    'Experts: 68-80 of 80 slots each'])

# =====================================================================================
# 2  TFR AND ROI MEASURES
# =====================================================================================
dark('2 Time-frequency and ROI measures', 'Normalised power, ERD, ERS and modulation per ROI and slot')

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
card(s, 6.35, 1.5, 6.38, 3.3, 'claude_Task_Res_ERDERS_ROI.m:66-74, 134-146', [
    "ROI.MotorLeft  = [15, 20, 10];",
    "ROI.MotorRight = [13, 19, 9];",
    "ROI.Visual     = [29, 30, 31];",
    "ROI.Frontal    = [4,  5,  6];",
    "BANDS(1) = Beta 15-25;  BANDS(2) = Alpha 8-15;",
    "ERD = min(mean(roi(bs:be, tERD), 1));",
    "ERS = max(mean(roi(bs:be, tERS), 1));",
    "Mod = abs(ERS - ERD);"], code=True, size=12)
card(s, 6.35, 4.95, 6.38, 1.85, 'Assumptions', [
    'Min/max picks the extreme of a noisy time course: it is biased away from zero in short or noisy slots',
    'Output keeps the 21-row behavioural order (IR04 = NaN)'])

s = content('2 ROI measures', 'Residents: beta ERD, ERS and modulation are flat across scenarios',
            foot='DataStructures/Figures_IR_ERDERS_avgref/IR_Beta_by_scenario.png (also by repetition, by suture point, Alpha) · claude_Task_Res_ERDERS_ROI.m')
pic(s, 'Figures_IR_ERDERS_avgref/IR_Beta_by_scenario.png', 0.6, 1.4, 7.9, 5.55)
card(s, 8.7, 1.4, 4.03, 5.55, 'What it shows', [
    'Motor and frontal ROIs: ERD stable near -0.9 and modulation ~1-1.5 in every scenario',
    'Visual: values 5x larger with very wide SD; driven by O2 in a few residents (see topographies)',
    'Rows = ROI, columns = ERD / ERS / modulation, mean +/- SD across residents (n >= 3)',
    'Same picture for alpha (IR_Alpha_by_scenario.png)'])

s = content('2 ROI measures', 'Experts vs residents and the suture-point trend',
            foot='claude_sumry.m (console) · inputs ERD_ERS_Modulation_Task2_ROI_bands.mat (experts) and ERD_ERS_Modulation_IR_ROI_bands_avgref.mat')
table(s, 0.6, 1.5, 7.4, [
    ['Measure (mean of subject means)', 'Experts', 'Residents'],
    ['Beta ERD MotorLeft', '-0.878', '-0.891'],
    ['Beta ERD Frontal', '-0.889', '-0.907'],
    ['Alpha ERS MotorRight', '2.97', '2.31'],
    ['Alpha ERS Frontal', '3.90', '3.37'],
    ['Alpha modulation MotorRight', '3.74', '3.13'],
    ['Beta ERS Visual (SD)', '5.09 (5.89)', '4.78 (5.44)'],
], colw=[3.4, 2.0, 2.0], size=12, rowh=0.44)
card(s, 0.6, 4.75, 7.4, 2.05, 'Reading', [
    'Residents: slightly deeper ERD, lower alpha ERS and modulation. Consistent direction, not tested here',
    'Between-group values also carry each person\'s 1/f shape (normalisation), so they are not a pure task effect'])
card(s, 8.2, 1.5, 4.53, 5.3, 'New: ERS rises from point 1 to 4 in residents', [
    'Beta MotorRight 0.29 -> 0.49',
    'Alpha MotorLeft 2.14 -> 2.56',
    'Alpha MotorRight 2.06 -> 2.44',
    'Experts: no such trend (e.g. alpha MotorLeft 2.40, 3.19, 2.85, 2.93)',
    ('Not yet tested: planned mixed model ERS ~ point (+ scenario) + (1|subject) per group, and point x group', {'bold': True, 'color': WARN, 'size': 12})])

# =====================================================================================
# 3  LEARNING
# =====================================================================================
dark('3 Learning: first vs last', 'Does the EEG change between the first and the last repetition?')

s = content('3 First vs last (ROI)', 'First vs last trial per scenario: method',
            foot='claude_Res_Modulation_FirstLast_plot.m (plots, rmANOVA, mixed model) · Task_Res_ttest_FirstLast_claude.m (paired tests, CSV)')
card(s, 0.6, 1.5, 5.6, 2.0, 'Why', [
    'If practice changes motor preparation, ERD/ERS should differ between the first and the last attempt of a scenario'])
card(s, 0.6, 3.65, 5.6, 3.15, 'How', [
    'Performed list = performance struct minus the skip list',
    'First / last = earliest / latest performed repetition with a value (mean of its 4 points)',
    'Shapiro-Wilk on differences -> paired t-test or Wilcoxon; Holm over the 6 scenarios per metric x band x ROI',
    'Also rmANOVA (Greenhouse-Geisser) and a mixed model on the same trials'])
card(s, 6.35, 1.5, 6.38, 2.5, 'claude_Res_Modulation_FirstLast_plot.m:35-37', [
    "REMOVE_OUTLIERS = true;",
    "ROBUST_Z = 3.5;  % median/MAD z above this",
    "LOO_Z    = 3;    % z vs mean of all OTHER residents"], code=True, size=12)
card(s, 6.35, 4.15, 6.38, 2.65, 'Subjects and assumptions', [
    'n per scenario 10-16 (residents with >= 2 usable trials in it)',
    'rmANOVA needs every scenario: excludes IR04, IR06, IR07, IR09, IR13, IR14, IR17',
    'The t-test script drops outliers IR14, IR23, IR25; the other scripts use their own rule: not harmonised',
    'A trial without a value is not replaced: that resident leaves that comparison'])

s = content('3 First vs last (ROI)', 'Beta modulation: first and last trial overlap in every scenario',
            foot='DataStructures/Figures_IR_FirstLast/IR_modulation_avgref_firstlast_summary_Beta.png (+ _Alpha, rmANOVA, unsucc_succ) · claude_Res_Modulation_FirstLast_plot.m')
pic(s, 'Figures_IR_FirstLast/IR_modulation_avgref_firstlast_summary_Beta.png', 0.6, 1.4, 7.6, 5.55)
card(s, 8.4, 1.4, 4.33, 5.55, 'What it says', [
    'Motor ROIs: first and last within a few hundredths, SD far larger',
    'Frontal beta modulation, last > first: Holm p = 0.045 (small effect); scenario effect in the mixed model Holm p = 0.042',
    'Unsuccessful vs successful trials: modulation lower in successful ones, uncorrected only',
    'Visual: scale 0-35, a few residents dominate',
    'n per scenario printed in each panel title (15-16)'])

s = content('3 First vs last (ROI)', 'Per-scenario paired tests: one result survives Holm',
            foot='DataStructures/IR_first_last_simple.csv (144 tests) · Task_Res_ttest_FirstLast_claude.m · outliers IR14, IR23, IR25 removed')
table(s, 0.6, 1.5, 8.2, [
    ['Metric', 'Band', 'ROI', 'Sc', 'n', 'First', 'Last', 'p', 'Holm'],
    ['ERD', 'Beta', 'Frontal', '2', '13', '-0.912', '-0.928', '0.004', ('0.021', GOOD)],
    ['ERD', 'Alpha', 'MotorRight', '1', '10', '-0.806', '-0.838', '0.012', '0.073'],
    ['ERS', 'Beta', 'Frontal', '1', '10', '0.63', '0.33', '0.037', '0.19'],
    ['ERS', 'Beta', 'Frontal', '4', '14', '0.45', '0.84', '0.026', '0.15'],
    ['ERS', 'Alpha', 'Frontal', '5', '12', '3.02', '3.97', '0.037', '0.22'],
    ['ERS', 'Alpha', 'MotorLeft', '5', '12', '2.00', '2.92', '0.042', '0.25'],
    ['Mod', 'Alpha', 'MotorLeft', '2', '13', '2.54', '3.18', '0.047', '0.28'],
    ['Mod', 'Alpha', 'Frontal', '5', '12', '3.81', '4.82', '0.035', '0.21'],
], colw=[0.8, 0.8, 1.25, 0.5, 0.5, 1.05, 1.05, 0.95, 1.3], size=12, rowh=0.44)
card(s, 9.0, 1.5, 3.73, 5.3, 'Reading', [
    'All rows with uncorrected p < 0.05 out of 144 tests',
    'Only ERD beta Frontal, scenario 2, survives Holm (deeper ERD in the last trial): isolated, no neighbouring scenario or ROI agrees',
    'Signs flip between scenarios (Frontal beta ERS: down in S1, up in S4)',
    'Conclusion: no consistent first-vs-last change in ROI power'])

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
    'All 20 residents; windows grasp -0.5..1.0 s, exit -2.0..0 s; Theta, Alpha, Beta, Gamma',
    'First/last are over the whole session (across scenarios), not within a scenario'])

s = content('3 First vs last (scalp)', 'Exit: theta and frontal alpha lower in the last repetition',
            foot='DataStructures/Figures_IR_ClusterFirstLast_avgref/IR_ClusterFirstLast_<event>_<band>_avgref.png · Task_Res_ClusterFirstLast.m (rerun 28 Nov)')
pic(s, 'Figures_IR_ClusterFirstLast_avgref/IR_ClusterFirstLast_exit_Theta_avgref.png', 0.6, 1.4, 4.0, 4.3)
pic(s, 'Figures_IR_ClusterFirstLast_avgref/IR_ClusterFirstLast_exit_Alpha_avgref.png', 4.75, 1.4, 4.0, 4.3)
tb(s, 0.6, 5.75, 8.15, 1.1, [
    ('t-map last minus first, N = 20; black dots = channels of the significant cluster', {'size': 11, 'color': MUTED}),
    ('Theta: 17 channels, frontal, central, parietal, occipital · Alpha: Fp1, Fp2, F3, Fz, F4', {'size': 11, 'color': MUTED})])
table(s, 9.0, 1.4, 3.73, [
    ['Exit cluster', 'p'],
    ['Theta, negative', ('0.003', GOOD)],
    ['Alpha, negative', ('0.007', GOOD)],
    ['Beta, Gamma', 'none'],
    ['Grasp, any band', 'none'],
    ['Experts (N1 file)', 'none'],
], colw=[2.5, 1.23], size=12, rowh=0.42)
card(s, 9.0, 4.15, 3.73, 2.7, 'Reading', [
    'Before the needle exit, residents\' theta and frontal alpha are lower in their last repetition than in their first',
    'Frontal theta/alpha drop with practice fits less effortful control; not seen in experts (already trained)'])

s = content('3 Learning (figure)', 'Learning across repetitions and points, motor areas separately',
            foot='DataStructures/Figures_motor_ROIs/fig2_learning_Beta_*.png · claude_Fig_learning_motorROIs.m · also Figures_claude_figs/fig2_learning.png (claude_figs.m)')
pic(s, 'Figures_motor_ROIs/fig2_learning_Beta_overlay.png', 0.6, 1.4, 7.9, 5.55)
card(s, 8.7, 1.4, 4.03, 5.55, 'What it shows', [
    'ERS and modulation: experts per repetition, both groups per scenario and per suture point',
    'MotorLeft, MotorRight and Motor = mean of the two (average of ROI metrics, not pooled channels)',
    'Left and right motor values correlate 0.62 across slots in residents, 0.35 in experts',
    'No learning trend that stands out from the between-subject spread'])

# =====================================================================================
# 4  SPACE AND PHASE
# =====================================================================================
dark('4 Space and phase', 'Scalp topographies and phase consistency (PLV)')

s = content('4 Topographies', 'Scalp maps: hot spots come from single residents',
            foot='DataStructures/Figures_IR_Topographies/IR_exit_topo_<band>_avgref.png, IR_commonscale_* · claude_Res_Topographies.m (WHICH = exit)')
pic(s, 'Figures_IR_Topographies/IR_exit_topo_Beta_avgref.png', 0.6, 1.3, 7.2, 3.9)
tb(s, 0.6, 5.3, 7.2, 1.6, [
    ('How: per resident the band power in the event window, per channel; heads = FIRST, LAST, GOOD (score >= 75 %), BAD trials. '
     'A trial is usable with >= 2 of 4 points; SAME_RESIDENTS = true, so all heads use the same people', {'size': 12}),
    ('Data: IR_norm_<event>.mat; 16 residents with all 4 maps', {'size': 12, 'color': MUTED})])
card(s, 8.0, 1.4, 4.73, 5.5, 'What it shows', [
    'Group means far above medians (O2 beta: mean 1.46, median 0.45)',
    'O2: IR25 (z 5.5), IR09, IR22 · O2 gamma: IR09 (z 7.5)',
    'TP9 and Fz theta: IR23 (z 10) · P4: IR12, IR08',
    'This is why the Visual ROI (O1 Oz O2) has very large values and SD',
    'Grasp maps exist only in the common-scale figure (set WHICH = grasp for separate ones)',
    'Few grasp trials: IR07 (3), IR09 (4), IR13 (1), IR14 (3)'])

s = content('4 Phase', 'Phase consistency (PLV) across scenarios',
            foot='DataStructures/Figures_IR_PhaseShift_avgref/ · Task_Res_PhaseShift.m -> PhaseAnalysis_Residents_avgref.mat')
card(s, 0.6, 1.5, 5.0, 1.75, 'Why', [
    'If movements become more stereotyped, the phase at grasp/exit should align more across trials'])
card(s, 0.6, 3.4, 5.0, 3.4, 'How', [
    'Fourier phase per slot (Hann 0.2 s, 4-35 Hz), unit phasors averaged over ROI channels and re-normalised',
    'PLV per resident and scenario over all trials (up to 40); bias-corrected PLVc',
    'Spearman rho of PLV vs scenario per resident, then signed-rank test on the rhos'])
card(s, 5.75, 1.5, 3.4, 1.75, 'Task_Res_PhaseShift.m:24, 211-214', [
    "PLVc = sqrt(max(0,",
    "  (N*PLV^2-1)/(N-1)));",
    "rho(s) = corr(sc, V(s,:)',",
    "  'Type','Spearman');",
    "p = signrank(rho(ok));"], code=True, size=11)
pic(s, 'Figures_IR_PhaseShift_avgref/IR_Phase_B_scenarios_Alpha_avgref.png', 5.6, 3.3, 3.6, 3.6)
card(s, 9.3, 1.5, 3.43, 5.3, 'Result', [
    ('Alpha MotorRight, grasp: PLV rises with scenario, mean rho 0.34, p = 0.002, n = 15', {'bold': True, 'size': 12, 'color': GOOD}),
    'Survives Holm over the 16 band x ROI x event tests (0.032); the star in the script is uncorrected',
    'Next closest: beta MotorRight grasp p = 0.065; beta MotorLeft exit p = 0.085 (negative)',
    'Isolated: alpha MotorLeft is flat and the power results show nothing related'])

# =====================================================================================
# 5  SPECTRAL PEAKS
# =====================================================================================
dark('5 Spectral peaks (FOOOF)', 'Peak frequency, peak power and the 1/f exponent, per slot and per repetition')

s = content('5 FOOOF per slot', 'FOOOF on every slot: method and how often a peak is found',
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
table(s, 9.0, 1.5, 3.73, [
    ['Peak found', 'Beta', 'Alpha'],
    ['IE exit motor', '47-50 %', '58-60 %'],
    ['IR exit motor', '50-51 %', '58-59 %'],
    ['IR exit Visual', ('40 %', WARN), '56 %'],
    ['IR exit Frontal', ('40 %', WARN), '65 %'],
    ['IE grasp (all)', '46-50 %', '47-57 %'],
    ['IR grasp (all)', '44-52 %', '47-56 %'],
], colw=[1.53, 1.1, 1.1], size=11, rowh=0.4)
tb(s, 9.0, 4.45, 3.73, 2.3, [
    ('Rate = slots with a peak / slots with an exponent (R^2 >= 0.8). Similar in both groups: the selection does not differ by group, but half the slots are lost to every cf and pow analysis', {'size': 11, 'color': MUTED})])

s = content('5 FOOOF vs duration', 'Do FOOOF measures predict how long a suture point takes?',
            foot='claude_FOOOF_duration_mixed.m (console; fixed 26-28 Nov: Satterthwaite df via fixedEffects) · durations: NeedlePassageTimes_IE_T2.mat, ExitERS_Times_IR.mat')
card(s, 0.6, 1.5, 5.6, 2.2, 'Why', [
    'The old pooled correlation mixed two things: people who differ (trait) and trials that differ (state)',
    'Split each measure into the person mean (xb) and the deviation from it (xw)'])
card(s, 0.6, 3.85, 5.6, 2.95, 'How and assumptions', [
    'Model A: dur ~ xw + xb + point (+ scen) + (1|subject); Model B adds rep (practice removed)',
    'Holm over the 40 within-person tests per model',
    'Duration differs by group: experts entry -> exit; residents time since the previous exit (includes the gap)',
    'Between-person p (xb) not interpreted yet: df, subject SD and person-level check columns added 28 Nov'])
card(s, 6.35, 1.5, 6.38, 2.2, 'claude_FOOOF_duration_mixed.m:71-81', [
    "mu = accumarray(si, x, [nSubj 1], @mean);   % xb",
    "T = table(subject, dur, x - mu(si), mu(si), ...);",
    "fA = 'dur ~ xw + xb + point + scen + (1|subject)';",
    "m = fitlme(T, fA);",
    "[~,~,C] = fixedEffects(m,'DFMethod','satterthwaite');"], code=True, size=11)
table(s, 6.35, 3.85, 6.38, [
    ['Within-person (residents, grasp)', 'slope', 'p', 'Holm'],
    ['MotorLeft alpha_cf', '-0.81 s/Hz', '0.011', '0.43'],
    ['Visual alpha_pow', '-13.9', '0.016', '0.64'],
    ['Frontal alpha_cf', '-0.77 s/Hz', '0.034', '1.0'],
    ['Experts: Visual exponent', '+2.99', '0.048', '1.0'],
], colw=[2.9, 1.3, 1.0, 1.18], size=11, rowh=0.38)
tb(s, 6.35, 5.85, 6.38, 0.95, [
    ('Nothing survives Holm in either group: within a person, FOOOF measures do not predict duration. The three alpha hits are one scalp-wide peak, and in MotorLeft the between-person slope has the opposite sign (+1.02), which is why pooling gave rho ~ 0', {'size': 11})])

s = content('5 Peaks per repetition', 'Alpha and beta peak over the whole repetition',
            foot='DataStructures/Figures_IR_Peaks/ · claude_Res_AlphaBetaPeak_wholeRep.m -> IR_AlphaBetaPeak_wholeRep_avgref.mat · helper claude_fooof_peak.m')
pic(s, 'Figures_IR_Peaks/IR_peak_firstlast_avgref.png', 0.6, 1.4, 6.6, 4.0)
tb(s, 0.6, 5.45, 6.6, 1.45, [
    ('How: window = go (MS) to the last validated exit of the repetition, cut at boundaries (>= 12 s kept); Welch spectrum (4 s Hamming, 50 %), ROI mean, FOOOF 4-35 Hz with the same settings as per slot', {'size': 12})])
card(s, 7.4, 1.4, 5.33, 5.5, 'What it shows (20 residents, 530 repetitions)', [
    'Alpha: solid peak in 14-16 of 20, mean ~10.4 Hz in all ROIs, also in successful trials only',
    'No usable alpha peak: IR17, IR19, IR23, IR10',
    'Left/right disagree: IR09 (13.9 vs 11.3 Hz), IR25 (10.3 vs 12.7); IR07 wide (two merged peaks?)',
    'Beta: solid peak in only 10-11 of 20 (others at the band edge or height < 0.10)',
    'First vs last: alpha MotorRight 10.65 -> 10.33 Hz, p = 0.044, Holm over 6 ~ 0.26; others p >= 0.07',
    'Residents with a peak fall from 20 at rep 1 to 10 at reps 9-10'])

# =====================================================================================
# 6  TIMING CONFOUNDS
# =====================================================================================
dark('6 Timing confounds', 'Are the ERD and ERS windows contaminated by neighbouring events?')

s = content('6 Gap timing', 'How close in time are grasp, entry and exit?',
            foot='DataStructures/Figures_Gap_Timing/ · claude_Gap_Timing.m -> GapTable.mat (behaviour only, no EEG)')
pic(s, 'Figures_Gap_Timing/Gap1_distributions.png', 0.6, 1.4, 7.4, 5.5)
card(s, 8.2, 1.4, 4.53, 5.5, 'Why and how', [
    'Windows were set once; fast sutures could put another event inside them',
    'EE = exit - entry (needle passage). EE < 2 s: the entry movement sits inside the ERS window -2..0 s',
    'GE = exit - grasp < 3 s: ERD and ERS windows of the same point overlap',
    'TR = next grasp - exit < 2 s: ERS of one point touches ERD of the next',
    'Experts (Task 2) and residents, ECDFs on log time with the window limits'])

s = content('6 Gap spectra', 'Short vs long needle passages: power barely changes',
            foot='DataStructures/Figures_Gap_Spectra/ (S1-S5) · claude_Gap_Spectra.m (residents from IR_norm_*.mat, experts from Task2_norm_*_allExp.mat)')
pic(s, 'Figures_Gap_Spectra/S2_band_timecourses.png', 0.6, 1.4, 6.3, 3.9)
tb(s, 0.6, 5.35, 6.3, 1.5, [
    ('How: each slot classed by EE: SHORT < 2 s, MID 2-4 s, LONG >= 4 s (fixed cut points, same for both groups). Subject class mean needs >= 3 slots; paired signed-rank short vs long, rank-sum experts vs residents', {'size': 12})])
table(s, 7.1, 1.4, 5.63, [
    ['Short - long', 'Residents', 'Experts'],
    ['Grasp alpha', '-0.033, p .088', '+0.033, p .195'],
    ['Grasp beta', '+0.003, p .836', '+0.035, p .039'],
    ['Exit alpha', ('-0.032, p .008', WARN), '-0.030, p 1.0'],
    ['Exit beta', '-0.009, p .535', '-0.001, p .742'],
    ['n', '16 (short class)', '8 (short class)'],
], colw=[1.6, 2.0, 2.03], size=12, rowh=0.42)
card(s, 7.1, 4.1, 5.63, 2.75, 'Reading', [
    'Only residents\' exit alpha is close: Holm over 8 tests 0.064, size ~3 % of the mean',
    'Experts vs residents: no difference in any class (all p > 0.15)',
    'Suture duration is not reflected in motor alpha/beta power, matching the FOOOF null'])

# =====================================================================================
# 7  SUMMARY
# =====================================================================================
dark('7 What holds', 'Results, assumptions, next steps and the script index')

s = content('7 Summary', 'What survives correction and what does not')
table(s, 0.6, 1.45, 12.13, [
    ['Analysis', 'Result', 'Corrected?', 'Script'],
    ['Cluster, exit, last vs first', 'Theta (17 ch) and frontal alpha (Fp1 Fp2 F3 Fz F4) lower in last rep', ('yes: p .003 / .007', GOOD), 'Task_Res_ClusterFirstLast.m'],
    ['PLV vs scenario', 'Alpha MotorRight grasp rises, rho 0.34', ('yes: Holm .032', GOOD), 'Task_Res_PhaseShift.m'],
    ['First vs last, Frontal beta modulation', 'last > first, small', ('yes: Holm .045', GOOD), 'claude_Res_Modulation_FirstLast_plot.m'],
    ['Per-scenario paired tests', 'ERD beta Frontal S2 only, isolated', ('1 of 144', WARN), 'Task_Res_ttest_FirstLast_claude.m'],
    ['Gap spectra, exit alpha', 'short < long in residents', ('borderline .064', WARN), 'claude_Gap_Spectra.m'],
    ['FOOOF vs duration (within)', 'three alpha hits, one peak', 'no (best .43)', 'claude_FOOOF_duration_mixed.m'],
    ['Peak frequency first vs last', 'alpha MotorRight -0.3 Hz', 'no (~.26)', 'claude_Res_AlphaBetaPeak_wholeRep.m'],
    ['Cluster, grasp; experts', 'no clusters', '-', 'Task_Res/Exp_ClusterFirstLast.m'],
], colw=[3.0, 4.2, 1.9, 3.03], size=12, rowh=0.52)
footer(s, 'Holm families: PLV 16 tests; paired tests 6 scenarios per metric x band x ROI; FOOOF 40 per model; gap 8; peaks 6')

s = content('7 Assumptions and caveats', 'What to keep in mind when reading any number')
card(s, 0.6, 1.5, 6.0, 5.3, 'Method', [
    'Global normalisation, no pre-event baseline: within-person effects are clean; between-person values include the 1/f shape',
    'ERD = minimum, ERS = maximum of a noisy time course: biased away from zero in short or noisy slots',
    'FOOOF cf and pow use only slots with a peak (40-65 %)',
    'Durations differ: experts entry -> exit, residents exit -> exit',
    'Exit epochs end at +0.5 s: the true post-exit rebound is not observable'])
card(s, 6.73, 1.5, 6.0, 5.3, 'Subjects and data', [
    'IR04 excluded throughout; behaviour files keep it as row 2',
    'Very few grasp slots: IR13 (4), IR07 (12), IR14 (12), IR09 (16), IR06 (40)',
    'Later repetitions come from about half of the residents',
    'Outlier rules differ: the t-test script drops IR14, IR23, IR25, the FirstLast script uses robust/LOO z',
    'Visual ROI dominated by O2 in a few residents (IR25, IR09, IR22); kept as defined, read with medians in mind'])

s = content('7 Next steps', 'Open items')
items = [
    ('1', 'Test the point 1 -> 4 ERS rise in residents', 'mixed model ERS ~ point (+ scenario) + (1|subject) per band x ROI, point x group, Holm over 8'),
    ('2', 'Read the between-person FOOOF checks', 'df, SDsubj and p_pers columns of claude_FOOOF_duration_mixed.m; report p_pers if df is inflated'),
    ('3', 'Optional: flat band power', 'power above the aperiodic fit on every slot, removes the peak-selection bias (residents now; experts need Task2_fooof.m to save spectra)'),
    ('4', 'Harmonise outlier rules', 'one rule for the t-test and FirstLast scripts'),
    ('5', 'Remaining old scripts', 'Correlation_ERDSBehav_Residents.m, Correlation_TaskClustBehav_Residents.m, claude_f2.m, claude_Res_SpectraCorrected.m still point to old files'),
]
for i, (n, a, b) in enumerate(items):
    y = 1.5 + i * 1.06
    rect(s, 0.6, y, 12.13, 0.92)
    tb(s, 0.75, y + 0.1, 0.6, 0.72, [n], size=24, bold=True, color=TEAL, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 1.4, y + 0.08, 11.2, 0.8, [(a, {'bold': True, 'size': 14, 'space': 2}), (b, {'size': 12, 'color': MUTED})], anchor=MSO_ANCHOR.MIDDLE)

s = content('Appendix', 'Script index: what to run, in order')
table(s, 0.6, 1.4, 12.13, [
    ['#', 'Script', 'Output', 'Figures'],
    ['1', 'claude_Task_events_Residents_v2.m', '*_events.set, EventInsertion_Log_IR_avgref.mat', '-'],
    ['2', 'claude_Task_Res_EpochsERDERS.m', '*_epochs.set, Epoching_Log_IR_avgref.mat', '-'],
    ['3', 'Task_Res_convert2Fieldtrip_ERDS_claude.m', '*_FT.mat', '-'],
    ['4', 'Task_Res_TFR_claude.m', 'IR_norm_grasp/exit.mat, *_IR_allSbj.mat', '-'],
    ['5', 'claude_Task_Res_ERDERS_ROI.m', 'ERD_ERS_Modulation_IR_ROI_bands/Last3_avgref.mat', 'Figures_IR_ERDERS_avgref(_Last3)'],
    ['6', 'claude_Res_Modulation_FirstLast_plot.m + Task_Res_ttest_FirstLast_claude.m', 'IR_first_last_simple.csv', 'Figures_IR_FirstLast'],
    ['7', 'Task_Res_ClusterFirstLast.m', 'Task_ClusterFirstLast_Residents_avgref.mat', 'Figures_IR_ClusterFirstLast_avgref'],
    ['8', 'claude_Res_Topographies.m', '-', 'Figures_IR_Topographies'],
    ['9', 'Task_Res_PhaseShift.m', 'PhaseAnalysis_Residents_avgref.mat', 'Figures_IR_PhaseShift_avgref'],
    ['10', 'Task_Res_FOOOF.m -> _Analysis.m -> claude_FOOOF_duration_mixed.m', 'Task_FOOOF_Residents_avgref.mat (+ _long.csv)', 'Figures_IR_FOOOF_avgref'],
    ['11', 'claude_Res_AlphaBetaPeak_wholeRep.m', 'IR_AlphaBetaPeak_wholeRep_avgref.mat', 'Figures_IR_Peaks'],
    ['12', 'claude_Gap_Timing.m -> claude_Gap_Spectra.m', 'GapTable.mat', 'Figures_Gap_Timing, _Spectra'],
    ['13', 'claude_Fig_learning_motorROIs.m, claude_figs.m, claude_sumry.m', '-', 'Figures_motor_ROIs, _claude_figs'],
], colw=[0.45, 5.2, 3.95, 2.53], size=10, rowh=0.4)
tb(s, 6.0, 0.62, 6.73, 0.4, ['Steps 1-4 write to IR_Task/ERDS_avgref/; the rest to DataStructures/'], size=11, color=MUTED, margin=0, align=PP_ALIGN.RIGHT)

prs.save(OUT)
print('saved', OUT, len(prs.slides), 'slides')
