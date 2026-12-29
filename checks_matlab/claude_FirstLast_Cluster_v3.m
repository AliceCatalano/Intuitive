% claude_FirstLast_Cluster_v3.m
% =====================================================================================================
% FIRST vs LAST repetition, cluster-based permutation test, RESIDENTS and EXPERTS (Task 2).
% Same data, windows and test settings as claude_Res_/claude_Exp_Cluster_MoveGraspExit_v2.m:
%   windows   grasp [grasp-0.5, grasp+0.5] | movement [exit-4.5, exit-0.5] | exit [exit-0.5, exit+0.5]
%   points    all repetitions (no success criterion); three windows valid and grasp -> exit >= 5 s
%   power     normalised band power per channel (Topo_norm_*.mat), grasp with the shared constant m
%   bands     Theta (low-frequency power) 4-8 | Alpha 8-15 | Beta 15-25 Hz
%   test      paired t, montecarlo, maxsum, clusteralpha 0.05, neighbours distance 0.8, >= 2 channels, two-sided
% Positive t = more power in the LAST repetition(s).
%
% RESIDENTS  A) whole session : earliest vs latest repetition with a used point (across scenarios)
%            B) each scenario : earliest vs latest repetition of that scenario (at least 2 repetitions)
% EXPERTS    C) first vs last repetition (1 vs 20)      D) first 3 vs last 3 repetitions
% Value of a repetition = mean over its used points.
%
% Output: checks_matlab/tableF_firstlast_clusters.csv , FirstLast_Cluster_v3.mat , figs/F_*.png
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath '/home/acatalano/Desktop/Intuitive';
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;

%% 1. SETTINGS
ROOT    = '/home/acatalano/Desktop/Intuitive/';
OUT     = [ROOT 'checks_matlab/'];
D       = [ROOT 'DataStructures/'];
fig_dir = [OUT 'figs/'];
if ~exist(fig_dir, 'dir'), mkdir(fig_dir); end
MIN_GE      = 5;        % s, minimum grasp -> exit
PERM_RES    = 10000;    % residents: random permutations
PERM_EXP    = 'all';    % experts: all 1024 (exact)
winNames    = {'Grasp', 'Movement', 'Exit'};

EEGref    = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', ROOT);
refLabels = {EEGref.chanlocs.labels}';
nCh       = numel(refLabels);
elec = [];
elec.label   = refLabels;
elec.chanpos = [[EEGref.chanlocs.X]' [EEGref.chanlocs.Y]' [EEGref.chanlocs.Z]'];
elec.elecpos = elec.chanpos;
cfg_n = [];  cfg_n.method = 'distance';  cfg_n.neighbourdist = 0.8;
cfg_n.elec = elec;
neighbours = ft_prepare_neighbours(cfg_n);

T = table();   Results = struct();

%% 2. RESIDENTS
[W, useP, subjects, bandNames] = load_group(D, OUT, 'IR', 'IR', MIN_GE);
nS = numel(subjects);   nB = numel(bandNames);
scOf  = ceil((1:240) / 40);
repId = ceil((1:240) / 4);              % 1..60 in session order

% families: 1 = whole session, 2..7 = scenarios 1..6
famName = [{'whole session'}, arrayfun(@(k) sprintf('scenario %d', k), 1:6, 'UniformOutput', false)];
for f = 1:7
    first = false(nS, 240);   last = false(nS, 240);
    for s = 1:nS
        pts = useP(s, :);
        if f > 1, pts = pts & scOf == f - 1; end
        reps = unique(repId(pts));
        if numel(reps) < 2, continue; end
        first(s, :) = pts & repId == reps(1);
        last(s, :)  = pts & repId == reps(end);
    end
    [T, Results] = run_family(T, Results, 'Residents', famName{f}, W, first, last, subjects, bandNames, ...
                              winNames, neighbours, elec, refLabels, PERM_RES);
end

%% 3. EXPERTS
[W, useP, subjects, bandNames] = load_group(D, OUT, 'IE', 'IE', MIN_GE);
nS = numel(subjects);
repId = ceil((1:80) / 4);               % 1..20
nAvg = [1 3];   eName = {'first vs last rep', 'first 3 vs last 3'};
for f = 1:2
    first = false(nS, 80);   last = false(nS, 80);
    for s = 1:nS
        reps = unique(repId(useP(s, :)));
        if numel(reps) < 2 * nAvg(f), continue; end
        first(s, :) = useP(s, :) & ismember(repId, reps(1:nAvg(f)));
        last(s, :)  = useP(s, :) & ismember(repId, reps(end - nAvg(f) + 1:end));
    end
    [T, Results] = run_family(T, Results, 'Experts', eName{f}, W, first, last, subjects, bandNames, ...
                              winNames, neighbours, elec, refLabels, PERM_EXP);
end

%% 4. TABLE
writetable(T, [OUT 'tableF_firstlast_clusters.csv']);
save([OUT 'FirstLast_Cluster_v3.mat'], 'Results', 'T', 'bandNames', 'winNames');
fprintf('\n=== ALL TESTS (p = smallest cluster p, two-sided; 1 = no cluster formed) ===\n');
disp(T);
fprintf('Tests with p < 0.05 (uncorrected for the number of tests):\n');
disp(T(T.p < 0.05, :));

%% 5. FIGURES
chl = EEGref.chanlocs;
% whole session and the two expert contrasts: rows = windows, columns = bands
one = {'Residents', 'whole session', 'F_res_session'; 'Experts', 'first vs last rep', 'F_exp_1v1'; ...
       'Experts', 'first 3 vs last 3', 'F_exp_3v3'};
for k = 1:size(one, 1)
    fig = figure('Color', 'w', 'Position', [50 50 1100 1000]);   colormap(fig, 'jet');
    for w = 1:3
        for b = 1:nB
            subplot(3, nB, (w - 1) * nB + b);
            draw_map(Results, one{k, 1}, one{k, 2}, w, b, chl);
            r = strcmp(T.group, one{k, 1}) & strcmp(T.contrast, one{k, 2}) & strcmp(T.window, winNames{w}) & strcmp(T.band, bandNames{b});
            title({sprintf('%s | %s', winNames{w}, bandNames{b}), sprintf('n = %d, p = %.3f', T.n(r), T.p(r))}, 'FontSize', 11);
        end
    end
    cb = colorbar('Position', [0.93 0.25 0.015 0.5]);   cb.Label.String = 't (last - first)';
    sgtitle(sprintf('%s: %s (black dots = cluster p < 0.05)', one{k, 1}, one{k, 2}), 'FontSize', 13);
    tidy(fig);
    exportgraphics(fig, [fig_dir one{k, 3} '.png'], 'Resolution', 200);
end
% residents per scenario: one figure per window, rows = bands, columns = scenarios
for w = 1:3
    fig = figure('Color', 'w', 'Position', [50 50 1700 850]);   colormap(fig, 'jet');
    for b = 1:nB
        for sc = 1:6
            subplot(nB, 6, (b - 1) * 6 + sc);
            draw_map(Results, 'Residents', famName{sc + 1}, w, b, chl);
            r = strcmp(T.group, 'Residents') & strcmp(T.contrast, famName{sc + 1}) & strcmp(T.window, winNames{w}) & strcmp(T.band, bandNames{b});
            title({sprintf('Scn %d | %s', sc, bandNames{b}), sprintf('n = %d, p = %.3f', T.n(r), T.p(r))}, 'FontSize', 10);
        end
    end
    cb = colorbar('Position', [0.94 0.25 0.012 0.5]);   cb.Label.String = 't (last - first)';
    sgtitle(sprintf('Residents, %s window: first vs last repetition of each scenario', winNames{w}), 'FontSize', 13);
    tidy(fig);
    exportgraphics(fig, [fig_dir sprintf('F_res_scenarios_%s.png', winNames{w})], 'Resolution', 200);
end
fprintf('Figures saved in %s (F_*.png)\n', fig_dir);

%% ======================================================================================================
function [W, useP, subjects, bandNames] = load_group(D, OUT, fileTag, mTag, MIN_GE)
% the three windows of one group; grasp rescaled to the shared m
    S = load([D 'Topo_norm_' fileTag '.mat']);
    subjects = S.subjects;   bandNames = S.bandNames;
    useP = S.valid & S.GE >= MIN_GE;
    M = readtable([OUT 'm_grasp.csv']);   M = M(strcmp(M.group, mTag), :);
    [found, row] = ismember(subjects(:), M.subject);
    if ~all(found), error('m_grasp missing for some %s subjects', mTag); end
    chG = double(S.chG);
    for s = 1:numel(subjects)
        chG(s, :, :, :) = (chG(s, :, :, :) + 1) * M.m_grasp(row(s)) / S.mConst(s) - 1;
    end
    W = {chG, double(S.chM), double(S.chE)};
end

function [T, Results] = run_family(T, Results, group, contrast, W, first, last, subjects, bandNames, winNames, neighbours, elec, labels, nPerm)
% one contrast: three windows x three bands
    keep = find(any(first, 2) & any(last, 2));   n = numel(keep);
    fprintf('\n--- %s | %s | n = %d: %s ---\n', group, contrast, n, strjoin(subjects(keep), ', '));
    nCh = numel(labels);
    for w = 1:3
        for b = 1:numel(bandNames)
            A = nan(n, nCh);   Z = nan(n, nCh);
            for i = 1:n
                s = keep(i);
                A(i, :) = mean(reshape(W{w}(s, first(s, :), :, b), [], nCh), 1, 'omitnan');
                Z(i, :) = mean(reshape(W{w}(s, last(s, :), :, b), [], nCh), 1, 'omitnan');
            end
            Ga = struct('label', {labels}, 'freq', 1, 'dimord', 'subj_chan_freq', 'elec', elec, 'powspctrm', reshape(Z, n, nCh, 1));
            Gb = Ga;   Gb.powspctrm = reshape(A, n, nCh, 1);

            cfg = [];
            cfg.method = 'montecarlo';   cfg.statistic = 'ft_statfun_depsamplesT';
            cfg.correctm = 'cluster';    cfg.clusteralpha = 0.05;   cfg.clusterstatistic = 'maxsum';
            cfg.minnbchan = 2;   cfg.tail = 0;   cfg.clustertail = 0;   cfg.alpha = 0.05;
            cfg.correcttail = 'prob';
            cfg.numrandomization = nPerm;
            cfg.neighbours = neighbours;
            cfg.design = [1:n 1:n; ones(1, n) 2 * ones(1, n)];   cfg.uvar = 1;   cfg.ivar = 2;
            cfg.feedback = 'no';
            stat = ft_freqstatistics(cfg, Ga, Gb);          % last - first

            sig = [];   p = 1;
            if isfield(stat, 'posclusters') && ~isempty(stat.posclusters)
                p = min([p stat.posclusters.prob]);
                for k = find([stat.posclusters.prob] < 0.05), sig = [sig; find(stat.posclusterslabelmat == k)]; end %#ok<AGROW>
            end
            if isfield(stat, 'negclusters') && ~isempty(stat.negclusters)
                p = min([p stat.negclusters.prob]);
                for k = find([stat.negclusters.prob] < 0.05), sig = [sig; find(stat.negclusterslabelmat == k)]; end %#ok<AGROW>
            end
            key = matlab.lang.makeValidName([group '_' contrast]);
            Results.(key){w, b} = struct('t', stat.stat, 'sig', sig, 'p', p, 'stat', stat);
            T = [T; table({group}, {contrast}, winNames(w), bandNames(b), n, numel(sig), p, ...
                 'VariableNames', {'group', 'contrast', 'window', 'band', 'n', 'n_sig_channels', 'p'})]; %#ok<AGROW>
        end
    end
end

function tidy(fig)
% room for the main title above the panel titles; no axes toolbar in the exported image
    ax = findobj(fig, 'Type', 'axes');
    for k = 1:numel(ax)
        p = get(ax(k), 'Position');
        set(ax(k), 'Position', [p(1) p(2) * 0.86 p(3) p(4) * 0.86]);
        ax(k).Toolbar.Visible = 'off';
    end
end

function draw_map(Results, group, contrast, w, b, chanlocs)
    R = Results.(matlab.lang.makeValidName([group '_' contrast])){w, b};
    topoplot(R.t, chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'off', ...
        'maplimits', [-5 5], 'emarker2', {R.sig, 'o', [0 0 0], 5, 1});
end
