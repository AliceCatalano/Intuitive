"""Check 7: residents' practice slopes (model C of claude_BrainBehaviour_mixed.m) with SE, 1 vs 2 component mixture, heterogeneity."""
import warnings; warnings.filterwarnings('ignore')
from common import *
from check456lib import load_mw
import scipy.io as sio
from scipy.stats import chi2
from sklearn.mixture import GaussianMixture

d = load_mw('IR'); subs = d['subjects']; nS = len(subs); foi = d['foi']
use = d['valid'] & (d['GE'] >= 5)
ROI = ['Motor', 'Frontal']; BL = {'Alpha': (foi >= 8) & (foi < 15), 'Beta': (foi >= 15) & (foi < 25.01)}
P = {w: np.stack([d[w][:, :, :, m].astype(float).mean(3) for m in BL.values()], 3) for w in ['specG', 'specM', 'specE']}
MOD = [10 * np.log10(P['specM'] / P['specG']), 10 * np.log10(P['specM'] / P['specE'])]
slot = np.arange(240); sc = slot // 40; rep = (slot // 4) % 10
Y = np.full((nS, 6, 10, 2, 2, 2), np.nan)                                   # s, scene, rep, roi, band, ref
for s in range(nS):
    for a in range(6):
        for r in range(10):
            m = np.where((sc == a) & (rep == r) & use[s])[0]
            if len(m) >= 2:
                for k in range(2): Y[s, a, r, :, :, k] = MOD[k][s, m].mean(0)
Time = np.full((nS, 6, 10), np.nan)
for g in sio.loadmat(DS + 'performanceStruct_IR_updated.mat', squeeze_me=True, struct_as_record=False)['GlobalData']:
    name = g.ID.split('_')[0]
    if name not in subs: continue
    for q in np.atleast_1d(g.Scenarios):
        for t in np.atleast_1d(q.Trials):
            if t.TrialID <= 10 and np.size(t.Time): Time[subs.index(name), q.ScenarioID - 1, t.TrialID - 1] = t.Time
row = ~np.isnan(Time) & ~np.isnan(Y).all(axis=(3, 4, 5))
I = np.argwhere(row); print(f'rows: {len(I)} repetitions from {len(set(I[:,0]))} residents (deck: 616 from 21)')
zrep = np.zeros(len(I))
for s, a in {(i[0], i[1]) for i in I}:
    q = (I[:, 0] == s) & (I[:, 1] == a); zrep[q] = I[q, 2] - I[q, 2].mean()

out = ['subject,roi,band,reference,n_reps,n_scenes,slope_dB_per_rep,se']
summ = []
rng = np.random.default_rng(1)

def aic12(x, cov):
    X = x[:, None]; fl = (0.2 * x.std()) ** 2
    g1 = GaussianMixture(1, reg_covar=1e-8).fit(X)
    g2 = GaussianMixture(2, covariance_type=cov, n_init=30, random_state=0, reg_covar=fl).fit(X)
    return g1.aic(X), g2.aic(X), g1.bic(X), g2.bic(X), g2

# false-positive rate of "AIC prefers 2 components" for 21 values from ONE normal distribution
fp = {}
for cov in ['tied', 'full']:
    hits = 0
    for _ in range(300):
        a1, a2, *_r = aic12(rng.standard_normal(21), cov); hits += a2 < a1
    fp[cov] = hits / 300
print(f'calibration: from a single normal (n = 21) AIC picks 2 components in {100*fp["tied"]:.0f}% of cases (equal variances), {100*fp["full"]:.0f}% (free variances)')

for r in range(2):
    for b, bn in enumerate(BL):
        for k, ref in enumerate(['grasp', 'exit']):
            y = Y[I[:, 0], I[:, 1], I[:, 2], r, b, k]; ok = ~np.isnan(y)
            sl = np.full(nS, np.nan); se = np.full(nS, np.nan)
            for s in range(nS):
                q = ok & (I[:, 0] == s)
                if q.sum() < 5: continue
                yc = y[q].copy(); scq = I[q, 1]
                for u in np.unique(scq): yc[scq == u] -= yc[scq == u].mean()
                x = zrep[q]; sl[s] = x @ yc / (x @ x)
                df = q.sum() - len(np.unique(scq)) - 1
                se[s] = np.sqrt(((yc - sl[s] * x) ** 2).sum() / df / (x @ x))
                out.append(f'{subs[s]},{ROI[r]},{bn},{ref},{q.sum()},{len(np.unique(scq))},{sl[s]:.5f},{se[s]:.5f}')
            x, e = sl[~np.isnan(sl)], se[~np.isnan(sl)]
            w = 1 / e ** 2; mw = (w * x).sum() / w.sum(); Q = (w * (x - mw) ** 2).sum(); pQ = chi2.sf(Q, len(x) - 1)
            I2 = max(0, (Q - len(x) + 1) / Q)
            line = f'{ROI[r]:7s} {bn:5s} vs {ref:5s}: mean {x.mean():+.3f} SD {x.std(ddof=1):.3f} n+ {(x>0).sum()} n- {(x<0).sum()}, |slope|>1.96 SE: +{((x>1.96*e)).sum()} -{((x<-1.96*e)).sum()} | Q={Q:.1f} df={len(x)-1} p={pQ:.3f} I2={100*I2:.0f}%'
            for cov in ['tied', 'full']:
                a1, a2, b1, b2, g2 = aic12(x, cov)
                lab = g2.predict(x[:, None]); n_ = [int((lab == c).sum()) for c in range(2)]
                line += f'\n        {"equal" if cov=="tied" else "free "} var: AIC1 {a1:.1f} AIC2 {a2:.1f} (BIC {b1:.1f}/{b2:.1f}) -> {2 if a2 < a1 else 1} comp; 2-comp means {np.round(g2.means_.ravel(),3)} sizes {n_}'
            print(line)
open(OUT + 'check7_slopes.csv', 'w').write('\n'.join(out) + '\n')
print('pooled over the 8 outcomes: expected number of |z|>1.96 slopes by chance = %.1f of %d' % (0.05 * (len(out) - 1), len(out) - 1))
