% claude_Exp_MovementWindow.m
% =====================================================================================================
% EXPERTS, TASK 2 (one scenario, 20 repetitions x 4 suture points): the same calculation as claude_Res_MovementWindow.m.
% Power during the WHOLE MOVEMENT between grasp and needle exit, compared with the short windows around the grasp and around the
% exit. One fixed window in every suture point.
%
%   time axis of one suture point:
%       grasp window    [grasp - 0.5, grasp + 0.5]         around the last grasp before the needle entry
%       MOVEMENT window fixed length MOVE_LEN, placed by MOVE_ANCHOR:
%           'end'   : the MOVE_LEN s just BEFORE the exit window  [exit - 0.5 - MOVE_LEN, exit - 0.5]
%           'start' : the MOVE_LEN s just AFTER the grasp window  [grasp + 0.5, grasp + 0.5 + MOVE_LEN]
%       exit window     [exit - 0.5, exit + 0.5]           around the needle exit
%   A point is used only if grasp -> exit lasts at least MOVE_LEN + 1 s (the three windows never overlap).
%
%   Task 2 is ONE scenario: the groups of repetitions replace the scenarios of the residents:
%       all 20 repetitions | first 3 (reps 1-3) | last 3 (reps 18-20)
%   No success criterion exists for the experts: every repetition with all three windows is used.
%   Same spectrum, bands (Alpha 8-15, Beta 15-25 Hz), ROIs (Motor, Frontal), raw power, dB ratios, 3 SD rule per band at subject
%   level and Wilcoxon signed-rank against 0 (Holm over all tests) as for the residents.
%   Figures: DataStructures/Figures_IE_MovementWindow_<anchor>_<len>s/  MW1_spectra, MW2_modulation_*, MW3_topo_<band>
%
% Input : IE_Task/Task2/<subj>_Task2_graspERD_events.set , <subj>_Task2_exitERS_events.set, GraspERD_Times_IE_T2.mat,
%         ExitERS_Times_IE_T2.mat
% RUN_COMPUTE = false loads the saved file and only redoes the selection, the statistics and the figures.
% =====================================================================================================
clear; clc;
restoredefaultpath;
addpath(fileparts(mfilename('fullpath')));
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;

%% 1. SETTINGS
RUN_COMPUTE = false;
SAVE_FIGS   = true;
MOVE_LEN    = 4;        % s, length of the movement window (same as the residents)
MOVE_ANCHOR = 'end';    % 'end' = counted back from the exit | 'start' = counted from the grasp
MOVE_START  = 0.5;      % s after the grasp (anchor 'start' only)
EDGE        = 0.5;      % s, half width of the grasp and exit windows
base_path = '/home/acatalano/Desktop/Intuitive/IE_Task/Task2';
D         = '/home/acatalano/Desktop/Intuitive/DataStructures/';
out_file  = [D sprintf('MovementWindow_IE_T2_%s_%gs.mat', MOVE_ANCHOR, MOVE_LEN)];
fig_dir   = [D sprintf('Figures_IE_MovementWindow_%s_%gs', MOVE_ANCHOR, MOVE_LEN)];
if SAVE_FIGS && ~exist(fig_dir, 'dir'), mkdir(fig_dir); end
MOTOR = [15 20 10 13 19 9];   FRONTAL = [4 5 6];   roiIdx = {MOTOR, FRONTAL};   roiNames = {'Motor', 'Frontal'};
bandNames = {'Alpha', 'Beta'};   bandLim = [8 15; 15 25];   nB = 2;
foi = 2:0.5:40;   nF = numel(foi);
fiB = false(nB, nF);   for b = 1:nB, fiB(b, :) = foi >= bandLim(b, 1) & foi < bandLim(b, 2) + (b == nB) * 0.01; end
% theta is used ONLY for the topography MW3_topo_Theta (the statistics stay on alpha and beta)
fiT = foi >= 4 & foi < 8;
topo_file = [D sprintf('MovementWindow_IE_T2_%s_%gs_theta.mat', MOVE_ANCHOR, MOVE_LEN)];
NUM_SLOTS = 80;   MIN_GE = 2 * EDGE + MOVE_LEN;   ATEND = strcmp(MOVE_ANCHOR, 'end');
groups = {1:20, 1:3, 18:20};   groupNames = {'all 20 reps', 'first 3 reps', 'last 3 reps'};   NG = numel(groups);
EEGref = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', '/home/acatalano/Desktop/Intuitive/');
refLabels = {EEGref.chanlocs.labels}';   nCh = numel(refLabels);

%% 2. COMPUTE (epochs cut here from the events datasets, not saved)
if RUN_COMPUTE
    G = load([D 'GraspERD_Times_IE_T2.mat']);   X = load([D 'ExitERS_Times_IE_T2.mat']);
    subjects = G.subjects(:)';   nS = numel(subjects);
    if ~isequal(subjects, X.subjects(:)'), error('Subject lists differ'); end
    GE = nan(nS, NUM_SLOTS);
    for s = 1:nS, for rp = 1:20, for pt = 1:4
        GE(s, (rp-1)*4 + pt) = X.ValidExitTimes(s, rp, pt) - G.LastGraspBeforeEntry(s, rp, pt);
    end, end, end
    specG = nan(nS, NUM_SLOTS, 2, nF, 'single');   specM = specG;   specE = specG;
    chG = nan(nS, NUM_SLOTS, nCh, nB, 'single');   chM = chG;   chE = chG;
    tG  = nan(nS, NUM_SLOTS, nCh, 1, 'single');    tM = tG;     tE = tG;         % theta power per channel
    cond(1).name = 'graspERD';  cond(1).pattern = '^G(\d+)_R(\d+)$';
    cond(1).win = [-EDGE - 0.2, EDGE + 0.2 + ~ATEND * (MOVE_START + MOVE_LEN - EDGE)];
    cond(2).name = 'exitERS';   cond(2).pattern = '^Ext(\d+)_R(\d+)$';
    cond(2).win = [-EDGE - 0.2 - ATEND * MOVE_LEN, EDGE + 0.2];
    for s = 1:nS
        fprintf('\n=== %s ===\n', subjects{s});
        for c = 1:2
            fname = sprintf('%s_Task2_%s_events.set', subjects{s}, cond(c).name);
            if ~exist(fullfile(base_path, fname), 'file'), warning('%s not found', fname); continue; end
            EEG = pop_loadset('filename', fname, 'filepath', base_path);
            types = cellfun(@(t) char(string(t)), {EEG.event.type}, 'UniformOutput', false);
            lockTypes = unique(types(~cellfun(@isempty, regexp(types, cond(c).pattern, 'once'))));
            if isempty(lockTypes), continue; end
            EEGep = pop_epoch(EEG, lockTypes, cond(c).win, 'epochinfo', 'yes');
            epSlot = nan(EEGep.trials, 1);
            for ep = 1:EEGep.trials
                typ = EEGep.epoch(ep).eventtype;   lat = EEGep.epoch(ep).eventlatency;
                if ~iscell(typ), typ = {typ}; end
                if ~iscell(lat), lat = {lat}; end
                idx = find(~cellfun(@isempty, regexp(typ, cond(c).pattern, 'once')));
                if isempty(idx), continue; end
                [~, k] = min(abs(cellfun(@(x) x, lat(idx))));
                tok = regexp(typ{idx(k)}, cond(c).pattern, 'tokens', 'once');
                epSlot(ep) = (str2double(tok{2}) - 1) * 4 + str2double(tok{1});          % (rep-1)*4 + point
            end
            data = eeglab2fieldtrip(EEGep, 'preprocessing', 'none');
            cfg = [];  cfg.output = 'pow';  cfg.method = 'mtmconvol';  cfg.taper = 'hann';  cfg.pad = 'nextpow2';
            cfg.foi = foi;  cfg.t_ftimwin = 0.2 * ones(size(foi));  cfg.keeptrials = 'yes';  cfg.channel = 'EEG';
            if c == 1, cfg.toi = -EDGE:0.05:(EDGE + ~ATEND * (MOVE_START + MOVE_LEN - EDGE));
            else,      cfg.toi = -(EDGE + ATEND * MOVE_LEN):0.05:EDGE; end
            TFR = ft_freqanalysis(cfg, data);
            [~, ro] = ismember(refLabels, TFR.label);
            if any(ro == 0), error('Channel mismatch for %s', subjects{s}); end
            P  = TFR.powspctrm(:, ro, :, :);
            tt = round(TFR.time * 100);
            for ep = 1:EEGep.trials
                k = epSlot(ep);   if isnan(k), continue; end
                Pc = reshape(P(ep, :, :, :), nCh, nF, []);
                if c == 1
                    wm = mean(Pc(:, :, tt <= round(EDGE * 100)), 3, 'omitnan');
                    [specG, chG] = putw(specG, chG, s, k, wm, roiIdx, fiB);
                    [~, tG] = putw(specG, tG, s, k, wm, roiIdx, fiT);
                    if ~ATEND
                        wm = mean(Pc(:, :, tt > round(MOVE_START * 100)), 3, 'omitnan');
                        [specM, chM] = putw(specM, chM, s, k, wm, roiIdx, fiB);
                    end
                else
                    wm = mean(Pc(:, :, tt >= -round(EDGE * 100)), 3, 'omitnan');
                    [specE, chE] = putw(specE, chE, s, k, wm, roiIdx, fiB);
                    [~, tE] = putw(specE, tE, s, k, wm, roiIdx, fiT);
                    if ATEND
                        wm = mean(Pc(:, :, tt < -round(EDGE * 100)), 3, 'omitnan');
                        [specM, chM] = putw(specM, chM, s, k, wm, roiIdx, fiB);
                        [~, tM] = putw(specM, tM, s, k, wm, roiIdx, fiT);
                    end
                end
            end
            fprintf('  [%s] %d epochs\n', cond(c).name, EEGep.trials);
        end
    end
    valid = squeeze(~isnan(specG(:, :, 1, 1)) & ~isnan(specM(:, :, 1, 1)) & ~isnan(specE(:, :, 1, 1)));
    if ~exist(out_file, 'file')      % the saved alpha / beta file is never overwritten
        save(out_file, 'specG', 'specM', 'specE', 'chG', 'chM', 'chE', 'GE', 'valid', 'foi', 'subjects', 'MOVE_LEN', 'MOVE_ANCHOR', 'EDGE', '-v7.3');
    end
    save(topo_file, 'tG', 'tM', 'tE', 'foi', 'subjects', '-v7.3');
else
    load(out_file);   nS = numel(subjects);
    load(topo_file);                 % tG, tM, tE: theta power per channel (made with RUN_COMPUTE = true)
end

%% 3. WHICH POINTS ARE USED
longEnough = GE >= MIN_GE;
repOf = ceil((1:NUM_SLOTS) / 4);
useP = valid & longEnough;
fprintf('\n=== EXPERTS Task 2: all repetitions with the three windows (no success criterion) ===\n');
fprintf('Movement window %.1f s, anchor %s: a point needs grasp -> exit >= %.1f s\n', MOVE_LEN, MOVE_ANCHOR, MIN_GE);
fprintf('\nPoints used per expert (max 80) | in brackets: dropped for being too short\n');
fprintf('%-6s %10s %10s %10s\n', 'subj', 'all', 'first 3', 'last 3');
for s = 1:nS
    fprintf('%-6s', subjects{s});
    for g = 1:NG
        m = ismember(repOf, groups{g});   fprintf('%6d (%2d)', nnz(useP(s, m)), nnz(valid(s, m) & ~longEnough(s, m)));
    end
    fprintf('\n');
end
fprintf('Total used %d | too short %d | with all windows %d\n', nnz(useP), nnz(valid & ~longEnough), nnz(valid));

%% 4. MODULATION PER POINT, THEN PER EXPERT AND GROUP OF REPETITIONS
Pg = nan(nS, NUM_SLOTS, 2, nB);   Pm = Pg;   Pe = Pg;
for b = 1:nB
    Pg(:, :, :, b) = mean(double(specG(:, :, :, fiB(b, :))), 4, 'omitnan');
    Pm(:, :, :, b) = mean(double(specM(:, :, :, fiB(b, :))), 4, 'omitnan');
    Pe(:, :, :, b) = mean(double(specE(:, :, :, fiB(b, :))), 4, 'omitnan');
end
cmp  = {'movement vs grasp window', 'movement vs exit window'};   cshort = {'grasp', 'exit'};
MODP = {10 * log10(Pm ./ Pg), 10 * log10(Pm ./ Pe)};
MODC = {10 * log10(double(chM) ./ double(chG)), 10 * log10(double(chM) ./ double(chE))};
res  = nan(nS, NG, 2, nB, 2);   resC = nan(nS, NG, nCh, nB, 2);
for k = 1:2
    A = MODP{k};   A(~repmat(useP, [1 1 2 nB])) = NaN;
    Sx.Mod_all = permute(A, [4 3 1 2]);
    [~, isOut] = claude_drop_outliers(Sx, ['experts T2: ' cmp{k}], subjects);
    for b = 1:nB
        for g = 1:NG
            m = ismember(repOf, groups{g});
            for r = 1:2, res(:, g, r, b, k) = mean(A(:, m, r, b), 2, 'omitnan'); end
            C = MODC{k}(:, m, :, b);   C(~repmat(useP(:, m), [1 1 nCh])) = NaN;
            resC(:, g, :, b, k) = mean(C, 2, 'omitnan');
        end
        res(isOut(:, b), :, :, b, k) = NaN;   resC(isOut(:, b), :, :, b, k) = NaN;
    end
end

% theta topography: same points (useP), same dB, same groups of repetitions; no outlier step (with n = 10 nobody can exceed 3 SD)
TOPOT = {10 * log10(double(tM) ./ double(tG)), 10 * log10(double(tM) ./ double(tE))};
resT  = nan(nS, NG, nCh, 2);
for k = 1:2
    for g = 1:NG
        m = ismember(repOf, groups{g});
        C = TOPOT{k}(:, m, :);   C(~repmat(useP(:, m), [1 1 nCh])) = NaN;
        resT(:, g, :, k) = mean(C, 2, 'omitnan');
    end
end
pv = nan(NG, 2, nB, 2);
for k = 1:2, for b = 1:nB, for r = 1:2, for g = 1:NG
    v = res(:, g, r, b, k);   v = v(~isnan(v));
    if numel(v) >= 6, pv(g, r, b, k) = signrank(v); end
end, end, end, end
padj = nan(size(pv));   okp = ~isnan(pv);   padj(okp) = claude_holm_adjust(pv(okp));
fprintf('\n================ modulation in dB: mean over experts [n] and Holm p (Wilcoxon vs 0, Holm over %d tests) ================\n', nnz(okp));
for k = 1:2
    fprintf('\n--- %s ---\n', cmp{k});
    fprintf('%-8s %-6s', 'ROI', 'band');  fprintf('%24s', groupNames{:});  fprintf('\n');
    for r = 1:2, for b = 1:nB
        fprintf('%-8s %-6s', roiNames{r}, bandNames{b});
        for g = 1:NG
            v = res(:, g, r, b, k);   v = v(~isnan(v));
            if isempty(v), fprintf('%24s', '--'); else
                fprintf('%24s', sprintf('%6.2f [%2d] p=%.3f', mean(v), numel(v), padj(g, r, b, k))); end
        end
        fprintf('\n');
    end, end
end

% 4.1 FIRST 3 vs LAST 3 REPETITIONS (paired, experts with both groups only; Holm over the 8 families)
fprintf('\n================ last 3 minus first 3 repetitions (dB): paired Wilcoxon and paired t-test, Holm over the 8 families ================\n');
pW = nan(2, nB, 2);   pT = pW;   nD = pW;   dM = pW;
for k = 1:2, for b = 1:nB, for r = 1:2
    a = res(:, 2, r, b, k);   z = res(:, 3, r, b, k);   ok = ~isnan(a) & ~isnan(z);   nD(r, b, k) = nnz(ok);
    if nnz(ok) < 6, continue; end
    dM(r, b, k) = mean(z(ok) - a(ok));   pW(r, b, k) = signrank(z(ok), a(ok));   [~, pT(r, b, k)] = ttest(z(ok), a(ok));
end, end, end
okD = ~isnan(pW);   hW = nan(size(pW));   hT = hW;   hW(okD) = claude_holm_adjust(pW(okD));   hT(okD) = claude_holm_adjust(pT(okD));
for k = 1:2
    fprintf('\n--- %s ---\n%-8s %-6s %4s %10s %12s %12s\n', cmp{k}, 'ROI', 'band', 'n', 'last-first', 'Wilcoxon Holm', 't-test Holm');
    for r = 1:2, for b = 1:nB
        fprintf('%-8s %-6s %4d %10.2f %12.3f %12.3f\n', roiNames{r}, bandNames{b}, nD(r, b, k), dM(r, b, k), hW(r, b, k), hT(r, b, k));
    end, end
end

%% 5. FIGURES
col =[0.00 0.45 0.74; 0.85 0.33 0.10; 0.47 0.67 0.19];
f1 = claude_figure_right('Experts movement window: spectra', 1400, 700);
W = {specG, specM, specE};
for r = 1:2, for g = 1:NG
    subplot(2, NG, (r - 1) * NG + g);  hold on;
    S = nan(nS, nF, 3);   m = ismember(repOf, groups{g});
    for w = 1:3, for s = 1:nS
        u = useP(s, m);   if ~any(u), continue; end
        a = reshape(double(W{w}(s, m, r, :)), nnz(m), nF);   S(s, :, w) = mean(a(u, :), 1, 'omitnan');
    end, end
    S = 10 * log10(S ./ mean(S, [2 3], 'omitnan'));   n = sum(~isnan(S(:, 1, 1)));
    for w = 1:3
        mu = mean(S(:, :, w), 1, 'omitnan');   e = std(S(:, :, w), 0, 1, 'omitnan') / sqrt(max(n, 1));
        fill([foi fliplr(foi)], [mu + e fliplr(mu - e)], col(w, :), 'FaceAlpha', 0.2, 'EdgeColor', 'none', 'HandleVisibility', 'off');
        plot(foi, mu, 'Color', col(w, :), 'LineWidth', 1.8);
    end
    xline(8, ':', 'Color', [.6 .6 .6]);  xline(15, ':', 'Color', [.6 .6 .6]);  xline(25, ':', 'Color', [.6 .6 .6]);
    xlim([2 40]);  grid on;  box on;  title(sprintf('%s, %s (n = %d)', roiNames{r}, groupNames{g}, n), 'FontSize', 10);
    if g == 1, ylabel('Power (dB re. expert mean)'); end
    if r == 2, xlabel('Hz'); end
    if r == 1 && g == 1, legend({'grasp', 'movement', 'exit'}, 'Location', 'northeast'); end
end, end
claude_same_ylim(f1);
sgtitle(sprintf('Experts, Task 2: spectrum around the grasp, during the movement (%.1f s) and around the exit; mean +/- SEM', MOVE_LEN));
if SAVE_FIGS, exportgraphics(f1, [fig_dir '/MW1_spectra.png'], 'Resolution', 120); end
for k = 1:2
    f2 = claude_figure_right(['Experts movement window: modulation ' cshort{k}], 1100, 750);
    for r = 1:2, for b = 1:nB
        subplot(2, nB, (r - 1) * nB + b);  hold on;
        mu = nan(1, NG);   se = nan(1, NG);
        for g = 1:NG
            v = res(:, g, r, b, k);   v = v(~isnan(v));   if isempty(v), continue; end
            plot(g + 0.24 * (rand(numel(v), 1) - 0.5), v, '.', 'Color', [.6 .6 .6], 'MarkerSize', 10);   % one dot per expert
            mu(g) = mean(v);   se(g) = std(v) / sqrt(numel(v));
        end
        errorbar(1, mu(1), se(1), 'o', 'Color', col(2, :), 'MarkerFaceColor', col(2, :), 'LineWidth', 1.8, 'MarkerSize', 7);   % all 20 reps
        errorbar(2:3, mu(2:3), se(2:3), '-o', 'Color', col(2, :), 'MarkerFaceColor', col(2, :), 'LineWidth', 1.8, 'MarkerSize', 7);   % first 3 -> last 3
        for g = find(~isnan(mu))
            if padj(g, r, b, k) < 0.05, text(g, mu(g) + se(g) + 0.15, '*', 'HorizontalAlignment', 'center', 'FontSize', 18); end
        end
        yline(0, 'k');  xticks(1:NG);  xticklabels(groupNames);  xlim([0.4 NG + 0.6]);  grid on;  box on;  ylabel('Modulation (dB)');
        title(sprintf('%s - %s', roiNames{r}, bandNames{b}));
    end, end
    claude_same_ylim(f2, 0.05);
    sgtitle(sprintf('Experts, Task 2: %s (dot = expert, * = Holm p < 0.05)', cmp{k}));
    if SAVE_FIGS, exportgraphics(f2, [fig_dir '/MW2_modulation_' cshort{k} '.png'], 'Resolution', 120); end
end
mm = mean(resC, 1, 'omitnan');
CL = [min(mm, [], 'all') max(mm, [], 'all')];
if ~all(isfinite(CL)) || CL(2) == 0
    CL = [-1 1];
elseif CL(1) >= 0
    CL = [0 CL(2)];                      % no negative value in any map: the scale starts at 0
else
    CL = max(abs(CL)) * [-1 1];          % values of both signs: symmetric scale
end
fprintf('\nTopographies: common colour scale %.2f to %.2f dB\n', CL(1), CL(2));
for b = 1:nB
    f3 = claude_figure_right(['Experts movement window: topographies ' bandNames{b}], 1300, 650);   set(f3, 'Color', 'w');
    for k = 1:2, for g = 1:NG
        subplot(2, NG, (k - 1) * NG + g);
        v = squeeze(mean(resC(:, g, :, b, k), 1, 'omitnan'))';   n = nnz(~isnan(resC(:, g, 1, b, k)));
        topoplot(v, EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'off', 'maplimits', CL);
        title(sprintf('%s, %s (n = %d)', cshort{k}, groupNames{g}, n), 'FontSize', 11);
    end, end
    shrink_axes(f3);
    colormap(f3, 'jet');   cb = colorbar('Position', [0.93 0.2 0.012 0.6]);   cb.Label.String = 'Modulation (dB)';
    sgtitle(sprintf('Experts, Task 2 - %s - movement vs grasp window (top) and vs exit window (bottom)', bandNames{b}));
    if SAVE_FIGS, print(f3, fullfile(fig_dir, sprintf('MW3_topo_%s.png', bandNames{b})), '-dpng', '-r110'); end
end

% theta: same layout as above, its own colour scale
mt = mean(resT, 1, 'omitnan');
CLt = [min(mt, [], 'all') max(mt, [], 'all')];
if ~all(isfinite(CLt)) || CLt(2) == 0
    CLt = [-1 1];
elseif CLt(1) >= 0
    CLt = [0 CLt(2)];                    % no negative value in any map: the scale starts at 0
else
    CLt = max(abs(CLt)) * [-1 1];        % values of both signs: symmetric scale
end
fprintf('Theta topographies: colour scale %.2f to %.2f dB\n', CLt(1), CLt(2));
f3 = claude_figure_right('Experts movement window: topographies Theta', 1300, 650);   set(f3, 'Color', 'w');
for k = 1:2, for g = 1:NG
    subplot(2, NG, (k - 1) * NG + g);
    v = squeeze(mean(resT(:, g, :, k), 1, 'omitnan'))';   n = nnz(~isnan(resT(:, g, 1, k)));
    topoplot(v, EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'off', 'maplimits', CLt);
    title(sprintf('%s, %s (n = %d)', cshort{k}, groupNames{g}, n), 'FontSize', 11);
end, end
shrink_axes(f3);
colormap(f3, 'jet');   cb = colorbar('Position', [0.93 0.2 0.012 0.6]);   cb.Label.String = 'Modulation (dB)';
sgtitle({'Experts, Task 2 - low-frequency power 4-8 Hz (called theta in the other analyses) - movement vs grasp window (top) and vs exit window (bottom)', ...
    'with a 0.2 s window this band also contains power below 4 Hz and some alpha: it is not a true theta peak'}, 'FontSize', 11);
if SAVE_FIGS, print(f3, fullfile(fig_dir, 'MW3_topo_Theta.png'), '-dpng', '-r110'); end

fprintf('\nFigures: %s\n', fig_dir);

%% Local functions
function shrink_axes(f)
% leaves room at the top of the figure so the main title does not overlap the panel titles
    ax = findobj(f, 'Type', 'axes');
    for k = 1:numel(ax)
        p = get(ax(k), 'Position');
        set(ax(k), 'Position', [p(1) p(2) * 0.88 p(3) p(4) * 0.88]);
    end
end

function [A, B] = putw(A, B, s, k, wm, roiIdx, fiB)
% store one window of one point: ROI spectra into A [subj x slot x roi x freq], band power per channel into B [subj x slot x chan x band]
    for r = 1:numel(roiIdx), A(s, k, r, :) = mean(wm(roiIdx{r}, :), 1); end
    for b = 1:size(fiB, 1), B(s, k, :, b) = mean(wm(:, fiB(b, :)), 2); end
end
