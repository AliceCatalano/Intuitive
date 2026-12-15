"""Checks 4 (window overlap), 5 (point selection), 6 (averaging) from the saved times and movement-window files."""
from common import *
from subjvals import success_mask
import scipy.io as sio, csv, re
from scipy.stats import wilcoxon

def holm(p):
    p = np.ravel(p).astype(float); o = np.argsort(p); n = np.sum(~np.isnan(p)); adj = np.full(p.size, np.nan)
    adj[o[:n]] = np.minimum(1, np.maximum.accumulate(p[o[:n]] * np.arange(n, 0, -1))); return adj

def signrank(v):
    """MATLAB signrank defaults: exact for n <= 15, else normal approximation without continuity correction"""
    if len(v) <= 15: return wilcoxon(v, method='exact').pvalue
    return wilcoxon(v, method='approx', correction=False).pvalue

def load_mw(g):
    f = h5py.File(DS + ('MovementWindow_IR_end_4s.mat' if g == 'IR' else 'MovementWindow_IE_T2_end_4s.mat'), 'r')
    d = {k: np.array(f[k]).T for k in ['specG', 'specM', 'specE', 'GE', 'valid']}
    d['valid'] = d['valid'].astype(bool); d['foi'] = np.array(f['foi']).ravel(); d['subjects'] = h5cellstr(f, 'subjects'); return d

def raw_times(g):
    sfx = 'IR' if g == 'IR' else 'IE_T2'
    G = sio.loadmat(DS + f'GraspERD_Times_{sfx}.mat', squeeze_me=True)['LastGraspBeforeEntry']
    X = sio.loadmat(DS + f'ExitERS_Times_{sfx}.mat', squeeze_me=True)['ValidExitTimes']
    nS = G.shape[0]
    order = (0, 1, 2, 3) if G.ndim == 4 else (0, 1, 2)          # MATLAB [s sc rep pt] or [s rep pt] -> slot order: pt fastest
    return G.reshape(nS, -1), X.reshape(nS, -1)                  # C order: last index (point) fastest = slot order

for g in ['IR', 'IE']:
    d = load_mw(g); G, X = raw_times(g); GE = X - G
    use = d['valid'] & (d['GE'] >= 5); suc = success_mask(d['subjects']) if g == 'IR' else np.ones_like(use)
    used = use & suc
    both = ~np.isnan(GE)
    print(f'\n===================== {g} =====================')
    print(f'GE in saved .mat equals raw exit - grasp: {np.allclose(np.nan_to_num(d["GE"], nan=-999), np.nan_to_num(GE, nan=-999))}')
    print('--- check 4')
    gap = GE[used] - 5                      # movement starts exit-4.5, grasp window ends grasp+0.5
    print(f'used points {used.sum()}: nominal gap grasp window -> movement window: min {gap.min():.3f} s, median {np.median(gap):.2f} s, gap < 0.2 s: {(gap < 0.2).sum()} points')
    print(f'movement window ends exactly where the exit window starts (gap 0 s, by definition, all points)')
    for lab_, m in [('successful' if g == 'IR' else 'all', both & suc), ('all reps', both)]:
        print(f'[{lab_}] points with grasp and exit times {m.sum()}: GE<5 (grasp window would overlap movement) {(GE[m] < 5).sum()}; GE<4.5 (grasp event inside movement window) {(GE[m] < 4.5).sum()}; GE<1 (grasp and exit windows overlap) {(GE[m] < 1).sum()}; GE<=0 {(GE[m] <= 0).sum()}')
    print('--- check 5')
    m = both & suc
    print(f'from raw event matrices: {m.sum()} points with both times; of these GE>=5: {(m & (GE >= 5)).sum()}, GE<5: {(m & (GE < 5)).sum()}')
    print(f'with all three spectra (valid): {(d["valid"] & suc).sum()}; used (valid, GE>=5): {used.sum()}; dropped too short among valid: {(d["valid"] & suc & (d["GE"] < 5)).sum()}')
    print(f'lost for missing window although times exist: GE>=5 {(m & (GE >= 5) & ~d["valid"]).sum()}, GE<5 {(m & (GE < 5) & ~d["valid"]).sum()}; valid without times {(d["valid"] & suc & ~both).sum()}')
    print('per subject used:', dict(zip(d['subjects'], used.sum(1).tolist())))
    if g == 'IR':
        rows = list(csv.reader(open(ROOT + 'last3_successful_residents.csv', encoding='utf-8')))
        cells = {(r[0].strip(), k): r[k + 1].strip() for r in rows[1:] for k in range(6)}
        nr = [k for k, v in cells.items() if v.startswith('NR') or v == '']
        cnt = {}; marks = {}; bad = []
        for k, v in cells.items():
            for ch in re.sub(r'[0-9NR\- ]', '', v): marks[ch] = marks.get(ch, 0) + 1
            if k in nr: continue
            reps = [int(x) for x in re.sub(r'[^0-9\-]', '', v).split('-') if x]
            cnt[len(reps)] = cnt.get(len(reps), 0) + 1
            if any(x < 1 or x > 10 for x in reps) or len(set(reps)) != len(reps): bad.append((k, v))
        print(f'CSV: {len(rows)-1} residents, same set as the data: {sorted(r[0].strip() for r in rows[1:]) == sorted(d["subjects"])}; {len(cells)} cells, NR {len(nr)}, successful reps per cell {cnt}, out of range/duplicated {bad}, symbols {marks}')
        print('NR cells with any used point:', sum(used[d['subjects'].index(s), k * 40:(k + 1) * 40].any() for s, k in nr))
        print('non-NR cells with no used point:', [f'{s} Sc{k+1} ({v})' for (s, k), v in cells.items() if (s, k) not in nr and not used[d['subjects'].index(s), k * 40:(k + 1) * 40].any()])

    print('--- check 6: ROI modulation, script rule (dB per point, then mean) vs ratio of mean powers (mean power per scene, then dB)')
    foi = d['foi']; MOTOR = [15, 20, 10, 13, 19, 9]
    bl = {'alpha': (foi >= 8) & (foi < 15), 'beta': (foi >= 15) & (foi < 25.01)}
    P = {w: np.stack([np.nanmean(d[w][:, :, :, bl[b]], axis=3) for b in bl], axis=3) for w in ['specG', 'specM', 'specE']}   # s x slot x roi x band
    slot = np.arange(used.shape[1]); scene = slot // 40 if g == 'IR' else slot * 0; rep = (slot // 4) % 10 + 1 if g == 'IR' else slot // 4 + 1
    cells_ = [(f'Sc{k+1}', scene == k) for k in range(6)] if g == 'IR' else [('all20', rep > 0), ('first3', rep <= 3), ('last3', rep >= 18)]
    nS = used.shape[0]
    out = {}
    for rule in ['logs', 'ratio']:
        R = np.full((nS, len(cells_), 2, 2, 2), np.nan)                                 # s x cell x roi x band x ref
        for k, ref in enumerate(['specG', 'specE']):
            for c, (_, mc) in enumerate(cells_):
                for s in range(nS):
                    q = used[s] & mc
                    if not q.any(): continue
                    if rule == 'logs': R[s, c, :, :, k] = np.nanmean(10 * np.log10(P['specM'][s, q] / P[ref][s, q]), 0)
                    else: R[s, c, :, :, k] = 10 * np.log10(np.nanmean(P['specM'][s, q], 0) / np.nanmean(P[ref][s, q], 0))
        pv = np.full(R.shape[1:], np.nan)
        for i in np.ndindex(pv.shape):
            v = R[(slice(None),) + i]; v = v[~np.isnan(v)]
            if len(v) >= 6: pv[i] = signrank(v)
        out[rule] = (np.nanmean(R, 0), holm(pv).reshape(pv.shape), R)
    n_tests = np.sum(~np.isnan(out['logs'][1]))
    for rule in ['logs', 'ratio']:
        mu, hp, _ = out[rule]
        print(f'  {rule:5s}: {n_tests} tests | vs grasp positive cells {(mu[..., 0] > 0).sum()}/{mu[..., 0].size}, range {mu[..., 0].min():.2f}..{mu[..., 0].max():.2f} dB | vs exit range {mu[..., 1].min():.2f}..{mu[..., 1].max():.2f} dB | Holm<.05:',
              [f'{["Motor","Frontal"][r]} {["alpha","beta"][b]} {cells_[c][0]} vs {["grasp","exit"][k]} {mu[c,r,b,k]:.2f}dB p={hp[c,r,b,k]:.3f}' for c, r, b, k in np.argwhere(hp < .05)])
    print(f'  max |difference| between the two rules in any cell mean: {np.abs(out["logs"][0] - out["ratio"][0]).max():.2f} dB')
    np.savez(OUT + f'check6_{g}.npz', per_subject_logs=out['logs'][2], per_subject_ratio=out['ratio'][2], subjects=d['subjects'])
