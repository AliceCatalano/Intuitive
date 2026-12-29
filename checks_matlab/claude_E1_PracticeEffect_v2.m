% claude_E1_PracticeEffect_v2.m
% =====================================================================================================
% EXPERTS (IE), Task 2: PRACTICE EFFECT ON THE RIGHT CONTRAST = BETA, MOVEMENT MINUS GRASP, ALL 20 REPETITIONS
% (before, only first 3 vs last 3 repetitions were compared)
%
% Contrast of a point and channel: 10*log10( movement power / grasp power ), beta 15-25 Hz, same m for both windows
%   (grasp window corrected with m_grasp / m_shared, as in claude_Exp_Cluster_MoveGraspExit_v2.m)
% Value of a repetition = mean over its used points (a point is used if the three windows are valid and grasp -> exit >= 5 s)
%
% TEST 1, mixed model per ROI (Motor, Frontal):   contrast ~ repetition + (1 | expert)
%         repetition = 1...20 as a continuous predictor, slope in dB per repetition; expert = random intercept.
%         Check: the same with a random slope  (repetition | expert)  (only reported, may not converge with n = 10).
% TEST 2, channel-wise cluster test:  slope of every expert and channel (least squares over the repetitions, at least MIN_REPS
%         repetitions) compared with 0, paired t (depsamplesT against zeros), montecarlo cluster, distance 0.8, >= 2 channels,
%         clusteralpha 0.05, maxsum, TWO-SIDED (correcttail = 'prob'), all 1024 permutations (exact p).
%
% Output: checks_matlab/E1_PracticeEffect_v2.mat, tableE1_practice.csv, figs/E1_Practice_ROI.png, figs/E1_Practice_Topo.png
% Nothing existing is overwritten.
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath '/home/acatalano/Desktop/Intuitive';   % claude_ helper functions
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;

%% 1. SETTINGS
ROOT     = '/home/acatalano/Desktop/Intuitive/';
OUT      = [ROOT 'checks_matlab/'];
D        = [ROOT 'DataStructures/'];
fig_dir  = [OUT 'figs/'];
if ~exist(fig_dir, 'dir')
    mkdir(fig_dir);
end
m_file    = [OUT 'm_grasp.csv'];       % from claude_A0_check_m_v2.m
MIN_GE    = 5;                         % s, minimum grasp -> exit
MIN_REPS  = 10;                        % repetitions an expert needs for its slope
NUM_PERM  = 'all';                      % 10 experts = 1024 unique permutations: all of them are run, p-values are exact
SAVE_FIGS = true;
SIDED     = 'two-sided';
MOTOR = [15 20 10 13 19 9];   FRONTAL = [4 5 6];
roiIdx = {MOTOR, FRONTAL};    roiNames = {'Motor', 'Frontal'};
NREP = 20;

EEGref    = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', ROOT);
refLabels = {EEGref.chanlocs.labels}';
nCh       = numel(refLabels);
elec = [];
elec.label   = refLabels;
elec.chanpos = [[EEGref.chanlocs.X]' [EEGref.chanlocs.Y]' [EEGref.chanlocs.Z]'];
elec.elecpos = elec.chanpos;

%% 2. DATA: beta, movement minus grasp, dB, one value per expert, repetition and channel
S = load([D 'Topo_norm_IE.mat']);
subjects = S.subjects;
nS = numel(subjects);
bb = find(strcmp(S.bandNames, 'Beta'));
useP = S.valid & S.GE >= MIN_GE;

M = readtable(m_file);
M = M(strcmp(M.group, 'IE'), :);
[found, row] = ismember(subjects(:), M.subject);
if ~all(found)
    error('m_grasp missing for some subjects in %s', m_file);
end
mGrasp  = M.m_grasp(row);
mShared = S.mConst(:);
chG = double(S.chG(:, :, :, bb));
for s = 1:nS
    chG(s, :, :) = (chG(s, :, :) + 1) * mGrasp(s) / mShared(s) - 1;
end
chM = double(S.chM(:, :, :, bb));

C = 10 * log10((chM + 1) ./ (chG + 1));                 % subject x slot x channel
C(~repmat(useP, [1 1 nCh])) = NaN;
R = nan(nS, NREP, nCh);                                  % subject x repetition x channel
for rp = 1:NREP
    slots = (rp - 1) * 4 + (1:4);
    R(:, rp, :) = mean(C(:, slots, :), 2, 'omitnan');
end
RR = nan(nS, NREP, 2);                                   % subject x repetition x ROI
for r = 1:2
    RR(:, :, r) = mean(R(:, :, roiIdx{r}), 3, 'omitnan');
end
fprintf('Repetitions with at least one used point, per expert (max %d):\n', NREP);
for s = 1:nS
    fprintf('  %-5s %2d\n', subjects{s}, nnz(~isnan(RR(s, :, 1))));
end

%% 3. TEST 1: MIXED MODEL PER ROI
[sg, rp] = ndgrid(1:nS, 1:NREP);
Tab = table();
fit = struct();
for r = 1:2
    y  = RR(:, :, r);
    ok = ~isnan(y);
    tbl = table(y(ok), rp(ok), categorical(sg(ok)), 'VariableNames', {'y', 'rep', 'expert'});
    lme = fitlme(tbl, 'y ~ rep + (1|expert)');
    cf  = lme.Coefficients;
    ci  = coefCI(lme);
    k   = strcmp(cf.Name, 'rep');
    k0  = strcmp(cf.Name, '(Intercept)');
    fit(r).slope = cf.Estimate(k);
    fit(r).ci    = ci(k, :);
    fit(r).p     = cf.pValue(k);
    fit(r).icpt  = cf.Estimate(k0);
    fit(r).nobs  = height(tbl);
    try
        lme2 = fitlme(tbl, 'y ~ rep + (rep|expert)');
        c2 = lme2.Coefficients;
        fit(r).p_rs = c2.pValue(strcmp(c2.Name, 'rep'));
    catch
        fit(r).p_rs = NaN;
    end
    fprintf('%-8s slope %+.4f dB per repetition (95%% CI %+.4f to %+.4f), p = %.3f, random-slope model p = %.3f, %d repetitions\n', ...
        roiNames{r}, fit(r).slope, fit(r).ci(1), fit(r).ci(2), fit(r).p, fit(r).p_rs, fit(r).nobs);
    fprintf('         the interval allows a drift of %+.2f to %+.2f dB between repetition 1 and %d\n', fit(r).ci(1) * (NREP - 1), fit(r).ci(2) * (NREP - 1), NREP);
end
p_all = [fit.p];
[ps, ix] = sort(p_all);
pH = nan(size(p_all));
pH(ix) = min(1, cummax(ps .* (numel(p_all):-1:1)));
for r = 1:2
    fit(r).pHolm = pH(r);
    Tab = [Tab; table(roiNames(r), fit(r).slope, fit(r).ci(1), fit(r).ci(2), fit(r).p, fit(r).pHolm, fit(r).p_rs, fit(r).nobs, ...
        fit(r).ci(1) * (NREP - 1), fit(r).ci(2) * (NREP - 1), ...
        'VariableNames', {'roi', 'slope_dB_per_rep', 'ci_low', 'ci_high', 'p', 'p_holm_2_rois', 'p_random_slope_model', 'n_repetitions', 'drift_low_dB', 'drift_high_dB'})]; %#ok<AGROW>
end
writetable(Tab, [OUT 'tableE1_practice.csv']);

%% 4. TEST 2: CHANNEL-WISE CLUSTER TEST ON THE SLOPES
SL = nan(nS, nCh);                       % slope in dB per repetition, subject x channel
x = (1:NREP)';
for s = 1:nS
    for c = 1:nCh
        y  = squeeze(R(s, :, c))';
        ok = ~isnan(y);
        if nnz(ok) >= MIN_REPS
            pf = polyfit(x(ok), y(ok), 1);
            SL(s, c) = pf(1);
        end
    end
end
keep = ~any(isnan(SL), 2);
nKeep = nnz(keep);
fprintf('\nCluster test on the slopes: %d experts (%s)\n', nKeep, strjoin(subjects(keep), ', '));

cfg_n = [];
cfg_n.method        = 'distance';
cfg_n.neighbourdist = 0.8;

Gm = [];
Gm.label     = refLabels;
Gm.freq      = mean([15 25]);
Gm.dimord    = 'subj_chan_freq';
Gm.elec      = elec;
Gm.powspctrm = reshape(SL(keep, :), nKeep, nCh, 1);
Go = Gm;
Go.powspctrm = zeros(nKeep, nCh, 1);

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
cfg.correcttail      = 'prob';
cfg.numrandomization = NUM_PERM;
cfg.neighbours       = ft_prepare_neighbours(cfg_n, Gm);
cfg.design           = [1:nKeep 1:nKeep; ones(1, nKeep) 2 * ones(1, nKeep)];
cfg.uvar             = 1;
cfg.ivar             = 2;
stat = ft_freqstatistics(cfg, Gm, Go);                   % slope - 0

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
pmin = min(allp);
if pmin == 1
    fprintf('Cluster test: no cluster formed\n');
else
    fprintf('Cluster test: %d significant channels, smallest cluster p = %.3f (%s)\n', numel(sig), pmin, SIDED);
end

save([OUT 'E1_PracticeEffect_v2.mat'], 'RR', 'R', 'SL', 'fit', 'stat', 'sig', 'pmin', 'keep', 'subjects', 'roiNames', 'NUM_PERM');

%% 5. FIGURE 1: contrast across the 20 repetitions, per ROI (same y scale in both panels)
yl = [min(RR, [], 'all') max(RR, [], 'all')];
yl = yl + 0.05 * diff(yl) * [-1 1];
f1 = claude_figure_right('Practice effect, beta movement minus grasp', 1100, 520);
set(f1, 'Color', 'w');
for r = 1:2
    subplot(1, 2, r);
    hold on;
    for s = 1:nS
        plot(1:NREP, RR(s, :, r), '-', 'Color', [0.78 0.78 0.78], 'LineWidth', 0.8);
    end
    mu = mean(RR(:, :, r), 1, 'omitnan');
    se = std(RR(:, :, r), 0, 1, 'omitnan') ./ sqrt(sum(~isnan(RR(:, :, r)), 1));
    errorbar(1:NREP, mu, se, 'ko', 'MarkerFaceColor', 'k', 'MarkerSize', 4, 'LineWidth', 1);
    plot([1 NREP], fit(r).icpt + fit(r).slope * [1 NREP], 'r-', 'LineWidth', 2);
    yline(0, 'k:');
    ylim(yl);
    xlim([0.5 NREP + 0.5]);
    xlabel('Repetition (1 = first, 20 = last)');
    ylabel('Beta, movement minus grasp (dB)');
    title({sprintf('%s ROI', roiNames{r}), ...
        sprintf('slope %+.3f dB per repetition (95%% CI %+.3f to %+.3f)', fit(r).slope, fit(r).ci(1), fit(r).ci(2)), ...
        sprintf('mixed model p = %.3f (%s), Holm over the 2 ROIs p = %.3f', fit(r).p, SIDED, fit(r).pHolm)}, 'FontSize', 10);
end
shrink_axes(f1);
sgtitle({sprintf('Experts, Task 2, n = %d: does the beta contrast change over the 20 repetitions?', nS), ...
    'grey = one expert, black = mean +/- SEM, red = mixed model line (repetition as a continuous predictor, expert as random effect)'}, 'FontSize', 11);
if SAVE_FIGS
    exportgraphics(f1, [fig_dir 'E1_Practice_ROI.png'], 'Resolution', 200);
end

%% 6. FIGURE 2: t of the slope against 0 on the scalp
f2 = claude_figure_right('Practice effect topography', 650, 560);
set(f2, 'Color', 'w');
colormap(f2, 'jet');
lim = max(3, ceil(max(abs(stat.stat))));
topoplot(stat.stat, EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'off', ...
    'maplimits', [-lim lim], 'emarker2', {sig, 'o', [0 0 0], 5, 1});
cb = colorbar;
cb.Label.String = 't of the slope against 0 (no unit)';
if pmin == 1
    ptxt = sprintf('no cluster (%s)', SIDED);
else
    ptxt = sprintf('smallest cluster p = %.3f (%s), %d channels marked', pmin, SIDED, numel(sig));
end
title({sprintf('Experts, n = %d: change of the beta contrast per repetition', nKeep), ptxt}, 'FontSize', 11);
shrink_axes(f2);
annotation(f2, 'textbox', [0 0.005 1 0.05], 'String', 'positive t = the contrast grows with practice; black circles = channels of a cluster with p < 0.05', ...
    'EdgeColor', 'none', 'HorizontalAlignment', 'center', 'FontSize', 9);
if SAVE_FIGS
    exportgraphics(f2, [fig_dir 'E1_Practice_Topo.png'], 'Resolution', 200);
end
fprintf('Figures in %s\n', fig_dir);

%% Local functions
function shrink_axes(f)
% leaves room at the top of the figure so the main title does not overlap the panel titles
    ax = findobj(f, 'Type', 'axes');
    for k = 1:numel(ax)
        p = get(ax(k), 'Position');
        set(ax(k), 'Position', [p(1) p(2) * 0.88 + 0.02 p(3) p(4) * 0.80]);
    end
end
