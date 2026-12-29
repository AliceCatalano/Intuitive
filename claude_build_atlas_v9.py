# Atlas v7: only the final results and the final analysis choices (no history).
# Every number comes from a log, a csv or a MATLAB figure produced by the scripts named in the footers.
# Slide layout helpers are reused from the v3 builder; this script writes a NEW file and changes nothing else.
import re, csv, os, glob
from pptx import Presentation

ROOT = '/home/acatalano/Desktop/Intuitive/'
# ---- layout helpers (copied from the former v3 builder)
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

ROOT = '/home/acatalano/Desktop/Intuitive/'
OUT = ROOT + 'EEG_atlas_v9.pptx'

def header(slide, kicker, title):          # smaller title font for long titles, so a title never wraps into the content
    tb(slide, 0.6, 0.32, 12, 0.3, [kicker], size=11, color=TEAL, bold=True, margin=0)
    size = 26 if len(title) <= 55 else (22 if len(title) <= 70 else 19)
    tb(slide, 0.6, 0.58, 12.1, 0.7, [title], size=size, color=TXT, font=HEAD, bold=True, margin=0)



CM = ROOT + 'checks_matlab/'
FIG = CM + 'figs/'
MWR = DS + 'Figures_IR_MovementWindow_end_4s/'
MWE = DS + 'Figures_IE_MovementWindow_end_4s/'
# tables of analyses that did not change (taken from the 14 December results deck)
DECK_TABLES = {14: [[['Model / ROI', 'exponent', 'offset', 'raw theta', 'flat theta', 'flat alpha', 'flat beta'], ['C practice, Motor', '-0.006', '-0.007', '-0.003', '+0.000', '+0.001', '+0.001'], ['C practice, Frontal', '-0.002', '-0.003', '-0.003', '-0.000', '+0.001', '+0.002'], ['D session, Motor', '-0.004', '-0.004', '-0.002', '+0.000', '+0.007', '+0.004'], ['D session, Frontal', '-0.008', '-0.009', '+0.000', '+0.002', '+0.003', '+0.000']]], 15: [[['Model / ROI', 'exponent', 'offset', 'raw theta', 'flat theta', 'flat alpha', 'flat beta'], ['C practice, Motor', '-0.005 p=0.583', '-0.008 p=0.171', '-0.004 p=0.002*', '-0.001 p=1.000', '+0.001 p=1.000', '+0.001 p=0.303'], ['C practice, Frontal', '-0.007 p=0.290', '-0.010 p=0.103', '-0.004 p=0.634', '+0.001 p=1.000', '+0.001 p=1.000', '+0.001 p=0.780'], ['D session, Motor', '-0.059 p=0.692', '-0.089 p=0.204', '-0.050 p=0.003*', '-0.007 p=1.000', '+0.017 p=1.000', '+0.018 p=0.289'], ['D session, Frontal', '-0.075 p=0.338', '-0.115 p=0.138', '-0.048 p=0.634', '+0.004 p=1.000', '+0.014 p=1.000', '+0.017 p=0.717']]], 17: [[['Phase / ROI', 'C theta', 'C alpha', 'C beta', 'D theta', 'D alpha', 'D beta'], ['approach Motor', '+0.000', '-0.002', '+0.002', '-0.019 (p=.63)', '-0.000', '-0.005'], ['approach Frontal', '-0.007 (p=.19)', '-0.003', '+0.000', '-0.030 p=0.012*', '+0.002', '-0.004'], ['entry Motor', '-0.005', '-0.000', '-0.001', '-0.012', '-0.003', '+0.004'], ['entry Frontal', '-0.006', '+0.001', '-0.003', '-0.017', '-0.002', '-0.007'], ['passage Motor', '-0.002', '+0.001', '+0.001', '-0.011', '+0.011', '+0.005'], ['passage Frontal', '+0.001', '+0.001', '-0.001', '-0.011', '+0.002', '+0.005'], ['exit Motor', '-0.004', '+0.002', '+0.002', '-0.012', '+0.019 (p=.44)', '+0.008'], ['exit Frontal', '-0.002', '+0.006', '-0.003', '-0.017', '+0.021 (p=.58)', '+0.011']]], 18: [[['Phase / ROI', 'C theta', 'C alpha', 'C beta', 'D theta', 'D alpha', 'D beta'], ['approach Motor', '-0.001', '-0.000', '+0.001', '-0.013', '-0.007', '+0.006'], ['approach Frontal', '+0.001', '-0.000', '+0.000', '+0.014', '-0.005', '+0.005'], ['entry Motor', '-0.004', '+0.003', '-0.001', '-0.046', '+0.030', '-0.019'], ['entry Frontal', '-0.005', '-0.002', '-0.002', '-0.064', '-0.023', '-0.016'], ['passage Motor', '-0.004 (p=.16)', '-0.001', '-0.000', '-0.053 (p=.12)', '-0.022', '-0.004'], ['passage Frontal', '-0.003', '-0.002', '-0.001', '-0.045', '-0.028', '-0.007'], ['exit Motor', '-0.003', '+0.003', '+0.001', '-0.032', '+0.035', '+0.008'], ['exit Frontal', '-0.005', '+0.003', '-0.001', '-0.064', '+0.035', '-0.015']]]}


def fit(slide, path, x, y, w, h):
    from PIL import Image
    iw, ih = Image.open(path).size
    k = min(w / iw, h / ih)
    pic(slide, path, x + (w - iw * k) / 2, y, iw * k, ih * k)


# ------------------------------------------------------------------ readers
def lines(f):
    return open(f, errors='ignore').read().splitlines()


def readcsv(f):
    return list(csv.DictReader(open(f)))


def fp(x, nd=3):
    x = float(x)
    return '< .001' if x < 0.001 else ('%.*f' % (nd, x)).lstrip('0') if x < 1 else '1.000'


def hl(txt, p, thr=0.05):
    """highlight (bold, teal) a cell whose Holm p is below thr"""
    return (txt, GOOD) if float(p) < thr else txt


def parse_scen_tables(f, marker, nfam_marker):
    """modulation per scenario tables (residents): returns {'grasp': {(roi, band): [(mean, n, p)*6]}, 'exit': ...}"""
    L = lines(f)
    out = {'grasp': {}, 'exit': {}}
    on = False
    cur = None
    for ln in L:
        if marker in ln:
            on = True
            continue
        if on and ln.startswith('================'):
            break
        if not on:
            continue
        if '--- movement vs grasp window ---' in ln:
            cur = 'grasp'
        elif '--- movement vs exit window ---' in ln:
            cur = 'exit'
        m = re.match(r'^(Motor|Frontal)\s+(Theta|Alpha|Beta)\s+(.*)$', ln)
        if m and cur:
            cells = re.findall(r'(-?\d+\.\d+) \[(\d+)\] p=([\d.]+)', m.group(3))
            out[cur][(m.group(1), m.group(2))] = cells
    return out


def parse_across(f):
    """across scenarios: dict[(set, cmp)][(roi, band)] = (n, F, p_rm, nres, obs, Fm, p_m); set in 'succ','all'"""
    res = {}
    cur = None
    for ln in lines(f):
        m = re.match(r'^--- (successful reps only|ALL repetitions) \| movement vs (grasp|exit) window ---', ln)
        if m:
            cur = ('succ' if m.group(1).startswith('succ') else 'all', m.group(2))
            res[cur] = {}
            continue
        m = re.match(r'^(Motor|Frontal)\s+(Theta|Alpha|Beta)\s+\|\s+(\d+)\s+([\d.]+)\s+([\d.]+) \|\s+(\d+)\s+(\d+)\s+([\d.]+)\s+([\d.]+)', ln)
        if m and cur:
            res[cur][(m.group(1), m.group(2))] = m.groups()[2:]
    return res


def parse_points(f, prefix):
    rows = []
    for ln in lines(f):
        m = re.match(r'^(%s\d+)\s+(.*)$' % prefix, ln)
        if m and '(' in m.group(2):
            rows.append([m.group(1)] + re.findall(r'(\d+) \(\s*(\d+)\)', m.group(2)))
    return rows


def parse_exp_mod(f):
    """experts movement-window tables: {'grasp': {(roi, band): [(mean, n, p)*3]}, 'exit': ...} and last-first"""
    L = lines(f)
    out = {'grasp': {}, 'exit': {}}
    lf = {'grasp': {}, 'exit': {}}
    stage = None
    cur = None
    for ln in L:
        if 'Holm p (Wilcoxon vs 0' in ln:
            stage = 'mod'
        elif 'last 3 minus first 3' in ln:
            stage = 'lf'
        if '--- movement vs grasp window ---' in ln:
            cur = 'grasp'
        elif '--- movement vs exit window ---' in ln:
            cur = 'exit'
        if stage == 'mod':
            m = re.match(r'^(Motor|Frontal)\s+(Alpha|Beta)\s+(.*)$', ln)
            if m and cur:
                out[cur][(m.group(1), m.group(2))] = re.findall(r'(-?\d+\.\d+) \[(\d+)\] p=([\d.]+)', m.group(3))
        elif stage == 'lf':
            m = re.match(r'^(Motor|Frontal)\s+(Alpha|Beta)\s+(\d+)\s+(-?[\d.]+)\s+([\d.]+)\s+([\d.]+)', ln)
            if m and cur:
                lf[cur][(m.group(1), m.group(2))] = m.groups()[2:]
    return out, lf


def deck_table(slide_no, tab_idx=0):
    return [list(r) for r in DECK_TABLES[slide_no][tab_idx]]


def lowfreq(rows):
    return [[c.replace('theta', 'low-freq.').replace('Theta', 'Low-freq.') for c in r] for r in rows]


# ------------------------------------------------------------------ data
RM = parse_scen_tables(CM + 'log_ResMW.txt', 'modulation in dB per scenario', 72)
AC = parse_across(CM + 'log_ResMW.txt')
RP = parse_points(CM + 'log_ResMW.txt', 'IR')
EP = parse_points(CM + 'log_ExpMW.txt', 'IE')
EM, ELF = parse_exp_mod(CM + 'log_ExpMW.txt')
TA = {(r['group'], r['comparison'], r['band']): r for r in readcsv(CM + 'tableA_clusters.csv')}
E1 = readcsv(CM + 'tableE1_practice.csv')
E4 = readcsv(CM + 'tableE4_difficulty.csv')
E5 = readcsv(CM + 'tableE5_effect_sizes.csv')
E2 = readcsv(CM + 'tableE2_IAF.csv')
DD = readcsv(CM + 'tableD_drift.csv')
E2log = lines(CM + 'log_E2.txt')

# ------------------------------------------------------------------ slides
BANDS = ['Theta', 'Alpha', 'Beta']
SC = ['Sc1', 'Sc2', 'Sc3', 'Sc4', 'Sc5', 'Sc6']

# 1 ---------------------------------------------------------------- title
s = prs.slides.add_slide(BLANK)
s.background.fill.solid(); s.background.fill.fore_color.rgb = NAVY
tb(s, 0.9, 2.3, 11.5, 1.2, ['Intuitive EEG: analysis atlas, version 9'], size=40, color=WHITE, font=HEAD, bold=True, margin=0)
tb(s, 0.9, 3.7, 11.5, 1.6, ['Final analyses and results, 21 December 2026. Surgical suturing: 21 residents (IR) and 10 experts (IE).',
                            'Every slide gives the question, the method, the subjects and repetitions, and the result. Experts and residents are never compared with each other.'],
   size=17, color=ICE, margin=0)

# 2 ---------------------------------------------------------------- how to read
s = content('How to read this atlas', 'Conventions used on every slide')
card(s, 0.6, 1.5, 6.0, 5.3, 'Fixed rules', [
    'Two regions: Motor (channels 15 20 10 13 19 9: C4 CP2 FC2 C3 CP1 FC1) and Frontal (4 5 6: F3 Fz F4)',
    'Bands: theta 4-8, alpha 8-15, beta 15-25 Hz. "Theta" is always called low-frequency power: the 0.2 s window cannot separate it from the frequencies around it (slide 11)',
    'Subjects more than 3 SD from the group mean are removed per band; none in the movement-window tests, IR14 (beta) in the min/max analysis',
    'Residents: "successful" = the 3 last successful repetitions of each scenario. Experts: all 20 repetitions (no score)',
    'Every slide states: subjects, successful or all repetitions, and the number of points'], size=13)
card(s, 6.75, 1.5, 6.0, 5.3, 'Statistics', [
    'All p-values are two-sided unless the slide says otherwise',
    'Holm correction within the family named on the slide; the cluster tests are compared with .05 / 6 = .0083 per group',
    'Paired tests on subject values: every subject counts once',
    'Null results are reported with the size of effect the sample could have detected (slides 35-36)',
    'No test between experts and residents: they do different tasks',
    'One common y scale per figure; maps use the MATLAB topoplot with the jet-type colour map'], size=13)

# 3 ---------------------------------------------------------------- design
s = content('Study', 'Two groups, one suturing task, different amounts of practice')
table(s, 0.6, 1.5, 12.1, [
    ['', 'Experts (IE)', 'Residents (IR)'],
    ['Subjects', '10: IE01-05, IE07-11', '21: IR02, IR04-IR14, IR16-IR19, IR21-IR25'],
    ['Task analysed', 'Task 2: one scenario, 20 repetitions', 'Six scenarios of increasing difficulty, up to 10 repetitions each'],
    ['Task 1 (experts only)', 'Six scenarios of increasing difficulty, one repetition each', '-'],
    ['Suture points', '4 per repetition (80 slots = 20 x 4)', '4 per repetition (240 slots = 6 x 10 x 4)'],
    ['Move on rule', '-', 'a scenario ends after 3 successful repetitions (score >= 75 %)'],
    ['Recording', '32 channels, 250 Hz, average reference', '32 channels, 250 Hz, average reference'],
], colw=[2.4, 4.9, 4.8], size=13, rowh=0.5)
card(s, 0.6, 5.2, 12.1, 1.6, 'Events used in every analysis', [
    'GRASP = start of the last grasp before the needle entry; EXIT = validated needle exit; times are counted from the "go" marker of the repetition',
    'A repetition gets events only if it is valid in the behaviour file, has both go and end markers in the EEG, and its EEG duration agrees with the robot recording within 5 s'], size=13)

# 4 ---------------------------------------------------------------- preprocessing
s = content('Data', 'From the recording to the spectrum')
table(s, 0.6, 1.5, 12.1, [
    ['Step', 'What is done', 'Script'],
    ['1 Clean', 'filter, ICA, average reference, the same procedure for both groups (IR02, IR05-IR09 filtered again; IR04, IR22, IR25 re-cleaned)', 'claude_IR04_events.m, claude_IR22_IR25_filter.m'],
    ['2 Events', 'grasp and exit markers per repetition, 4 validity checks (right)', 'claude_Task_events_Residents_v2.m'],
    ['3 Epochs', 'grasp epoch -0.8..1.5 s, exit epoch -2.5..0.5 s; epochs touching removed data are rejected and logged', 'claude_Task_Res_EpochsERDERS.m'],
    ['4 Slot grid', 'trial k is the same scenario, repetition and point in every resident; empty slots stay NaN, never interpolated', 'Task_Res_convert2Fieldtrip_ERDS_claude.m'],
    ['5 Spectrum', 'FieldTrip mtmconvol, Hann taper, 0.2 s window, 2-40 Hz in 0.5 Hz steps, 0.05 s time steps', 'Task_Res_TFR_claude.m'],
], colw=[1.5, 7.2, 3.4], size=12, rowh=0.62)
card(s, 0.6, 5.5, 12.1, 1.35, 'Event checks (a repetition must pass all four)', [
    '1 valid in the behaviour output   2 go and end marker exist in the EEG (no fallback to the start marker, which is about 30 s earlier)',
    '3 EEG duration agrees with the robot duration within 5 s   4 no event outside go-end'], size=13)

# 5 ---------------------------------------------------------------- residents data
s = content('Data · residents', 'What happened to the 689 recorded repetitions of the 21 residents')
table(s, 0.6, 1.5, 7.0, [
    ['Category', 'Repetitions'],
    ['Recorded', '689'],
    ['Skip list (marked S/X in the annotation sheet)', '29'],
    ['No go/end marker in the EEG', '15'],
    ['EEG longer than the robot recording by > 5 s', '9'],
    ['Kept, but with only 1-3 of the 4 points', '55'],
    ['Kept with all 4 suture points', '581'],
], colw=[5.6, 1.4], size=14, rowh=0.5)
card(s, 7.85, 1.5, 4.85, 5.3, 'Reading', [
    'Residents stop a scenario after 3 successes, so a full grid of 240 slots is not expected',
    'Empty slots are NaN; a resident leaves a comparison for which it has no value',
    'Missing points inside kept repetitions: grasp epoch rejected, removed data in the epoch, no grasp start before the needle entry, no valid needle exit',
    'The movement-window analyses use only points with grasp -> exit >= 5 s (slides 6-7)'], size=13)
footer(s, 'claude_res_missing_reasons.m, EventInsertion_Log_IR_avgref.mat, Epoching_Log_IR_avgref.mat')

# 6 ---------------------------------------------------------------- points residents
rows = [['Resident'] + SC]
tot = 0
for r in RP:
    cells = [r[0]]
    for k in range(6):
        n, short = r[1 + k]
        cells.append('%s (%s)' % (n, short)); tot += int(n)
    rows.append(cells)
s = content('Data · residents', 'Points used per resident and scenario: successful repetitions, grasp -> exit >= 5 s')
table(s, 0.6, 1.3, 7.6, rows, colw=[1.3] + [1.05] * 6, size=9, rowh=0.215)
card(s, 8.45, 1.3, 4.25, 5.5, 'Counts', [
    'Number = points used; in brackets = points dropped for lasting less than 5 s',
    'Used 1051 of 1224 successful points with all three windows; 173 dropped as too short',
    '0 = the resident has no successful repetition with all windows in that scenario',
    'Residents per scenario: Sc1 17, Sc2 18, Sc3 13, Sc4 19, Sc5 21, Sc6 19',
    'Only 9 residents have points in all 6 scenarios: that is the n of the across-scenario ANOVA on successful repetitions',
    'Scenario 3 has the fewest residents (13)'], size=12)
footer(s, 'claude_Res_MovementWindow.m (log_ResMW.txt)')

# 7 ---------------------------------------------------------------- points experts
rows = [['Expert', 'All 20 reps', 'First 3 reps', 'Last 3 reps']]
for r in EP:
    rows.append([r[0]] + ['%s (%s)' % (r[1 + k][0], r[1 + k][1]) for k in range(3)])
s = content('Data · experts', 'Points used per expert (Task 2, all 20 repetitions, maximum 80 points)')
table(s, 0.6, 1.4, 7.2, rows, colw=[1.5, 1.9, 1.9, 1.9], size=12, rowh=0.38)
card(s, 8.1, 1.4, 4.6, 5.3, 'Counts', [
    'Number = points used; in brackets = points dropped for lasting less than 5 s',
    'Used 532 of 730 points with all three windows; 198 dropped as too short',
    'All 10 experts contribute to every test',
    'No success criterion exists for the experts: all repetitions are used'], size=13)
footer(s, 'claude_Exp_MovementWindow.m (log_ExpMW.txt)')

# 8 ---------------------------------------------------------------- windows
s = content('Measures', 'The three windows of a suture point')
table(s, 0.6, 1.5, 12.1, [
    ['Window', 'Definition', 'Length'],
    ['Grasp', '[grasp - 0.5, grasp + 0.5] s around the last grasp before the needle entry', '1 s'],
    ['Movement', '[exit - 4.5, exit - 0.5] s: the 4 s that end where the exit window begins', '4 s'],
    ['Exit', '[exit - 0.5, exit + 0.5] s around the validated needle exit', '1 s'],
], colw=[1.8, 8.9, 1.4], size=14, rowh=0.55)
card(s, 0.6, 4.0, 12.1, 2.85, 'Point selection and why', [
    'A point is used only if the three windows are valid and grasp -> exit lasts at least 5 s: the windows then never overlap',
    'The movement window is the same length in every point, so every subject is seen in the same movement space',
    'The value of a subject in a scenario is the mean over its used points; group statistics use one value per subject and scenario',
    'Residents: successful repetitions (3 per scenario). Experts: all 20 repetitions; also the first 3 and the last 3 repetitions separately'], size=14)

# 9 ---------------------------------------------------------------- measures
s = content('Measures', 'Two measures: modulation in dB, and normalised band power')
card(s, 0.6, 1.5, 6.0, 5.3, 'Modulation (movement-window analyses)', [
    'Raw band power of each window, ROI mean',
    'Modulation vs grasp = 10 log10 (movement power / grasp power); vs exit = 10 log10 (movement power / exit power)',
    'Above 0: more power during the movement',
    'The ratio is taken inside the same point, so any per-subject scale factor cancels: no baseline and no normalisation constant needed',
    'Used for: scenario tables, practice, brain-behaviour (slides 14-27, 37-38, 40-52)'], size=13)
card(s, 6.75, 1.5, 6.0, 5.3, 'Normalised band power (maps and cluster tests)', [
    '(power - m) / m with ONE constant m per subject: the mean over all slots, channels, frequencies and times',
    'No pre-event baseline: the waits between trials and scenarios are full of movement artefacts',
    'Movement and exit share one m. The grasp spectrum was saved with its own m, so it is rescaled: (grasp + 1) x m_grasp / m_shared - 1',
    'Ratio m_grasp / m_shared: 0.855-1.173 in residents (mean 0.969), 0.916-1.145 in experts (mean 1.003); the recomputed grasp spectrum equals the saved one for all 31 subjects',
    'Used for: activation maps and cluster tests (slides 28-34)'], size=13)

# 10 --------------------------------------------------------------- m ratio figure
s = content('Measures · normalisation', 'Grasp and the other windows are put on one scale', 'checks_matlab/claude_A0_check_m_v2.m, claude_A_figures_v2.m · 21 residents, 10 experts')
pic(s, FIG + 'A1_m_ratio.png', 0.6, 1.3, 7.6, 5.6)
card(s, 8.45, 1.5, 4.25, 5.3, 'What the plot shows', [
    'For every subject: the constant of the grasp spectrum divided by the shared constant of movement and exit',
    'A ratio of 1 means the same scale',
    'Residents 0.855-1.173, experts 0.916-1.145',
    'All grasp values in maps and cluster tests are rescaled with this ratio'], size=12)

# 11 --------------------------------------------------------------- resolution
s = content('Measures · frequency resolution', 'The 0.2 s window mixes neighbouring bands', 'checks_matlab/claude_B_resolution_v2.m · real mtmconvol settings')
pic(s, FIG + 'B1_hann_response.png', 0.6, 1.3, 5.9, 3.0)
pic(s, FIG + 'B2_band_leakage.png', 6.75, 1.3, 5.9, 3.0)
table(s, 0.6, 4.55, 7.2, [
    ['Band (as computed)', '< 4 Hz', '4-8', '8-15', '15-25', '> 25'],
    ['theta 4-8', '46 %', '40 %', '14 %', '0 %', '0 %'],
    ['alpha 8-15', '6 %', '25 %', '59 %', '10 %', '0 %'],
    ['beta 15-25', '0 %', '0 %', '15 %', '75 %', '10 %'],
], colw=[2.2, 1.0, 1.0, 1.0, 1.0, 1.0], size=12, rowh=0.4)
card(s, 8.05, 4.55, 4.65, 2.3, 'Consequence', [
    'Noise bandwidth 7.7 Hz; assuming 1/f power, only 40 % of "theta" comes from 4-8 Hz',
    'Hence: low-frequency power, not theta',
    'A true theta statement needs the 2 s spectra (slides 43-46)'], size=12)

# 12 --------------------------------------------------------------- statistics
s = content('Statistics', 'Tests used')
table(s, 0.6, 1.5, 12.1, [
    ['Question', 'Test', 'Correction / threshold'],
    ['Modulation against 0, per scenario, ROI and band', 'Wilcoxon signed-rank on subject values (n >= 6)', 'Holm over 72 tests (residents) or 24 tests (experts)'],
    ['Across the 6 scenarios', 'rmANOVA with Greenhouse-Geisser, Friedman, and mixed model: modulation ~ scenario + (1 | resident)', 'Holm over 12 families (2 comparisons x 2 ROIs x 3 bands)'],
    ['Last 3 vs first 3 repetitions (experts)', 'Paired Wilcoxon and paired t', 'Holm over 8 families'],
    ['Movement vs grasp, movement vs exit on the scalp', 'Cluster permutation test, paired t, all 32 channels', 'cluster p, then compared with .05 / 6 per group'],
    ['Practice over repetitions', 'Mixed model with a random intercept per subject; random-slope versions as a check', 'Holm over the ROIs or bands of the family'],
], colw=[3.9, 5.2, 3.0], size=12, rowh=0.72)
card(s, 0.6, 5.95, 12.1, 0.9, 'Cluster test settings', [
    ('FieldTrip montecarlo, depsamplesT, clusteralpha .05, maxsum, >= 2 neighbouring channels, neighbour distance 0.8 (3 to 8 neighbours per channel, 5.7 on average), two-sided. Residents: 100 000 random permutations. Experts: all 1024 possible permutations (exact p).', {'size': 12})], size=12)

# ============================================================== RESULTS
dark('Results', 'Movement, grasp and exit windows: residents, experts, scalp, practice, workload, sensitivity')

# 14 --------------------------------------------------------------- residents vs grasp table
def scen_table(D, title, kicker, foot, extra):
    rows = [['ROI', 'Band'] + ['%s' % c for c in SC]]
    for roi in ['Motor', 'Frontal']:
        for b in BANDS:
            cells = D[(roi, b)]
            rows.append([roi, 'Low-freq.' if b == 'Theta' else b] + [hl('%s [%s] %s' % (m, n, fp(p)), p) for (m, n, p) in cells])
    s = content(kicker, title, foot)
    table(s, 0.6, 1.5, 12.1, rows, colw=[1.0, 1.1] + [1.67] * 6, size=12, rowh=0.52)
    tb(s, 0.6, 5.85, 12.1, 1.0, extra, size=13, color=TXT)
    return s


scen_table(RM['grasp'], 'Residents: the movement window has more power than the grasp window in all 36 cells',
           'Residents · successful repetitions · 21 residents · movement vs grasp',
           'claude_Res_MovementWindow.m · cell = mean dB [residents] Holm p · Wilcoxon vs 0, Holm over 72 tests · 1051 points',
           ['One cell passes Holm: Frontal alpha, scenario 4 (0.65 dB, 19 residents, p = .033). Motor alpha in scenarios 5 and 6 reach .056 and .051.',
            'All 36 means are positive (0.23 to 0.88 dB); the n of a cell is the number of residents with at least one successful point in that scenario.'])
scen_table(RM['exit'], 'Residents: the movement window and the exit window do not differ',
           'Residents · successful repetitions · 21 residents · movement vs exit',
           'claude_Res_MovementWindow.m · cell = mean dB [residents] Holm p · Wilcoxon vs 0, Holm over 72 tests · 1051 points',
           ['No cell passes Holm: the means lie between -0.13 and +0.54 dB and the smallest Holm p is .331 (Frontal beta, scenario 1).'])

# 16 --------------------------------------------------------------- residents figures
s = content('Residents · figures', 'Modulation per scenario: movement vs grasp (left) and vs exit (right)', 'claude_Res_MovementWindow.m · successful repetitions · dot = one resident, * = Holm p < .05 · same y scale in all panels')
pic(s, MWR + 'MW2_modulation_grasp.png', 0.5, 1.3, 6.2, 5.6)
pic(s, MWR + 'MW2_modulation_exit.png', 6.8, 1.3, 6.2, 5.6)

# 17 --------------------------------------------------------------- residents across scenarios
def across_slide(key_set, kicker, title, foot, note):
    s = content(kicker, title, foot)
    rows = [['Comparison', 'ROI', 'Band', 'n', 'F rmANOVA', 'Holm p', 'Residents (mixed)', 'Obs.', 'F mixed', 'Holm p']]
    for cmpn in ['grasp', 'exit']:
        for roi in ['Motor', 'Frontal']:
            for b in BANDS:
                n, F, p, nres, obs, Fm, pm = AC[(key_set, cmpn)][(roi, b)]
                rows.append(['vs ' + cmpn, roi, 'Low-freq.' if b == 'Theta' else b, n, F, p, nres, obs, Fm, pm])
    table(s, 0.6, 1.4, 12.1, rows, colw=[1.4, 1.0, 1.1, 0.6, 1.3, 1.1, 1.9, 0.9, 1.5, 1.3], size=10, rowh=0.33)
    tb(s, 0.6, 5.95, 12.1, 1.0, note, size=12)
    return s


across_slide('all', 'Residents · difference across the 6 scenarios · ALL repetitions', 'Across the 6 scenarios: nothing, with all repetitions of all 21 residents',
             'claude_Res_MovementWindow.m · Holm over 12 families · 126 resident-scenario cells in the mixed model',
             ['rmANOVA: all 21 residents with at least one repetition in every scenario. Mixed model: modulation ~ scenario + (1 | resident), 21 residents, 126 observations.',
              'Both tests agree: no scenario effect in any band or ROI (every Holm p = 1.000).'])
across_slide('succ', 'Residents · difference across the 6 scenarios · successful repetitions', 'Across the 6 scenarios: nothing, with the successful repetitions',
             'claude_Res_MovementWindow.m · Holm over 12 families · 107 resident-scenario cells in the mixed model',
             ['rmANOVA needs all six scenarios: only 9 residents have successful points in each, so its n is 9. The mixed model uses all 21 residents (107 observations).',
              'Smallest Holm p: .635 (rmANOVA) and .580 (Friedman, Frontal alpha vs exit); mixed model: all 1.000.'])

# 19 --------------------------------------------------------------- residents maps
for b in BANDS:
    s = content('Residents · maps · successful repetitions', 'Modulation per channel, %s: vs grasp (top), vs exit (bottom)' % ('low-frequency power' if b == 'Theta' else b.lower()),
                'claude_Res_MovementWindow.m · MW3_topo_%s.png · n residents in each panel title · common colour scale -0.98 to 0.98 dB · no test on these maps' % b)
    pic(s, MWR + 'MW3_topo_%s.png' % b, 0.5, 1.3, 12.3, 4.4)
    tb(s, 0.6, 5.85, 12.1, 1.0, ['Mean over residents of the modulation at each channel, scenario by scenario. Maps are for visual comparison; the channel-wise statistics are the cluster tests (slides 31-34).'], size=12, color=MUTED)

# 22 --------------------------------------------------------------- experts table
rows = [['Reference', 'ROI', 'Band', 'All 20 reps', 'First 3 reps', 'Last 3 reps']]
for cmpn in ['grasp', 'exit']:
    for roi in ['Motor', 'Frontal']:
        for b in ['Alpha', 'Beta']:
            c = EM[cmpn][(roi, b)]
            rows.append(['vs ' + cmpn, roi, b] + [hl('%s [%s] %s' % (m, n, fp(p)), p) for (m, n, p) in c])
s = content('Experts · Task 2 · all 20 repetitions', 'Experts: modulation against 0 in the movement window',
            'claude_Exp_MovementWindow.m · cell = mean dB [experts] Holm p · Wilcoxon vs 0, Holm over 24 tests · 10 experts, 532 points')
table(s, 0.6, 1.5, 12.1, rows, colw=[1.7, 1.4, 1.4, 2.5, 2.5, 2.6], size=13, rowh=0.45)
tb(s, 0.6, 5.7, 12.1, 1.2, ['Only one cell has a Holm p below .05: Frontal beta vs exit over all 20 repetitions (0.42 dB, p = .047). It is a fragile result: first 3 repetitions .732, last 3 .090.',
                            'Low-frequency power is not part of this family (24 tests = alpha and beta); it is shown in the maps and the cluster tests.'], size=13)

# 23 --------------------------------------------------------------- experts first vs last
rows = [['Reference', 'ROI', 'Band', 'n', 'Last - first (dB)', 'Wilcoxon Holm p', 't-test Holm p']]
for cmpn in ['grasp', 'exit']:
    for roi in ['Motor', 'Frontal']:
        for b in ['Alpha', 'Beta']:
            n, d, pw, pt = ELF[cmpn][(roi, b)]
            rows.append(['vs ' + cmpn, roi, b, n, d, pw, pt])
s = content('Experts · Task 2 · practice', 'Last 3 minus first 3 repetitions: no change', 'claude_Exp_MovementWindow.m · 10 experts · Holm over 8 families · 8 of 8 Holm p = 1.000')
table(s, 0.6, 1.5, 6.6, rows, colw=[1.2, 1.0, 0.9, 0.6, 1.1, 0.9, 0.9], size=11, rowh=0.42)
pic(s, MWE + 'MW2_modulation_grasp.png', 7.4, 1.4, 5.4, 4.6)
tb(s, 0.6, 5.75, 6.7, 1.1, ['With 10 experts only large changes are detectable; the interval of the practice slope over all 20 repetitions is on slide 38.'], size=12, color=MUTED)

# 24 --------------------------------------------------------------- experts figures
s = content('Experts · figures', 'Modulation: movement vs exit (all 20 repetitions, first 3, last 3)', 'claude_Exp_MovementWindow.m · dot = one expert, * = Holm p < .05 · same y scale in all panels')
pic(s, MWE + 'MW2_modulation_exit.png', 0.6, 1.3, 7.8, 5.6)
card(s, 8.6, 1.5, 4.1, 5.0, 'Reading', [
    'Means 0.15-0.58 dB, all positive',
    'Frontal beta is the largest (0.42 dB over 20 repetitions)',
    'The same experts contribute to the three columns'], size=13)

# 25-27 ------------------------------------------------------------ experts maps
for b in BANDS:
    s = content('Experts · maps · all 20 repetitions', 'Modulation per channel, %s: vs grasp (top), vs exit (bottom)' % ('low-frequency power' if b == 'Theta' else b.lower()),
                'claude_Exp_MovementWindow.m · MW3_topo_%s.png · 10 experts · common colour scale %s dB · no test on these maps' % (b, '-0.87 to 0.87' if b == 'Theta' else '-0.94 to 0.94'))
    pic(s, MWE + 'MW3_topo_%s.png' % b, 0.5, 1.3, 12.3, 4.4)
    tb(s, 0.6, 5.85, 12.1, 1.0, ['Mean over experts of the modulation at each channel; groups of repetitions as in the figure panels. Maps are for visual comparison; the channel-wise statistics are the cluster tests (slides 31-34).'], size=12, color=MUTED)

# 28 --------------------------------------------------------------- activation maps
for g, n, foot in [('Residents', '21 residents, successful repetitions, 1048 points', 'A4_activation_Residents.png'),
                   ('Experts', '10 experts, all 20 repetitions, 531 points', 'A4_activation_Experts.png')]:
    s = content('Scalp activation · %s' % g.lower(), 'Normalised power at grasp, movement and exit', 'checks_matlab/claude_A4_activation_v2.m · %s · grasp rescaled to the shared constant · one colour scale per band · no statistic on this slide' % n)
    pic(s, FIG + foot, 0.6, 1.25, 12.1, 5.7)

s = content('Scalp activation', 'What can be read from the maps')
card(s, 0.6, 1.5, 6.0, 5.3, 'Visible', [
    'Both groups: the three moments look practically the same; the spatial pattern is set by the recording, not by the moment',
    'Residents and experts: high alpha and beta power over the back of the head; low power over the right centro-parietal region',
    'Each subject is normalised by one overall mean (not one per channel), so the spatial pattern is shared by all three windows'], size=13)
card(s, 6.75, 1.5, 6.0, 5.3, 'Not visible, therefore tested', [
    'Differences between moments are small relative to the spatial pattern: they are tested channel by channel in the cluster tests (next slides)',
    'The maps carry no statistic: a visible or invisible difference says nothing about significance',
    'One colour scale per band: size is comparable between moments of a band, not between bands'], size=13)

# 30 --------------------------------------------------------------- cluster method
s = content('Cluster tests', 'Movement vs grasp and movement vs exit on the scalp: method')
card(s, 0.6, 1.5, 6.0, 5.3, 'Data and test', [
    'Residents: 21 residents, successful repetitions, 1048 points (3 of the 1051 points fall at the edge of the new epochs)',
    'Experts: 10 experts, all 20 repetitions, 531 of the 532 points',
    'Value per subject and channel: mean band power of a window over the used points, normalised by one m per subject',
    'Paired t at every channel; a channel enters a cluster only if at least 2 of its neighbours also pass (neighbour distance 0.8, 3 to 8 neighbours per channel); clusteralpha .05, maxsum, two-sided',
    'Positive t = more power in the movement window'], size=13)
card(s, 6.75, 1.5, 6.0, 5.3, 'Permutations and correction', [
    'Residents: 100 000 random permutations (2 097 152 are possible); Monte Carlo error about .0003 at p = .01',
    'Experts: with 10 subjects only 1024 permutations exist; all 1024 are run, so p is exact (smallest possible two-sided p = 2/1024 = .0020)',
    '6 tests per group (3 bands x 2 comparisons): .05 / 6 = .0083 is the line for a result that holds after correcting',
    'The 3 SD outlier rule is not applied: all channels and all subjects enter'], size=13)

# 31 --------------------------------------------------------------- cluster results table
def trow(g, cmpn, band, label):
    r = TA[(g, cmpn, band)]
    nch = int(r['new_nch'])
    if nch == 0:
        return [g, label, 'Low-freq.' if band == 'Theta' else band, '-', 'no cluster', '-']
    p = float(r['new_p_final'])
    return [g, label, 'Low-freq.' if band == 'Theta' else band, str(nch), (fp(p, 4) if g == 'Residents' else '%.4f (exact)' % p), ('yes' if p < 0.05 / 6 else 'no')]


rows = [['Group', 'Comparison', 'Band', 'Channels', 'Cluster p (two-sided)', 'Below .05/6']]
for g, lim in [('Residents', 100000), ('Experts', 1024)]:
    for cmpn, lab in [('movement minus grasp', 'movement vs grasp'), ('movement minus exit', 'movement vs exit')]:
        for b in BANDS:
            rows.append(trow(g, cmpn, b, lab))
s = content('Cluster tests · results', 'Beta is higher in the movement window in both groups', 'checks_matlab/claude_Res/Exp_Cluster_MoveGraspExit_v2.m, claude_A_figures_v2.m · residents 100 000 permutations, experts all 1024')
table(s, 0.6, 1.4, 8.0, rows, colw=[1.1, 1.8, 1.0, 1.0, 2.2, 0.9], size=11, rowh=0.36)
card(s, 8.85, 1.4, 3.85, 5.4, 'Reading', [
    'Residents: beta vs grasp (20 channels, .003) and low-frequency vs exit (13 channels, .004) pass .05/6',
    'Residents: low-frequency (8 channels, .015) and alpha (9 channels, .017) vs grasp hold only without the correction',
    'Residents: beta vs exit is the weakest result: 3 channels, p = .036, does not pass the correction',
    'Experts: beta higher than grasp (14 channels, p = .0020) and than exit (12 channels, p = .0039), both exact, both pass',
    'Experts: no low-frequency or alpha cluster'], size=11)

# 32-33 ------------------------------------------------------------ cluster figures
s = content('Cluster tests · residents', 'Movement vs grasp (top) and vs exit (bottom): t-maps and cluster channels', 'checks_matlab/claude_Res_Cluster_MoveGraspExit_v2.m · 21 residents, successful repetitions, 1048 points · 100 000 permutations · black dots = cluster channels')
pic(s, FIG + 'Res_Cluster_MoveGraspExit_v2.png', 0.6, 1.25, 8.6, 5.7)
card(s, 9.4, 1.5, 3.3, 5.0, 'Reading', [
    'Movement vs grasp: more power in the movement window in low-frequency (fronto-central), alpha (frontal) and beta (widespread)',
    'Movement vs exit: LESS low-frequency power in the movement window (frontal, central, left posterior); a small beta cluster over right-central channels'], size=12)
s = content('Cluster tests · experts', 'Movement vs grasp (top) and vs exit (bottom): t-maps and cluster channels', 'checks_matlab/claude_Exp_Cluster_MoveGraspExit_v2.m · 10 experts, all 20 repetitions, 531 points · all 1024 permutations · black dots = cluster channels')
pic(s, FIG + 'Exp_Cluster_MoveGraspExit_v2.png', 0.6, 1.25, 8.6, 5.7)
card(s, 9.4, 1.5, 3.3, 5.0, 'Reading', [
    'Beta: higher power in the movement window than at grasp (widespread) and than at exit (frontal and right posterior)',
    'Low-frequency and alpha: no cluster in either comparison'], size=12)

# 34 --------------------------------------------------------------- effect sizes
s = content('Sensitivity', 'Effect sizes with 95 % intervals, and what the samples could detect', 'checks_matlab/claude_E5_Sensitivity_v2.m · dz = paired Cohen\'s d of the ROI value per subject · interval from the non-central t distribution')
pic(s, FIG + 'E5_Sensitivity.png', 0.5, 1.2, 12.3, 5.0)
tb(s, 0.6, 6.25, 12.1, 0.75, ['Experts (n = 10): only |dz| above 1.00 is detectable with 80 % power (1.37 with alpha .05/6). Residents (n = 21): 0.64 (0.83 with .05/6). A null result in the experts excludes only effects larger than about 1; the intervals of every expert null are wide (for example low-frequency vs grasp, Motor: dz -0.13, 95 % interval -0.75 to +0.49).'], size=11)

rowsR = [['Group (n)', 'Band', 'Comparison', 'ROI', 'dz', '95 % interval', 'dz of 80 % power']]
for r in E5:
    rowsR.append([('%s (%s)' % (r['group'], r['n'])), 'Low-freq.' if r['band'] == 'Theta' else r['band'], r['comparison'], r['roi'],
                  '%+.2f' % float(r['dz']), '%+.2f to %+.2f' % (float(r['ci_low']), float(r['ci_high'])), '%.2f' % float(r['smallest_dz_80pct_power'])])
rowsR_hl = [rowsR[0]] + [[(c, GOOD) if (float(r[5].split(' to ')[0]) > 0 or float(r[5].split(' to ')[1]) < 0) and i == 5 else c for i, c in enumerate(r)] for r in rowsR[1:]]
s = content('Sensitivity', 'Effect sizes (dz) per group, band, comparison and ROI', 'checks_matlab/tableE5_effect_sizes.csv · teal = interval excludes 0')
table(s, 0.6, 1.2, 12.1, rowsR_hl[:13], colw=[1.7, 1.2, 2.4, 1.2, 1.0, 2.4, 2.2], size=9, rowh=0.21)
table(s, 0.6, 4.1, 12.1, [rowsR_hl[0]] + rowsR_hl[13:], colw=[1.7, 1.2, 2.4, 1.2, 1.0, 2.4, 2.2], size=9, rowh=0.21)

# 36 --------------------------------------------------------------- residents practice slopes
s = content('Practice · residents', 'Within a scenario, the movement modulation does not change with repetition', 'checks_matlab/claude_D_slopes_v2.m · 21 residents, 616 repetitions (all repetitions with >= 2 used points) · one slope per resident')
pic(s, FIG + 'D1_slopes.png', 0.5, 1.25, 8.2, 5.7)
rows = [['ROI', 'Band', 'Ref.', 'Mean slope (dB/rep)', '95 % interval', 'Drift over 9 steps (dB)']]
for r in DD:
    rows.append([r['roi'], r['band'], r['reference'], '%+.3f' % float(r['mean_slope']), '%+.3f to %+.3f' % (float(r['ci_low']), float(r['ci_high'])),
                 '%+.2f to %+.2f' % (float(r['drift_low_dB']), float(r['drift_high_dB']))])
table(s, 8.85, 1.3, 4.0, [[r[0] + ' ' + r[1] + ' ' + r[2], r[3], r[5]] if i else ['ROI band reference', 'Mean slope', 'Drift 9 steps (dB)'] for i, r in enumerate(rows)],
      colw=[1.9, 0.9, 1.2], size=8, rowh=0.3)
tb(s, 8.85, 4.2, 4.0, 2.7, ['Mean slopes are between -0.02 and +0.02 dB per repetition; individual slopes split 9-13 positive and 8-12 negative.',
                            'The intervals allow a drift of about -0.58 to +0.76 dB over the 9 steps of a 10-repetition scenario: as large as the modulation itself (0.2-0.9 dB).',
                            'Supported: no change with practice. Not excluded: a change as large as the effect.'], size=11)

# 37 --------------------------------------------------------------- experts practice
s = content('Practice · experts', 'Experts, 20 repetitions: the beta contrast does not change', 'checks_matlab/claude_E1_PracticeEffect_v2.m · 10 experts, 185 expert-repetitions (17-20 per expert) · beta, movement minus grasp · mixed model contrast ~ repetition + (1 | expert)')
pic(s, FIG + 'E1_Practice_ROI.png', 0.5, 1.25, 8.4, 4.6)
rows = [['ROI', 'Slope (dB/rep)', '95 % interval', 'p', 'Holm (2 ROIs)', 'Drift rep 1 to 20 (dB)']]
for r in E1:
    rows.append([r['roi'], '%+.4f' % float(r['slope_dB_per_rep']), '%+.4f to %+.4f' % (float(r['ci_low']), float(r['ci_high'])), '%.3f' % float(r['p']), '%.3f' % float(r['p_holm_2_rois']),
                 '%+.2f to %+.2f' % (float(r['drift_low_dB']), float(r['drift_high_dB']))])
table(s, 0.6, 5.95, 12.1, rows, colw=[1.4, 1.8, 2.6, 1.0, 1.9, 3.4], size=11, rowh=0.33)
card(s, 9.1, 1.4, 3.6, 4.4, 'Reading', [
    'Random-slope model: p = .409 (Motor), .788 (Frontal)',
    'Slopes are tiny and their intervals include 0',
    'The intervals allow drifts of about +/- 0.5 dB over the 19 steps: as large as the modulation (0.29 dB)',
    'No change detected; a change of the size of the effect is not excluded'], size=11)

s = content('Practice · experts', 'Practice slope on the scalp: no cluster', 'checks_matlab/claude_E1_PracticeEffect_v2.m · 10 experts · slope of every expert and channel tested against 0 · all 1024 permutations · two-sided')
pic(s, FIG + 'E1_Practice_Topo.png', 0.6, 1.25, 6.8, 5.7)
card(s, 7.7, 1.5, 5.0, 5.0, 'Reading', [
    'Beta contrast (movement minus grasp), slope per repetition at every channel against 0',
    'No cluster formed: no channel group changes with practice',
    'Colours = t of the slope; positive = the contrast grows with practice',
    'With 10 experts only large changes are detectable (slide 35)'], size=13)

# brain and behaviour, per suture point -------------------------------
BT = readcsv(CM + 'tableI_block_tests.csv'); SL = readcsv(CM + 'tableI_slopes.csv')
assert len(BT) == 12 and all(float(r['p_block']) > .05 for r in BT)
SHORT = {'Residents': 'Residents', 'Experts Task 2': 'Exp. Task 2', 'Experts Task 1': 'Exp. Task 1'}
OUTN = {'accuracy': 'needle distance', 'speed': 'log time'}
EF = {'betaMotor': 'beta Motor', 'betaFrontal': 'beta Frontal', 'lowFreqF': 'low-freq. Frontal', 'flatAlpha': 'flat alpha Motor'}
def f2(x): return '%+.2f' % float(x)
def ci3(r, a_, b_, c_): return '%+.3f (%+.3f to %+.3f)' % (float(r[a_]), float(r[b_]), float(r[c_]))

s = content('Brain and behaviour · method', 'Does the EEG of a suture point predict how that point went?', 'checks_matlab/claude_Behaviour_EEG_points_v2.m')
card(s, 0.6, 1.5, 6.0, 5.3, 'One row per suture point', [
    'Point time = grasp to exit, from our EEG event timing (the simulator clock is unreliable and is not used)',
    'Accuracy = mean needle distance (mm) of the entry and exit hole of the point, log scale; lower = better',
    'EEG block: beta movement-minus-grasp (Motor, Frontal), low-frequency movement-minus-exit (Frontal), flat alpha (8-15 Hz above the 1/f fit, Motor)',
    'Movement window 4 s (points >= 5 s) and, as a sensitivity check, 2 s (points >= 3 s)',
    'The composite score is not used'], size=13)
card(s, 6.75, 1.5, 6.0, 5.3, 'Model', [
    'Needle distance: log time (within subject and scenario, plus the subject mean), scenario, repetition, point',
    'Log time: scenario, repetition, point. Experts Task 2 has no scenario, Task 1 no repetition',
    'Then the four within-person EEG features are added together: likelihood-ratio test (4 df), random intercept and one random slope per feature and subject',
    'Leave-one-subject-out R2 with and without the EEG',
    'One primary test per group: residents needle distance, experts Task 2 time. The rest is secondary. Experts and residents are not compared'], size=13)

rows = [['Dataset', 'Outcome', 'Role', 'Window', 'Points', 'Subj.', 'chi2 (4 df)', 'Block p', 'LOSO R2 within: without EEG', 'with EEG']]
for r in BT:
    rows.append([SHORT[r['dataset']], OUTN[r['outcome']], r['role'], r['window_s'] + ' s', r['n_points'], r['n_subj'], '%.2f' % float(r['chi2']), '%.2f' % float(r['p_block']),
                 '%.3f' % float(r['loso_within_R2_base']), '%.3f' % float(r['loso_within_R2_eeg'])])
s = content('Brain and behaviour · block tests', 'The EEG features did not predict point behaviour in any model', 'checks_matlab/tableI_block_tests.csv · LOSO = leave one subject out; negative R2 = worse than predicting the mean')
table(s, 0.6, 1.3, 12.1, rows, colw=[1.3, 1.5, 1.1, 0.85, 0.7, 0.6, 1.1, 0.8, 2.55, 1.6], size=11, rowh=0.38)
tb(s, 0.6, 6.35, 12.1, 0.6, ['All 12 block tests: p from .14 to .95. Adding the EEG does not improve the prediction of a new subject. The 2 s window, which keeps the fast points, gives the same answer.'], size=13)

s = content('Brain and behaviour · primary models', 'EEG slopes of the two primary models', 'checks_matlab/figs/I_slopes_primary.png · within person · 95 % intervals, not corrected')
fit(s, FIG + 'I_slopes_primary.png', 0.4, 1.2, 12.5, 5.15)
tb(s, 0.6, 6.45, 12.1, 0.55, ['One interval just excludes 0 (residents, beta Motor, 2 s, p = .038; not at 4 s, p = .10); the block test of that model is null (p = .14). Intervals rule out standardised slopes beyond about 0.11 (residents) and 0.17 (experts Task 2).'], size=11)

def sltab(sel):
    out = [['Dataset', 'Outcome', 'Window', 'EEG feature', 'Within person (95 % CI)', 'p', 'Between persons (95 % CI)', 'p']]
    for r in BT:
        if (r['dataset'], r['outcome']) not in sel:
            continue
        get = {x['term']: x for x in SL if x['dataset'] == r['dataset'] and x['outcome'] == r['outcome'] and x['window_s'] == r['window_s']}
        for k, name in EF.items():
            w, bb = get[k + '_w'], get[k + '_b']
            out.append([SHORT[r['dataset']], OUTN[r['outcome']], r['window_s'] + ' s', name, ci3(w, 'std', 'std_lo', 'std_hi'), '%.3f' % float(w['p']),
                        ci3(bb, 'std', 'std_lo', 'std_hi'), '%.3f' % float(bb['p'])])
    return out
groups = [([('Residents', 'accuracy'), ('Residents', 'speed'), ('Experts Task 2', 'speed')], 'EEG slopes: residents and experts Task 2 time'),
          ([('Experts Task 1', 'speed'), ('Experts Task 2', 'accuracy'), ('Experts Task 1', 'accuracy')], 'EEG slopes: experts Task 1 and needle distance')]
for sel, title in groups:
    rr = sltab(sel)
    assert len(rr) == 25
    s = content('Brain and behaviour · all EEG slopes', title, 'checks_matlab/tableI_slopes.csv · standardised slopes · between persons from a separate model, not leaned on (10 experts)')
    table(s, 0.5, 1.2, 12.3, rr, colw=[1.3, 1.5, 0.8, 1.7, 2.8, 0.7, 2.8, 0.7], size=9, rowh=0.22)

TN = {'logT_w': 'log time, within', 'logT_b': 'log time, subject mean', 'Rep': 'repetition'}
def tname(t):
    return TN.get(t, t.replace('Scene_', 'scenario %s vs 1' % '').replace('Point_', 'point ') + (' vs 1' if t.startswith('Point_') else '')) if not t.startswith('Scene_') else 'scenario %s vs 1' % t[6:]
cols = [('Residents', 'accuracy'), ('Experts Task 2', 'speed')]
cov = {}
order = []
for r in SL:
    k = (r['dataset'], r['outcome'])
    if k in cols and r['window_s'] == '4' and r['term'] != '(Intercept)' and not r['term'].endswith(('Motor_w', 'Motor_b', 'Frontal_w', 'Frontal_b', 'FreqF_w', 'FreqF_b', 'Alpha_w', 'Alpha_b')):
        cov.setdefault(r['term'], {})[k] = '%+.3f (%+.3f to %+.3f), ' % (float(r['b']), float(r['lo']), float(r['hi'])) + ('p < .001' if float(r['p']) < .001 else 'p = %.3f' % float(r['p']))
        if r['term'] not in order: order.append(r['term'])
rows = [['Term', 'Residents: log needle distance', 'Experts Task 2: log time']]
for t in order:
    rows.append([tname(t), cov[t].get(cols[0], '-'), cov[t].get(cols[1], '-')])
s = content('Brain and behaviour · other terms', 'Duration, scenario, repetition and point in the primary models', 'checks_matlab/tableI_slopes.csv · raw coefficients on the log scale, 4 s window, model with the EEG block')
table(s, 0.6, 1.3, 12.1, rows, colw=[2.5, 4.8, 4.8], size=11, rowh=0.36)
tb(s, 0.6, 6.0, 12.1, 0.8, ['Within a resident and scenario, slower points have a larger needle distance. Experts become faster over the 20 repetitions of Task 2.'], size=13)

# 41 --------------------------------------------------------------- aperiodic
for slide_no, g, foot, note in [(14, 'residents', 'claude_ThetaAperiodic.m · 21 residents, 618 repetitions (>= 2 used points) · ALL repetitions · FOOOF 3-35 Hz, fixed aperiodic, median R2 0.94',
                                 ['Welch spectrum with 2 s Hann segments of the 4 s movement window (separates 4-8 from 8-15 Hz), FOOOF per repetition and ROI; "flat" = oscillatory power after removing the 1/f fit.',
                                  'C = slope per repetition within a scenario; D = slope per 10 repetitions across the session. Mixed models with random intercept and slope per resident; Holm over 24 tests: every p = 1.000.']),
                                (15, 'experts', 'claude_ThetaAperiodic.m · 10 experts, 165 repetitions · all 20 repetitions · FOOOF 3-35 Hz, fixed aperiodic, median R2 0.95',
                                 ['Raw 4-8 Hz power in Motor falls over repetitions (Holm .002 within a scenario, .003 across the session) while the 1/f-corrected 4-8 Hz power does not change.',
                                  'The spectrum shifts down as a whole (exponent and offset drift down, not significant): a broadband change, not a change of an oscillation. A 4-8 Hz peak exists in only about one repetition in three (slide 49). The data cannot separate arousal, electrode contact and less movement artefact.'])]:
    rows = lowfreq(deck_table(slide_no))
    s = content('1/f and low-frequency · %s' % g, 'Practice effects on the aperiodic fit and on band power: %s' % g, foot)
    table(s, 0.6, 1.4, 12.1, rows, colw=[2.6, 1.6, 1.6, 1.8, 1.6, 1.4, 1.5] if len(rows[0]) == 7 else None, size=11, rowh=0.45)
    tb(s, 0.6, 4.3, 12.1, 2.5, note, size=13)

s = content('1/f and low-frequency · figures', 'Spectra and slopes', 'claude_ThetaAperiodic.m · TA1 = spectra of the first and last third of the session, TA2 = per-person slopes (SD per 10 repetitions)')
pic(s, DS + 'Figures_IR_ThetaAperiodic/TA1_spectra.png', 0.5, 1.3, 6.1, 2.7)
pic(s, DS + 'Figures_IR_ThetaAperiodic/TA2_slopes.png', 6.7, 1.3, 6.1, 2.7)
pic(s, DS + 'Figures_IE_ThetaAperiodic/TA1_spectra.png', 0.5, 4.1, 6.1, 2.7)
pic(s, DS + 'Figures_IE_ThetaAperiodic/TA2_slopes.png', 6.7, 4.1, 6.1, 2.7)
tb(s, 0.6, 1.0, 12, 0.3, ['Top: residents (21). Bottom: experts (10).'], size=11, color=MUTED)

s = content('Low-frequency · peak', 'A 4-8 Hz peak exists in only part of the repetitions', 'checks_matlab/claude_B_resolution_v2.m · FOOOF on the saved 2 s movement-window spectra · 21 residents, 10 experts')
pic(s, FIG + 'B3_theta_peak.png', 0.6, 1.3, 7.2, 5.5)
card(s, 8.0, 1.5, 4.7, 5.0, 'Numbers', [
    'Share of repetitions with a FOOOF peak at 4-8 Hz:',
    'Residents: Motor 35 %, Frontal 57 %',
    'Experts: Motor 34 %, Frontal 58 %',
    'Statements about "theta" are therefore statements about 1/f-corrected 4-8 Hz power'], size=13)

# 44 --------------------------------------------------------------- phase locked
for slide_no, g, foot, note in [(17, 'residents', 'claude_PhaseLocked_practice.m · 21 residents, 528 repetitions, 1706 of 2617 points · ALL repetitions · raw log10 band power · Holm over 24 tests per table',
                                 ['Four phases around the needle entry: approach (4 s before the entry window), entry (+/- 0.5 s), passage, exit (+/- 0.5 s). A point needs grasp -> entry >= 2 s and entry -> exit >= 2 s and no removed data inside.',
                                  'One result passes: raw frontal low-frequency power in the approach phase falls across the session (Holm .012). It falls in every phase, so it is a general drift, not specific to a phase. Relative to the other three phases: smallest Holm p = .219.']),
                                (18, 'experts', 'claude_PhaseLocked_practice.m · 10 experts, 131 repetitions, 402 of 776 points · all 20 repetitions · raw log10 band power · Holm over 24 tests per table',
                                 ['Smallest Holm p = .119 (Motor low-frequency power, passage phase, across the session). Low-frequency power falls in nearly every phase: the same broadband drift as above, not phase-specific. Relative measure: every Holm p = 1.000.'])]:
    rows = lowfreq(deck_table(slide_no))
    s = content('Phases around the needle entry · %s' % g, 'Practice slopes per phase: %s' % g, foot)
    table(s, 0.6, 1.4, 12.1, rows, colw=[2.4, 1.6, 1.6, 1.6, 1.8, 1.7, 1.4], size=10, rowh=0.33)
    tb(s, 0.6, 4.85, 12.1, 2.0, note, size=12)

s = content('Phases around the needle entry · figures', 'Slopes per phase (raw band power)', 'claude_PhaseLocked_practice.m · top: residents (21), bottom: experts (10)')
pic(s, DS + 'Figures_IR_PhaseLocked/PL1_slopes_raw.png', 0.5, 1.3, 12.3, 2.75)
pic(s, DS + 'Figures_IE_PhaseLocked/PL1_slopes_raw.png', 0.5, 4.15, 12.3, 2.75)

# first vs last, scalp ------------------------------------------------
TF = readcsv(CM + 'tableF_firstlast_clusters.csv')
def bn(b): return 'Low-freq.' if b == 'Theta' else b

dark('First vs last repetition', 'Cluster tests on the scalp: residents (whole session and each scenario) and experts')
s = content('First vs last · scalp', 'Method', 'checks_matlab/claude_FirstLast_Cluster_v3.m')
card(s, 0.6, 1.5, 6.0, 5.3, 'Data', [
    'Same three windows, normalised power and bands as the movement-window cluster tests (slide 31); all repetitions, no success criterion',
    'A repetition = mean over its used points (three windows valid, grasp -> exit >= 5 s)',
    'Residents, whole session: earliest vs latest repetition with data (21 residents)',
    'Residents, each scenario: earliest vs latest repetition of that scenario (20-21 residents)',
    'Experts: repetition 1 vs 20, and the first 3 vs the last 3 (10 experts)'], size=13)
card(s, 6.75, 1.5, 6.0, 5.3, 'Test', [
    'Paired t at all 32 channels, cluster permutation (maxsum, clusteralpha .05, >= 2 neighbours, two-sided). Residents 10 000 permutations, experts all 1024',
    'Positive t = more power in the LAST repetition(s)',
    'Number of tests: 9 whole session, 54 per scenario, 18 experts (3 windows x 3 bands)',
    'The p-values shown are not corrected across these tests',
    'Whole session compares mostly scenario 1 with scenario 6: practice and difficulty cannot be separated'], size=13)

rows = [['Group', 'Contrast', 'Window', 'Band', 'n', 'Channels', 'Cluster p', 'Last vs first']]
direction = {('whole session', 'Movement', 'Theta'): 'lower, occipital and right parietal', ('whole session', 'Exit', 'Theta'): 'lower, occipital',
             ('scenario 1', 'Movement', 'Theta'): 'lower, fronto-central and occipital', ('scenario 5', 'Movement', 'Alpha'): 'higher, centro-parietal',
             ('first 3 vs last 3', 'Movement', 'Theta'): 'lower, right frontal'}
for r in TF:
    if float(r['p']) < 0.05:
        rows.append([r['group'], r['contrast'], r['window'], bn(r['band']), r['n'], r['n_sig_channels'], fp(r['p']), direction[(r['contrast'], r['window'], r['band'])]])
s = content('First vs last · results', 'A few small clusters; only one reaches a corrected threshold, barely', 'checks_matlab/tableF_firstlast_clusters.csv · only the tests with a cluster p < .05 are listed; the other %d tests have no cluster below .05' % (len(TF) - len(rows) + 1))
table(s, 0.6, 1.5, 12.1, rows, colw=[1.3, 2.0, 1.2, 1.1, 0.5, 1.1, 1.1, 3.8], size=12, rowh=0.45)
card(s, 0.6, 4.9, 12.1, 1.95, 'Reading', [
    'Thresholds after Bonferroni: .05/9 = .0056 (whole session), .05/54 = .0009 (scenarios), .05/18 = .0028 (experts). Only one is below: whole session, movement, low-frequency, p = .0052 (10 000 permutations, Monte Carlo error about .0014, so it sits at the threshold); it is far above .05/81 = .0006 for all tests together',
    'The recurring direction is less low-frequency power in the last repetitions; treat it as a lead to check, not as a result',
    'Repetition 1 vs 20 in the experts: no cluster at all'], size=13)

for f, t, ft in [('F_res_session.png', 'Residents, whole session: last minus first repetition', '21 residents · rows = windows, columns = bands'),
                 ('F_res_scenarios_Grasp.png', 'Residents, each scenario, grasp window', '20-21 residents · rows = bands, columns = scenarios'),
                 ('F_res_scenarios_Movement.png', 'Residents, each scenario, movement window', '20-21 residents · rows = bands, columns = scenarios'),
                 ('F_res_scenarios_Exit.png', 'Residents, each scenario, exit window', '20-21 residents · rows = bands, columns = scenarios'),
                 ('F_exp_1v1.png', 'Experts: repetition 20 minus repetition 1', '10 experts · rows = windows, columns = bands'),
                 ('F_exp_3v3.png', 'Experts: last 3 minus first 3 repetitions', '10 experts · rows = windows, columns = bands')]:
    s = content('First vs last · maps', t, 'checks_matlab/claude_FirstLast_Cluster_v3.m · %s · black dots = cluster p < .05' % ft)
    fit(s, FIG + f, 0.5, 1.25, 12.3, 5.7)

# 47 --------------------------------------------------------------- Task 1
s = content('Task 1 · experts', 'Task 1: low-frequency power of the whole repetition falls with difficulty', 'checks_matlab/claude_E4_Task1_difficulty_v2.m · 10 experts, 8 with all six scenarios (IE02 lacks scenarios 1 and 4, IE10 scenario 6) · one repetition per scenario · whole repetition, Motor')
pic(s, FIG + 'E4_Task1_bands.png', 0.4, 1.2, 12.5, 3.5)
rows = [['Measure', 'Slope per difficulty step', '95 % interval', 'p (mixed)', 'Holm (3 bands)', 'Friedman p (8 experts)']]
for r in E4:
    rows.append([r['measure'], '%+.3f' % float(r['slope_per_difficulty_step']), '%+.3f to %+.3f' % (float(r['ci_95_1']), float(r['ci_95_2'])), '%.4f' % float(r['p_mixed_model']),
                 ('-' if r['p_holm_3_bands'] == 'NaN' else '%.4f' % float(r['p_holm_3_bands'])), '%.3f' % float(r['p_friedman'])])
table(s, 0.6, 4.85, 12.1, rows, colw=[3.3, 2.3, 2.3, 1.2, 1.5, 1.5], size=10, rowh=0.3)
tb(s, 0.6, 6.45, 12.1, 0.55, ['Mixed model: value (dB relative to the expert\'s own mean) ~ difficulty + (1 | expert). Repetition duration also falls with difficulty (-5.7 s per step), so the low-frequency effect may follow the length of the repetition and not the difficulty. Whole-repetition power, not an event-locked modulation.'], size=10, color=MUTED)

s = content('Task 1 · experts', 'Task 1 spectra by difficulty', 'checks_matlab/claude_E4_Task1_difficulty_v2.m · mean over experts · raw Welch spectrum of the whole repetition, 4 s windows')
pic(s, FIG + 'E4_Task1_spectra.png', 0.5, 1.3, 12.3, 5.6)

# ------------------------------------------------------------------ min/max modulation
TG = readcsv(CM + 'tableG_minmax.csv')
TGE = readcsv(CM + 'tableG_experts_first3last3.csv')
FLlog = lines(CM + 'log_FLanova.txt')
MMlog = lines(CM + 'log_minmax.txt')
RD = DS + 'Figures_IR_ERDERS_avgref/'
L3 = DS + 'Figures_IR_ERDERS_avgref_Last3/'
FL = DS + 'Figures_IR_FirstLast/'
REP = DS + 'Figures_Report_ERDERS/'


def pv(x):
    return '-' if x in ('NaN', '') else fp(x)


def gtable(slide, y, dataset, factor, labels, x=0.6, w=12.1, rowh=0.33, size=10):
    rows = [['ROI', 'Band'] + labels + ['n all', 'Friedman p', 'Holm (4)']]
    for r in TG:
        if r['dataset'] == dataset and r['factor'] == factor:
            m, sd = r['mean_per_level'].split(), r['sd_per_level'].split()
            cells = ['%s (%s)' % (a, b) for a, b in zip(m, sd)]
            rows.append([r['roi'], r['band']] + cells + [r['n_complete'], pv(r['p']), hl(pv(r['p_holm']), r['p_holm'])])
    k = len(labels)
    table(slide, x, y, w, rows, colw=[0.9, 0.7] + [(w - 4.1) / k] * k + [0.7, 1.0, 0.8], size=size, rowh=rowh)


dark('Min/max ERD-ERS modulation', 'Scenarios, suture points, repetitions, and first vs last')
s = content('Min/max modulation · method', 'Definition and data', 'claude_Task_Res_ERDERS_ROI.m, Task12_Exp_ERD_ERS_ROI.m, claude_drop_outliers.m')
card(s, 0.6, 1.5, 6.0, 5.3, 'Measure', [
    'Normalised band power, mean over the channels of a region (Motor, Frontal)',
    'ERD = minimum over time in [-0.5, 1.0] s around the grasp; ERS = maximum in [-2.0, 0.0] s before the exit',
    'Modulation = |ERS - ERD|, per suture point, then averaged per subject',
    'Beta 15-25 and alpha 8-15 Hz (15 Hz belongs to both here); no low-frequency band',
    'These windows and this measure differ from the movement-window analyses: the numbers are not comparable'], size=13)
card(s, 6.75, 1.5, 6.0, 5.3, 'Subjects and caution', [
    'Residents: 21 (IR14 removed in beta, 3 SD rule), all repetitions, and the 3 successful ones per scenario',
    'Experts: 10, Task 2 (20 repetitions) and Task 1 (6 scenarios)',
    'ERD sits near -0.85 in every condition (power cannot go below -1), so changes of the modulation come mainly from ERS',
    'A maximum over time grows with noise, and it is taken over single-point spectra'], size=13)

for dsname, lab in [('Residents, all reps', 'all repetitions'), ('Residents, 3 successful', '3 successful repetitions')]:
    s = content('Min/max · residents · scenarios', 'Modulation by scenario, %s: mean (SD)' % lab,
                'checks_matlab/claude_ModMinMax_tests_v2.m · units of normalised power, not dB · "n all" = residents with all six scenarios, used by Friedman')
    gtable(s, 1.6, dsname, 'scenario', ['Sc%d' % i for i in range(1, 7)], rowh=0.45, size=11)
    tb(s, 0.6, 4.3, 12.1, 2.0, ['No scenario effect survives the Holm correction in this Friedman test.' if dsname.endswith('reps') else
                                'Only 9 residents have successful repetitions in all six scenarios. No scenario effect survives Holm.',
                                'The repeated-measures ANOVA on first and last repetitions and the mixed model (slides below) do find a scenario effect in Frontal beta.'], size=13)

for folder, f1, f2, lab, note in [(RD, 'IR_Beta_by_scenario.png', 'IR_Alpha_by_scenario.png', 'all repetitions', 'mean ± SD'),
                                  (L3, 'IR_Last3_Beta_1_newFilt.png', 'IR_Last3_Alpha_1_newFilt.png', '3 successful repetitions', 'grey = single residents')]:
    s = content('Min/max · residents · figures', 'ERD, ERS and modulation by scenario, %s: beta (left), alpha (right)' % lab, 'claude_Task_Res_ERDERS_ROI.m · %s · n >= 3 per point' % note)
    fit(s, folder + f1, 0.4, 1.3, 6.25, 5.6)
    fit(s, folder + f2, 6.7, 1.3, 6.25, 5.6)

s = content('Min/max · residents · suture points', 'Modulation by suture point: beta rises from point 1 to point 4', 'checks_matlab/claude_ModMinMax_tests_v2.m · mean (SD) · mean over scenarios and repetitions')
tb(s, 0.6, 1.25, 12, 0.3, ['All repetitions'], size=12, bold=True)
gtable(s, 1.6, 'Residents, all reps', 'suture point', ['Pt1', 'Pt2', 'Pt3', 'Pt4'])
tb(s, 0.6, 3.5, 12, 0.3, ['3 successful repetitions'], size=12, bold=True)
gtable(s, 3.85, 'Residents, 3 successful', 'suture point', ['Pt1', 'Pt2', 'Pt3', 'Pt4'])
tb(s, 0.6, 5.85, 12.1, 1.0, ['With all repetitions the beta rise survives Holm in Motor and Frontal; with the successful ones it does not. Point 4 always comes after point 1, so the stitch and the time spent in the repetition cannot be separated.'], size=12)
s = content('Min/max · residents · figures', 'By suture point, all repetitions: beta (left), alpha (right)', 'claude_Task_Res_ERDERS_ROI.m')
fit(s, RD + 'IR_Beta_by_suture_point.png', 0.4, 1.3, 6.25, 5.6)
fit(s, RD + 'IR_Alpha_by_suture_point.png', 6.7, 1.3, 6.25, 5.6)

# ---- experts
s = content('Min/max · experts · Task 2', 'Twenty repetitions: no difference between repetitions', 'claude_Report_ERDERS_figs.m · 8-10 experts per repetition · mean ± SD · beta (left), alpha (right)')
fit(s, REP + 'IE_Beta_by_repetition.png', 0.4, 1.3, 6.25, 4.9)
fit(s, REP + 'IE_Alpha_by_repetition.png', 6.7, 1.3, 6.25, 4.9)
fr = [r for r in TG if r['dataset'] == 'Experts Task 2' and r['factor'] == 'repetition']
tb(s, 0.6, 6.25, 12.1, 0.7, ['Friedman over the 20 repetitions: ' + ', '.join('%s %s p = %s' % (r['band'], r['roi'], pv(r['p'])) for r in fr) + '. Only 4 experts have all 20 repetitions, so this test is weak.'], size=11)

s = content('Min/max · experts', 'Suture points (Task 2 and Task 1) and scenarios (Task 1): nothing survives Holm', 'checks_matlab/claude_ModMinMax_tests_v2.m · mean (SD) · 10 experts')
tb(s, 0.6, 1.2, 12, 0.3, ['Task 2, by suture point'], size=12, bold=True)
gtable(s, 1.5, 'Experts Task 2', 'suture point', ['Pt1', 'Pt2', 'Pt3', 'Pt4'], rowh=0.27, size=9)
tb(s, 0.6, 3.0, 12, 0.3, ['Task 1, by suture point'], size=12, bold=True)
gtable(s, 3.3, 'Experts Task 1', 'suture point', ['Pt1', 'Pt2', 'Pt3', 'Pt4'], rowh=0.27, size=9)
tb(s, 0.6, 4.8, 12, 0.3, ['Task 1, by scenario (8 experts with all six)'], size=12, bold=True)
gtable(s, 5.1, 'Experts Task 1', 'scenario', ['Sc%d' % i for i in range(1, 7)], rowh=0.3, size=9)

# ---- residents first vs last
s = content('Min/max · residents · first vs last', 'First and last repetition of each scenario: method', 'claude_Res_Modulation_FirstLast_plot.m, claude_residents_rm2way.m')
card(s, 0.6, 1.5, 6.0, 5.3, 'Data', [
    'First / last = earliest / latest performed repetition that has a value (skip list removed); value = mean of its suture points',
    'A resident needs two such repetitions in the scenario',
    'IR14 removed in beta (3 SD). IR17 has one usable repetition in scenario 3',
    'Residents per scenario: 19-20 in beta, 20-21 in alpha'], size=13)
card(s, 6.75, 1.5, 6.0, 5.3, 'Tests', [
    'Wilcoxon signed-rank, pooled over scenarios (Holm over 4) and per scenario (Holm over 6); 9 of 28 sets of differences are not normal',
    'Repeated-measures ANOVA Scenario (6) x Repetition (first, last): 19 residents in beta, 20 in alpha; Holm over the 4 band-ROI tests',
    'Mixed model value ~ scenario x first/last + (1 | resident) on all available data',
    'ANOVA of first/last x suture point per scenario (Holm over 36 per band)'], size=13)

rows = [['Band', 'ROI', 'n', 'First: mean ± SD', 'Last: mean ± SD', 'p', 'Holm (4)']]
for ln in FLlog:
    m = re.match(r'^(Beta|Alpha)\s+(Motor|Frontal)\s+(\d+)\s+([\d.]+)\+-([\d.]+)\s+([\d.]+)\+-([\d.]+)\s+[\d.]+\s+([\d.]+)\s+([\d.]+)', ln)
    if m:
        g = m.groups()
        rows.append([g[0], g[1], g[2], '%s ± %s' % (g[3], g[4]), '%s ± %s' % (g[5], g[6]), fp(g[7]), fp(g[8])])
assert len(rows) == 5
rows2 = [['Band', 'ROI', 'Sc1', 'Sc2', 'Sc3', 'Sc4', 'Sc5', 'Sc6']]
for ln in FLlog:
    m = re.match(r'^(Beta|Alpha)\s+(Motor|Frontal)\s+(n=\d+ [^|]*)$', ln)
    if m:
        c = re.findall(r'n=(\d+) ([+-])([\d.]+)', m.group(3))
        rows2.append([m.group(1), m.group(2)] + ['%s %s (%s)' % ('up' if sg == '+' else 'down', fp(p), n) for n, sg, p in c])
assert len(rows2) == 5
s = content('Min/max · residents · first vs last', 'Paired tests: nothing survives correction', 'claude_Res_Modulation_FirstLast_plot.m (log_FLanova.txt)')
table(s, 0.6, 1.4, 12.1, rows, colw=[1.2, 1.3, 0.7, 2.7, 2.7, 1.6, 1.9], size=11, rowh=0.36)
tb(s, 0.6, 3.5, 12, 0.3, ['Per scenario: direction of the change, raw p (residents)'], size=12, bold=True)
table(s, 0.6, 3.85, 12.1, rows2, colw=[1.0, 1.2] + [1.65] * 6, size=11, rowh=0.36)
tb(s, 0.6, 5.85, 12.1, 1.0, ['Smallest values: Frontal beta pooled p = .025 (Holm .100), Frontal beta scenario 4 p = .040 (Holm .24). Both are increases.'], size=12)
s = content('Min/max · residents · first vs last', 'First (light) and last (dark) repetition per scenario: beta (left), alpha (right)', 'claude_Res_Modulation_FirstLast_plot.m · mean ± SD, one dot per resident')
fit(s, FL + 'IR_modulation_avgref_firstlast_summary_Beta.png', 0.4, 1.3, 6.25, 5.6)
fit(s, FL + 'IR_modulation_avgref_firstlast_summary_Alpha.png', 6.7, 1.3, 6.25, 5.6)

# rmANOVA and mixed model
av = []
cur = None
for ln in FLlog:
    m = re.match(r'^--- Modulation \| (Beta|Alpha) (Motor|Frontal) \| (\d+) residents', ln)
    if m:
        cur = list(m.groups()); av.append(cur)
    m = re.match(r'^\s+(Scenario|Repetition|Scenario x Repetition)\s+F\((\d+),(\d+)\) =\s+([\d.]+) \| p = ([\d.]+)', ln)
    if m and cur is not None:
        cur.append('F(%s,%s) = %s, p = %s' % (m.group(2), m.group(3), m.group(4), fp(m.group(5))))
holm = {}
eff = None
for ln in FLlog:
    m = re.match(r'^--- effect: (.*) ---', ln)
    if m: eff = m.group(1)
    m = re.match(r'^(Beta|Alpha)\s+(Motor|Frontal)\s+(?:n=)?(\d+)(?: residents)? \| p=([\d.]+) \| p\(Holm\)=([\d.]+)', ln)
    if m:
        holm[(eff, m.group(1), m.group(2), 'mm' if 'residents' in ln else 'av')] = (m.group(4), m.group(5))


def htable(slide, y, kind, names):
    rows = [['Band', 'ROI', 'n'] + names]
    for a in av:
        cells = []
        for e in names:
            key = {'Scenario': 'Scenario', 'Repetition (first vs last)': 'Repetition' if kind == 'av' else 'Condition',
                   'Interaction': 'Scenario x Repetition' if kind == 'av' else 'Scenario x Condition'}[e]
            p, ph = holm[(key, a[0], a[1], kind)]
            cells.append(hl('p = %s (Holm %s)' % (fp(p), fp(ph)), ph))
        n = a[2] if kind == 'av' else ('20' if a[0] == 'Beta' else '21')
        rows.append([a[0], a[1], n] + cells)
    table(slide, 0.6, y, 12.1, rows, colw=[1.1, 1.2, 0.8, 3.0, 3.0, 3.0], size=12, rowh=0.38)


assert len(av) == 4
s = content('Min/max · residents · ANOVA', 'First vs last is not significant; the scenario effect is, in Frontal beta', 'claude_Res_Modulation_FirstLast_plot.m (log_FLanova.txt) · teal = Holm p < .05')
names = ['Scenario', 'Repetition (first vs last)', 'Interaction']
tb(s, 0.6, 1.25, 12, 0.3, ['Repeated-measures ANOVA (residents with all 6 scenarios x first/last)'], size=12, bold=True)
htable(s, 1.6, 'av', names)
tb(s, 0.6, 3.7, 12, 0.3, ['Mixed model (all available data)'], size=12, bold=True)
htable(s, 4.05, 'mm', names)
tb(s, 0.6, 6.15, 12.1, 0.8, ['Frontal beta: ANOVA scenario F(5,90) = 3.43; no pair of scenarios and no first-vs-last difference within a scenario survives Holm.'], size=12)
s = content('Min/max · residents · ANOVA', 'The ANOVA cells: beta (left), alpha (right)', 'claude_Res_Modulation_FirstLast_plot.m · mean ± SD, residents with all 6 scenarios')
fit(s, FL + 'IR_modulation_avgref_rmANOVA_Beta.png', 0.4, 1.3, 6.25, 5.6)
fit(s, FL + 'IR_modulation_avgref_rmANOVA_Alpha.png', 6.7, 1.3, 6.25, 5.6)

s = content('Min/max · residents · first/last x suture point', 'No first/last effect or interaction survives correction', 'claude_Res_Modulation_FirstLast_plot.m section 12b · residents with all 4 points in both repetitions (18-21 per scenario)')
card(s, 0.6, 1.5, 12.1, 4.0, 'Tests with raw p < .05 (Holm over 36 tests per band: none below .27)', [
    'Suture point, beta Motor scenario 2: F = 3.54, p = .033',
    'Suture point, beta Frontal scenario 1: F = 5.04, p = .008; scenario 2: F = 4.07, p = .015',
    'First/last x suture point, alpha Frontal scenario 4: F = 3.80, p = .024; scenario 6: F = 3.05, p = .049',
    'Main effect of first/last: no raw p < .05 in any scenario, band or region'], size=14)

rows = [['Band', 'ROI', 'n', 'Reps 1-3', 'Reps 18-20', 'Test', 'p', 'Holm (4)']]
for r in TGE:
    rows.append([r['band'], r['roi'], r['n'], '%.2f' % float(r['first3']), '%.2f' % float(r['last3']), r['test'], fp(r['p']), fp(r['p_holm'])])
s = content('Min/max · experts · first vs last', 'Experts: first 3 vs last 3 repetitions, no difference', 'checks_matlab/claude_ModMinMax_tests_v2.m · 10 experts, Task 2 · paired t or Wilcoxon according to Shapiro-Wilk')
table(s, 0.6, 1.4, 12.1, rows, colw=[1.2, 1.3, 0.7, 1.5, 1.5, 2.0, 1.8, 2.1], size=12, rowh=0.4)
rows = [['Band · ROI', 'Period (first/last)', 'Repetition (3)', 'Period x Repetition']]
for ln in MMlog:
    m = re.match(r'^ANOVA (\w+) (\w+) \(n = \d+\):(.*)$', ln)
    if m:
        c = re.findall(r'F\((\d+),(\d+)\) = ([\d.]+) p\(GG\) = ([\d.]+)', m.group(3))
        rows.append(['%s %s' % (m.group(1), m.group(2))] + ['F(%s,%s) = %s, p = %s' % (a, b, f, fp(p)) for a, b, f, p in c])
assert len(rows) == 5
table(s, 0.6, 3.75, 12.1, rows, colw=[2.5, 3.2, 3.2, 3.2], size=12, rowh=0.4)
tb(s, 0.6, 5.95, 12.1, 0.9, ['One raw p below .05 among 12 (alpha Motor interaction, p = .046), not corrected for the 12 tests: not taken as a result.'], size=12)


# ------------------------------------------------------------------ whole-repetition peaks
def peak_blocks(f):
    """list of (task, condition, band, rows[(subj, L, R, both)])"""
    out = []; task = 'Residents'; cond = 'all'; cur = None
    for ln in lines(f):
        m = re.match(r'^#+ (.*?) #+$', ln)
        if m:
            t = m.group(1)
            if t.startswith('Task'): task = t
            else: cond = 'all' if t == 'ALL TRIALS' else 'successful'
        m = re.search(r'(Alpha|Beta) PEAK OF EACH', ln)
        if m:
            cur = (task, cond, m.group(1), []); out.append(cur)
        m = re.match(r'^(I[RE]\d+)\s+(.*)$', ln)
        if m and cur is not None:
            c = re.findall(r'NaN|[\d.]+ \(h[\d.]+ w[\d.]+\)\*?~?', m.group(2))
            if len(c) == 3:
                cur[3].append([m.group(1)] + c)
    return out


def short(c):
    if c == 'NaN': return '-'
    m = re.match(r'([\d.]+) \(h([\d.]+) w[\d.]+\)(\*?)(~?)', c)
    return '%s%s%s' % (m.group(1), m.group(3), m.group(4))


def summ(rows, k):
    v = [float(r[k].split()[0]) for r in rows if r[k] != 'NaN']
    return '%d of %d, %.2f Hz' % (len(v), len(rows), sum(v) / len(v))


PR = peak_blocks(CM + 'log_peakRes.txt')
PE = peak_blocks(CM + 'log_peakExp.txt')
assert len(PR) == 4 and len(PE) == 4
assert all(len(b[3]) == 21 for b in PR) and all(len(b[3]) == 10 for b in PE)
PK = DS + 'Figures_IR_Peaks/'
PKE = DS + 'Figures_Exp_BetaPeak/'

dark('Spectral peaks', 'Alpha and beta peak frequency of the whole repetition (go to last needle exit)')
rows = [['Group, task', 'Repetitions', 'Band', 'Motor left', 'Motor right', 'Motor left + right']]
for task, cond, band, r in PR + PE:
    g = 'Residents' if task == 'Residents' else 'Experts, ' + task
    rows.append([g, '3 successful per scenario' if cond == 'successful' else 'all', band, summ(r, 1), summ(r, 2), summ(r, 3)])
s = content('Peaks · summary', 'Subjects with a peak, and mean peak frequency', 'claude_Res_AlphaBetaPeak_wholeRep.m, claude_Exp_BetaPeak_wholeRep.m · FOOOF 4-35 Hz on Welch spectra (4 s windows) · 21 residents (620 repetitions; 302 successful), 10 experts')
table(s, 0.6, 1.4, 12.1, rows, colw=[2.2, 2.5, 0.9, 2.1, 2.1, 2.3], size=11, rowh=0.38)
tb(s, 0.6, 5.55, 12.1, 1.3, ['Peak = highest FOOOF peak centred in 8-15 Hz (alpha) or 15-25 Hz (beta); no peak found = no value. FOOOF fit, residents: median R² .997.',
                             'Many beta peaks are broad, low or close to a band edge: residents, Motor left+right, all repetitions: 19 peaks, 12 of them solid (not within 1 Hz of an edge and height >= 0.10).'], size=12)

a, b = PR[0][3], PR[1][3]
rows = [['Resident', 'Alpha L', 'Alpha R', 'Alpha L+R', 'Beta L', 'Beta R', 'Beta L+R']]
for x, y in zip(a, b):
    rows.append([x[0]] + [short(c) for c in x[1:]] + [short(c) for c in y[1:]])
s = content('Peaks · residents', 'Peak frequency of every resident, all repetitions (Hz)', 'claude_Res_AlphaBetaPeak_wholeRep.m (log_peakRes.txt) · - = no peak · * = within 1 Hz of a band edge · ~ = height < 0.10')
table(s, 0.6, 1.2, 12.1, rows, colw=[1.6] + [1.75] * 6, size=9, rowh=0.255)

for f, t in [('IR_peak_spectra_avgref.png', 'all repetitions'), ('IR_peak_spectra_avgref_successful.png', 'successful repetitions')]:
    s = content('Peaks · residents · spectra', 'Spectra after removing the 1/f fit, %s' % t, 'claude_Res_AlphaBetaPeak_wholeRep.m · 21 residents · dot = peak, black = mean, grey = band')
    fit(s, PK + f, 0.4, 1.25, 12.5, 5.7)

rows = [['Band', 'ROI', 'n', 'First (Hz)', 'Last (Hz)', 'p (Wilcoxon)']]
for ln in lines(CM + 'log_peakRes.txt'):
    m = re.match(r'^(Alpha|Beta)\s+(Motor \(L\+R\)|MotorLeft|MotorRight)\s+(\d+)\s+([\d.]+) Hz\s+([\d.]+) Hz\s+([\d.]+)', ln)
    if m:
        rows.append([m.group(1), m.group(2), m.group(3), m.group(4), m.group(5), fp(m.group(6))])
assert len(rows) == 7
s = content('Peaks · residents · first vs last', 'Peak frequency does not change from first to last repetition', 'claude_Res_AlphaBetaPeak_wholeRep.m · first and last usable repetition of each scenario, mean over scenarios · uncorrected p')
table(s, 0.6, 1.4, 6.0, rows, colw=[0.8, 1.6, 0.6, 1.0, 1.0, 1.0], size=11, rowh=0.4)
fit(s, PK + 'IR_peak_firstlast_avgref.png', 6.75, 1.4, 6.2, 5.0)
s = content('Peaks · residents · repetitions', 'Peak frequency over the 10 repetitions', 'claude_Res_AlphaBetaPeak_wholeRep.m · every resident = mean over scenarios · fewer residents reach the late repetitions (about 12 of 21 at repetition 10)')
fit(s, PK + 'IR_peak_acrossReps_avgref.png', 0.4, 1.25, 12.5, 5.7)

for t1, t2 in [('Alpha', 'alpha'), ('Beta', 'beta')]:
    blk = [b for b in PE if b[2] == t1]
    rows = [['Expert', 'Task 1 L', 'Task 1 R', 'Task 1 L+R', 'Task 2 L', 'Task 2 R', 'Task 2 L+R']]
    for x, y in zip(blk[0][3], blk[1][3]):
        rows.append([x[0]] + [short(c) for c in x[1:]] + [short(c) for c in y[1:]])
    s = content('Peaks · experts', '%s peak of every expert (Hz), Task 1 and Task 2' % t1, 'claude_Exp_BetaPeak_wholeRep.m (log_peakExp.txt) · - = no peak · * = within 1 Hz of a band edge · ~ = height < 0.10')
    table(s, 0.6, 1.4, 12.1, rows, colw=[1.6] + [1.75] * 6, size=11, rowh=0.4)
    s = content('Peaks · experts · spectra', 'Experts, %s: spectra after removing the 1/f fit' % t2, 'claude_Exp_BetaPeak_wholeRep.m · 10 experts · top Task 1, bottom Task 2')
    fit(s, PKE + 'Exp_%s_peak_spectra.png' % t1, 0.4, 1.25, 12.5, 5.7)
    s = content('Peaks · experts · repetitions', 'Experts, %s: peak frequency by scenario (Task 1) and repetition (Task 2)' % t2, 'claude_Exp_BetaPeak_wholeRep.m · dots = experts, black = mean ± SD · no test')
    fit(s, PKE + 'Exp_%s_peak_acrossReps.png' % t1, 0.4, 1.25, 12.5, 5.7)

# 49 --------------------------------------------------------------- IAF
rows = [['Expert', 'Alpha peak (Hz)', 'Beta peak (Hz)', 'Own alpha band (Hz)', 'Own beta band (Hz)']]
for r in E2:
    a = 'none (group median %.2f)' % 9.87 if r['alpha_peak_missing'] == '1' else '%.2f' % float(r['IAF_Hz'])
    b = 'none (group median)' if r['beta_peak_missing'] == '1' else '%.2f' % float(r['beta_peak_Hz'])
    rows.append([r['expert'], a if r['alpha_peak_missing'] == '1' else '%.2f' % float(r['IAF_Hz']), b if r['beta_peak_missing'] == '1' else '%.2f' % float(r['beta_peak_Hz']),
                 '%.1f-%.1f' % (float(r['alpha_lo']), float(r['alpha_hi'])), '%.1f-%.1f' % (float(r['beta_lo']), float(r['beta_hi']))])
s = content('Individual alpha frequency · experts', 'Own alpha and beta bands from FOOOF peaks', 'checks_matlab/claude_E2_IAF_v2.m · 10 experts, Task 2, whole-task Motor spectrum (left and right), FOOOF 4-35 Hz')
table(s, 0.6, 1.4, 8.3, rows, colw=[1.0, 2.2, 1.9, 1.7, 1.5], size=10, rowh=0.36)
card(s, 9.1, 1.4, 3.6, 5.4, 'Method', [
    'Alpha band = peak +/- 2 Hz; beta band = peak +/- 5 Hz, never starting below the upper alpha limit',
    'FOOOF found an alpha peak in 6 of 10 experts and a beta peak in 9 of 10',
    'Experts without a peak use the group median (alpha 9.87 Hz: IE03, IE05, IE07, IE08; beta: IE04)',
    'The widths are a choice; the fixed bands are 8-15 and 15-25 Hz'], size=11)

s = content('Individual alpha frequency · experts', 'Own bands give the same modulation as fixed bands', 'checks_matlab/claude_E2_IAF_v2.m · 10 experts · Wilcoxon signed-rank, own vs fixed, two-sided · movement window, Task 2, all 20 repetitions')
rows = [['ROI', 'Band', 'Comparison', 'Fixed (dB)', 'Own (dB)', 'Own - fixed', 'p']]
for ln in E2log:
    m = re.match(r'^(Motor|Frontal)\s+(Alpha|Beta)\s+(movement vs (?:grasp|exit))\s+([+-][\d.]+)\s+([+-][\d.]+)\s+([+-][\d.]+)\s+([\d.]+)$', ln)
    if m:
        rows.append(list(m.groups()))
table(s, 0.6, 1.4, 7.0, rows, colw=[1.0, 0.9, 1.9, 0.9, 0.8, 0.9, 0.6], size=11, rowh=0.42)
pic(s, FIG + 'E2_fixed_vs_own_Motor.png', 7.8, 1.3, 5.0, 4.9)
tb(s, 0.6, 5.3, 7.0, 1.5, ['No difference between the fixed bands and the individual bands (all p >= .131). The result of the movement window does not depend on the fixed band limits, within the limits of 4 experts without an alpha peak.'], size=12)
s = content('Individual alpha frequency · IE01', 'The same spectra with fixed and with own bands', 'checks_matlab/claude_E2_IAF_v2.m · IE01, Task 2, Motor ROI · yellow = alpha, green = beta')
pic(s, FIG + 'E2_IE01_fixed_vs_own.png', 0.6, 1.3, 12.1, 5.6)

# 51 --------------------------------------------------------------- summary
s = content('Summary', 'What holds')
table(s, 0.6, 1.4, 12.1, [
    ['Finding', 'Subjects and repetitions', 'Evidence'],
    ['Beta power is higher in the movement window than at grasp and at exit in experts', '10 experts, all 20 repetitions, 531 points', '14 channels p = .0020, 12 channels p = .0039 (exact); pass .05/6'],
    ['Beta is higher in the movement window than at grasp in residents; low-frequency power is lower than at exit', '21 residents, successful repetitions, 1048 points', '20 channels p = .003; 13 channels p = .004; both pass .05/6'],
    ['Residents: low-frequency and alpha higher than at grasp; beta slightly higher than at exit', 'same', 'p = .015, .017, .036; hold only without correction'],
    ['Movement window vs grasp is positive in every scenario for residents', '21 residents, 36 cells', 'all means 0.23-0.88 dB; one cell passes Holm over 72 (Frontal alpha, scenario 4, p = .033)'],
    ['No scenario effect in the movement-window contrast', '21 residents; 10 experts', 'every Holm p >= .58'],
    ['EEG features of a suture point did not predict its needle distance or time beyond duration, scenario, repetition and point', '21 residents (2128 points); 10 experts (532 Task 2 points)', 'primary block tests p = .42 and .91'],
    ['No practice effect in the movement-window contrast', 'experts 185 repetitions; residents 616', 'slopes -0.02 to +0.02 dB per repetition; drifts of +/- 0.5 dB not excluded'],
    ['Raw 4-8 Hz power in Motor falls over repetitions in experts, the corrected power does not', '10 experts, 165 repetitions', 'Holm .002 / .003; broadband drift'],
    ['Task 1: 4-8 Hz power of the whole repetition falls with difficulty', '8 experts with six scenarios', 'slope -0.08 dB per step, Holm .0016; duration also falls'],
], colw=[4.8, 3.3, 4.0], size=10, rowh=0.5)

s = content('Summary', 'What holds (continued): min/max modulation, first vs last, peaks')
table(s, 0.6, 1.4, 12.1, [
    ['Finding', 'Subjects and repetitions', 'Evidence'],
    ['Min/max modulation, residents: no first-to-last change', '19-21 residents, first and last repetition of each scenario', 'rmANOVA repetition: Holm >= .17; mixed model: Holm >= .66'],
    ['Min/max beta modulation in Frontal differs between scenarios', '19 residents (ANOVA), 20 (mixed model)', 'Holm .028 and .003; no single scenario pair differs'],
    ['Min/max beta modulation rises from suture point 1 to 4', '20 residents, all repetitions', 'Friedman Holm .026 (Motor), .032 (Frontal); point order = time in the repetition'],
    ['Experts, min/max: first 3 and last 3 repetitions do not differ', '10 experts', 'all Holm >= .43'],
    ['First vs last on the scalp: nothing clearly survives correction', '21 residents; 10 experts', 'smallest p = .0052 (less low-frequency power, residents, whole session), at the .05/9 threshold'],
    ['Alpha and beta peak frequency: no first-to-last change', '18-21 residents', 'all uncorrected p >= .10'],
], colw=[4.8, 3.3, 4.0], size=11, rowh=0.55)

s = content('Interpretation limits', 'What the results do not say')
card(s, 0.6, 1.5, 6.0, 5.3, 'Not claimed', [
    'The comparisons are between moments of a stitch: they describe activation, not learning',
    'Experts and residents are not compared: different tasks, different numbers of repetitions',
    'No difference between scenarios is not evidence of equality: with 9-21 residents per scenario small differences stay undetected',
    'Low-frequency power is not a theta oscillation: the window cannot separate it and a theta peak exists in about a third of repetitions',
    'Task 1 power is whole-repetition power; it follows the duration of the repetition as well as the difficulty'], size=12)
card(s, 6.75, 1.5, 6.0, 5.3, 'What the samples could detect', [
    'Experts (n = 10): |dz| above 1.00 (1.37 after .05/6); null results exclude only larger effects',
    'Residents (n = 21): |dz| above 0.64 (0.83 after .05/6)',
    'Practice slopes: drift of about +/- 0.5 dB over the repetitions of a scenario or of Task 2 stays possible, as large as the modulation',
    'The residents\' beta result against exit (3 channels, p near .04) does not survive the correction over 6 tests',
    'The movement-window tables use the mean of dB per point; the ratio of mean powers was not used',
    'Broken occipital electrodes in IR09, IR13 and IR25 enter the normalisation constant of those residents (maps and cluster tests); the dB analyses are unaffected, because the ratio is taken inside the same point'], size=12)

# 53 --------------------------------------------------------------- scripts
s = content('Appendix', 'Script index: what produces what')
table(s, 0.6, 1.3, 12.1, [
    ['Analysis', 'Script', 'Output'],
    ['Movement window, residents / experts', 'claude_Res_MovementWindow.m / claude_Exp_MovementWindow.m', 'MovementWindow_*_end_4s.mat; MW1-MW3 figures'],
    ['Scalp activation maps', 'claude_Topo_activation_norm.m, checks_matlab/claude_A4_activation_v2.m', 'Topo_norm_*.mat; A4 figures'],
    ['Cluster tests', 'checks_matlab/claude_Res_Cluster_MoveGraspExit_v2.m, claude_Exp_Cluster_MoveGraspExit_v2.m, claude_A_figures_v2.m', '*_Cluster_MoveGraspExit_v2.mat; tableA_clusters.csv'],
    ['Sensitivity and effect sizes', 'checks_matlab/claude_E5_Sensitivity_v2.m', 'tableE5_effect_sizes.csv'],
    ['Practice: residents / experts', 'checks_matlab/claude_D_slopes_v2.m / claude_E1_PracticeEffect_v2.m', 'tableD_*.csv; tableE1_practice.csv'],
    ['Behaviour and EEG', 'checks_matlab/claude_Behaviour_EEG_points_v2.m', 'tableI_*.csv; I_slopes_primary.png'],
    ['1/f and low-frequency', 'claude_ThetaAperiodic.m, checks_matlab/claude_B_resolution_v2.m', 'Figures_I*_ThetaAperiodic; B1-B3'],
    ['Phases around the needle entry', 'claude_PhaseLocked_practice.m', 'Figures_I*_PhaseLocked'],
    ['First vs last (scalp)', 'checks_matlab/claude_FirstLast_Cluster_v3.m', 'tableF_*.csv; F_*.png'],
    ['Min/max modulation and its tests', 'claude_Task_Res_ERDERS_ROI.m, Task12_Exp_ERD_ERS_ROI.m, claude_Res_Modulation_FirstLast_plot.m, checks_matlab/claude_ModMinMax_tests_v2.m', 'tableG_*.csv; log_FLanova.txt'],
    ['Spectral peaks', 'claude_Res_AlphaBetaPeak_wholeRep.m, claude_Exp_BetaPeak_wholeRep.m', 'log_peakRes.txt, log_peakExp.txt'],
    ['Task 1 by difficulty', 'checks_matlab/claude_E4_Task1_difficulty_v2.m', 'tableE4_difficulty.csv'],
    ['Individual alpha frequency', 'checks_matlab/claude_E2_IAF_v2.m (MATLAB started with LD_PRELOAD=/lib/x86_64-linux-gnu/libexpat.so.1)', 'tableE2_*.csv'],
], colw=[3.3, 5.8, 3.0], size=10, rowh=0.36)

prs.save(OUT)
print('saved', OUT, 'slides', len(prs.slides))
