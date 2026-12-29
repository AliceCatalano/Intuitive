% claude_Res_Cluster_MoveGraspExit_v2.m
% =====================================================================================================
% RESIDENTS (IR): cluster-based permutation test between the three moments of the suture point
%   MOVEMENT vs GRASP        and        MOVEMENT vs EXIT         (same as claude_Exp_Cluster_MoveGraspExit.m for the experts)
% Positive t = more power in the MOVEMENT window.
% Same as claude_Res_Cluster_MoveGraspExit.m with two changes:
%   1. the grasp window is normalised with the SAME constant m as movement and exit (before, it kept the m of its own TFR)
%      grasp_new = (grasp + 1) * m_grasp / m_shared - 1        m_grasp per subject from checks/out/check1_m.csv
%   2. cfg.correcttail = 'prob': the cluster p-values are two-tailed (doubled)
%   grasp window     [grasp - 0.5, grasp + 0.5]
%   movement window  [exit - 4.5, exit - 0.5]
%   exit window      [exit - 0.5, exit + 0.5]
% Input : DataStructures/Topo_norm_IR.mat   (made by claude_Topo_activation_norm.m with GROUP = 'IR')
%         band power per slot and channel, total-power normalised: chG, chM, chE [subject x slot x channel x band]
% Points: SUCCESSFUL repetitions only (the 3 per scene of last3_successful_residents.csv); a point is used if the three windows are
%         valid and grasp -> exit >= 5 s.
% Value of a resident and channel = mean over its used points in each scene, then mean over its scenes.
% Test  : same as Task_Res_ClusterFirstLast.m / the experts: paired t (depsamplesT), montecarlo, cluster over neighbouring channels
%         (distance 0.8, at least 2 channels), clusteralpha 0.05, maxsum, two-sided, alpha 0.05, 100000 permutations.
%         One test per band (Theta 4-8, Alpha 8-15, Beta 15-25 Hz) and per comparison.
% Output: DataStructures/Res_Cluster_MoveGraspExit_sharedM.mat ; figure in DataStructures/Figures_IR_Topo/
%         rows = comparisons, columns = bands, t-map, black dots = channels of the significant clusters (p < 0.05)
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath '/home/acatalano/Desktop/Intuitive';   % claude_ helper functions
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;

%% 1. SETTINGS
ROOT     = '/home/acatalano/Desktop/Intuitive/';
OUT      = [ROOT 'checks_matlab/'];
D        = '/home/acatalano/Desktop/Intuitive/DataStructures/';
fig_dir  = [OUT 'figs/'];
csv_file = '/home/acatalano/Desktop/Intuitive/last3_successful_residents.csv';
if ~exist(fig_dir, 'dir')
    mkdir(fig_dir);
end
m_file   = [ROOT 'checks_matlab/m_grasp.csv'];   % from claude_A0_check_m_v2.m
MIN_GE   = 5;            % s, minimum grasp -> exit
NUM_PERM = 100000;         % 2 097 152 possible permutations (21 residents): 100000 draws, Monte Carlo error about +/-.0004
SAVE_FIGS = true;

EEGref    = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', '/home/acatalano/Desktop/Intuitive/');
refLabels = {EEGref.chanlocs.labels}';
nCh       = numel(refLabels);

% electrode positions, needed to find the neighbouring channels (as in Task_Res_TFR_claude.m)
elec = [];
elec.label   = refLabels;
elec.chanpos = [[EEGref.chanlocs.X]' [EEGref.chanlocs.Y]' [EEGref.chanlocs.Z]'];
elec.elecpos = elec.chanpos;

%% 2. DATA
S = load([D 'Topo_norm_IR.mat']);       % chG, chM, chE, GE, valid, subjects, bandNames
subjects  = S.subjects;
bandNames = S.bandNames;
nS = numel(subjects);
nB = numel(bandNames);

NUM_SLOTS = 240;
NS        = 6;
scOf  = ceil((1:NUM_SLOTS) / 40);
repOf = mod(ceil((1:NUM_SLOTS) / 4) - 1, 10) + 1;

% successful repetitions (CSV): the 3 per scene
succ = false(nS, NUM_SLOTS);
txt  = splitlines(strtrim(fileread(csv_file)));
for k = 2:numel(txt)
    parts = strsplit(txt{k}, ',');
    sidx  = find(strcmp(strtrim(parts{1}), subjects));
    if isempty(sidx)
        continue
    end
    for sc = 1:NS
        cellTxt = regexprep(parts{sc + 1}, '[^0-9\-NR]', '');
        if isempty(cellTxt) || strcmp(cellTxt, 'NR')
            continue
        end
        reps = str2double(strsplit(cellTxt, '-'));
        succ(sidx, scOf == sc & ismember(repOf, reps)) = true;
    end
end

useP = S.valid & S.GE >= MIN_GE & succ;        % subject x slot

% grasp window with the shared normalisation constant
M = readtable(m_file);
M = M(strcmp(M.group, 'IR'), :);
[found, row] = ismember(subjects(:), M.subject);
if ~all(found)
    error('m_grasp missing for some subjects in %s', m_file);
end
mGrasp  = M.m_grasp(row);
mShared = S.mConst(:);
% the recomputed grasp TFR must equal the saved one (checked in claude_A0_check_m_v2.m)
if any(~M.same_size(row)) || any(M.p999_diff(row) > 1e-4) || any(M.nan_mismatch(row) > 0)
    error('the recomputed grasp TFR differs from the saved one: see %s', m_file);
end
chG = double(S.chG);
for s = 1:nS
    chG(s, :, :, :) = (chG(s, :, :, :) + 1) * mGrasp(s) / mShared(s) - 1;
    fprintf('  %-5s m grasp %.4f | m shared %.4f | ratio %.3f\n', subjects{s}, mGrasp(s), mShared(s), mGrasp(s) / mShared(s));
end
W = {chG, S.chM, S.chE};

% value of each resident: mean over its used points in each scene, then over its scenes, per channel and band
V = nan(nS, 3, nCh, nB);                % subject x window (grasp, movement, exit) x channel x band
for s = 1:nS
    for w = 1:3
        for b = 1:nB
            perScene = nan(NS, nCh);
            for sc = 1:NS
                use = useP(s, :) & scOf == sc;
                if any(use)
                    x = reshape(W{w}(s, use, :, b), nnz(use), nCh);
                    perScene(sc, :) = mean(x, 1, 'omitnan');
                end
            end
            V(s, w, :, b) = mean(perScene, 1, 'omitnan');
        end
    end
end
keep = ~any(isnan(V(:, 1, 1, :)), 4);   % residents with at least one used point
fprintf('Residents in the test: %d of %d (%s)\n', nnz(keep), nS, strjoin(subjects(keep), ', '));
for s = 1:nS
    fprintf('  %-5s %3d points used\n', subjects{s}, nnz(useP(s, :)));
end
nKeep = nnz(keep);

%% 3. CLUSTER TESTS
comp(1).name = 'Movement vs Grasp';  comp(1).other = 1;
comp(2).name = 'Movement vs Exit';   comp(2).other = 3;
MOVE = 2;

cfg_n = [];
cfg_n.method        = 'distance';
cfg_n.neighbourdist = 0.8;

Results = struct();
tmap = nan(2, nB, nCh);
sigCh = cell(2, nB);
pmin = ones(2, nB);                  % smallest cluster p of each test, 1 = no cluster formed
SIDED = 'two-sided';                 % cfg.correcttail = 'prob'; used in the figure titles

for c = 1:2
    for b = 1:nB
        % one FieldTrip structure per condition: subject x channel
        Gm = [];
        Gm.label     = refLabels;
        Gm.freq      = mean([4 25]);
        Gm.dimord    = 'subj_chan_freq';
        Gm.elec      = elec;
        Gm.powspctrm = reshape(V(keep, MOVE, :, b), nKeep, nCh, 1);
        Go = Gm;
        Go.powspctrm = reshape(V(keep, comp(c).other, :, b), nKeep, nCh, 1);

        cfg = [];
        cfg.method           = 'montecarlo';
        cfg.statistic        = 'ft_statfun_depsamplesT';
        cfg.correctm         = 'cluster';
        cfg.clusteralpha     = 0.05;
        cfg.clusterstatistic = 'maxsum';
        cfg.minnbchan        = 2;
        cfg.tail             = 0;
        cfg.clustertail      = 0;
        cfg.alpha            = 0.05;
        cfg.correcttail      = 'prob';     % two-tailed p-values
        cfg.numrandomization = NUM_PERM;
        cfg.neighbours       = ft_prepare_neighbours(cfg_n, Gm);
        cfg.design           = [1:nKeep 1:nKeep; ones(1, nKeep) 2 * ones(1, nKeep)];
        cfg.uvar             = 1;
        cfg.ivar             = 2;

        stat = ft_freqstatistics(cfg, Gm, Go);          % movement - other
        Results.(sprintf('c%d', c)).(bandNames{b}) = stat;
        tmap(c, b, :) = stat.stat;

        % significant channels
        sig = [];
        allp = 1;
        if isfield(stat, 'posclusters') && ~isempty(stat.posclusters)
            allp = [allp, stat.posclusters.prob];
            for k = find([stat.posclusters.prob] < 0.05)
                sig = [sig; find(stat.posclusterslabelmat == k)];
            end
        end
        if isfield(stat, 'negclusters') && ~isempty(stat.negclusters)
            allp = [allp, stat.negclusters.prob];
            for k = find([stat.negclusters.prob] < 0.05)
                sig = [sig; find(stat.negclusterslabelmat == k)];
            end
        end
        sigCh{c, b} = sig;
        pmin(c, b)  = min(allp);

        if numel(allp) == 1
            fprintf('%s | %-5s: no cluster formed\n', comp(c).name, bandNames{b});
        else
            fprintf('%s | %-5s: %d significant channels, smallest cluster p = %.3f\n', comp(c).name, bandNames{b}, numel(sig), min(allp));
        end
    end
end

save([OUT 'Res_Cluster_MoveGraspExit_v2.mat'], 'V', 'Results', 'tmap', 'sigCh', 'bandNames', 'comp', 'keep', 'subjects', 'NUM_PERM');

%% 4. FIGURE: rows = comparisons, columns = bands, t-map, same limits everywhere
f = claude_figure_right('Residents cluster test', 1100, 750);
set(f, 'Color', 'w');
colormap(f, 'jet');
for c = 1:2
    for b = 1:nB
        subplot(2, nB, (b) + (c - 1) * nB);
        topoplot(squeeze(tmap(c, b, :)), EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'off', ...
            'maplimits', [-5 5], 'emarker2', {sigCh{c, b}, 'o', [0 0 0], 5, 1});
        if pmin(c, b) == 1
            ptxt = sprintf('no cluster (%s)', SIDED);
        else
            ptxt = sprintf('smallest cluster p = %.3f (%s)', pmin(c, b), SIDED);
            if abs(pmin(c, b) - 0.05) <= 1.96 * sqrt(pmin(c, b) * (1 - pmin(c, b)) / NUM_PERM)
                ptxt = [ptxt ', borderline'];        % the Monte Carlo interval of p includes .05
            end
        end
        title({sprintf('%s | %s', comp(c).name, bandNames{b}), ptxt}, 'FontSize', 11);
    end
end
ax = findobj(f, 'Type', 'axes');          % leave room at the top for the main title
for k = 1:numel(ax)
    p = get(ax(k), 'Position');
    set(ax(k), 'Position', [p(1) p(2) * 0.88 p(3) p(4) * 0.88]);
end
cb = colorbar('Position', [0.93 0.25 0.014 0.5]);
cb.Label.String = 't (movement - other)';
sgtitle({sprintf('Residents, successful repetitions, n = %d: cluster test between windows', nKeep), ...
    sprintf('black dots = channels of a cluster with p < 0.05 (%s), one m per subject', SIDED)}, 'FontSize', 12);

if SAVE_FIGS
    exportgraphics(f, fullfile(fig_dir, 'Res_Cluster_MoveGraspExit_v2.png'), 'Resolution', 200);
    fprintf('Figure saved in %s\n', fig_dir);
end
