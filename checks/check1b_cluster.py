"""Check 1b: replica of the FieldTrip cluster test; (i) validate on the saved results, (ii) grasp re-normalised by the shared m."""
from common import *
from subjvals import load_topo, values
from scipy.stats import t as tdist
from scipy.sparse.csgraph import connected_components

lab, xyz = chanlocs()
D = np.linalg.norm(xyz[:, None] - xyz[None], axis=2)
A = (D < 1) & ~np.eye(32, dtype=bool)                       # cfg.method distance, neighbourdist 1
print('neighbours per channel: min %d, median %d, max %d (distance unit: head radius ~ %.2f)' % (A.sum(1).min(), np.median(A.sum(1)), A.sum(1).max(), np.linalg.norm(xyz, axis=1).mean()))

def tvals(diff):                                            # diff [perm x subj x chan]
    n = diff.shape[1]
    return diff.mean(1) / (diff.std(1, ddof=1) / np.sqrt(n))

def clusters(mask):
    m = mask.copy()
    while True:                                             # minnbchan = 2 (findcluster.m)
        rm = m & ((A[:, m].sum(1)) < 2)
        if not rm.any(): break
        m[rm] = False
    idx = np.where(m)[0]
    if not len(idx): return []
    _, comp = connected_components(A[np.ix_(idx, idx)], directed=False)
    return [idx[comp == k] for k in range(comp.max() + 1)]

def cluster_test(diff, nperm, seed=1):
    n = diff.shape[0]; crit = tdist.ppf(0.975, n - 1)
    rng = np.random.default_rng(seed)
    if nperm >= 2 ** n:                                     # every sign flip
        S = 1 - 2 * ((np.arange(2 ** n)[:, None] >> np.arange(n)) & 1)
    else:
        S = rng.choice([-1, 1], size=(nperm, n))
    obs = tvals(diff[None])[0]
    T = np.concatenate([tvals(S[i:i + 2000][:, :, None] * diff[None]) for i in range(0, len(S), 2000)])
    maxpos = np.zeros(len(T)); maxneg = np.zeros(len(T))
    for i, tv in enumerate(T):
        for c in clusters(tv > crit): maxpos[i] = max(maxpos[i], tv[c].sum())
        for c in clusters(tv < -crit): maxneg[i] = min(maxneg[i], tv[c].sum())
    out = []
    for sign, mx, mask in [(1, maxpos, obs > crit), (-1, maxneg, obs < -crit)]:
        for c in clusters(mask):
            st = obs[c].sum()
            p = (np.sum(mx > st) + 1) / (len(T) + 1) if sign > 0 else (np.sum(mx < st) + 1) / (len(T) + 1)
            out.append((sign, len(c), float(st), float(p), [lab[j] for j in c]))
    return obs, out

def fmt(cl):
    if not cl: return 'no cluster'
    cl = sorted(cl, key=lambda c: c[3])
    return ' ; '.join(f"{'+' if c[0] > 0 else '-'}{c[1]}ch p={c[3]:.4f}" for c in cl[:2])

import scipy.io as sio
rows = []
for g, name in [('IR', 'Res'), ('IE', 'Exp')]:
    d = load_topo(g)
    V, use = values(g, d)
    M = sio.loadmat(DS + f'{name}_Cluster_MoveGraspExit.mat', squeeze_me=True, struct_as_record=False)
    keep = ~np.isnan(V[:, 0, 0]).any(1)
    mg = {r.split(',')[1]: float(r.split(',')[2]) for r in open(OUT + 'check1_m.csv').read().splitlines()[1:] if r.startswith(g + ',')}
    fac = np.array([mg[s] / d['mConst'][i] for i, s in enumerate(d['subjects'])])
    chG_new = (d['chG'].astype(float) + 1) * fac[:, None, None, None] - 1       # (p - m_shared) / m_shared
    Vn, _ = values(g, d, chG_new)
    print(f'\n===== {g}: n = {keep.sum()}, {use.sum()} points; max |saved tmap - replica| below =====')
    np.savez(OUT + f'check1_values_{g}.npz', V_original=V, V_grasp_renormalised=Vn, subjects=d['subjects'])
    for ci, (cname, other) in enumerate([('Movement vs Grasp', 0), ('Movement vs Exit', 2)]):
        for b, band in enumerate(['Theta', 'Alpha', 'Beta']):
            diff = V[keep, 1, :, b] - V[keep, other, :, b]
            obs, cl = cluster_test(diff, 100000 if g == 'IR' else 2 ** 10)
            err = np.abs(obs - M['tmap'][ci, b]).max()
            st = getattr(getattr(M['Results'], f'c{ci+1}'), band)
            ftp = [float(c.prob) for k in ['posclusters', 'negclusters'] for c in np.atleast_1d(getattr(st, k, [])) if hasattr(c, 'prob')]
            ct = str(getattr(st.cfg, 'correcttail', 'n/a'))
            line = f'{cname:18s} {band:5s} | saved p {min(ftp) if ftp else "none"!s:8s} (correcttail={ct}) | replica err {err:.1e}: {fmt(cl)}'
            if other == 0:
                obs2, cl2 = cluster_test(Vn[keep, 1, :, b] - Vn[keep, 0, :, b], 100000 if g == 'IR' else 2 ** 10)
                line += f' || GRASP RE-NORMALISED: {fmt(cl2)} (t {obs2.min():.2f}..{obs2.max():.2f}, was {obs.min():.2f}..{obs.max():.2f})'
                rows.append((g, band, cl, cl2))
            print(line, flush=True)
            if cl: print('        channels:', ' | '.join(','.join(c[4]) for c in cl if c[3] < 0.05))
with open(OUT + 'check1_clusters_renormalised.csv', 'w') as fo:
    fo.write('group,band,version,sign,n_channels,cluster_stat,p_one_tail,p_two_tailed,channels\n')
    for g, band, old, new in rows:
        for ver, cl in [('original', old), ('shared_m', new)]:
            for c in cl: fo.write(f'{g},{band},{ver},{c[0]},{c[1]},{c[2]:.3f},{c[3]:.4f},{min(1, 2*c[3]):.4f},{" ".join(c[4])}\n')
