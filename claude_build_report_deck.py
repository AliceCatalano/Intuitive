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
    tb(slide, 0.6, 0.6, 10.35, 0.7, [title], size=22, color=TXT, font=HEAD, bold=True, margin=0)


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
    tb(s, 0.9, 1.6, 11.5, 2.0, [title], size=36, color=WHITE, font=HEAD, bold=True, margin=0, anchor=MSO_ANCHOR.BOTTOM)
    tb(s, 0.9, 3.85, 11.5, 1.4, [sub], size=16, color=ICE, margin=0)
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

# =====================================================================================
# REPORT VERSION: experts first, then residents, in every section
# =====================================================================================
OUT = ROOT + 'EEG_IE_IR_analysis_report.pptx'
IEC = RGBColor(0x26, 0x40, 0x73)          # experts
IRC = RGBColor(0x0E, 0x7C, 0x7B)          # residents
BOTHC = RGBColor(0x5B, 0x65, 0x73)

RE = 'Figures_Report_ERDERS/'; L3 = 'Figures_IR_ERDERS_avgref_Last3/'; ET = 'Figures_Experts_ERStiming/'
EC = 'Figures_Exp_ClusterFirstLast/'; ETO = 'Figures_Exp_Topographies/'; EP = 'Figures_Exp_BetaPeak/'
CF = 'Figures_claude_figs/'; FL = 'Figures_IR_FirstLast/'; TO = 'Figures_IR_Topographies/'
PH = 'Figures_IR_PhaseShift_avgref/'; PK = 'Figures_IR_Peaks/'; FO = 'Figures_IR_FOOOF_avgref/'
GS = 'Figures_Gap_Spectra/'; GT = 'Figures_Gap_Timing/'; MR = 'Figures_motor_ROIs/'; CL = 'Figures_IR_ClusterFirstLast_avgref/'


def tag(s, group):
    if not group: return
    lab, col = {'IE': ('EXPERTS', IEC), 'IR': ('RESIDENTS', IRC), 'both': ('BOTH GROUPS', BOTHC)}[group]
    r = rect(s, 11.13, 0.3, 1.6, 0.36, col); r.adjustments[0] = 0.5
    tb(s, 11.13, 0.3, 1.6, 0.36, [lab], size=11, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE, align=PP_ALIGN.CENTER, margin=0)


def cs(group, kicker, title, foot=None):
    s = content(kicker, title, foot=foot); tag(s, group); return s


def bl(items, size=13):
    return [(it, {'bullet': True, 'size': size}) if isinstance(it, str) else it for it in items]


def fig(group, kicker, title, imgs, bullets, foot, layout='R', head='What it shows'):
    s = cs(group, kicker, title, foot)
    if layout == 'R':          # one image left, card right
        pic(s, imgs[0], 0.6, 1.3, 8.25, 5.62)
        card(s, 9.0, 1.3, 3.73, 5.62, head, bullets, size=13)
    elif layout == 'RR':       # two images stacked left, card right
        pic(s, imgs[0], 0.6, 1.3, 8.25, 2.75); pic(s, imgs[1], 0.6, 4.15, 8.25, 2.75)
        card(s, 9.0, 1.3, 3.73, 5.62, head, bullets, size=13)
    elif layout == 'H2':       # two images side by side, card below
        pic(s, imgs[0], 0.6, 1.3, 6.0, 4.0); pic(s, imgs[1], 6.73, 1.3, 6.0, 4.0)
        card(s, 0.6, 5.42, 12.13, 1.5, None, bullets, size=12)
    elif layout == 'H3':
        for i in range(3): pic(s, imgs[i], 0.6 + i * 4.08, 1.3, 3.97, 3.75)
        card(s, 0.6, 5.2, 12.13, 1.72, None, bullets, size=12)
    elif layout == 'G4':       # 2 x 2 grid left, card right
        for i, im in enumerate(imgs[:4]):
            pic(s, im, 0.6 + (i % 2) * 4.15, 1.3 + (i // 2) * 2.83, 4.05, 2.75)
        card(s, 9.0, 1.3, 3.73, 5.62, head, bullets, size=13)
    elif layout == 'W':        # one wide image, card below
        pic(s, imgs[0], 0.6, 1.3, 12.13, 3.95)
        card(s, 0.6, 5.35, 12.13, 1.57, None, bullets, size=12)
    return s


def method(group, kicker, title, why, how, code_head, code, extra_head, extra, foot):
    s = cs(group, kicker, title, foot)
    card(s, 0.6, 1.4, 5.6, 2.15, 'Why', why, size=13)
    card(s, 0.6, 3.7, 5.6, 3.2, 'How', how, size=13)
    card(s, 6.35, 1.4, 6.38, 2.9, code_head, code, code=True, size=12)
    card(s, 6.35, 4.45, 6.38, 2.45, extra_head, extra, size=13)
    return s

# =====================================================================================
# 0  OPENING
# =====================================================================================
dark('Intuitive EEG: analysis report, experts and residents',
     'Every analysis step: why we did it, how the code does it, which subjects, which assumptions, what it produced '
     'for the experts and for the residents, and which script and figure to open',
     notes='Built 2026-11-28. Residents rerun on the filtered + average-referenced data (IR_Task/ERDS_avgref) after re-cleaning IR02, IR05-IR09. '
           'Experts: Task 2 files in IE_Task/Task2 (unchanged). Paths relative to /home/acatalano/Desktop/Intuitive.')

s = content('How to use this report', 'One block per analysis: method, experts, residents, comparison')
card(s, 0.6, 1.4, 3.9, 5.5, 'Every analysis block', [
    'Method: why, how (code with file:line), subjects, assumptions',
    'EXPERTS results (dark blue tag)',
    'RESIDENTS results (teal tag)',
    'BOTH GROUPS comparison where the same analysis exists',
    'Beta (15-25 Hz) and alpha (8-15 Hz) shown for every measure',
    'Footer: figure folder · script that made it'])
card(s, 4.72, 1.4, 3.9, 5.5, 'Sections', [
    '1 Data and preparation',
    '2 Time-frequency power and ROI measures (ERD, ERS, modulation)',
    '3 Learning: first vs last (ROI, clusters)',
    '4 Topographies and phase',
    '5 Spectral peaks (FOOOF)',
    '6 Timing confounds',
    '7 What holds, assumptions, next steps, script index'])
card(s, 8.84, 1.4, 3.9, 5.5, 'Reading the numbers', [
    'Power is normalised per subject: values are relative to the subject\'s own overall mean power (section 2)',
    '"p" = uncorrected; "Holm" = corrected within the family named on the slide',
    'ROI plots: every panel has its own y scale (Visual, driven by O2, would flatten the others)',
    'Visual ROI: read with care, O2 under diagnosis (claude_O2_diagnostic.m)'])

s = content('Study design', 'Two groups, the same suture task, different amounts of practice')
table(s, 0.6, 1.4, 7.6, [
    ['', 'Experts (IE)', 'Residents (IR)'],
    ['Subjects analysed', '10: IE01-05, IE07-11', '20: IR02, IR05-14, IR16-19, IR21-25'],
    ['Excluded / absent', 'IE06', 'IR04 excluded; IR15, IR20 do not exist'],
    ['Task analysed', 'Task 2: scenario 4 x 20 reps (Task 1: 6 scenarios once)', '6 scenarios x up to 10 reps'],
    ['Suture points', '4 per repetition', '4 per repetition'],
    ['Slots per subject', '80 = 20 x 4', '240 = 6 x 10 x 4'],
    ['Move-on rule', '-', '3 successful reps (score >= 75 %)'],
    ['Slots with data', '94 % (68-80 of 80)', '38 % (4-162 of 240)'],
], colw=[1.9, 2.75, 2.95], size=12, rowh=0.5)
card(s, 8.5, 1.4, 4.23, 3.0, 'Events locked to', [
    'GRASP (ERD): last grasp start before the needle entry',
    'EXIT (ERS): validated needle exit',
    'Times from the "go" marker of each repetition'])
card(s, 8.5, 4.55, 4.23, 2.35, 'Why so many empty resident slots', [
    'Residents stop a scenario after 3 successes, skip reps, or lose events at data boundaries; empty slots stay NaN'])
footer(s, 'Behaviour: DataStructures/*_Times_IR.mat (21 rows incl. IR04), *_IE_T2.mat · experts Task 1: IE_Task/IE_sixRep_behav/')

s = content('Pipeline', 'The same steps for both groups')
steps = [
    ('1 Clean', 'filter + ICA, average reference', 'Task1_Esperti_afterICA.m (same code)', '<subj>_afterICA.set'),
    ('2 Events', 'Task2_ExpEvents_GraspERD/ExitERS.m', 'claude_Task_events_Residents_v2.m', '_events.set'),
    ('3 Epochs', 'Task2_Exp_EpochsERD/ERS.m', 'claude_Task_Res_EpochsERDERS.m', '_epochs.set'),
    ('4 FieldTrip', 'Task2_Exp_Grasp/ExitERS_Fieldtrip.m', 'Task_Res_convert2Fieldtrip_ERDS_claude.m', '_FT.mat (slot grid)'),
    ('5 TFR', 'Task2_fft_Exp.m', 'Task_Res_TFR_claude.m', 'Task2_norm_* / IR_norm_*'),
    ('6 ROI measures', 'Task12_Exp_ERD_ERS_ROI.m', 'claude_Task_Res_ERDERS_ROI.m', 'ERD_ERS_Modulation_*.mat'),
    ('7 Tests, figures', 'Task_Exp_ClusterFirstLast.m, claude_Exp_*', 'Task_Res_*, claude_Res_*, claude_Gap_*', 'DataStructures/Figures_*'),
]
tb(s, 2.75, 1.25, 3.6, 0.3, [('EXPERTS', {'bold': True, 'color': IEC, 'size': 12})], margin=0)
tb(s, 6.45, 1.25, 3.9, 0.3, [('RESIDENTS', {'bold': True, 'color': IRC, 'size': 12})], margin=0)
for i, (a, b, c, d) in enumerate(steps):
    y = 1.6 + i * 0.75
    rect(s, 0.6, y, 12.13, 0.64)
    tb(s, 0.75, y + 0.04, 2.0, 0.56, [a], size=14, bold=True, color=TEAL, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 2.75, y + 0.04, 3.6, 0.56, [b], size=11, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 6.45, y + 0.04, 3.9, 0.56, [c], size=11, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 10.4, y + 0.04, 2.3, 0.56, [d], size=10, color=MUTED, font=MONO, anchor=MSO_ANCHOR.MIDDLE)
footer(s, 'Experts: IE_Task/Task2/ · Residents: IR_Task/ERDS_avgref/ · results and figures: DataStructures/')

s = content('Rules used everywhere', 'Assumptions shared by all analyses')
card(s, 0.6, 1.4, 6.0, 5.5, 'Data conventions', [
    'Slot: experts (rep-1)*4 + point; residents (scenario-1)*40 + (rep-1)*4 + point; slot k is the same trial in every subject',
    'Empty slots stay NaN: never interpolated or replaced',
    'Subjects matched by name across files',
    'Every subject counts once in group statistics (subject means first)',
    'ROIs: MotorLeft [15 20 10] = C4 CP2 FC2; MotorRight [13 19 9] = C3 CP1 FC1; Visual [29 30 31] = O1 Oz O2; Frontal [4 5 6] = F3 Fz F4',
    'Bands: Alpha 8-15 Hz, Beta 15-25 Hz (clusters and maps also Theta 4-8, Gamma 25-35)'])
card(s, 6.73, 1.4, 6.0, 5.5, 'Analysis conventions', [
    'Windows: ERD grasp-locked -0.5..1.0 s (epoch -0.8..1.5); ERS exit-locked -2.0..0 s (epoch -2.5..0.5)',
    'Power normalised per subject: (pow - mean)/mean, one mean over all trials, channels, frequencies and times',
    'No pre-event baseline. Within a trial the task is continuous, so the pre-event power contains the previous movement; the waits between trials and scenarios are no cleaner, the subject relaxes and moves, so the EEG there is full of artefacts',
    'Within-subject comparisons are valid; between-subject values also carry each person\'s 1/f shape',
    'Exit epochs end at +0.5 s: the post-exit rebound itself is not observable'])

# =====================================================================================
# 1  DATA
# =====================================================================================
dark('1 Data and preparation', 'Which data each group contributes, and the re-cleaning of six residents')

s = cs('IE', '1 Data', 'Experts: Task 2, almost complete data', foot='Slots with data: claude_sumry.m (beta MotorLeft ERD) · TFR: IE_Task/Task2/Task2_norm_grasp/exit_allExp.mat (Task2_fft_Exp.m)')
ie = ['IE01', 'IE02', 'IE03', 'IE04', 'IE05', 'IE07', 'IE08', 'IE09', 'IE10', 'IE11']
ies = [76, 80, 72, 80, 75, 74, 79, 68, 71, 76]
cd = CategoryChartData(); cd.categories = ie; cd.add_series('Slots with data (of 80)', ies)
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.35), Inches(7.6), Inches(5.5), cd).chart
ch.has_legend = False; ch.has_title = True; ch.chart_title.text_frame.text = 'Slots with data per expert (of 80)'
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
pl = ch.plots[0]; pl.gap_width = 50; pl.has_data_labels = True; pl.data_labels.font.size = Pt(10)
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
pl.series[0].format.fill.solid(); pl.series[0].format.fill.fore_color.rgb = IEC
ch.value_axis.maximum_scale = 90; ch.value_axis.minimum_scale = 0
ch.category_axis.tick_labels.font.size = Pt(10); ch.value_axis.tick_labels.font.size = Pt(10)
card(s, 8.4, 1.35, 4.33, 5.5, 'What it means', [
    '10 experts, 20 repetitions of scenario 4 each, 4 suture points: 80 slots',
    '68-80 slots with data per expert (94 % overall): repetition trends are estimated on almost every expert',
    'Same preprocessing as the residents (filter, ICA, average reference; Task1_Esperti_afterICA.m)',
    'Task 1 (6 scenarios once) is used only to compare with the residents\' scenarios (section 3)'])

method('IR', '1 Data', 'Residents: re-cleaning IR02, IR05-IR09',
       ['Six residents had been filtered wrongly in the first preprocessing',
        'Raw data received again, filtered, ICA with the same code as the experts; everything downstream recomputed for all 20 together'],
       ['Same reference: mean |channel-mean| / SD = 0-0.05 in old and new residents (average reference)',
        'Same format: 32 channels, 250 Hz; power above 50 Hz ~ 0',
        'Events .fdt size = new afterICA size: events come from the new data',
        'Old outputs moved to old/stale_2026-11-26/ (178 files, MANIFEST + RESTORE.sh)'],
       'Data folders', ['IR_Task/ERDS_avgref/   <- used by every analysis', 'IR_Task/ERDS/          <- original, never modified',
                        'old/stale_2026-11-26/  <- superseded results'],
       'Result', ['Old and new residents share reference, filter, channel order and pipeline',
                  'Gap-spectra rerun from IR_norm_*.mat gave identical numbers to the per-subject TFR files: the re-cleaned TFRs were already correct',
                  'IR04 stays excluded'],
       'Check snippet run in MATLAB on the afterICA sets · new files copied ERDS -> ERDS_avgref (identical by cmp)')

method('IR', '1 Data', 'Residents: events, epochs and the 240-slot grid',
       ['Markers must sit on the right repetition of a continuous recording',
        'A fixed slot grid makes trial k the same scenario / repetition / point in every resident'],
       ['A repetition gets events only if valid in behaviour, MS and ME exist, EEG duration matches RepDur within 5 s, and no event falls outside MS-ME',
        'Two datasets per resident (grasp, exit), same repetitions in both',
        'Epochs touching a boundary are rejected and logged; missing slots NaN-padded in FieldTrip'],
       'claude_Task_Res_EpochsERDERS.m:30-33 · FieldTrip header',
       ["cond(1).win = [-0.8 1.5];   % graspERD", "cond(2).win = [-2.5 0.5];   % exitERS",
        "% slot = (scenario-1)*40 + (rep-1)*4 + point", "% trialinfo = [scenario rep point valid]"],
       'Logs', ['EventInsertion_Log_IR_avgref.mat', 'Epoching_Log_IR_avgref.mat (epochs lost at boundaries)'],
       'claude_Task_events_Residents_v2.m · claude_Task_Res_EpochsERDERS.m · Task_Res_convert2Fieldtrip_ERDS_claude.m')

s = cs('IR', '1 Data', 'Residents: how much data each one contributes',
       foot='Numbers: claude_sumry.m (grasp slots, beta MotorLeft ERD) and claude_Res_AlphaBetaPeak_wholeRep.m (repetitions)')
res = ['IR02', 'IR05', 'IR06', 'IR07', 'IR08', 'IR09', 'IR10', 'IR11', 'IR12', 'IR13', 'IR14', 'IR16', 'IR17', 'IR18', 'IR19', 'IR21', 'IR22', 'IR23', 'IR24', 'IR25']
slots = [132, 137, 40, 12, 129, 16, 155, 115, 132, 4, 12, 80, 67, 137, 162, 96, 101, 133, 113, 125]
cd = CategoryChartData(); cd.categories = res; cd.add_series('Grasp slots with data (of 240)', slots)
ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.35), Inches(8.3), Inches(5.5), cd).chart
ch.has_legend = False; ch.has_title = True; ch.chart_title.text_frame.text = 'Grasp slots with data per resident (of 240)'
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(13)
pl = ch.plots[0]; pl.gap_width = 40; pl.has_data_labels = True; pl.data_labels.font.size = Pt(9)
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
for i, v in enumerate(slots):
    pt = pl.series[0].points[i]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = WARN if v < 41 else IRC
ch.category_axis.tick_labels.font.size = Pt(10); ch.value_axis.tick_labels.font.size = Pt(10)
card(s, 9.1, 1.35, 3.63, 5.5, 'What it means', [
    'Orange = 40 slots or fewer: IR13 (4), IR07 (12), IR14 (12), IR09 (16), IR06 (40)',
    'They add little to grasp analyses and drop out of tests needing >= 3 slots per class',
    'Repetitions with an exit value: 10 (IR09) to 42 (IR19) of 60',
    'Usable trials fall from 363 (scenario 1) to 258 (scenario 6)'])

# =====================================================================================
# 2  TIME-FREQUENCY AND ROI MEASURES
# =====================================================================================
dark('2 Time-frequency power and ROI measures', 'Normalised power, then ERD, ERS and modulation per ROI, band and slot: experts, residents, comparison')

method('both', '2 Time-frequency', 'Time-frequency power and its normalisation',
       ['Alpha and beta power drop around grasping (ERD) and rise around the exit (ERS)',
        'Power must be comparable across subjects with different overall amplitude'],
       ['Hann sliding window 0.2 s, 2-40 Hz in 0.5 Hz steps, 0.05 s steps, all slots kept',
        'Each subject divided by ONE mean over all slots, channels, frequencies and times',
        'No pre-event baseline: inside a trial it contains the previous movement; the waits between trials are full of movement artefacts (the subject relaxes)',
        'Same settings in both groups'],
       'Task_Res_TFR_claude.m:35-39, 64 (experts: Task2_fft_Exp.m)',
       ["cfg.taper = 'hann';  cfg.pad = 'nextpow2';", "cfg.foi   = 2:0.5:40;", "cfg.method    = 'mtmconvol';",
        "cfg.t_ftimwin = 0.2 * ones(size(cfg.foi));", "", "pow_norm = (P - nanmean(P,[1 2 3 4])) ./ nanmean(P,[1 2 3 4]);"],
       'Consequence', ['Low frequencies dominate the mean, so alpha/beta sit far below it: ERD around -0.88 means beta is ~12 % of the all-frequency mean, not 88 % desynchronisation',
                       'Within-subject changes are only rescaled by the constant'],
       'Experts: IE_Task/Task2/Task2_norm_*_allExp.mat · Residents: IR_Task/ERDS_avgref/IR_norm_grasp/exit.mat')

fig('IE', '2 Time-frequency', 'Experts: motor-ROI time-frequency maps around grasp and exit', [GS + 'S1_TF_Experts.png'], [
    'Motor ROI (MotorLeft + MotorRight channels), normalised power, mean over experts',
    'Top: grasp-locked; bottom: exit-locked; columns = short / mid / long needle passage and short - long (section 6)',
    'Red below ~8 Hz, blue above: the normalisation makes alpha and beta strongly negative everywhere',
    'The alpha/beta dip after grasp and the rise before exit are small modulations on top of that'],
    GS + 'S1_TF_Experts.png · claude_Gap_Spectra.m')
fig('IR', '2 Time-frequency', 'Residents: motor-ROI time-frequency maps around grasp and exit', [GS + 'S1_TF_Residents.png'], [
    'Same layout as the experts (n = 16-20 per column)',
    'Same picture: power concentrated below 8 Hz, alpha and beta below the subject mean in every time bin',
    'The short - long column shows mostly noise (section 6)'],
    GS + 'S1_TF_Residents.png · claude_Gap_Spectra.m')

method('both', '2 ROI measures', 'ERD, ERS and modulation: definitions',
       ['One number per slot, ROI and band, with identical definitions in both groups'],
       ['ROI mean of the band power over time',
        'ERD = minimum in the grasp window -0.5..1.0 s',
        'ERS = maximum in the exit window -2.0..0 s',
        'Modulation = |ERS - ERD|, only where both exist in the same slot'],
       'claude_Task_Res_ERDERS_ROI.m:66-74, 134-146 (= Task12_Exp_ERD_ERS_ROI.m)',
       ["ROI.MotorLeft  = [15, 20, 10];", "ROI.MotorRight = [13, 19, 9];", "ROI.Visual     = [29, 30, 31];",
        "ROI.Frontal    = [4,  5,  6];", "ERD = min(mean(roi(bs:be, tERD), 1));", "ERS = max(mean(roi(bs:be, tERS), 1));",
        "Mod = abs(ERS - ERD);"],
       'Assumptions and how the figures are drawn', [
           'Min/max picks the extreme of a noisy time course: biased away from zero in noisy slots',
           'Figures: rows = ROI, columns = ERD | ERS | modulation, mean +/- SD across subjects, every panel its own y scale'],
       'Experts: IE_Task/Task2/ERD_ERS_Modulation_Task2_ROI_bands.mat · Residents: DataStructures/ERD_ERS_Modulation_IR_ROI_bands_avgref.mat · figures: claude_Report_ERDERS_figs.m')

fig('IE', '2 ROI measures', 'Experts, beta: ERD, ERS and modulation across the 20 repetitions', [RE + 'IE_Beta_by_repetition.png'], [
    'ERD stable around -0.88 in motor and frontal ROIs over all 20 repetitions',
    'Motor ERS ~0.5-0.7 and modulation ~1.5: no systematic trend, repetition-to-repetition jitter within the SD',
    'First 3 vs last 3 reps (mean): MotorLeft ERS 0.68 -> 0.42, modulation 1.55 -> 1.30; Frontal ERS 1.00 -> 0.79',
    'Visual: own scale, values ~5 with SD ~6',
    'n = 9-10 experts per repetition'],
    RE + 'IE_Beta_by_repetition.png · claude_Report_ERDERS_figs.m · numbers claude_sumry.m')
fig('IE', '2 ROI measures', 'Experts, alpha: ERD, ERS and modulation across the 20 repetitions', [RE + 'IE_Alpha_by_repetition.png'], [
    'ERD around -0.77 (motor) and -0.80 (frontal)',
    'ERS: MotorLeft 3.07 -> 2.41, MotorRight 3.13 -> 2.85, Frontal 4.20 -> 3.58 (first 3 vs last 3 reps)',
    'Modulation: MotorLeft 3.84 -> 3.19, Frontal 4.99 -> 4.39',
    'A mild downward drift of alpha ERS/modulation with practice, small against the SD (tested in section 3)'],
    RE + 'IE_Alpha_by_repetition.png · claude_Report_ERDERS_figs.m · numbers claude_sumry.m')
fig('IE', '2 ROI measures', 'Experts: ERD, ERS and modulation across the 4 suture points', [RE + 'IE_Beta_by_suture_point.png', RE + 'IE_Alpha_by_suture_point.png'], [
    'Left beta, right alpha; mean over the 20 repetitions',
    'Beta: flat across points in every ROI (MotorLeft modulation 1.40, 1.47, 1.44, 1.50)',
    'Alpha: point 2 slightly higher in ERS and modulation (MotorLeft ERS 2.40, 3.19, 2.85, 2.93); no monotonic trend'],
    RE + 'IE_<band>_by_suture_point.png · claude_Report_ERDERS_figs.m', layout='H2')

fig('IR', '2 ROI measures', 'Residents, beta: ERD, ERS and modulation across the 6 scenarios', [RE + 'IR_Beta_by_scenario.png'], [
    'ERD around -0.89 in motor and -0.91 in frontal ROIs, a slight rise (less negative) in scenarios 4-6',
    'Motor ERS dips in scenarios 2-3 and returns in 4-6; modulation follows ERS (MotorLeft ~1.2 -> 1.4)',
    'Frontal modulation increases towards scenarios 4-6 (mixed-model scenario effect, Holm p = 0.042, section 3)',
    'Visual: own scale, ~5 with SD ~5'],
    RE + 'IR_Beta_by_scenario.png · claude_Report_ERDERS_figs.m')
fig('IR', '2 ROI measures', 'Residents, alpha: ERD, ERS and modulation across the 6 scenarios', [RE + 'IR_Alpha_by_scenario.png'], [
    'ERD around -0.80 (motor) and -0.84 (frontal), flat',
    'ERS ~2.2-2.5 (motor) and ~3.2-3.9 (frontal); modulation ~3 (motor), ~4 (frontal)',
    'No consistent scenario trend; scenario 5 Frontal ERS slightly higher',
    'Values are lower than in experts (comparison slides)'],
    RE + 'IR_Alpha_by_scenario.png · claude_Report_ERDERS_figs.m')
fig('IR', '2 ROI measures', 'Residents, beta: across repetitions within a scenario', [RE + 'IR_Beta_by_repetition.png'], [
    'Repetition number inside each scenario (mean over scenarios), n under each tick',
    'n falls from 19-20 at rep 1 to ~17 at rep 10: later repetitions come from residents who needed more attempts',
    'ERD, ERS and modulation flat across repetitions in every ROI'],
    RE + 'IR_Beta_by_repetition.png · claude_Report_ERDERS_figs.m')
fig('IR', '2 ROI measures', 'Residents, alpha: across repetitions within a scenario', [RE + 'IR_Alpha_by_repetition.png'], [
    'Same layout as beta',
    'Flat in motor ROIs; Frontal ERS and modulation fluctuate (~3-4) without a trend',
    'Repetition is confounded with who reaches it (struggling residents do more repetitions)'],
    RE + 'IR_Alpha_by_repetition.png · claude_Report_ERDERS_figs.m')
fig('IR', '2 ROI measures', 'Residents: ERD, ERS and modulation across the 4 suture points', [RE + 'IR_Beta_by_suture_point.png', RE + 'IR_Alpha_by_suture_point.png'], [
    'Left beta, right alpha; mean over scenarios and repetitions',
    'ERS and modulation RISE from point 1 to 4: beta MotorRight ERS 0.29 -> 0.49; alpha MotorLeft ERS 2.14 -> 2.56, MotorRight 2.06 -> 2.44; alpha Frontal modulation 3.75 -> 4.36',
    'ERD slightly less negative at later points. Not yet tested (next steps)'],
    RE + 'IR_<band>_by_suture_point.png · claude_Report_ERDERS_figs.m', layout='H2')
fig('IR', '2 ROI measures', 'Residents: only the 3 successful repetitions of each scenario', [L3 + 'IR_Last3_Beta_1_newFilt.png', L3 + 'IR_Last3_Alpha_1_newFilt.png'], [
    'Left beta, right alpha, by scenario; grey = single residents, coloured = mean +/- SD',
    'Uses only the 3 repetitions that let the resident move on (last3_successful_residents.csv): the "learned" state',
    'Same level and the same flat scenario profile as all repetitions (beta MotorLeft modulation 1.28 vs 1.38 overall)'],
    L3 + 'IR_Last3_<band>_1_newFilt.png · claude_Task_Res_ERDERS_ROI.m (PART 2)', layout='H2')
fig('IR', '2 ROI measures', 'Residents, 3 successful repetitions: across suture points', [L3 + 'IR_Last3_Beta_2_newFilt.png', L3 + 'IR_Last3_Alpha_2_newFilt.png'], [
    'Left beta, right alpha, by suture point (mean over scenarios)',
    'The point 1 -> 4 rise seen in all repetitions is also visible here, so it is not only a feature of failed attempts'],
    L3 + 'IR_Last3_<band>_2_newFilt.png · claude_Task_Res_ERDERS_ROI.m (PART 2)', layout='H2')

fig('both', '2 ROI measures', 'Experts vs residents, beta, across suture points', [RE + 'IEvsIR_Beta_by_suture_point.png'], [
    'Dark blue = experts, teal = residents, same axes, each panel its own scale',
    'Beta ERD slightly deeper in residents at points 1-2 (MotorLeft -0.90 vs -0.88); converge by point 4',
    'Beta ERS and modulation: residents rise from point 1 to 4, experts flat; overlapping SDs'],
    RE + 'IEvsIR_Beta_by_suture_point.png · claude_Report_ERDERS_figs.m')
fig('both', '2 ROI measures', 'Experts vs residents, alpha, across suture points', [RE + 'IEvsIR_Alpha_by_suture_point.png'], [
    'Alpha ERS and modulation lower in residents at every point in motor and frontal ROIs (MotorRight ERS 2.31 vs 2.97 overall)',
    'Residents rise from point 1 to 4 and approach the experts at point 4',
    'Experts peak at point 2 and stay flat',
    'Group levels also carry the 1/f shape (normalisation): direction consistent, not tested'],
    RE + 'IEvsIR_Alpha_by_suture_point.png · claude_Report_ERDERS_figs.m')
s = cs('both', '2 ROI measures', 'Experts vs residents: group means', foot='claude_sumry.m (console) · subject means first, then group mean')
table(s, 0.6, 1.4, 7.7, [
    ['Measure', 'Experts', 'Residents'],
    ['Beta ERD MotorLeft / MotorRight', '-0.878 / -0.872', '-0.891 / -0.887'],
    ['Beta ERD Frontal', '-0.889', '-0.907'],
    ['Beta modulation MotorLeft / MotorRight', '1.45 / 1.51', '1.38 / 1.32'],
    ['Beta modulation Frontal', '1.81', '1.66'],
    ['Alpha ERD MotorLeft / MotorRight', '-0.770 / -0.768', '-0.802 / -0.800'],
    ['Alpha ERS MotorLeft / MotorRight', '2.84 / 2.97', '2.47 / 2.31'],
    ['Alpha modulation MotorLeft / MotorRight', '3.62 / 3.74', '3.38 / 3.13'],
    ['Alpha modulation Frontal', '4.71', '4.29'],
    ['Visual beta / alpha ERS (SD)', '5.09 (5.89) / 7.40 (4.79)', '4.78 (5.44) / 6.87 (6.21)'],
], colw=[3.3, 2.2, 2.2], size=12, rowh=0.48)
card(s, 8.5, 1.4, 4.23, 5.5, 'Reading', [
    'Residents: deeper ERD and lower ERS/modulation in every motor and frontal measure, both bands',
    'Differences are small compared with the between-subject SD',
    'Visual is about 5x the other ROIs in BOTH groups: O2 is not a resident-only problem',
    'Between-group levels include each person\'s 1/f shape'])
fig('both', '2 ROI measures', 'Residents vs experts\' Task 1, modulation per scenario', [CF + 'fig2b_modulation_scenarios_Task1.png'], [
    'Experts did the 6 scenarios once (Task 1); residents repeated them',
    'Top beta, bottom alpha; orange = residents (all reps), blue = experts Task 1; mean +/- SEM',
    'Experts\' modulation higher in most scenarios, most clearly alpha motor and frontal',
    'Experts n = 8-10 per scenario, residents 16-18'],
    CF + 'fig2b_modulation_scenarios_Task1.png · claude_figs.m')

# =====================================================================================
# 3  LEARNING
# =====================================================================================
dark('3 Learning: first vs last', 'Does the EEG change between the first and the last repetitions? ROI measures, then the whole scalp')

method('both', '3 First vs last', 'First vs last: method',
       ['If practice changes motor preparation or control, ERD/ERS should differ between early and late attempts'],
       ['Experts: first 3 vs last 3 repetitions (1-3 vs 18-20) of Task 2, one line per expert',
        'Residents: first vs last performed repetition of each scenario (mean of its 4 points), per scenario',
        'Residents: Shapiro-Wilk -> paired t or Wilcoxon; Holm over the 6 scenarios per metric x band x ROI; also rmANOVA and mixed model'],
       'claude_Res_Modulation_FirstLast_plot.m:35-37',
       ["REMOVE_OUTLIERS = true;", "ROBUST_Z = 3.5;  % median/MAD z above this", "LOO_Z    = 3;    % z vs mean of all OTHER residents"],
       'Subjects and assumptions', [
           'Residents n per scenario 10-16; rmANOVA needs all scenarios (excludes IR04, IR06, IR07, IR09, IR13, IR14, IR17)',
           'The t-test script drops IR14, IR23, IR25; outlier rules not harmonised'],
       'Experts: claude_comparisons_ERDS.m · Residents: claude_Res_Modulation_FirstLast_plot.m, Task_Res_ttest_FirstLast_claude.m')

fig('IE', '3 First vs last', 'Experts: behaviour improves strongly with practice', [ET + 'fig6a_first_vs_last_time.png', ET + 'fig1_timing_vs_repetition.png'], [
    'Left: completion time 102 -> 67 s and exit time of point 4 from ~97 to ~68 s, first 1-3 vs last 18-20, almost every expert faster',
    'Right: exit time of each point vs repetition: the drop happens in the first 2-3 repetitions, then a plateau',
    'So the task gets faster: any EEG change must be separated from this timing change'],
    ET + 'fig6a_first_vs_last_time.png, fig1_timing_vs_repetition.png · claude_comparisons_ERDS.m', layout='H2')
fig('IE', '3 First vs last', 'Experts, beta: first 3 vs last 3 repetitions', [ET + 'fig6a_first_vs_last_Beta.png'], [
    'One line per expert; ERS (left) and modulation (right) per ROI',
    'MotorLeft ERS 0.68 -> 0.42 and modulation 1.55 -> 1.30: most experts go down',
    'MotorRight: no change (0.64 -> 0.73); Frontal ERS 1.00 -> 0.79',
    'Visual: one expert dominates the scale'],
    ET + 'fig6a_first_vs_last_Beta.png · claude_comparisons_ERDS.m')
fig('IE', '3 First vs last', 'Experts, alpha: first 3 vs last 3 repetitions', [ET + 'fig6a_first_vs_last_Alpha.png'], [
    'ERS MotorLeft 3.07 -> 2.41, MotorRight 3.13 -> 2.85, Frontal 4.20 -> 3.58',
    'Modulation MotorLeft 3.84 -> 3.19, Frontal 4.99 -> 4.39',
    'Direction: alpha ERS lower after practice in most experts',
    'Experts\' trend is downward; residents (next slides) show no consistent change'],
    ET + 'fig6a_first_vs_last_Alpha.png · claude_comparisons_ERDS.m')
fig('IE', '3 First vs last', 'Experts: is the ERS decrease just the faster timing?', [ET + 'fig2_ERS_vs_repetition.png', ET + 'fig4_ERS_vs_repetition_within_timing_terciles.png'], [
    'Top: ERS per repetition (blue) with the mean exit time (orange dashed) for beta and alpha in every ROI: both drop early',
    'Bottom: ERS by repetition block inside each timing tercile; the repetition effect is not consistent within terciles, so timing and practice cannot be separated cleanly with 10 experts'],
    ET + 'fig2_ERS_vs_repetition.png, fig4_*.png · claude_comparisons_ERDS.m', layout='RR', head='What it shows')
fig('IE', '3 First vs last', 'Experts: change in EEG vs change in time, per expert', [ET + 'fig6b_dEEG_vs_dTime_completion.png'], [
    'One dot per expert: x = change in completion time (last - first), y = change in ERS or modulation',
    'Rows = ROI, columns = beta ERS, beta modulation, alpha ERS, alpha modulation',
    'No consistent relation: experts who sped up more did not change their EEG more'],
    ET + 'fig6b_dEEG_vs_dTime_completion.png (also _Pt4, exit time) · claude_comparisons_ERDS.m')

fig('IR', '3 First vs last', 'Residents, beta modulation: first vs last trial per scenario', [FL + 'IR_modulation_avgref_firstlast_summary_Beta.png'], [
    'Light = first trial, dark = last trial, mean +/- SD; dots = single residents; n = 15-16 per scenario',
    'Motor ROIs: first and last within a few hundredths',
    'Frontal: last > first, clearest in scenario 4 (pooled over scenarios Holm p = 0.045, small effect)',
    'Visual: scale 0-35, a few residents dominate'],
    FL + 'IR_modulation_avgref_firstlast_summary_Beta.png · claude_Res_Modulation_FirstLast_plot.m')
fig('IR', '3 First vs last', 'Residents, alpha modulation: first vs last trial per scenario', [FL + 'IR_modulation_avgref_firstlast_summary_Alpha.png'], [
    'Same layout as beta',
    'Motor ROIs: last slightly above first in scenarios 4-5, below in 6; no consistent direction',
    'Frontal: overlapping in every scenario',
    'Paired tests per scenario: none survives Holm for alpha modulation'],
    FL + 'IR_modulation_avgref_firstlast_summary_Alpha.png · claude_Res_Modulation_FirstLast_plot.m')
fig('IR', '3 First vs last', 'Residents: first vs last, every resident and scenario', [FL + 'IR_modulation_avgref_firstlast_Beta.png', FL + 'IR_modulation_avgref_firstlast_Alpha.png'], [
    'Left beta, right alpha; one small panel per ROI x scenario, lines join each resident\'s first and last value',
    'Lines go both up and down in every panel: no shared direction across residents'],
    FL + 'IR_modulation_avgref_firstlast_<band>.png · claude_Res_Modulation_FirstLast_plot.m', layout='H2')
fig('IR', '3 First vs last', 'Residents: residents with all 6 scenarios (rmANOVA set)', [FL + 'IR_modulation_avgref_rmANOVA_Beta.png', FL + 'IR_modulation_avgref_rmANOVA_Alpha.png'], [
    'Left beta, right alpha; n = 14 residents who have first and last trials in all 6 scenarios',
    'Same picture as the full set: Frontal beta last > first in scenario 4, everything else overlapping (rmANOVA, Greenhouse-Geisser)'],
    FL + 'IR_modulation_avgref_rmANOVA_<band>.png · claude_Res_Modulation_FirstLast_plot.m', layout='H2')
fig('IR', '3 First vs last', 'Residents: first unsuccessful vs first successful trial', [FL + 'IR_modulation_avgref_unsucc_succ_Beta.png', FL + 'IR_modulation_avgref_unsucc_succ_Alpha.png'], [
    'Left beta, right alpha; light = first unsuccessful, dark = first successful trial of a scenario; n = 3-9 per scenario',
    'Modulation is slightly lower in the successful trial in most panels: uncorrected only, small n'],
    FL + 'IR_modulation_avgref_unsucc_succ_<band>.png · claude_Res_Modulation_FirstLast_plot.m (PART B)', layout='H2')
fig('IR', '3 First vs last', 'Residents: ERD, ERS and modulation, first vs last (beta)', [FL + 'IR_simple_ERD_Beta.png', FL + 'IR_simple_ERS_Beta.png', FL + 'IR_simple_Modulation_Beta.png'], [
    'ERD | ERS | modulation, first vs last performed trial per scenario (mean +/- SD), outliers IR14, IR23, IR25 removed',
    'ERD: Frontal scenario 2 deeper in the last trial (the only Holm-surviving test, p = 0.021); ERS and modulation overlap'],
    FL + 'IR_simple_<metric>_Beta.png · Task_Res_ttest_FirstLast_claude.m', layout='H3')
fig('IR', '3 First vs last', 'Residents: ERD, ERS and modulation, first vs last (alpha)', [FL + 'IR_simple_ERD_Alpha.png', FL + 'IR_simple_ERS_Alpha.png', FL + 'IR_simple_Modulation_Alpha.png'], [
    'Same layout, alpha',
    'ERS last > first in scenario 5 (MotorLeft, Frontal) and modulation in scenarios 2 and 5: uncorrected p 0.035-0.047, none survives Holm'],
    FL + 'IR_simple_<metric>_Alpha.png · Task_Res_ttest_FirstLast_claude.m', layout='H3')
s = cs('IR', '3 First vs last', 'Residents: every paired test with uncorrected p < 0.05',
       foot='DataStructures/IR_first_last_simple.csv (144 tests) · Task_Res_ttest_FirstLast_claude.m')
table(s, 0.6, 1.4, 8.2, [
    ['Metric', 'Band', 'ROI', 'Sc', 'n', 'First', 'Last', 'p', 'Holm'],
    ['ERD', 'Beta', 'Frontal', '2', '13', '-0.912', '-0.928', '0.004', ('0.021', GOOD)],
    ['ERD', 'Alpha', 'MotorRight', '1', '10', '-0.806', '-0.838', '0.012', '0.073'],
    ['ERS', 'Beta', 'Frontal', '1', '10', '0.63', '0.33', '0.037', '0.19'],
    ['ERS', 'Beta', 'Frontal', '4', '14', '0.45', '0.84', '0.026', '0.15'],
    ['ERS', 'Alpha', 'Frontal', '5', '12', '3.02', '3.97', '0.037', '0.22'],
    ['ERS', 'Alpha', 'MotorLeft', '5', '12', '2.00', '2.92', '0.042', '0.25'],
    ['Mod', 'Alpha', 'MotorLeft', '2', '13', '2.54', '3.18', '0.047', '0.28'],
    ['Mod', 'Alpha', 'Frontal', '5', '12', '3.81', '4.82', '0.035', '0.21'],
], colw=[0.8, 0.8, 1.25, 0.5, 0.5, 1.05, 1.05, 0.95, 1.3], size=12, rowh=0.46)
card(s, 9.0, 1.4, 3.73, 5.5, 'Reading', [
    '8 of 144 tests below 0.05 uncorrected, about what chance gives (7)',
    'Only ERD beta Frontal scenario 2 survives Holm: isolated',
    'Signs flip between scenarios (Frontal beta ERS down in S1, up in S4)',
    'No consistent first-vs-last change in residents\' ROI power'])
fig('both', '3 Learning', 'Learning and within-suture behaviour, both groups', [CF + 'fig2_learning.png'], [
    'Beta, left motor ROI. Top: ERS; bottom: modulation. Left: experts per repetition; middle: per scenario (residents orange, experts Task 1 blue dashed); right: per suture point',
    'Experts per repetition: drift down; per scenario experts Task 1 above residents in scenarios 4 and 6',
    'Per suture point: residents rise, experts flat-to-rising'],
    CF + 'fig2_learning.png · claude_figs.m (motor areas separately: Figures_motor_ROIs, claude_Fig_learning_motorROIs.m)')
fig('both', '3 Learning', 'Left vs right motor area, beta', [MR + 'fig2_learning_Beta_overlay.png'], [
    'Same panels as the previous slide with MotorLeft, MotorRight and their mean on the same axes',
    'The two motor areas move together: left-right correlation across slots 0.62 in residents, 0.35 in experts',
    'Joining them (mean) loses little'],
    MR + 'fig2_learning_Beta_overlay.png (+ _MotorLeft, _MotorRight, _Motor) · claude_Fig_learning_motorROIs.m')

method('both', '3 Clusters', 'Cluster permutation test: method',
       ['ROI tests can miss effects elsewhere; clusters test all channels and control the family-wise error'],
       ['Per subject the FIRST and LAST usable repetition (N1) or the first 3 vs last 3 (N3, experts)',
        'ft_freqdescriptives per subject -> ft_freqgrandaverage (keepindividual) -> mean over the window',
        'N in the test = number of SUBJECTS: one first and one last map per subject; paired t, maxsum clusters, >= 2 neighbouring channels, 1000 permutations, two-sided'],
       'Task_Res_ClusterFirstLast.m:41-44, 88-119',
       ["firstSlots = (repData(1)-1)*4 + (1:4);", "lastSlots  = (repData(end)-1)*4 + (1:4);",
        "cfg.statistic = 'ft_statfun_depsamplesT';", "cfg.clusterstatistic = 'maxsum'; cfg.minnbchan = 2;",
        "cfg.numrandomization = 1000;", "stat = ft_freqstatistics(cfg, GA_last, GA_first);"],
       'Subjects', ['Experts: 10 (Task_Exp_ClusterFirstLast.m, same procedure, N1 and N3)', 'Residents: 20; first/last over the whole session'],
       'Experts: Task_ClusterFirstLast_Experts_N1/N3.mat · Residents: Task_ClusterFirstLast_Residents_avgref.mat')
fig('IE', '3 Clusters', 'Experts: exit t-maps, first vs last single repetition (N1)', [EC + 'Exp_exitERS_Theta_N1.png', EC + 'Exp_exitERS_Alpha_N1.png', EC + 'Exp_exitERS_Beta_N1.png', EC + 'Exp_exitERS_Gamma_N1.png'], [
    'Theta, alpha, beta, gamma. Paired t across N = 10 EXPERTS: one map per expert for the first and one for the last repetition (mean of its suture points)',
    'No significant cluster in any band, at exit or grasp',
    'Theta and alpha mostly negative (last < first) over frontal-central channels, as in residents, but not significant with one repetition each'],
    EC + 'Exp_exitERS_<band>_N1.png (grasp: Exp_graspERD_*) · Task_Exp_ClusterFirstLast.m', layout='G4')
fig('IE', '3 Clusters', 'Experts: first 3 vs last 3 repetitions (N3): frontal theta lower', [EC + 'Exp_exitERS_Theta_N3.png', EC + 'Exp_exitERS_Alpha_N3.png'], [
    'N = 10 experts, each with the mean of its first 3 and of its last 3 repetitions: significant negative exit theta cluster Fz, F4, FC2, C4, p = 0.020',
    'Alpha (right) negative frontal-central, not significant; beta, gamma and all grasp maps: no cluster',
    'Same direction and region as the residents\' exit theta cluster (next slides)'],
    EC + 'Exp_exitERS_<band>_N3.png · Task_Exp_ClusterFirstLast.m (N_AVG = 3)', layout='H2')
fig('IR', '3 Clusters', 'Residents: exit theta and frontal alpha lower after practice', [CL + 'IR_ClusterFirstLast_exit_Theta_avgref.png', CL + 'IR_ClusterFirstLast_exit_Alpha_avgref.png'], [
    'Theta: negative cluster of 17 channels (frontal, central, parietal, occipital), p = 0.003',
    'Alpha: negative cluster Fp1, Fp2, F3, Fz, F4, p = 0.007',
    'Black dots = cluster channels. Paired t across N = 20 RESIDENTS: each contributes one map for its first and one for its last repetition with data (mean of its 1-4 suture points)'],
    CL + 'IR_ClusterFirstLast_exit_<band>_avgref.png · Task_Res_ClusterFirstLast.m (rerun 28 Nov)', layout='H2')
fig('IR', '3 Clusters', 'Residents: all 8 t-maps (grasp and exit, 4 bands)', [CF + 'fig5_clusters.png'], [
    'Top grasp, bottom exit; theta, alpha, beta, gamma',
    'Grasp: no cluster in any band',
    'Exit: theta and alpha clusters (previous slide); beta and gamma none',
    'Both groups: exit theta lower after practice over frontal-central channels; residents also frontal alpha'],
    CF + 'fig5_clusters.png · claude_figs.m (from Task_ClusterFirstLast_Residents_avgref.mat)')

# =====================================================================================
# 4  TOPOGRAPHIES AND PHASE
# =====================================================================================
dark('4 Topographies and phase', 'Where on the scalp the band power sits, and whether the phase aligns across trials')

method('both', '4 Topographies', 'Scalp maps: method',
       ['ROIs were chosen a priori; maps show whether power sits where the ROIs are'],
       ['Per subject: band power in the event window per channel (normalised units), mean over trials, then mean over subjects',
        'Experts: first repetition, last repetition, mean of all',
        'Residents: first trial, last trial, all good (score >= 75 %), all bad; usable trial = >= 2 of 4 points; same 16 residents in all heads'],
       'claude_Res_Topographies.m:29-30',
       ["MIN_POINTS = 2;    % usable points needed", "CUTOFF     = 75;   % good / bad trials",
        "SAME_RESIDENTS = true;", "WHICH = 'exit';    % Part A event"],
       'Notes', ['Each figure its own colour scale, except the "commonscale" figures (both events, one scale)',
                 'Experts: claude_Exp_T2_Topographies.m'],
       'Experts: Figures_Exp_Topographies · Residents: Figures_IR_Topographies')
fig('IE', '4 Topographies', 'Experts: alpha and beta maps around grasp', [ETO + 'Exp_T2_grasp_topo_Alpha.png', ETO + 'Exp_T2_grasp_topo_Beta.png'], [
    'Left alpha, right beta; first | last | mean of all repetitions, n = 10',
    'Alpha: high frontal-midline spot (Fz), parieto-occipital and right temporal; beta: highest occipitally, lowest centrally',
    'First and last repetition look the same'],
    ETO + 'Exp_T2_grasp_topo_<band>.png · claude_Exp_T2_Topographies.m', layout='H2')
fig('IE', '4 Topographies', 'Experts: alpha and beta maps before the exit', [ETO + 'Exp_T2_exit_topo_Alpha.png', ETO + 'Exp_T2_exit_topo_Beta.png'], [
    'Left alpha, right beta; first | last | mean',
    'Alpha: Fz, parieto-occipital and right temporal maxima; beta: occipital maximum (O1-O2), right temporal',
    'The occipital maximum is present in experts too'],
    ETO + 'Exp_T2_exit_topo_<band>.png · claude_Exp_T2_Topographies.m', layout='H2')
fig('IE', '4 Topographies', 'Experts: theta and gamma maps before the exit', [ETO + 'Exp_T2_exit_topo_Theta.png', ETO + 'Exp_T2_exit_topo_Gamma.png'], [
    'Theta: strong frontal-midline maximum (Fz), stable from first to last',
    'Gamma: low everywhere except occipital (O2 side) and right temporal: the signature of muscle activity, not cortex'],
    ETO + 'Exp_T2_exit_topo_<band>.png · claude_Exp_T2_Topographies.m', layout='H2')
fig('IE', '4 Topographies', 'Experts: common colour scale, both events', [ETO + 'Exp_T2_commonscale_Alpha.png', ETO + 'Exp_T2_commonscale_Theta.png'], [
    'Left alpha, right theta; top grasp, bottom exit; one colour scale (+/- 3.67) for all bands',
    'On a common scale theta dominates (frontal midline), alpha moderate, beta and gamma flat: the 1/f shape of the normalisation'],
    ETO + 'Exp_T2_commonscale_<band>.png (also Beta, Gamma) · claude_Exp_T2_Topographies.m', layout='H2')
fig('IR', '4 Topographies', 'Residents: alpha and beta maps before the exit', [TO + 'IR_exit_topo_Alpha_avgref.png', TO + 'IR_exit_topo_Beta_avgref.png'], [
    'Left alpha, right beta; first | last | all good | all bad trials, n = 16',
    'Maximum right parieto-occipital (P4-O2), driven by single residents: O2 IR25 (z 5.5), IR09, IR22; P4 IR12, IR08',
    'Group means far above medians (O2 beta mean 1.46, median 0.45)'],
    TO + 'IR_exit_topo_<band>_avgref.png · claude_Res_Topographies.m', layout='H2')
fig('IR', '4 Topographies', 'Residents: theta and gamma maps before the exit', [TO + 'IR_exit_topo_Theta_avgref.png', TO + 'IR_exit_topo_Gamma_avgref.png'], [
    'Theta: frontal-midline and TP9 maxima, driven by IR23 (z 10)',
    'Gamma: occipital O2 maximum, driven by IR09 (z 7.5), IR22, IR25: muscle-like, as in experts'],
    TO + 'IR_exit_topo_<band>_avgref.png · claude_Res_Topographies.m', layout='H2')
fig('IR', '4 Topographies', 'Residents: single residents and condition differences', [TO + 'IR_C1_single_residents_exit_Alpha_avgref.png', TO + 'IR_C4_differences_exit_avgref.png'], [
    'Left: alpha map of each resident (one colour scale): IR09, IR22, IR25 carry the occipital maximum; most residents have none',
    'Right: last - first and good - bad differences per band (each head its own scale): small, scattered, no consistent spatial pattern'],
    TO + 'IR_C1_*, IR_C4_* (also C3 demeaned, C5 exit - grasp) · claude_Res_Topographies.m', layout='H2')
fig('IR', '4 Topographies', 'Residents: common colour scale, both events', [TO + 'IR_commonscale_Alpha_avgrefERS (exit-locked).png', TO + 'IR_commonscale_Theta_avgrefERS (exit-locked).png'], [
    'Left alpha, right theta; top grasp, bottom exit; first | last | good | bad, one scale (+/- 3.99)',
    'As in experts, theta dominates and the conditions look alike; the file name says "ERS" but both events are in the figure'],
    TO + 'IR_commonscale_<band>_avgref*.png · claude_Res_Topographies.m', layout='H2')

method('IR', '4 Phase', 'Phase consistency (PLV): method',
       ['If movements become more stereotyped, the phase at grasp/exit should align more across trials'],
       ['Fourier phase per slot (Hann 0.2 s, 4-35 Hz), unit phasors averaged over ROI channels and re-normalised',
        'A: across residents for each slot; B: within each resident over all trials of a scenario (up to 40)',
        'Bias-corrected PLVc; Spearman rho of PLV vs scenario per resident, then signed-rank test'],
       'Task_Res_PhaseShift.m:24, 211-214',
       ["PLVc = sqrt(max(0, (N*PLV^2-1)/(N-1)));", "rho(s) = corr(sc, V(s,:)', 'Type','Spearman');", "p = signrank(rho(ok));"],
       'Experts', ['Phase was computed for experts with the older code (Phaseshift_matGen_ExpT2.m, PhaseShift_expT2.m) without the bias correction; no figures in the current pipeline, so no expert slide'],
       'Task_Res_PhaseShift.m -> PhaseAnalysis_Residents_avgref.mat · Figures_IR_PhaseShift_avgref/')
fig('IR', '4 Phase', 'Residents: phase consistency is near zero', [PH + 'IR_Phase_A_heatmap_Alpha_avgref.png', PH + 'IR_Phase_A_heatmap_Beta_avgref.png'], [
    'Option A, across residents: bias-corrected PLV per scenario x suture point, grasp (top) and exit (bottom), each ROI; left alpha, right beta',
    'Almost all cells below 0.1 (scale 0-0.3): the phase at grasp/exit is not aligned across residents'],
    PH + 'IR_Phase_A_heatmap_<band>_avgref.png · Task_Res_PhaseShift.m', layout='H2')
fig('IR', '4 Phase', 'Residents: within-resident PLV across scenarios', [PH + 'IR_Phase_B_scenarios_Alpha_avgref.png', PH + 'IR_Phase_B_scenarios_Beta_avgref.png'], [
    'Option B: PLV over the trials of each scenario, grey = residents, black = mean +/- SEM; left alpha, right beta',
    'Values ~0.01-0.03; Alpha MotorRight at grasp rises with scenario: mean rho 0.34, p = 0.002 (n = 15), survives Holm over 16 tests (0.032). Isolated'],
    PH + 'IR_Phase_B_scenarios_<band>_avgref.png · Task_Res_PhaseShift.m', layout='H2')
fig('IR', '4 Phase', 'Residents: PLV spectrum and mean phase per scenario', [PH + 'IR_Phase_PLV_spectrum_avgref.png', PH + 'IR_Phase_Phase_Alpha_avgref.png'], [
    'Left: within-resident PLV vs frequency, one line per scenario: below 0.06 everywhere, no band stands out',
    'Right: mean phase per scenario (spoke length = PLV): directions scattered, no preferred phase'],
    PH + 'IR_Phase_PLV_spectrum_avgref.png, IR_Phase_Phase_<band>_avgref.png · Task_Res_PhaseShift.m', layout='H2')

# =====================================================================================
# 5  SPECTRAL PEAKS
# =====================================================================================
dark('5 Spectral peaks (FOOOF)', 'Peak frequency, peak power and the 1/f exponent: per slot, then per whole repetition')

method('both', '5 FOOOF', 'FOOOF per slot: method',
       ['Normalised power mixes oscillations and the 1/f background; FOOOF separates them'],
       ['ROI spectrum of each slot from the RAW epochs (normalised TFR can be negative), same windows as ERD/ERS',
        'FOOOF 4-35 Hz, fixed aperiodic; alpha / beta peak = highest peak with centre in 8-15 / 15-25 Hz',
        'Fits with R^2 < 0.8 dropped; peak frequency (cf) and height (pow) exist only when a peak is found'],
       'Task_Res_FOOOF.m:40-42 (experts: Task2_fooof.m, same settings)',
       ["fs = struct('peak_width_limits',[1 12],", "  'max_n_peaks',4,'min_peak_height',0.05,",
        "  'peak_threshold',2.0,'aperiodic_mode','fixed');", "freq_range = [4 35];"],
       'Peak found (slots with a peak / slots with a fit)', [
           'Experts: beta 46-50 %, alpha 47-64 %', 'Residents: beta 40-52 %, alpha 47-65 %',
           'Similar in both groups, but half the slots drop out of every cf and pow analysis'],
       'Experts: Task2_FOOOF_Experts.mat · Residents: Task_FOOOF_Residents_avgref.mat (+ _long.csv)')
fig('IE', '5 FOOOF', 'Experts: aperiodic-corrected spectra', [CF + 'fig6_spectraCorrected_experts.png'], [
    'One line per expert: log power minus the 1/f fit; triangle = peak; top exit, bottom grasp; four ROIs',
    'Clear alpha peak around 10 Hz in most experts in motor and frontal ROIs',
    'Beta: small bumps 18-25 Hz, much weaker than alpha',
    'Visual: peaks spread out, some experts with a broad high-frequency rise'],
    CF + 'fig6_spectraCorrected_experts.png · claude_figs.m')
fig('IR', '5 FOOOF', 'Residents: aperiodic-corrected spectra', [CF + 'fig7_spectraCorrected_residents.png'], [
    'Same layout, n = 20',
    'Alpha peak around 10 Hz in most residents, more spread than in experts',
    'A few residents peak in beta (~25 Hz) instead',
    'Visual: wider spread, some residents rising at high frequencies'],
    CF + 'fig7_spectraCorrected_residents.png · claude_figs.m')
fig('IR', '5 FOOOF', 'Residents: spectra by success, and the dominant peak', [CF + 'fig3_spectra.png', CF + 'fig4_peakhist.png'], [
    'Left: mean log spectrum, successful (score >= 75 %) vs not, per ROI; the two overlap completely',
    'Right: distribution of the dominant FOOOF peak per slot: two humps, alpha (~10 Hz) and beta (~20 Hz); Visual and Frontal shift towards alpha'],
    CF + 'fig3_spectra.png, fig4_peakhist.png · claude_figs.m', layout='H2')
fig('IR', '5 FOOOF', 'Residents: peak frequency by scenario and point (MotorLeft, exit)', [FO + 'IR_FOOOF_exitERS_MotorLeft_alpha_cf_avgref.png', FO + 'IR_FOOOF_exitERS_MotorLeft_beta_cf_avgref.png'], [
    'Left alpha, right beta; each: across scenarios and within the trial (point), successful (green) vs not (red)',
    'Alpha 11-11.7 Hz, beta 19.5-21 Hz; no consistent scenario or point trend; successful and unsuccessful overlap (error bars cross)'],
    FO + 'IR_FOOOF_<event>_<ROI>_<alpha|beta|dom>_cf_avgref.png (24 figures) · Task_Res_FOOOF_Analysis.m', layout='H2')
fig('IR', '5 FOOOF', 'Residents: the same at grasp (MotorLeft)', [FO + 'IR_FOOOF_graspERD_MotorLeft_alpha_cf_avgref.png', FO + 'IR_FOOOF_graspERD_MotorLeft_beta_cf_avgref.png'], [
    'Left alpha, right beta at grasp',
    'Same ranges and the same absence of a trend; within the trial alpha rises slightly from point 1 to 4 (~10.8 -> 11.2 Hz), within the error bars'],
    FO + 'IR_FOOOF_graspERD_MotorLeft_*_cf_avgref.png · Task_Res_FOOOF_Analysis.m', layout='H2')
fig('IR', '5 FOOOF', 'Residents: dominant peak frequency per resident', [FO + 'IR_FOOOF_subjects_dom_cf_exitERS_avgref.png', FO + 'IR_FOOOF_subjects_dom_cf_graspERD_avgref.png'], [
    'Grey = single residents, black = mean; left exit, right grasp; four ROIs',
    'Residents sit at 12-24 Hz and stay at their own level across scenarios: the dominant frequency is a trait, not a learning measure'],
    FO + 'IR_FOOOF_subjects_dom_cf_<event>_avgref.png · Task_Res_FOOOF_Analysis.m', layout='H2')

method('both', '5 FOOOF vs duration', 'Do FOOOF measures predict how long a suture point takes?',
       ['The old pooled correlation mixed people who differ (trait) with trials that differ (state)'],
       ['Measure split into the person mean (xb) and the deviation from it (xw)',
        'Model A: dur ~ xw + xb + point (+ scen) + (1|subject); Model B adds rep (practice removed)',
        'Holm over the 40 within-person tests per model and group',
        'Duration: experts entry -> exit; residents time since the previous exit (includes the gap)'],
       'claude_FOOOF_duration_mixed.m:71-81',
       ["mu = accumarray(si, x, [nSubj 1], @mean);  % xb", "fA = 'dur ~ xw + xb + point + scen + (1|subject)';",
        "m  = fitlme(T, fA);", "[~,~,C] = fixedEffects(m,'DFMethod','satterthwaite');"],
       'Between-person p (xb)', ['Not interpreted yet: df, subject SD and person-level (p_pers) columns added 28 Nov to check them'],
       'claude_FOOOF_duration_mixed.m (console)')
s = cs('both', '5 FOOOF vs duration', 'Within-person effects: nothing survives correction',
       foot='claude_FOOOF_duration_mixed.m (console, 26-28 Nov)')
tb(s, 0.6, 1.35, 6.0, 0.35, [('EXPERTS (10, 338-748 slots per test)', {'bold': True, 'color': IEC, 'size': 13})], margin=0)
table(s, 0.6, 1.75, 6.0, [
    ['Smallest within p', 'slope', 'p', 'Holm'],
    ['grasp Visual exponent', '+2.99', '0.048', '1.0'],
    ['exit Frontal exponent', '+4.39', '0.057', '1.0'],
    ['exit Visual beta_pow', '-14.5', '0.081', '1.0'],
], colw=[2.8, 1.1, 1.0, 1.1], size=12, rowh=0.42)
tb(s, 6.73, 1.35, 6.0, 0.35, [('RESIDENTS (19-20, 797-2078 slots per test)', {'bold': True, 'color': IRC, 'size': 13})], margin=0)
table(s, 6.73, 1.75, 6.0, [
    ['Smallest within p', 'slope', 'p', 'Holm'],
    ['grasp MotorLeft alpha_cf', '-0.81 s/Hz', '0.011', '0.43'],
    ['grasp Visual alpha_pow', '-13.9', '0.016', '0.64'],
    ['grasp Frontal alpha_cf', '-0.77 s/Hz', '0.034', '1.0'],
], colw=[2.8, 1.1, 1.0, 1.1], size=12, rowh=0.42)
card(s, 0.6, 3.7, 12.13, 3.2, 'Reading', [
    'Within a person, FOOOF measures do not predict how long a suture point takes, in either group',
    'The three resident hits are one scalp-wide alpha peak seen in three ROIs; best p 0.011 x 40 tests = 0.43',
    'Sign flip in residents\' MotorLeft alpha_cf: between persons +1.02 s/Hz (slower people have higher alpha peaks), within a person -0.81 s/Hz; pooled rho ~ 0 because the two cancel',
    'Pooled correlations were |rho| <= 0.26 in both groups'], size=13)

fig('IE', '5 Peaks per repetition', 'Experts: alpha and beta peaks over the whole repetition', [EP + 'Exp_Alpha_peak_spectra.png', EP + 'Exp_Beta_peak_spectra.png'], [
    'Spectrum of the whole repetition minus the FOOOF aperiodic fit, one line per expert, dot = peak; Task 1 (top) and Task 2 (bottom), MotorLeft / MotorRight / Motor',
    'Alpha: clear peak ~10 Hz in every expert; beta (15-25 Hz): small, flat bumps around 18-22 Hz'],
    EP + 'Exp_<band>_peak_spectra.png · claude_Exp_BetaPeak_wholeRep.m', layout='H2')
fig('IE', '5 Peaks per repetition', 'Experts: peak frequency across repetitions', [EP + 'Exp_Alpha_peak_acrossReps.png', EP + 'Exp_Beta_peak_acrossReps.png'], [
    'Dots = experts, black = mean +/- SD; Task 1 by scenario, Task 2 by repetition',
    'Alpha stable ~10-11 Hz across all 20 repetitions; beta ~19-21 Hz with wide spread; no trend with practice'],
    EP + 'Exp_<band>_peak_acrossReps.png · claude_Exp_BetaPeak_wholeRep.m', layout='H2')
fig('IR', '5 Peaks per repetition', 'Residents: alpha and beta peaks over the whole repetition', [PK + 'IR_peak_spectra_avgref.png', PK + 'IR_peak_spectra_avgref_successful.png'], [
    'Left all repetitions, right successful ones only; one line per resident; top alpha, bottom beta',
    'Alpha: solid peak in 14-16 of 20, mean ~10.4 Hz; no usable peak in IR17, IR19, IR23, IR10. Beta: solid in only 10-11 of 20; one resident has a strong ~25 Hz peak'],
    PK + 'IR_peak_spectra_avgref*.png · claude_Res_AlphaBetaPeak_wholeRep.m', layout='H2')
fig('IR', '5 Peaks per repetition', 'Residents: peak frequency across repetitions and first vs last', [PK + 'IR_peak_acrossReps_avgref.png', PK + 'IR_peak_firstlast_avgref.png'], [
    'Left: peak per repetition (mean over scenarios), right: first vs last usable repetition, lines = residents',
    'Alpha MotorRight 10.65 -> 10.33 Hz (p = 0.044, Holm over 6 ~ 0.26); all others p >= 0.07. No change in peak frequency with practice, as in experts'],
    PK + 'IR_peak_acrossReps_avgref.png, IR_peak_firstlast_avgref.png · claude_Res_AlphaBetaPeak_wholeRep.m', layout='H2')

# =====================================================================================
# 6  TIMING CONFOUNDS
# =====================================================================================
dark('6 Timing confounds', 'Are the ERD and ERS windows contaminated by neighbouring events?')

method('both', '6 Gap timing', 'Event gaps: method',
       ['The windows were set once; fast sutures could put another event inside them'],
       ['EE = exit - entry (needle passage): EE < 2 s puts the entry inside the ERS window -2..0 s',
        'GE = exit - grasp < 3 s: ERD and ERS windows of the same point overlap',
        'TR = next grasp - exit < 2 s: ERS of one point touches ERD of the next',
        'Behaviour only, both groups'],
       'claude_Gap_Spectra.m:30-32, 45', ["GAP_DEF   = 'EE';", "MIN_SLOTS = 3;   % slots per subject in a class",
                                           "EDGES     = [2 4];  % SHORT < 2 s, MID 2-4 s, LONG >= 4 s"],
       'Subjects', ['Experts 10 (Task 2), residents 20', 'Fixed cut points, so "short" means the same in both groups'],
       'claude_Gap_Timing.m -> GapTable.mat · claude_Gap_Spectra.m')
fig('both', '6 Gap timing', 'How long the parts of a suture point take', [GT + 'Gap1_distributions.png', GT + 'Gap2_subject_medians.png'], [
    'Left: cumulative distributions (log time), orange residents, blue experts; right: one dot per subject (median)',
    'Residents slower in approach (~3.8 vs ~2.2 s), whole point (~8.3 vs ~6.4 s) and transport (~11 vs ~9 s); needle passage similar (~4.4 vs ~3.7 s)'],
    GT + 'Gap1_distributions.png, Gap2_subject_medians.png · claude_Gap_Timing.m', layout='H2')
fig('both', '6 Gap timing', 'How often the windows are contaminated', [GT + 'Gap4_threshold_sweep.png', GT + 'Gap5_short_per_suture.png'], [
    'Left: % of points below a threshold (median and IQR over subjects); right: number of short needle passages (EE < 2 s) per suture',
    'About half of all sutures have no short passage, ~30 % one, ~15 % two, in both groups; GE < 3 s is rare'],
    GT + 'Gap4_threshold_sweep.png, Gap5_short_per_suture.png · claude_Gap_Timing.m', layout='H2')
fig('both', '6 Gap timing', 'Needle passage across repetitions and points', [GT + 'Gap3_trend_repetitions.png', GT + 'Gap6_EE_by_point.png'], [
    'Left: median EE and % of short passages per repetition; right: median EE per suture point (thin = subjects)',
    'Experts\' passage shortens over the 20 repetitions; residents flat within a scenario; points 3-4 slightly faster than 1-2 in both'],
    GT + 'Gap3_trend_repetitions.png, Gap6_EE_by_point.png · claude_Gap_Timing.m', layout='H2')
fig('both', '6 Gap spectra', 'Short vs long needle passages: band time courses', [GS + 'S2_band_timecourses.png'], [
    'Motor ROI, mean +/- SEM over subjects; red short, blue long passages; grey = analysis window',
    'Residents (left) and experts (right), grasp and exit, alpha (top) and beta (bottom)',
    'The classes overlap in every panel',
    'Residents exit alpha short < long (-0.032, p = 0.008, Holm over 8 = 0.064); experts grasp beta p = 0.039 (n = 8); all others p > 0.08'],
    GS + 'S2_band_timecourses.png · claude_Gap_Spectra.m')
fig('both', '6 Gap spectra', 'Short vs long: single slots sorted by passage time', [GS + 'S3_sorted_slots.png'], [
    'Every slot of the motor ROI (beta) sorted by EE; black dots = entry, green = grasp / exit',
    'Top residents, bottom experts; left grasp-locked, right exit-locked',
    'No band of high or low beta follows the entry position: the entry inside the ERS window does not create a visible power change'],
    GS + 'S3_sorted_slots.png · claude_Gap_Spectra.m')
fig('both', '6 Gap spectra', 'Short vs long: scalp maps over time, exit alpha', [GS + 'S4_topo_Experts_exit_Alpha.png', GS + 'S4_topo_Residents_exit_Alpha.png'], [
    'Left experts, right residents; rows SHORT, LONG and SHORT - LONG, columns = time bins from -2.5 to +0.5 s',
    'SHORT and LONG maps nearly identical; the differences are small and scattered (also for beta and grasp: S4_topo_* files)'],
    GS + 'S4_topo_<group>_<event>_<band>.png · claude_Gap_Spectra.m', layout='H2')

# =====================================================================================
# 7  SUMMARY
# =====================================================================================
dark('7 What holds', 'Results for both groups, assumptions, next steps and the script index')

s = content('7 Summary', 'What survives correction and what does not')
table(s, 0.6, 1.35, 12.13, [
    ['Analysis', 'Experts', 'Residents', 'Corrected?'],
    ['Cluster, exit, last vs first', 'Theta Fz F4 FC2 C4 lower (N3, p .020); N1 none', 'Theta (17 ch) and frontal alpha lower, p .003 / .007', ('yes, both groups', GOOD)],
    ['Cluster, grasp', 'none', 'none', '-'],
    ['ROI first vs last', 'alpha ERS / modulation drift down (descriptive)', 'Frontal beta modulation last > first, Holm .045; 1 of 144 paired tests', ('residents: weak', WARN)],
    ['Suture point 1 -> 4', 'flat (alpha peak at point 2)', 'ERS and modulation rise (beta and alpha)', ('not tested yet', WARN)],
    ['Group levels', 'higher alpha ERS / modulation', 'deeper ERD, lower ERS / modulation', 'not tested'],
    ['PLV vs scenario', 'not in current pipeline', 'Alpha MotorRight grasp rho .34', ('Holm .032', GOOD)],
    ['FOOOF vs duration (within)', 'nothing', 'three alpha hits, one peak', 'no'],
    ['Peak frequency vs practice', 'stable', 'alpha MotorRight -0.3 Hz', 'no (~.26)'],
    ['Short vs long passages', 'grasp beta p .039', 'exit alpha p .008', ('borderline .064', WARN)],
], colw=[2.6, 3.6, 3.9, 2.03], size=11, rowh=0.52)
footer(s, 'Holm families: PLV 16; paired tests 6 scenarios per metric x band x ROI; FOOOF 40 per model; gap 8; peaks 6')

s = content('7 Assumptions and caveats', 'What to keep in mind when reading any number')
card(s, 0.6, 1.4, 6.0, 5.5, 'Method', [
    'Global normalisation, no pre-event baseline (continuous task; inter-trial waits full of movement artefacts): within-person effects are clean, between-person values include the 1/f shape',
    'ERD = minimum, ERS = maximum of a noisy time course: biased away from zero',
    'FOOOF cf and pow use only slots with a peak (40-65 %)',
    'Durations differ: experts entry -> exit, residents exit -> exit',
    'Exit epochs end at +0.5 s: the true post-exit rebound is not observable'])
card(s, 6.73, 1.4, 6.0, 5.5, 'Subjects and data', [
    'Experts: 10, almost complete data. Residents: IR04 excluded; very few grasp slots in IR13, IR07, IR14, IR09, IR06',
    'Later resident repetitions come from about half the group',
    'Outlier rules differ between the residents\' t-test and FirstLast scripts',
    'Visual ROI ~5x the other ROIs in both groups; gamma maps show an O2 / right-temporal pattern typical of muscle: under diagnosis (claude_O2_diagnostic.m)'])

s = content('7 Next steps', 'Open items')
items = [
    ('1', 'O2 diagnosis', 'claude_O2_diagnostic.m: muscle vs bad contact; then interpolate O2 in bad-contact subjects, or report Visual without O2 / with medians'),
    ('2', 'Test the point 1 -> 4 rise in residents', 'mixed model ERS ~ point (+ scenario) + (1|subject) per band x ROI, point x group, Holm over 8'),
    ('3', 'Read the between-person FOOOF checks', 'df, SDsubj and p_pers columns of claude_FOOOF_duration_mixed.m'),
    ('4', 'Experts\' ROI first vs last as a test', 'the expert slides are descriptive; a paired test with the residents\' rules would make the groups comparable'),
    ('5', 'Harmonise outlier rules; update old scripts', 'Correlation_*_Residents.m, claude_f2.m, claude_Res_SpectraCorrected.m still point to old files'),
]
for i, (n, a, b) in enumerate(items):
    y = 1.4 + i * 1.08
    rect(s, 0.6, y, 12.13, 0.95)
    tb(s, 0.75, y + 0.1, 0.6, 0.75, [n], size=24, bold=True, color=TEAL, font=HEAD, anchor=MSO_ANCHOR.MIDDLE)
    tb(s, 1.4, y + 0.08, 11.2, 0.82, [(a, {'bold': True, 'size': 14, 'space': 2}), (b, {'size': 12, 'color': MUTED})], anchor=MSO_ANCHOR.MIDDLE)

s = content('Appendix', 'Script index')
tb(s, 6.0, 0.62, 6.73, 0.4, ['Steps 1-4 write to the data folders; the rest to DataStructures/'], size=11, color=MUTED, margin=0, align=PP_ALIGN.RIGHT)
table(s, 0.6, 1.3, 12.13, [
    ['Step', 'Experts', 'Residents', 'Figures'],
    ['Events, epochs, FT', 'Task2_ExpEvents_*, Task2_Exp_Epochs*, Task2_Exp_*_Fieldtrip', 'claude_Task_events_Residents_v2, claude_Task_Res_EpochsERDERS,  Task_Res_convert2Fieldtrip_ERDS_claude', '-'],
    ['TFR', 'Task2_fft_Exp', 'Task_Res_TFR_claude', '-'],
    ['ROI ERD/ERS', 'Task12_Exp_ERD_ERS_ROI', 'claude_Task_Res_ERDERS_ROI', 'Figures_IR_ERDERS_avgref_Last3'],
    ['ROI figures', 'claude_Report_ERDERS_figs (both)', 'claude_Report_ERDERS_figs (both)', 'Figures_Report_ERDERS'],
    ['First vs last', 'claude_comparisons_ERDS', 'claude_Res_Modulation_FirstLast_plot, Task_Res_ttest_FirstLast_claude', 'Figures_Experts_ERStiming, Figures_IR_FirstLast'],
    ['Clusters', 'Task_Exp_ClusterFirstLast', 'Task_Res_ClusterFirstLast', 'Figures_Exp_ClusterFirstLast, _IR_ClusterFirstLast_avgref'],
    ['Topographies', 'claude_Exp_T2_Topographies', 'claude_Res_Topographies', 'Figures_Exp_Topographies, Figures_IR_Topographies'],
    ['Phase', '(old code)', 'Task_Res_PhaseShift', 'Figures_IR_PhaseShift_avgref'],
    ['FOOOF per slot', 'Task2_fooof', 'Task_Res_FOOOF -> _Analysis -> claude_FOOOF_duration_mixed', 'Figures_IR_FOOOF_avgref'],
    ['Peaks whole rep', 'claude_Exp_BetaPeak_wholeRep', 'claude_Res_AlphaBetaPeak_wholeRep', 'Figures_Exp_BetaPeak, Figures_IR_Peaks'],
    ['Timing', 'claude_Gap_Timing -> claude_Gap_Spectra (both)', 'claude_Gap_Timing -> claude_Gap_Spectra (both)', 'Figures_Gap_Timing, Figures_Gap_Spectra'],
    ['Overview figures', 'claude_figs, claude_Fig_learning_motorROIs, claude_sumry (both)', 'same', 'Figures_claude_figs, Figures_motor_ROIs'],
], colw=[1.45, 3.35, 4.95, 2.38], size=10, rowh=0.45)

prs.save(OUT)
print('saved', OUT, len(prs.slides), 'slides')
