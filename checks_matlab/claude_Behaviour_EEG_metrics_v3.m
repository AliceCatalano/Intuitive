% claude_Behaviour_EEG_metrics_v3.m
% =====================================================================================================
% Do the EEG features predict our behaviour metrics beyond duration, scenario and repetition?
% BEHAVIOUR (only these)
%   one row per SUTURE (repetition)   completion time   our matrices (ExecTime_Matrix), log
%                                     needle path length our matrices (PathLength_Matrix), log
%                                     accuracy score    scores.accuracy_score of the metrics file (higher = better)
%                                     total score       scores.final_score_percent (includes the simulator's own time)
%   one row per STITCH (point)        stitch time       grasp -> exit from our EEG events, log
% EEG: the features of each point saved by claude_Behaviour_EEG_points_v2.m (tableI_points.csv):
%   betaMotor, betaFrontal (movement minus grasp, dB), lowFreqF (movement minus exit, dB, Frontal), flatAlpha (Motor).
%   A suture = mean over its points with all four features (at least 2 points).
% MODELS
%   path, accuracy, total score:  y ~ logT_w + logT_b + Scene + Rep                  (+ EEG within)
%   completion time: y ~ Scene + Rep                                    (+ EEG within)
%   stitch time:     y ~ Scene + Rep + Point                            (+ EEG within)
%     logT_w = log completion time minus the subject's mean in that scenario (Task 1: minus the subject's mean);
%     logT_b = the subject's mean
%   Experts Task 2: no Scene.  Experts Task 1: no Rep (each suture once).
%   Block test of the 4 EEG features (likelihood ratio, 4 df), Holm over the 5 outcomes of a dataset.
%   Leave-one-subject-out R2 (within person) with and without EEG.  All slopes with 95 % CI.
% Movement window 4 s (points >= 5 s) and 2 s (points >= 3 s).  All repetitions.  No test between groups.
% Output: tableJ_sutures.csv, tableJ_block_tests.csv, tableJ_slopes.csv, figs/J_slopes.png
% =====================================================================================================
clear; close all; clc;
addpath '/home/acatalano/Desktop/Intuitive';
ROOT = '/home/acatalano/Desktop/Intuitive/';   D = [ROOT 'DataStructures/'];   OUT = [ROOT 'checks_matlab/'];
BEH  = [ROOT 'BehavioraldVRKData/'];           PL = [ROOT 'Path Length, Time, ERD, ERS/'];
WIN = [4 2];   MIN_GE = WIN + 1;   MIN_PTS = 2;
feat = {'betaMotor', 'betaFrontal', 'lowFreqF', 'flatAlpha'};   nF = numel(feat);
setNames = {'Residents', 'Experts Task 2', 'Experts Task 1'};
A = readtable([OUT 'tableI_points.csv'], 'TextType', 'char');

%% 1. OUR BEHAVIOUR MATRICES (rows = subjects)
P  = load([D 'performanceStruct_IR_updated.mat']);   idIR = strtok({P.GlobalData.ID}', '_');   % rows of the residents' matrices
idIE = {'IE01'; 'IE02'; 'IE03'; 'IE04'; 'IE05'; 'IE07'; 'IE08'; 'IE09'; 'IE10'; 'IE11'};       % rows of the experts' matrices
R1 = load([D 'Residents_PathLength_ExecTime.mat']);
R2 = load([D 'Experts_Task2_PathLength_Times.mat']);
T1t = load([PL 'Experts_Task1_ExecTime.mat']);   T1p = load([PL 'Experts_Task1_PathLength.mat']);
Gr = {load([D 'GraspERD_Times_IR.mat']), load([D 'GraspERD_Times_IE_T2.mat']), load([D 'GraspERD_Times_IE.mat'])};   % for the row check
Ex = {load([D 'ExitERS_Times_IR.mat']),  load([D 'ExitERS_Times_IE_T2.mat']),  load([D 'ExitERS_Times_IE.mat'])};

%% 2. ONE ROW PER SUTURE: behaviour, plus a check that the matrix rows belong to the right subject
S = cell(1, 3);
for d = 1:3
    a = A(strcmp(A.dataset, setNames{d}), :);
    [u, ~, g] = unique(a(:, {'subject', 'scene', 'rep'}));
    n = height(u);
    u.time = nan(n, 1);   u.path = u.time;   u.accuracy = u.time;   u.score = u.time;
    u.span = nan(n, 1);                     % first grasp -> last exit, only if all 4 stitches are marked
    for i = 1:n
        subj = u.subject{i};   sc = u.scene(i);   rp = u.rep(i);
        if d == 1
            s = find(strcmp(idIR, subj));
            u.time(i) = R1.ExecTime_Matrix(s, sc, rp);       u.path(i) = R1.PathLength_Matrix(s, sc, rp);
        elseif d == 2
            s = find(strcmp(idIE, subj));
            u.time(i) = R2.ExecTime_Matrix(s, rp);           u.path(i) = R2.PathLength_Matrix(s, rp);
        else
            s = find(strcmp(idIE, subj));
            u.time(i) = T1t.ExecTime_Matrix(s, sc);          u.path(i) = T1p.PathLength_Matrix(s, sc);
        end
        k = find(strcmp(Ex{d}.subjects, subj));
        if d == 1,     tg = Gr{d}.LastGraspBeforeEntry(k, sc, rp, :);   te = Ex{d}.ValidExitTimes(k, sc, rp, :);
        elseif d == 2, tg = Gr{d}.LastGraspBeforeEntry(k, rp, :);       te = Ex{d}.ValidExitTimes(k, rp, :);
        else,          tg = Gr{d}.LastGraspBeforeEntry(k, sc, :);       te = Ex{d}.ValidExitPunctureMatrix(k, sc, :);
        end
        if all(~isnan(tg(:))) && all(~isnan(te(:))), u.span(i) = max(te(:)) - min(tg(:)); end
        f = metrics_file(BEH, P, d, subj, sc, rp);
        if ~isempty(f)
            J = jsondecode(fileread(f));
            if isfield(J, 'scores') && isfield(J.scores, 'accuracy_score'), u.accuracy(i) = J.scores.accuracy_score; end
            if isfield(J, 'scores') && isfield(J.scores, 'final_score_percent'), u.score(i) = J.scores.final_score_percent; end
        end
    end
    u.dataset = repmat(setNames(d), n, 1);
    S{d} = u;
    ids = unique(u.subject);   r = nan(numel(ids), 1);
    for i = 1:numel(ids)
        q = strcmp(u.subject, ids{i}) & isfinite(u.time) & isfinite(u.span);
        if nnz(q) > 3, r(i) = corr(u.time(q), u.span(q)); end
    end
    fprintf(['%s: %d sutures | time %d | path %d | accuracy score %d | total score %d\n' ...
        '   row check, completion time vs first grasp -> last exit, per subject: median r = %.2f, lowest r = %.2f\n'], ...
        setNames{d}, n, nnz(isfinite(u.time)), nnz(isfinite(u.path)), nnz(isfinite(u.accuracy)), nnz(isfinite(u.score)), median(r, 'omitnan'), min(r));
end

%% 3. MODELS
outcomes = {'completion time', 'path length', 'accuracy score', 'stitch time', 'total score'};
BT = table();   SL = table();
for d = 1:3
    a = A(strcmp(A.dataset, setNames{d}), :);
    for w = 1:2
        cols = strcat(feat, sprintf('_%ds', WIN(w)));
        V = a{:, cols};   ok = all(~isnan(V), 2) & a.GE >= MIN_GE(w);
        a2 = a(ok, :);   V = V(ok, :);
        for f = 1:nF                                                    % 3 SD rule on the subject means
            [g, ids] = findgroups(a2.subject);
            bad = claude_outlier_flag(splitapply(@mean, V(:, f), g), 3);
            if any(bad)
                fprintf('  %s %d s: subject removed (3 SD, %s): %s\n', setNames{d}, WIN(w), feat{f}, strjoin(ids(bad)', ', '));
                keep = ~ismember(a2.subject, ids(bad));   a2 = a2(keep, :);   V = V(keep, :);
            end
        end
        for o = 1:numel(outcomes)
            if o ~= 4                                                    % one row per suture
                [u, ~, g] = unique(a2(:, {'subject', 'scene', 'rep'}));
                X = nan(height(u), nF);
                for f = 1:nF, X(:, f) = splitapply(@mean, V(:, f), g); end
                enough = accumarray(g, 1) >= MIN_PTS;
                [~, row] = ismember(u, S{d}(:, {'subject', 'scene', 'rep'}));
                b = S{d}(row, :);
                if o == 1, y = log(b.time); elseif o == 2, y = log(b.path); elseif o == 3, y = b.accuracy; else, y = b.score; end
                lt = log(b.time);   point = ones(height(u), 1);
                use = enough & isfinite(y) & isfinite(lt);
            else                                                         % one row per stitch
                u = a2(:, {'subject', 'scene', 'rep'});   X = V;   point = a2.point;
                y = log(a2.GE);   lt = y;   use = isfinite(y);
            end
            M = table(categorical(u.subject(use)), categorical(u.scene(use)), u.rep(use), categorical(point(use)), y(use), ...
                'VariableNames', {'subject', 'Scene', 'Rep', 'Point', 'y'});
            g = findgroups(M.subject);   gs = findgroups(M.subject, M.Scene);
            if d == 3, gs = g; end                % Task 1: one suture per scenario, so the time is centred within subject
            lt = lt(use);   m1 = splitapply(@mean, lt, gs);   m2 = splitapply(@mean, lt, g);
            M.logT_w = lt - m1(gs);   M.logT_b = m2(g);
            X = X(use, :);
            for f = 1:nF, mm = splitapply(@mean, X(:, f), g);   M.([feat{f} '_w']) = X(:, f) - mm(g);   M.([feat{f} '_b']) = mm(g); end

            base = 'y ~ 1';
            if d ~= 2, base = [base ' + Scene']; end %#ok<AGROW>
            if d ~= 3, base = [base ' + Rep']; end %#ok<AGROW>
            if o == 2 || o == 3 || o == 5, base = [base ' + logT_w + logT_b']; end %#ok<AGROW>
            if o == 4, base = [base ' + Point']; end %#ok<AGROW>
            [r, sl] = block_model(M, base, feat);
            lab = table(setNames(d), outcomes(o), WIN(w), 'VariableNames', {'dataset', 'outcome', 'window_s'});
            BT = [BT; [lab r]]; %#ok<AGROW>
            SL = [SL; [repmat(lab, height(sl), 1) sl]]; %#ok<AGROW>
        end
    end
end
BT.p_holm = nan(height(BT), 1);
for d = 1:3
    for w = 1:2
        i = find(strcmp(BT.dataset, setNames{d}) & BT.window_s == WIN(w));
        BT.p_holm(i) = claude_holm_adjust(BT.p_block(i));
    end
end
fprintf('\n================ BLOCK TESTS (Holm over the 5 outcomes of a dataset and window) ================\n');
disp(BT);
fprintf('\n================ EEG slopes (standardised, 95 %% CI) ================\n');
disp(SL(endsWith(SL.term, '_w') & ~startsWith(SL.term, 'logT'), {'dataset', 'outcome', 'window_s', 'term', 'std', 'std_lo', 'std_hi', 'p'}));
writetable(BT, [OUT 'tableJ_block_tests.csv']);
writetable(SL, [OUT 'tableJ_slopes.csv']);
writetable(vertcat(S{:}), [OUT 'tableJ_sutures.csv']);

%% 4. FIGURE: within-person EEG slopes, 4 s window, one panel per outcome
fig = figure('Color', 'w', 'Position', [50 50 2100 600]);
col = [0.85 0.33 0.10; 0.00 0.30 0.70; 0.30 0.65 0.90];
isEEG = endsWith(SL.term, '_w') & ~startsWith(SL.term, 'logT') & SL.window_s == 4;
lim = 1.1 * max(abs([SL.std_lo(isEEG); SL.std_hi(isEEG)]));
tl = tiledlayout(1, 5, 'TileSpacing', 'compact');
for o = 1:5
    nexttile;   hold on;   h = gobjects(1, 3);
    for d = 1:3
        for f = 1:nF
            i = find(isEEG & strcmp(SL.dataset, setNames{d}) & strcmp(SL.outcome, outcomes{o}) & strcmp(SL.term, [feat{f} '_w']));
            yy = nF + 1 - f + 0.22 * (2 - d);
            plot([SL.std_lo(i) SL.std_hi(i)], [yy yy], '-', 'Color', col(d, :), 'LineWidth', 1.6);
            h(d) = plot(SL.std(i), yy, 'o', 'Color', col(d, :), 'MarkerFaceColor', col(d, :));
        end
    end
    xline(0, 'k');   xlim([-lim lim]);   ylim([0.5 nF + 0.5]);   yticks(1:nF);   yticklabels(flip(feat));   grid on;   box on;
    title(outcomes{o});   xlabel('standardised slope (95 % CI)');
end
lg = legend(h, setNames, 'Orientation', 'horizontal');   lg.Layout.Tile = 'south';
title(tl, {'Within person: EEG and our behaviour metrics, 4 s window', 'different tasks and repetition structure: no test between groups'});
exportgraphics(fig, [OUT 'figs/J_slopes.png'], 'Resolution', 200);
fprintf('\nSaved tableJ_sutures.csv, tableJ_block_tests.csv, tableJ_slopes.csv, figs/J_slopes.png\n');

%% ======================================================================================================
function [r, sl] = block_model(M, base, feat)
% mixed model with and without the four EEG features (same random part), leave-one-subject-out R2, slopes with CI
    w = strcat(feat, '_w');   b = strcat(feat, '_b');   nF = numel(feat);
    full = [base ' + ' strjoin(w, ' + ')];
    ran = [' + (1 | subject)' sprintf(' + (%s - 1 | subject)', w{:})];   model = 'random slopes';
    try
        m0 = fitlme(M, [base ran]);   m1 = fitlme(M, [full ran]);
    catch err
        fprintf('  random slopes failed (%s): intercept only\n', err.message);
        ran = ' + (1 | subject)';   model = 'intercept only';
        m0 = fitlme(M, [base ran]);   m1 = fitlme(M, [full ran]);
    end
    chi = max(0, 2 * (m1.LogLikelihood - m0.LogLikelihood));
    ids = categories(removecats(M.subject));
    h0 = nan(height(M), 1);   h1 = h0;
    for i = 1:numel(ids)
        te = M.subject == ids{i};
        h0(te) = predict(fitlme(M(~te, :), [base ' + (1 | subject)']), M(te, :), 'Conditional', false);
        h1(te) = predict(fitlme(M(~te, :), [full ' + (1 | subject)']), M(te, :), 'Conditional', false);
    end
    g = findgroups(M.subject);   center = @(v) v - group_mean(v, g);
    r2 = @(h) 1 - sum((center(M.y) - center(h)).^2) / sum(center(M.y).^2);
    r = table(height(M), numel(ids), {model}, chi, 1 - chi2cdf(chi, nF), r2(h0), r2(h1), ...
        'VariableNames', {'n_rows', 'n_subj', 'random_part', 'chi2', 'p_block', 'loso_within_R2_base', 'loso_within_R2_eeg'});
    s1 = slopes(fitlme(M, [full ran], 'FitMethod', 'REML'), M);
    s2 = slopes(fitlme(M, [full ' + ' strjoin(b, ' + ') ran], 'FitMethod', 'REML'), M);
    sl = [s1; s2(ismember(s2.term, b), :)];
end

function s = slopes(lme, M)
    c = lme.Coefficients;   ci = coefCI(lme, 'DFMethod', 'satterthwaite');
    [~, ~, st] = fixedEffects(lme, 'DFMethod', 'satterthwaite');
    term = c.Name(:);   n = numel(term);
    g = findgroups(M.subject);   sdy = std(M.y - group_mean(M.y, g));
    k = nan(n, 1);                                              % standardisation, continuous terms only
    for i = 1:n
        if ismember(term{i}, M.Properties.VariableNames), k(i) = std(M.(term{i})) / sdy; end
    end
    s = table(term, c.Estimate, ci(:, 1), ci(:, 2), c.Estimate .* k, ci(:, 1) .* k, ci(:, 2) .* k, st.pValue, ...
        'VariableNames', {'term', 'b', 'lo', 'hi', 'std', 'std_lo', 'std_hi', 'p'});
end

function m = group_mean(v, g)
    mm = splitapply(@mean, v, g);   m = mm(g);
end

function f = metrics_file(BEH, P, d, subj, sc, rp)
% the metrics file of one suture ('' if there is none); same rule as in claude_Behaviour_EEG_points_v2.m
    f = '';
    if d == 1
        for g = 1:numel(P.GlobalData)
            if ~strcmp(strtok(P.GlobalData(g).ID, '_'), subj), continue; end
            q = find([P.GlobalData(g).Scenarios.ScenarioID] == sc);   if isempty(q), continue; end
            Tr = P.GlobalData(g).Scenarios(q(1)).Trials;   k = find([Tr.TrialID] == rp);   if isempty(k), continue; end
            L = dir(fullfile(BEH, 'IR_metrics', '**', Tr(k(1)).FileName));
            if ~isempty(L), f = fullfile(L(1).folder, L(1).name); end
        end
    else
        L = dir(fullfile(BEH, 'IE_metrics', [subj '_metrics'], '**', '*.json'));
        if d == 2, pat = sprintf('^%s_4_%d_metrics', lower(subj), rp); else, pat = sprintf('^%s_%d_metrics', lower(subj), sc); end
        names = lower({L.name});
        k = find(~cellfun(@isempty, regexp(names, pat, 'once')));
        if isempty(k), return; end
        [~, o] = sort(names(k));   k = k(o(end));
        f = fullfile(L(k).folder, L(k).name);
    end
end
