# Same FOOOF settings as claude_fooof_batch.py; writes 1 if a peak with centre 4-8 Hz is found, else 0. Called from MATLAB.
import sys, warnings
import numpy as np
warnings.filterwarnings('ignore')
from fooof import FOOOF
fin, fout, lo, hi = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
D = np.loadtxt(fin, delimiter=',', ndmin=2)
f = D[0]; S = D[1:]
out = np.full(S.shape[0], np.nan)
for i, sp in enumerate(S):
    fm = FOOOF(peak_width_limits=[1, 12], max_n_peaks=4, min_peak_height=0.05, peak_threshold=2.0, aperiodic_mode='fixed', verbose=False)
    fm.fit(f, sp, [lo, hi])
    P = np.atleast_2d(fm.peak_params_)
    out[i] = float(any(4 <= p[0] < 8 for p in P))
np.savetxt(fout, out)
