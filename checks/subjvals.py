"""Subject x window x channel x band values, built exactly as the cluster scripts do (from Topo_norm_<g>.mat)."""
from common import *
import csv

def success_mask(subjects):
    rows = list(csv.reader(open(ROOT + 'last3_successful_residents.csv', encoding='utf-8')))[1:]
    slot = np.arange(240); sc = slot // 40; rep = (slot // 4) % 10 + 1
    M = np.zeros((len(subjects), 240), bool)
    for r in rows:
        if r[0].strip() not in subjects: continue
        i = subjects.index(r[0].strip())
        for s in range(6):
            t = ''.join(ch for ch in r[s + 1] if ch.isdigit() or ch in '-NR')
            if not t or t == 'NR': continue
            M[i, (sc == s) & np.isin(rep, [int(x) for x in t.split('-')])] = True
    return M

def load_topo(g):
    f = h5py.File(DS + f'Topo_norm_{g}.mat', 'r')
    d = {k: np.array(f[k]).transpose() for k in ['chG', 'chM', 'chE', 'GE', 'valid']}     # back to MATLAB index order
    d['subjects'] = h5cellstr(f, 'subjects'); d['mConst'] = np.array(f['mConst']).ravel()
    d['valid'] = d['valid'].astype(bool)
    return d

def values(g, d, chG=None):
    chG = d['chG'] if chG is None else chG
    nS = len(d['subjects']); use = d['valid'] & (d['GE'] >= 5)
    if g == 'IR': use &= success_mask(d['subjects'])
    scene = np.arange(use.shape[1]) // 40 if g == 'IR' else np.zeros(use.shape[1], int)
    V = np.full((nS, 3, 32, 3), np.nan)
    for s in range(nS):
        for w, X in enumerate([chG, d['chM'], d['chE']]):
            per = [np.nanmean(X[s, use[s] & (scene == sc)].astype(float), axis=0) for sc in np.unique(scene) if (use[s] & (scene == sc)).any()]
            if per: V[s, w] = np.nanmean(per, axis=0)
    return V, use
