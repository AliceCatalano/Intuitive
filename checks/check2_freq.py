"""Check 2: frequency axes, bins per band, spectral smoothing of the 0.2 s Hann window, FOOOF theta peaks."""
import warnings; warnings.filterwarnings('ignore')
from common import *
import fooof
from fooof import FOOOF
fs = 250; FOI = np.arange(2, 40.01, .5)
print('--- actual frequency axes (cfg.pad = nextpow2)')
for name, dur in [('grasp saved TFR, epoch -0.8..1.496', 575), ('exit epoch -0.7..0.7', 350), ('movement epoch -4.7..0.7', 1350)]:
    f, N = ft_freqs(dur, fs, FOI)
    cnt = {b: int(((f >= lo) & (f < hi)).sum()) for b, (lo, hi) in BANDS.items()}
    print(f'{name:36s} {dur:5d} samples -> pad {N:4d}, grid {fs/N:.3f} Hz, {len(f)} freqs, max |actual-nominal| {np.abs(f-FOI).max():.3f} Hz, bins {cnt}, first {np.round(f[:5],3)}')
print('nominal foi bins (movement-window scripts):', {b: int(((FOI >= lo) & (FOI < hi)).sum()) for b, (lo, hi) in BANDS.items()})

print('\n--- response of the 0.2 s Hann window (50 samples, symmetric)')
w = 0.5 * (1 - np.cos(2 * np.pi * np.arange(50) / 49)); n = np.arange(50)
H = lambda d: np.abs(np.exp(-2j * np.pi * np.outer(d, n) / fs) @ w) ** 2 / w.sum() ** 2
d = np.arange(0, 20, .01); h = H(d)
half = d[np.argmax(h < .5)]; null = d[np.argmax(h < 1e-4)]
enbw = fs * (w ** 2).sum() / w.sum() ** 2
print(f'-3 dB full width {2*half:.1f} Hz, first zero at +/-{null:.1f} Hz, equivalent noise bandwidth {enbw:.1f} Hz, 1/T = 5.0 Hz')
print('response to a pure oscillation: band mean of the analysis bins, relative to the strongest band (grid of the grasp TFR)')
f, _ = ft_freqs(575, fs, FOI)
for f0 in [6, 10, 12, 20]:
    r = H(f - f0) + H(f + f0)
    v = {b: r[(f >= lo) & (f < hi)].mean() for b, (lo, hi) in BANDS.items()}
    print(f'  {f0:2d} Hz  ' + '  '.join(f'{b} {v[b]/max(v.values()):.2f}' for b in v))
print('share of each analysis band\'s power coming from each true range (assumed input spectrum 1-45 Hz):')
f0 = np.arange(1, 45, .05)
src = {'<4': (1, 4), '4-8': (4, 8), '8-15': (8, 15), '15-25': (15, 25), '>25': (25, 45)}
R = H(np.subtract.outer(f, f0).ravel()).reshape(len(f), len(f0)) + H(np.add.outer(f, f0).ravel()).reshape(len(f), len(f0))
for slope in [0, 1, 1.5]:
    S = f0 ** -float(slope)
    for b, (lo, hi) in BANDS.items():
        c = R[(f >= lo) & (f < hi)].mean(0) * S
        print(f'  input 1/f^{slope}: {b:5s} <- ' + '  '.join(f'{k} {100*c[(f0>=a)&(f0<z)].sum()/c.sum():3.0f}%' for k, (a, z) in src.items()))

print('\n--- FOOOF refit of the saved Welch spectra of claude_ThetaAperiodic.m (fooof %s, same settings)' % fooof.__version__)
nom = np.arange(2, 40.01, .5)
print('Welch: 2 s Hann (equivalent noise bandwidth 0.75 Hz), 0.5 Hz grid; points inside FIT_RANGE 3-35 below 8 Hz:',
      int(((nom >= 3) & (nom < 8)).sum()), '| inside theta 4-8:', int(((nom >= 4) & (nom < 8)).sum()))
for g in ['IR', 'IE']:
    T = h5py.File(DS + f'ThetaAperiodic_{g}_spectra.mat', 'r'); spec = np.array(T['specW']).transpose().astype(float)
    W = h5py.File(DS + ('MovementWindow_IR_end_4s.mat' if g == 'IR' else 'MovementWindow_IE_T2_end_4s.mat'), 'r')
    valid = np.array(W['valid']).T.astype(bool); GE = np.array(W['GE']).T
    use = valid & (GE >= 5) & ~np.isnan(spec[:, :, 0, 0])
    slot = np.arange(spec.shape[1])
    sc = slot // 40 if g == 'IR' else slot * 0; rp = (slot // 4) % 10 if g == 'IR' else slot // 4
    res = {0: [], 1: []}; r2 = []; thetaw = []; per = {}
    for s in range(spec.shape[0]):
        for a in np.unique(sc):
            for b in np.unique(rp):
                m = use[s] & (sc == a) & (rp == b)
                if m.sum() < 2: continue
                for r in range(2):
                    fm = FOOOF(peak_width_limits=[1, 12], max_n_peaks=4, min_peak_height=0.05, peak_threshold=2.0, aperiodic_mode='fixed', verbose=False)
                    fm.fit(nom, spec[s, m, r].mean(0), [3, 35]); r2.append(fm.r_squared_)
                    P = np.atleast_2d(fm.peak_params_)
                    th = [p for p in P if 4 <= p[0] < 8]
                    res[r].append(bool(th)); per.setdefault((s, r), []).append(bool(th))
                    thetaw += [p[2] for p in th]
    print(f'{g}: {len(res[0])} repetitions, median R2 {np.median(r2):.3f}')
    for r, roi in enumerate(['Motor', 'Frontal']):
        frac = [np.mean(v) for (s, rr), v in per.items() if rr == r]
        print(f'   {roi:7s}: theta peak (centre 4-8 Hz) found in {sum(res[r])} of {len(res[r])} repetitions ({100*np.mean(res[r]):.0f}%); per person: median {100*np.median(frac):.0f}%, range {100*min(frac):.0f}-{100*max(frac):.0f}%')
    if thetaw: print(f'   theta peak width: median {np.median(thetaw):.2f} Hz, {100*np.mean(np.array(thetaw) > 4):.0f}% wider than the 4 Hz theta band')
