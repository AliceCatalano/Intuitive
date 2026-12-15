% Recomputes the grasp TFR (same cfg as Task_Res_TFR_claude.m / Task2_fft_Exp.m), checks it equals the saved normalised TFR,
% and saves m_grasp per subject. Reads only; writes checks_matlab/m_grasp.csv.
clear; close all; clc;
restoredefaultpath;
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;
ROOT = '/home/acatalano/Desktop/Intuitive/';
OUT  = [ROOT 'checks_matlab/'];
EEGref    = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', ROOT);
refLabels = {EEGref.chanlocs.labels}';
res = table();

for g = 1:2
    if g == 1
        group = 'IR';  base = [ROOT 'IR_Task/ERDS_avgref/'];  sfx = '_IR_graspERD_FT.mat';
        S = load([base 'IR_norm_grasp.mat']);               saved = S.IR_norm_grasp;
    else
        group = 'IE';  base = [ROOT 'IE_Task/Task2/'];       sfx = '_Task2_graspERD_FT.mat';
        S = load([base 'Task2_norm_grasp_allExp.mat']);      saved = S.Task2_norm_grasp_allExp;
    end
    subjects = S.subjects;
    for i = 1:numel(subjects)
        D = load([base subjects{i} sfx]);
        cfg            = [];
        cfg.output     = 'pow';
        cfg.taper      = 'hann';
        cfg.pad        = 'nextpow2';
        cfg.foi        = 2:0.5:40;
        cfg.method     = 'mtmconvol';
        cfg.t_ftimwin  = 0.2 * ones(size(cfg.foi));
        cfg.toi        = -0.8:0.05:1.5;
        cfg.keeptrials = 'yes';
        cfg.channel    = 'EEG';
        T = ft_freqanalysis(cfg, D.data);
        [~, ro] = ismember(refLabels, T.label);
        P = T.powspctrm(:, ro, :, :);
        m = mean(P, [1 2 3 4], 'omitnan');
        Pn = (P - m) ./ m;
        Q  = saved{i}.powspctrm;
        sameSize = isequal(size(Pn), size(Q));
        d99 = NaN;  dmax = NaN;  nanDiff = NaN;
        if sameSize
            d = abs(Pn(:) - Q(:));
            nanDiff = nnz(isnan(Pn(:)) ~= isnan(Q(:)));
            d = d(~isnan(d));
            dmax = max(d);
            d = sort(d);
            d99 = d(ceil(0.999 * numel(d)));
        end
        fprintf('%s  m_grasp %.6f | same size %d | max diff %.2g | 99.9 pct %.2g | NaN mismatch %d\n', subjects{i}, m, sameSize, dmax, d99, nanDiff);
        res = [res; table({group}, subjects(i), m, sameSize, dmax, d99, nanDiff, 'VariableNames', ...
            {'group', 'subject', 'm_grasp', 'same_size', 'max_diff', 'p999_diff', 'nan_mismatch'})]; %#ok<AGROW>
        clear P Pn Q T D
    end
    clear S saved
end
writetable(res, [OUT 'm_grasp.csv']);
