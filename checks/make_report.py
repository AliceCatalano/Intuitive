"""Writes REPORT.md (the two per-subject tables are read from out/check1_m.csv)."""
import csv
from common import ROOT, OUT
rows = list(csv.DictReader(open(OUT + 'check1_m.csv')))
tab = '| subject | m grasp | m exit/movement | grasp / shared |\n|---|---|---|---|\n' + '\n'.join(
    f"| {r['subject']} | {float(r['m_grasp']):.4f} | {float(r['m_exit_move']):.4f} | {float(r['ratio']):.3f} |" for r in rows)
txt = open('report_text.md', encoding='utf-8').read().replace('{M_TABLE}', tab)
open('REPORT.md', 'w', encoding='utf-8').write(txt)
