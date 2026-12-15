"""Check 8: Holm family sizes (from the script array shapes) and what the 3 SD rule removes / would remove in every analysis."""
from common import *
from check456lib import load_mw
from subjvals import load_topo, values, success_mask
from scipy.stats import chi2

def z(v):
    v = np.asarray(v, float); o = ~np.isnan(v); out = np.full(v.shape, np.nan); out[o] = (v[o] - v[o].mean()) / v[o].std(ddof=1); return out

def report(label, v, subs):
    s = z(v); n = int((~np.isnan(v)).sum()); i = int(np.nanargmax(np.abs(s)))
    flag = [f'{subs[j]} (z={s[j]:+.2f})' for j in np.where(np.abs(s) > 3)[0]]
    print(f'  {label:58s} n={n:2d}  max |z| {np.abs(s[i]):.2f} ({subs[i]})  removed: {", ".join(flag) if flag else "nobody"}   [largest possible z = {(n-1)/np.sqrt(n):.2f}]')

print('Holm family sizes = number of non-NaN p-values in the array passed to claude_holm_adjust')
for name, dims in [('Residents movement window vs 0: 6 scenes x 2 ROI x 2 bands x 2 refs', (6, 2, 2, 2)),
                   ('Experts movement window vs 0: 3 rep groups x 2 ROI x 2 bands x 2 refs', (3, 2, 2, 2)),
                   ('Scene / first-last blocks (each test type separately): 2 ROI x 2 bands x 2 refs', (2, 2, 2)),
                   ('Step 1 residents: 2 ROI x 2 bands x 2 refs x 3 models', (2, 2, 2, 3)),
                   ('Step 1 experts: 2 ROI x 2 bands x 2 refs x 2 models', (2, 2, 2, 2)),
                   ('Step 2: 2 models x 2 ROI x 6 measures', (2, 2, 6)),
                   ('Step 3, per model and RAW/REL table: 4 phases x 2 ROI x 3 bands', (4, 2, 3))]:
    print(f'  {name}: {int(np.prod(dims))}')

for g in ['IR', 'IE']:
    d = load_mw(g); subs = d['subjects']; foi = d['foi']
    ge = d['valid'] & (d['GE'] >= 5); suc = ge & success_mask(subs) if g == 'IR' else ge
    print(f'\n===== {g} =====')
    BL = {'alpha': (foi >= 8) & (foi < 15), 'beta': (foi >= 15) & (foi < 25.01)}
    for bn, m in BL.items():
        P = {w: d[w][:, :, :, m].astype(float).mean(3) for w in ['specG', 'specM', 'specE']}
        for ref, w in [('grasp', 'specG'), ('exit', 'specE')]:
            A = 10 * np.log10(P['specM'] / P[w])
            for lab_, use in [('used points', suc)] + ([('all reps (Step 1, block 4.2)', ge)] if g == 'IR' else []):
                v = [np.nanmean(A[s, use[s]]) for s in range(len(subs))]
                report(f'movement window {bn} vs {ref}, {lab_}', v, subs)
    # Step 3 and cluster values (the scripts apply no rule there)
    T = h5py.File(DS + f'PhaseLocked_{g}_bandpower.mat', 'r'); bp = np.array(T['bp']).T.astype(float)   # s x slot x phase x roi x band
    ok = ~np.isnan(bp[:, :, :, 0, 0]).any(2)
    for b, bn in enumerate(['theta', 'alpha', 'beta']):
        report(f'Step 3 log10 {bn} power (mean of phases, ROIs) [rule not applied]', [bp[s, ok[s], :, :, b].mean() for s in range(len(subs))], subs)
    T = h5py.File(DS + f'ThetaAperiodic_{g}_spectra.mat', 'r'); sp = np.array(T['specW']).T.astype(float)
    nom = np.arange(2, 40.01, .5)
    for bn, (lo, hi) in BANDS.items():
        x = np.log10(sp[:, :, :, (nom >= lo) & (nom < hi)].mean(3)).mean(2)
        report(f'Step 2 raw {bn.lower()} (log10, mean of ROIs) [rule not applied]', [np.nanmean(x[s, ge[s]]) for s in range(len(subs))], subs)
    D = load_topo(g); V, _ = values(g, D)
    for b, bn in enumerate(['theta', 'alpha', 'beta']):
        report(f'Topography / cluster values {bn} (mean windows, channels)', V[:, :, :, b].mean((1, 2)), D['subjects'])
        for w, wn in enumerate(['grasp', 'movement', 'exit']):
            s = z(V[:, w, :, b].mean(1))
            if np.nanmax(np.abs(s)) > 3: print(f'      note: {wn} alone would flag {D["subjects"][int(np.nanargmax(np.abs(s)))]} (z={np.nanmax(np.abs(s)):.2f})')
