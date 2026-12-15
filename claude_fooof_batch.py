# Batch FOOOF: reads spectra (one per row) from a CSV, writes exponent, offset, r2 per row. Called from MATLAB (claude_fooof_batch.m).
import sys, warnings
import numpy as np
warnings.filterwarnings('ignore')
from fooof import FOOOF
fin, fout, lo, hi = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
D = np.loadtxt(fin, delimiter=',', ndmin=2)
f = D[0]; S = D[1:]
out = np.full((S.shape[0], 3), np.nan)
for i, sp in enumerate(S):
    try:
        fm = FOOOF(peak_width_limits=[1, 12], max_n_peaks=4, min_peak_height=0.05, peak_threshold=2.0, aperiodic_mode='fixed', verbose=False)
        fm.fit(f, sp, [lo, hi])
        out[i] = [fm.aperiodic_params_[1], fm.aperiodic_params_[0], fm.r_squared_]
    except Exception:
        pass
np.savetxt(fout, out, delimiter=',')
