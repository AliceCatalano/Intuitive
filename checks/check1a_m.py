"""Check 1a: rebuild the grasp TFR from <subj>_graspERD_FT.mat, verify it equals the saved normalised TFR, get m_grasp;
compare with the exit/movement m saved in Topo_TFR."""
from common import *
FOI = np.arange(2, 40.01, 0.5); TOI = np.arange(-0.8, 1.5001, 0.05)
lab_ref, _ = chanlocs()
rows = []
for g, c in GROUPS.items():
    f = h5py.File(c['dir'] + c['norm'], 'r')
    subs = h5cellstr(f, 'subjects'); refs = np.array(f[c['var']]).ravel()
    for s, sub in enumerate(subs):
        d = sio.loadmat(c['dir'] + c['ft'] % sub, squeeze_me=True, struct_as_record=False)['data']
        lab = [str(l) for l in np.ravel(d.label)]; ro = [lab.index(l) for l in lab_ref]
        P = []
        for tr, t in zip(d.trial, d.time):
            if np.isnan(tr).all(): P.append(None); continue
            P.append(mtmconvol(tr[ro], t, d.fsample, FOI, np.array(f[refs[s]]['time']).ravel()).astype(np.float32))      # the saved time axis
        shp = next(p for p in P if p is not None).shape
        P = np.stack([p if p is not None else np.full(shp, np.nan, np.float32) for p in P])   # slot x chan x freq x time
        m = np.nanmean(P, dtype=np.float64)
        saved = np.array(f[refs[s]]['powspctrm']).transpose(3, 2, 1, 0)
        mine = (P - m) / m
        both = ~np.isnan(saved) & ~np.isnan(mine)
        d_ = np.abs(saved[both] - mine[both]) / (np.abs(saved[both]) + 1)
        maxdiff = float(np.percentile(d_, 99.9)); within = float((d_ < 1e-3).mean())
        ratio_saved = float(np.median(P[both] / (saved[both] + 1)))           # = m used for the saved file if the rebuild is right
        nanmis = int((np.isnan(saved) != np.isnan(mine)).sum())
        me = float(np.array(h5py.File(DS + f'Topo_TFR/Topo_TFR_{g}_{sub}.mat', 'r')['m']).ravel()[0])
        rows.append((g, sub, m, me, m / me, maxdiff, nanmis, within, ratio_saved))
        print(f'{g} {sub}: m_grasp {m:8.4f}  m_exit/move {me:8.4f}  ratio {m/me:6.3f} | rebuild: {100*within:.2f}% of values within 0.1%, 99.9th pct diff {maxdiff:.1e}, m recovered from saved file {ratio_saved:.4f}, NaN mismatches {nanmis}', flush=True)
with open(OUT + 'check1_m.csv', 'w') as fo:
    fo.write('group,subject,m_grasp,m_exit_move,ratio,rebuild_p999_diff,nan_mismatch,frac_within_0.1pct,m_from_saved\n')
    for r in rows: fo.write(','.join(str(v) for v in r) + '\n')
for g in GROUPS:
    r = np.array([x[4] for x in rows if x[0] == g])
    print(f'{g}: ratio mean {r.mean():.3f}  median {np.median(r):.3f}  range {r.min():.3f}-{r.max():.3f}  (>1 in {(r>1).sum()} of {len(r)})')
