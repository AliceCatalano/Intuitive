"""movement-window .mat loader shared by checks 6-8"""
from common import *

def load_mw(g):
    f = h5py.File(DS + ('MovementWindow_IR_end_4s.mat' if g == 'IR' else 'MovementWindow_IE_T2_end_4s.mat'), 'r')
    d = {k: np.array(f[k]).T for k in ['specG', 'specM', 'specE', 'GE', 'valid']}
    d['valid'] = d['valid'].astype(bool); d['foi'] = np.array(f['foi']).ravel(); d['subjects'] = h5cellstr(f, 'subjects'); return d

