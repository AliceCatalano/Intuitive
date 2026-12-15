"""Shared helpers for the read-only audit. Nothing here writes outside checks/."""
import numpy as np, h5py, scipy.io as sio

ROOT = '/home/acatalano/Desktop/Intuitive/'
DS = ROOT + 'DataStructures/'
OUT = ROOT + 'checks/out/'
BANDS = {'Theta': (4, 8), 'Alpha': (8, 15), 'Beta': (15, 25.01)}
GROUPS = {
    'IR': dict(dir=ROOT + 'IR_Task/ERDS_avgref/', norm='IR_norm_grasp.mat', var='IR_norm_grasp', ft='%s_IR_graspERD_FT.mat', slots=240),
    'IE': dict(dir=ROOT + 'IE_Task/Task2/', norm='Task2_norm_grasp_allExp.mat', var='Task2_norm_grasp_allExp', ft='%s_Task2_graspERD_FT.mat', slots=80),
}

def h5str(f, ref):
    return ''.join(chr(int(c)) for c in np.array(f[ref]).ravel())

def h5cellstr(f, name):
    return [h5str(f, r) for r in np.array(f[name]).ravel()]

def chanlocs():
    p = ROOT + 'IR06_EO_downS_filt.set'
    try:
        S = sio.loadmat(p, squeeze_me=True, struct_as_record=False)
        cl = S['EEG'].chanlocs if 'EEG' in S else S['chanlocs']
        lab = [str(c.labels) for c in cl]
        xyz = np.array([[c.X, c.Y, c.Z] for c in cl], float)
    except NotImplementedError:
        f = h5py.File(p, 'r')
        g = f['EEG']['chanlocs'] if 'EEG' in f else f['chanlocs']
        lab = [h5str(f, r) for r in g['labels'][:, 0]]
        xyz = np.array([[np.array(f[g[k][i, 0]]).ravel()[0] for k in 'XYZ'] for i in range(len(lab))])
    return lab, xyz

def mround(x):
    """MATLAB round: half away from zero"""
    x = np.asarray(x, float)
    return np.sign(x) * np.floor(np.abs(x) + 0.5 + 1e-9)

def ft_freqs(nsamp, fs, foi):
    """actual frequency axis of ft_freqanalysis mtmconvol with cfg.pad='nextpow2' (ft_specest_mtmconvol.m)"""
    N = int(2 ** np.ceil(np.log2(nsamp)))
    boi = np.floor(np.asarray(foi) / (fs / N) + 0.5).astype(int)     # MATLAB round (half away from zero)
    return boi * fs / N, N

def mtmconvol(x, time, fs, foi, toi, winlen=0.2):
    """power [chan x freq x time] of ONE trial, same numbers as FieldTrip mtmconvol, hann, demeaned trial"""
    n = x.shape[1]
    freqs, _ = ft_freqs(n, fs, foi)
    nw = int(round(winlen * fs))
    tap = 0.5 * (1 - np.cos(2 * np.pi * np.arange(nw) / (nw - 1)))          # cfg.taper = hann -> window('hann'): symmetric, zero end points
    tap /= np.linalg.norm(tap)
    ang = (np.arange(nw) - (nw - 1) / 2)[:, None] * (2 * np.pi / fs) * freqs[None, :]
    W = tap[:, None] * np.exp(1j * ang)                                  # [nw x freq]
    x = x - x.mean(axis=1, keepdims=True)
    tu = np.unique(mround(np.round(np.asarray(toi), 6) * fs) / fs)
    boi = mround(tu * fs - mround(time[0] * fs)).astype(int) + 1      # 1-based sample of each time point
    P = np.full((x.shape[0], len(freqs), len(tu)), np.nan)
    ok = (boi >= nw / 2) & (boi < n - nw / 2)
    j = boi[ok] - 1
    idx = j[:, None] + nw // 2 - np.arange(nw)[None, :]                      # sample x[j + nw/2 - i] goes with weight i
    seg = x[:, idx]                                                          # [chan x time x nw]
    Y = np.einsum('ctk,kf->cft', seg, W, optimize=True) * np.sqrt(2 / nw)
    P[:, :, ok] = np.abs(Y) ** 2
    return P
