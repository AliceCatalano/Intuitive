% claude_BrainBehaviour_mixed.m
% =====================================================================================================
% STEP 1 of the "reset" plan: is the EEG of a repetition tied to HOW the person performed it, and does it follow practice?
% Instead of first vs last (2 repetitions per scenario) every repetition is used, with a linear mixed model per resident / expert.
%
%   GROUP = 'IR'  residents (6 scenarios x up to 10 repetitions)      GROUP = 'IE'  experts, Task 2 (1 scenario x 20 repetitions)
%
% EEG measure per repetition = mean over its used suture points of the modulation of the 4 s movement window (dB), as in
% claude_Res_MovementWindow.m / claude_Exp_MovementWindow.m (same windows, spectrum, bands, ROIs, 3 SD rule). Alpha 8-15, Beta 15-25 Hz,
% Motor and Frontal, vs the grasp window and vs the exit window = 8 outcomes.
% !! ALL repetitions are used here (successful or not): a learning curve and a speed coupling need the repetitions that were NOT yet
% !! successful. (The "successful only" rule of the movement-window scripts cannot be applied to a learning curve.)
% A point is used if it has the three windows and grasp -> exit >= 5 s; a repetition needs >= 2 used points.
%
% Models, one per outcome (Scene = categorical, fixed; Resident = random):
%   A  SPEED COUPLING   y ~ Scene + zTime  + (1 + zTime  | Resident)   zTime  = log(execution time) minus the resident's mean in that scene
%                       (slope > 0: the slower repetitions of the same person in the same scene have the higher EEG value)
%   B  SCORE COUPLING   y ~ Scene + zScore + (1 | Resident)            zScore = performance score minus the resident's mean in that scene (residents only)
%   C  PRACTICE TREND   y ~ Scene + zRep   + (1 + zRep   | Resident)   zRep   = repetition number within the scene, centred per resident and scene
% If a random-slope model does not converge the script falls back to a random intercept and says so.
% Holm over all (outcomes x models) tests. Then, per resident, the slope of the same relation (scene-centred), to see whether people go
% in the SAME direction: mean slope, SD of slopes across residents, number positive / negative, sign test.
% Figures: DataStructures/Figures_<GROUP>_BrainBehaviour/  BB1_speed_slopes.png, BB2_practice_slopes.png (grey dot = one person's slope,
% coloured = mean +/- SEM). Needs the movement-window .mat (RUN the movement-window script first).
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath(fileparts(mfilename('fullpath')));
GROUP     = 'IE';            % 'IR' residents | 'IE' experts Task 2
SAVE_FIGS = true;
MOVE_LEN  = 4;   MIN_GE = 5;   MIN_PTS = 2;
D = '/home/acatalano/Desktop/Intuitive/DataStructures/';
if strcmp(GROUP, 'IR'), W = load([D sprintf('MovementWindow_IR_end_%gs.mat', MOVE_LEN)]); NS = 6; NR = 10; gname = 'Residents';
else,                   W = load([D sprintf('MovementWindow_IE_T2_end_%gs.mat', MOVE_LEN)]); NS = 1; NR = 20; gname = 'Experts (Task 2)'; end
subjects = W.subjects(:)';   nS = numel(subjects);   foi = W.foi;   nSlot = size(W.GE, 2);
fig_dir = [D sprintf('Figures_%s_BrainBehaviour', GROUP)];   if SAVE_FIGS && ~exist(fig_dir, 'dir'), mkdir(fig_dir); end
roiNames = {'Motor', 'Frontal'};   bandNames = {'Alpha', 'Beta'};   bandLim = [8 15; 15 25];   nB = 2;
fiB = false(nB, numel(foi));   for b = 1:nB, fiB(b, :) = foi >= bandLim(b, 1) & foi < bandLim(b, 2) + (b == nB) * 0.01; end
if strcmp(GROUP, 'IR'), scOf = ceil((1:nSlot) / 40);  repOf = mod(ceil((1:nSlot) / 4) - 1, 10) + 1;
else,                   scOf = ones(1, nSlot);        repOf = ceil((1:nSlot) / 4); end

%% 1. EEG: modulation per point -> per repetition
useP = W.valid & (W.GE >= MIN_GE);                                  % ALL repetitions
Pg = nan(nS, nSlot, 2, nB);   Pm = Pg;   Pe = Pg;
for b = 1:nB
    Pg(:, :, :, b) = mean(double(W.specG(:, :, :, fiB(b, :))), 4, 'omitnan');
    Pm(:, :, :, b) = mean(double(W.specM(:, :, :, fiB(b, :))), 4, 'omitnan');
    Pe(:, :, :, b) = mean(double(W.specE(:, :, :, fiB(b, :))), 4, 'omitnan');
end
cmp = {'vs grasp', 'vs exit'};   MODP = {10 * log10(Pm ./ Pg), 10 * log10(Pm ./ Pe)};
for k = 1:2                                                        % 3 SD rule per band at subject level, on the used points
    A = MODP{k};   A(~repmat(useP, [1 1 2 nB])) = NaN;   Sx.Mod_all = permute(A, [4 3 1 2]);
    [~, isOut] = claude_drop_outliers(Sx, [gname ' ' cmp{k}], subjects);
    for b = 1:nB, A(isOut(:, b), :, :, b) = NaN; end
    MODP{k} = A;
end
Y = nan(nS, NS, NR, 2, nB, 2);                                      % resident x scene x rep x roi x band x comparison
for s = 1:nS, for sc = 1:NS, for rp = 1:NR
    m = find(scOf == sc & repOf == rp);
    for k = 1:2, for b = 1:nB, for r = 1:2
        v = MODP{k}(s, m, r, b);   if nnz(~isnan(v)) >= MIN_PTS, Y(s, sc, rp, r, b, k) = mean(v, 'omitnan'); end
    end, end, end
end, end, end

%% 2. BEHAVIOUR per repetition
Time = nan(nS, NS, NR);   Score = nan(nS, NS, NR);
if strcmp(GROUP, 'IR')
    P = load([D 'performanceStruct_IR_updated.mat']);
    for g = 1:numel(P.GlobalData)
        s = find(strcmp(subjects, strtok(P.GlobalData(g).ID, '_')));   if isempty(s), continue; end
        for q = 1:numel(P.GlobalData(g).Scenarios)
            sc = P.GlobalData(g).Scenarios(q).ScenarioID;   Tr = P.GlobalData(g).Scenarios(q).Trials;
            for i = 1:numel(Tr), if Tr(i).TrialID <= NR, Time(s, sc, Tr(i).TrialID) = Tr(i).Time;   Score(s, sc, Tr(i).TrialID) = Tr(i).Score; end, end
        end
    end
else
    X = load([D 'Experts_Task2_PathLength_Times.mat']);   Time(:, 1, :) = reshape(X.ExecTime_Matrix, nS, 1, NR);   % same subject order as the times files (check!)
end
fprintf('\n=== %s: ALL repetitions with >= %d used points; Time available for %d repetitions ===\n', gname, MIN_PTS, nnz(~isnan(Time)));

%% 3. LONG TABLE (one row = one repetition of one person, per outcome the NaNs are dropped when fitting)
[si, sj, sk] = ind2sub(size(Time), find(~isnan(Time) & any(~isnan(reshape(Y, nS, NS, NR, [])), 4)));
T = table(categorical(subjects(si))', categorical(sj), sk, log(Time(sub2ind(size(Time), si, sj, sk))), Score(sub2ind(size(Time), si, sj, sk)), ...
          'VariableNames', {'Person', 'Scene', 'Rep', 'logTime', 'Score'});
T.idx = [si sj sk];
T.zTime = nan(height(T), 1);   T.zScore = T.zTime;   T.zRep = T.zTime;
for s = 1:nS, for sc = 1:NS
    m = si == s & sj == sc;   if ~any(m), continue; end
    T.zTime(m) = T.logTime(m) - mean(T.logTime(m));   T.zScore(m) = T.Score(m) - mean(T.Score(m), 'omitnan');   T.zRep(m) = T.Rep(m) - mean(T.Rep(m));
end, end
fprintf('Rows (repetitions): %d from %d people\n', height(T), numel(unique(si)));

%% 4. MIXED MODELS
mods = {'A speed (zTime)', 'zTime'; 'B score (zScore)', 'zScore'; 'C practice (zRep)', 'zRep'};
if strcmp(GROUP, 'IE'), mods = mods([1 3], :); end
nM = size(mods, 1);
est = nan(2, nB, 2, nM);   pr = est;   nObs = est;   slopes = nan(nS, 2, nB, 2, nM);
for m = 1:nM
    pred = mods{m, 2};
    for k = 1:2, for b = 1:nB, for r = 1:2
        idx = sub2ind(size(Y), T.idx(:, 1), T.idx(:, 2), T.idx(:, 3), r * ones(height(T), 1), b * ones(height(T), 1), k * ones(height(T), 1));
        T.y = Y(idx);   ok = ~isnan(T.y) & ~isnan(T.(pred));   Tm = T(ok, :);   nObs(r, b, k, m) = height(Tm);
        if height(Tm) < 30 || numel(unique(Tm.Person)) < 6, continue; end
        if NS > 1, fixed = ['y ~ Scene + ' pred];   else, fixed = ['y ~ ' pred]; end
        lme = [];
        try
            if strcmp(pred, 'zScore'), error('intercept only'); end
            lme = fitlme(Tm, [fixed ' + (1 + ' pred ' | Person)']);
        catch
            try
                lme = fitlme(Tm, [fixed ' + (1 | Person)']);
                if ~strcmp(pred, 'zScore'), fprintf('   [random intercept only] %s %s %s %s\n', roiNames{r}, bandNames{b}, cmp{k}, mods{m, 1}); end
            catch
            end
        end
        if isempty(lme), continue; end
        c = lme.Coefficients;   i = strcmp(c.Name, pred);   est(r, b, k, m) = c.Estimate(i);   pr(r, b, k, m) = c.pValue(i);
        yy = Tm.y;   xx = Tm.(pred);                                % per-person slope on scene-centred data
        for s = 1:nS
            q = Tm.idx(:, 1) == s;   if nnz(q) < 5, continue; end
            yc = yy(q);   sc = Tm.idx(q, 2);   for u = unique(sc)', yc(sc == u) = yc(sc == u) - mean(yc(sc == u)); end
            xc = xx(q);   if std(xc) > 0, slopes(s, r, b, k, m) = (xc' * yc) / (xc' * xc); end
        end
    end, end, end
end
okp = ~isnan(pr);   hp = nan(size(pr));   hp(okp) = claude_holm_adjust(pr(okp));
fprintf('\n================ mixed models: fixed slope of y (dB) per unit of predictor, Holm p over %d tests ================\n', nnz(okp));
fprintf('zTime: log-time units (0.1 = 10%% slower) | zScore: score points | zRep: one repetition\n');
for m = 1:nM
    fprintf('\n--- model %s ---\n%-8s %-6s %-10s %8s %10s %6s | %6s %6s %5s %5s %9s\n', mods{m, 1}, 'ROI', 'band', 'comparison', 'slope', 'Holm p', 'obs', ...
        'mean', 'SD', 'n+', 'n-', 'sign p');
    for r = 1:2, for b = 1:nB, for k = 1:2
        sl = squeeze(slopes(:, r, b, k, m));   sl = sl(~isnan(sl));
        if isempty(sl), npos = NaN; nneg = NaN; sp = NaN; else, npos = nnz(sl > 0); nneg = nnz(sl < 0); sp = 2 * min(0.5, binocdf(min(npos, nneg), npos + nneg, 0.5)); end
        fprintf('%-8s %-6s %-10s %8.3f %10.3f %6d | %6.3f %6.3f %5d %5d %9.3f\n', roiNames{r}, bandNames{b}, cmp{k}, est(r, b, k, m), hp(r, b, k, m), ...
            nObs(r, b, k, m), mean(sl), std(sl), npos, nneg, sp);
    end, end, end
end
fprintf('\nColumns to the right of "|": per-person slopes (mean, SD across people, how many positive / negative, two-sided sign test, NOT corrected).\n');

%% 5. FIGURES: per-person slopes, speed coupling (model A) and practice trend (model C)
col = [0.85 0.33 0.10];   fn = {'BB1_speed_slopes', 'BB2_practice_slopes'};   mi = [1 nM];   ttl = {'speed coupling (slope per log time)', 'practice trend (slope per repetition)'};
for f = 1:2
    fh = claude_figure_right([gname ' ' ttl{f}], 1000, 700);
    for r = 1:2, for b = 1:nB
        subplot(2, nB, (r - 1) * nB + b);  hold on;
        mu = nan(1, 2);   se = mu;
        for k = 1:2
            sl = squeeze(slopes(:, r, b, k, mi(f)));   sl = sl(~isnan(sl));   if isempty(sl), continue; end
            plot(k + 0.24 * (rand(numel(sl), 1) - 0.5), sl, '.', 'Color', [.6 .6 .6], 'MarkerSize', 10);
            mu(k) = mean(sl);   se(k) = std(sl) / sqrt(numel(sl));
        end
        errorbar(1:2, mu, se, '-o', 'Color', col, 'MarkerFaceColor', col, 'LineWidth', 1.8, 'MarkerSize', 7);
        for k = 1:2, if hp(r, b, k, mi(f)) < 0.05, text(k, mu(k) + se(k), '*', 'FontSize', 18, 'HorizontalAlignment', 'center'); end, end
        yline(0, 'k');  xticks(1:2);  xticklabels(cmp);  xlim([0.4 2.6]);  grid on;  box on;  ylabel('dB per unit');  title(sprintf('%s - %s', roiNames{r}, bandNames{b}));
    end, end
    claude_same_ylim(fh, 0.05);
    sgtitle(sprintf('%s: %s | dot = person, * = Holm p < 0.05 of the mixed model', gname, ttl{f}));
    if SAVE_FIGS, exportgraphics(fh, [fig_dir '/' fn{f} '.png'], 'Resolution', 120); end
end
fprintf('\nFigures: %s\n', fig_dir);
