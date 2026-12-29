% claude_Behaviour_EEG_points_v2.m
% =====================================================================================================
% Does the EEG of a suture point predict its behaviour beyond duration, scenario, repetition and point?
% One row per SUTURE POINT. One block test per model: the four EEG features together.
%
% BEHAVIOUR of a point
%   speed     log(grasp -> exit, s), from the EEG events
%   accuracy  log(needle distance + 0.1 mm), mean of the entry and exit hole of that point (metrics .json; LOWER = better)
% EEG of a point (movement window before the exit), fixed in advance
%   betaMotor, betaFrontal  beta 15-25 Hz, movement minus grasp, dB
%   lowFreqF                4-8 Hz, movement minus exit, dB, Frontal
%   flatAlpha               8-15 Hz above the 1/f fit (FOOOF 3-35 Hz, Welch), Motor
% MODELS (mixed, per dataset)
%   accuracy:  y ~ logT_w + logT_b + Scene + Rep + Point            (+ EEG within)
%   speed:     y ~ Scene + Rep + Point                              (+ EEG within)
%     logT_w = log-time minus the mean of that subject in that scenario;  logT_b = mean log-time of the subject
%     EEG within = feature minus the mean of that subject
%   Residents: all terms.  Experts Task 2: no Scene (one suture).  Experts Task 1: no Rep (each suture once; suture = order).
%   Random part, the same with and without EEG: intercept and one independent slope per EEG feature, per subject.
%   Block test: likelihood-ratio test (ML, 4 df).  Leave-one-subject-out R2 with and without the EEG block.
%   All slopes with 95 % CI (REML).  Between-person EEG means: a separate model, for the table only.
% ONE PRIMARY TEST PER GROUP: residents = accuracy, experts = Task 2 speed. Everything else is secondary.
% SENSITIVITY: movement window 4 s (points >= 5 s, primary) and 2 s (points >= 3 s).
% No test between experts and residents.
% Output: tableI_points.csv, tableI_block_tests.csv, tableI_slopes.csv, figs/I_slopes_primary.png
% The EEG of the points is saved in Behaviour_points_EEG_v2.mat (set RUN_EXTRACT = true to compute it again).
% =====================================================================================================
clear; close all; clc;
addpath '/home/acatalano/Desktop/Intuitive';
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;
ROOT = '/home/acatalano/Desktop/Intuitive/';   D = [ROOT 'DataStructures/'];   OUT = [ROOT 'checks_matlab/'];
BEH  = [ROOT 'BehavioraldVRKData/'];
EXPERT_ACCURACY = true;              % the expert .json files have hole distances too: secondary outcome
WIN = [4 2];   MIN_GE = WIN + 1;     % s: movement window lengths and the shortest point each allows
MOTOR = [15 20 10 13 19 9];   FRONTAL = [4 5 6];   roiIdx = {MOTOR, FRONTAL};
foi = 2:0.5:40;
feat = {'betaMotor', 'betaFrontal', 'lowFreqF', 'flatAlpha'};   nF = numel(feat);
EEGref = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', ROOT);
refLabels = {EEGref.chanlocs.labels}';
setNames = {'Residents', 'Experts Task 2', 'Experts Task 1'};
cacheFile = [OUT 'Behaviour_points_EEG_v2.mat'];
RUN_EXTRACT = ~exist(cacheFile, 'file');

%% 1. EEG PER POINT, both window lengths
if RUN_EXTRACT
    E = cell(1, 3);
    E{1} = extract_events(D, ROOT, 'IR', refLabels, foi, roiIdx);
    E{2} = extract_events(D, ROOT, 'IE', refLabels, foi, roiIdx);
    E{3} = extract_task1(D, ROOT, refLabels, foi, roiIdx);
    save(cacheFile, 'E', '-v7.3');
else
    load(cacheFile, 'E');   fprintf('EEG of the points loaded from %s\n', cacheFile);
end

%% 2. ONE TABLE PER DATASET: one row per point
T = cell(1, 3);
for d = 1:3
    X = E{d};   [s, k] = find(~isnan(X.GE));
    n = numel(s);
    t = table(repmat(setNames(d), n, 1), reshape(X.subjects(s), [], 1), reshape(X.scOf(k), [], 1), reshape(X.repOf(k), [], 1), reshape(X.ptOf(k), [], 1), ...
        'VariableNames', {'dataset', 'subject', 'scene', 'rep', 'point'});
    ix = sub2ind(size(X.GE), s, k);
    t.GE = X.GE(ix);
    for w = 1:2
        g = X.specG;   m = X.specM{w};   e = X.specE;
        bi = foi >= 15 & foi <= 25.01;   li = foi >= 4 & foi < 8;
        beta = 10 * log10(mean(double(m(:, :, :, bi)), 4) ./ mean(double(g(:, :, :, bi)), 4));
        low  = 10 * log10(mean(double(m(:, :, :, li)), 4) ./ mean(double(e(:, :, :, li)), 4));
        SP = reshape(double(X.welch{w}), [], numel(foi));   SP = SP(ix, :);
        fa = flat_alpha(foi, SP);
        V = [reshape(beta(:, :, 1), [], 1) reshape(beta(:, :, 2), [], 1) reshape(low(:, :, 2), [], 1)];
        V = [V(ix, :) fa];
        V(t.GE < MIN_GE(w), :) = NaN;
        for f = 1:nF, t.(sprintf('%s_%ds', feat{f}, WIN(w))) = V(:, f); end
    end
    T{d} = t;
    fprintf('\n%s: %d points with grasp and exit times | shorter than 5 s: %d | shorter than 3 s: %d\n', ...
        setNames{d}, n, nnz(t.GE < 5), nnz(t.GE < 3));
end

%% 3. BEHAVIOUR PER POINT (needle distances), with a check that trials and points are matched correctly
P = load([D 'performanceStruct_IR_updated.mat']);
for d = 1:3
    t = T{d};   t.accuracy = nan(height(t), 1);   X = E{d};
    dj = [];   de = [];                                       % time between successive exits: json vs EEG
    [keys, ~, gk] = unique(t(:, {'subject', 'scene', 'rep'}));
    for i = 1:height(keys)
        subj = keys.subject{i};   sc = keys.scene(i);   rp = keys.rep(i);
        f = metrics_file(BEH, P, d, subj, sc, rp);
        if isempty(f), continue; end
        J = jsondecode(fileread(f));
        rows = find(gk == i);
        for q = rows'
            t.accuracy(q) = point_distance(J, t.point(q));
        end
        if isfield(J, 'insertion_events') && isfield(J.insertion_events, 'exit_times')
            s = find(strcmp(X.subjects, subj));
            k = find(X.scOf == sc & X.repOf == rp);           % 4 slots, in point order
            te = X.exitT(s, k);
            tj = nan(1, 4);
            for p = 1:4, fn = sprintf('x%d', p - 1); if isfield(J.insertion_events.exit_times, fn), tj(p) = J.insertion_events.exit_times.(fn); end, end
            ok = ~isnan(diff(te)) & ~isnan(diff(tj));
            a = diff(tj);   b = diff(te);   dj = [dj a(ok)];   de = [de b(ok)]; %#ok<AGROW>
        end
    end
    fprintf('%s: needle distance found for %d of %d points | matching check: correlation of exit-to-exit times json vs EEG = %.2f (n = %d, median difference %.1f s)\n', ...
        setNames{d}, nnz(~isnan(t.accuracy)), height(t), corr(dj(:), de(:)), numel(dj), median(abs(dj - de)));
    T{d} = t;
end
writetable(vertcat(T{:}), [OUT 'tableI_points.csv']);

%% 4. MODELS
jobs = {1, 'accuracy', 'primary';   1, 'speed', 'secondary';   2, 'speed', 'primary';   3, 'speed', 'secondary'};
if EXPERT_ACCURACY, jobs = [jobs; {2, 'accuracy', 'secondary'; 3, 'accuracy', 'secondary'}]; end
R = table();   S = table();
for j = 1:size(jobs, 1)
    [d, outcome, role] = jobs{j, :};
    for w = 1:2
        [r, sl] = block_model(T{d}, d, outcome, strcat(feat, sprintf('_%ds', WIN(w))), feat, MIN_GE(w));
        lab = table(setNames(d), {outcome}, {role}, WIN(w), 'VariableNames', {'dataset', 'outcome', 'role', 'window_s'});
        R = [R; [lab r]]; %#ok<AGROW>
        S = [S; [repmat(lab, height(sl), 1) sl]]; %#ok<AGROW>
    end
end
fprintf('\n================ BLOCK TESTS (one primary per group; 4 s primary window, 2 s sensitivity) ================\n');
disp(R);
fprintf('\n================ EEG slopes (standardised, 95 %% CI) ================\n');
disp(S(ismember(S.term, [strcat(feat, '_w') strcat(feat, '_b')]), {'dataset', 'outcome', 'window_s', 'term', 'std', 'std_lo', 'std_hi', 'p'}));
writetable(R, [OUT 'tableI_block_tests.csv']);
writetable(S, [OUT 'tableI_slopes.csv']);

%% 5. FIGURE: EEG slopes of the two primary models, both windows
fig = figure('Color', 'w', 'Position', [50 50 1300 500]);
prim = {'Residents', 'accuracy', 'Residents: needle distance (lower = better)'; 'Experts Task 2', 'speed', 'Experts Task 2: log-time'};
lim = 1.1 * max(abs([S.std_lo(endsWith(S.term, '_w')); S.std_hi(endsWith(S.term, '_w'))]));
col = [0.00 0.30 0.70; 0.85 0.33 0.10];
for a = 1:2
    subplot(1, 2, a);   hold on;   h = gobjects(1, 2);
    for w = 1:2
        for f = 1:nF
            i = find(strcmp(S.dataset, prim{a, 1}) & strcmp(S.outcome, prim{a, 2}) & S.window_s == WIN(w) & strcmp(S.term, [feat{f} '_w']));
            yy = nF + 1 - f + 0.15 * (3 - 2 * w);
            plot([S.std_lo(i) S.std_hi(i)], [yy yy], '-', 'Color', col(w, :), 'LineWidth', 1.8);
            h(w) = plot(S.std(i), yy, 'o', 'Color', col(w, :), 'MarkerFaceColor', col(w, :));
        end
    end
    xline(0, 'k');   xlim([-lim lim]);   ylim([0.5 nF + 0.5]);   yticks(1:nF);   yticklabels(flip(feat));   grid on;   box on;
    title(prim{a, 3});   xlabel('standardised within-person slope (95 % CI)');
    legend(h, {'4 s window (points >= 5 s)', '2 s window (points >= 3 s)'}, 'Location', 'southoutside');
end
sgtitle({'EEG of a suture point and its behaviour, beyond duration, scenario, repetition and point', 'different tasks and outcomes: no test between groups'});
exportgraphics(fig, [OUT 'figs/I_slopes_primary.png'], 'Resolution', 200);
fprintf('\nSaved tableI_points.csv, tableI_block_tests.csv, tableI_slopes.csv, figs/I_slopes_primary.png\n');

%% ======================================================================================================
function [r, sl] = block_model(t, d, outcome, cols, feat, minGE)
% mixed models with and without the EEG block for one dataset, outcome and window
    nF = numel(feat);
    V = t{:, cols};
    y = log(t.GE);   if strcmp(outcome, 'accuracy'), y = log(t.accuracy + 0.1); end
    ok = all(~isnan(V), 2) & isfinite(y) & t.GE >= minGE;
    [g, ids] = findgroups(t.subject(ok));                                     % 3 SD rule on the subject means
    Vk = V(ok, :);
    for f = 1:nF
        bad = claude_outlier_flag(splitapply(@mean, Vk(:, f), g), 3);
        if any(bad)
            fprintf('  %s %s: subject removed (3 SD, %s): %s\n', t.dataset{1}, outcome, feat{f}, strjoin(ids(bad)', ', '));
            ok = ok & ~ismember(t.subject, ids(bad));
        end
    end
    t = t(ok, :);   V = V(ok, :);   y = y(ok);
    [g, ~] = findgroups(t.subject);
    M = table(categorical(t.subject), categorical(t.scene), t.rep, categorical(t.point), y, 'VariableNames', {'subject', 'Scene', 'Rep', 'Point', 'y'});
    lt = log(t.GE);
    gs = findgroups(t.subject, t.scene);
    m1 = splitapply(@mean, lt, gs);   m2 = splitapply(@mean, lt, g);
    M.logT_w = lt - m1(gs);   M.logT_b = m2(g);
    for f = 1:nF
        mm = splitapply(@mean, V(:, f), g);
        M.([feat{f} '_b']) = mm(g);   M.([feat{f} '_w']) = V(:, f) - mm(g);
    end
    base = 'y ~ Point';
    if strcmp(outcome, 'accuracy'), base = [base ' + logT_w + logT_b']; end
    if d ~= 2, base = [base ' + Scene']; end
    if d ~= 3, base = [base ' + Rep']; end
    w = strcat(feat, '_w');   b = strcat(feat, '_b');
    withEEG = [base ' + ' strjoin(w, ' + ')];
    ran = [' + (1 | subject)' sprintf(' + (%s - 1 | subject)', w{:})];  model = 'random slopes';
    try
        m0 = fitlme(M, [base ran]);   m1f = fitlme(M, [withEEG ran]);
    catch err
        fprintf('  random slopes failed (%s): intercept only\n', err.message);
        ran = ' + (1 | subject)';   model = 'intercept only';
        m0 = fitlme(M, [base ran]);   m1f = fitlme(M, [withEEG ran]);
    end
    chi = max(0, 2 * (m1f.LogLikelihood - m0.LogLikelihood));   p = 1 - chi2cdf(chi, nF);

    % leave one subject out (random intercept model, fixed effects only for the new subject)
    ids = categories(removecats(M.subject));
    err0 = nan(height(M), 1);   err1 = err0;   errT = err0;   h0 = err0;   h1 = err0;
    for i = 1:numel(ids)
        te = M.subject == ids{i};
        a = fitlme(M(~te, :), [base ' + (1 | subject)']);   c = fitlme(M(~te, :), [withEEG ' + (1 | subject)']);
        h0(te) = predict(a, M(te, :), 'Conditional', false);   h1(te) = predict(c, M(te, :), 'Conditional', false);
        errT(te) = M.y(te) - mean(M.y(~te));
    end
    err0 = M.y - h0;   err1 = M.y - h1;
    yc = M.y - subject_mean(M.y, g);
    r2 = @(h) 1 - sum((yc - (h - subject_mean(h, g))).^2) / sum(yc.^2);
    r = table(height(M), numel(ids), {model}, chi, nF, p, 1 - sum(err0.^2) / sum(errT.^2), 1 - sum(err1.^2) / sum(errT.^2), r2(h0), r2(h1), ...
        'VariableNames', {'n_points', 'n_subj', 'random_part', 'chi2', 'df', 'p_block', 'loso_R2_base', 'loso_R2_eeg', 'loso_within_R2_base', 'loso_within_R2_eeg'});

    % every slope with its CI: model with the EEG block (REML); between-person EEG from a separate model
    s1 = slopes(fitlme(M, [withEEG ran], 'FitMethod', 'REML'), M);
    s2 = slopes(fitlme(M, [withEEG ' + ' strjoin(b, ' + ') ran], 'FitMethod', 'REML'), M);
    sl = [s1; s2(ismember(s2.term, b), :)];
end

function s = slopes(lme, M)
    c = lme.Coefficients;   ci = coefCI(lme, 'DFMethod', 'satterthwaite');
    [~, ~, st] = fixedEffects(lme, 'DFMethod', 'satterthwaite');
    term = c.Name(:);   n = numel(term);
    sdy = std(M.y - subject_mean(M.y, M.subject));
    k = nan(n, 1);                                           % standardisation (continuous terms only)
    for i = 1:n
        if ismember(term{i}, M.Properties.VariableNames), k(i) = std(M.(term{i})) / sdy; end
    end
    s = table(term, c.Estimate, ci(:, 1), ci(:, 2), c.Estimate .* k, ci(:, 1) .* k, ci(:, 2) .* k, st.pValue, ...
        'VariableNames', {'term', 'b', 'lo', 'hi', 'std', 'std_lo', 'std_hi', 'p'});
end

function m = subject_mean(v, subj)
    g = findgroups(subj);   mm = splitapply(@mean, v, g);   m = mm(g);
end

function fa = flat_alpha(foi, SP)
% mean of log10 power above the FOOOF aperiodic fit, 8-15 Hz; one row per spectrum (NaN if missing or fit failed)
    fa = nan(size(SP, 1), 1);
    ok = find(all(~isnan(SP) & SP > 0, 2));
    [ex, of] = claude_fooof_batch(foi, SP(ok, :), [3 35]);
    ai = foi >= 8 & foi < 15;
    res = log10(SP(ok, ai)) - (of - ex * log10(foi(ai)));
    fa(ok) = mean(res, 2);
end

function f = metrics_file(BEH, P, d, subj, sc, rp)
% the metrics .json of one trial ('' if there is none)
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
        [~, o] = sort(names(k));   k = k(o(end));             % the latest if recorded twice
        f = fullfile(L(k).folder, L(k).name);
    end
end

function v = point_distance(J, pt)
% mean of the entry and exit distance (mm) of hole pt; NaN unless both exist
    v = NaN;
    if ~isfield(J, 'hole_distances'), return; end
    a = one_hole(J.hole_distances, 'entry_distances_mm', pt);   b = one_hole(J.hole_distances, 'exit_distances_mm', pt);
    v = (a + b) / 2;
end

function v = one_hole(H, field, pt)
    v = NaN;
    if ~isfield(H, field) || isempty(H.(field)), return; end
    L = H.(field);   k = find([L.hole_number] == pt, 1);
    if ~isempty(k), v = L(k).distance_mm; end
end

function X = extract_events(D, ROOT, grp, refLabels, foi, roiIdx)
% Residents ('IR') or experts Task 2 ('IE'): grasp, exit and 4 s movement spectra from the saved files; 2 s movement computed here
    isIR = strcmp(grp, 'IR');
    if isIR
        W = load([D 'MovementWindow_IR_end_4s.mat']);      SP = load([D 'ThetaAperiodic_IR_spectra.mat']);
        Xt = load([D 'ExitERS_Times_IR.mat']);             base = [ROOT 'IR_Task/ERDS_avgref'];
        fmt = '%s_IR_exitERS_events.set';                  pat = '^Ext_S(\d+)_T(\d+)_P(\d+)$';
        k = 1:240;   X.scOf = ceil(k / 40);   X.repOf = mod(ceil(k / 4) - 1, 10) + 1;
    else
        W = load([D 'MovementWindow_IE_T2_end_4s.mat']);   SP = load([D 'ThetaAperiodic_IE_spectra.mat']);
        Xt = load([D 'ExitERS_Times_IE_T2.mat']);          base = [ROOT 'IE_Task/Task2'];
        fmt = '%s_Task2_exitERS_events.set';               pat = '^Ext(\d+)_R(\d+)$';
        k = 1:80;    X.scOf = ones(1, 80);    X.repOf = ceil(k / 4);
    end
    X.ptOf = mod(k - 1, 4) + 1;
    X.subjects = W.subjects(:)';   nS = numel(X.subjects);   nK = numel(k);
    if ~isequal(W.subjects(:), SP.subjects(:)) || ~isequal(W.subjects(:), Xt.subjects(:)), error('subject order differs (%s)', grp); end
    X.GE = W.GE;   X.specG = W.specG;   X.specE = W.specE;
    X.specM = {W.specM, nan(size(W.specM), 'single')};
    X.welch = {squeeze(SP.specW(:, :, 1, :)), nan(nS, nK, numel(foi))};          % Motor
    X.exitT = nan(nS, nK);
    for s = 1:nS
        for q = 1:nK
            if isIR, X.exitT(s, q) = Xt.ValidExitTimes(s, X.scOf(q), X.repOf(q), X.ptOf(q));
            else,    X.exitT(s, q) = Xt.ValidExitTimes(s, X.repOf(q), X.ptOf(q)); end
        end
        EEG = pop_loadset('filename', sprintf(fmt, X.subjects{s}), 'filepath', base);
        fs = EEG.srate;   types = cellfun(@(t) char(string(t)), {EEG.event.type}, 'UniformOutput', false);
        lats = [EEG.event.latency];   bnd = lats(strcmp(types, 'boundary'));
        [~, ro] = ismember(refLabels, {EEG.chanlocs.labels}');   if any(ro == 0), error('channel mismatch %s', X.subjects{s}); end
        chk = [];
        for i = 1:numel(types)
            tok = regexp(types{i}, pat, 'tokens', 'once');   if isempty(tok), continue; end
            v = str2double(tok);
            if isIR, q = (v(1) - 1) * 40 + (v(2) - 1) * 4 + v(3); else, q = (v(2) - 1) * 4 + v(1); end
            [pm, pw] = movement(EEG, ro, round(lats(i)), 2, bnd, foi, refLabels);
            if isempty(pm), continue; end
            for r = 1:2, X.specM{2}(s, q, r, :) = mean(pm(roiIdx{r}, :), 1); end
            X.welch{2}(s, q, :) = mean(pw(roiIdx{1}, :), 1);
            if s == 1                                           % check of the cutting: recompute 4 s and compare with the saved file
                p4 = movement(EEG, ro, round(lats(i)), 4, bnd, foi, refLabels);
                if ~isempty(p4) && ~isnan(W.specM(s, q, 1, 1))
                    a = double(mean(p4(roiIdx{1}, :), 1));   c = double(reshape(W.specM(s, q, 1, :), 1, []));
                    chk(end+1) = median(abs(10 * log10(a ./ c))); %#ok<AGROW>
                end
            end
        end
        if s == 1, fprintf('cutting check %s %s: 4 s spectra recomputed vs saved, median difference %.3f dB (should be close to 0)\n', grp, X.subjects{s}, median(chk)); end
        fprintf('%s %s done\n', grp, X.subjects{s});
    end
end

function X = extract_task1(D, ROOT, refLabels, foi, roiIdx)
% experts Task 1: everything computed from the continuous data, times relative to the go marker MS
    G = load([D 'GraspERD_Times_IE.mat']);   Xt = load([D 'ExitERS_Times_IE.mat']);
    X.subjects = G.subjects(:)';   nS = numel(X.subjects);
    if ~isequal(X.subjects, Xt.subjects(:)'), error('Task 1 subject lists differ'); end
    excl = {'IE02', [1 4]; 'IE10', 6};
    k = 1:24;   X.scOf = ceil(k / 4);   X.repOf = ones(1, 24);   X.ptOf = mod(k - 1, 4) + 1;
    z = nan(nS, 24, 2, numel(foi), 'single');
    X.GE = nan(nS, 24);   X.exitT = nan(nS, 24);   X.specG = z;   X.specE = z;   X.specM = {z, z};
    X.welch = {nan(nS, 24, numel(foi)), nan(nS, 24, numel(foi))};
    len = [4 2];
    for s = 1:nS
        EEG = pop_loadset('filename', [X.subjects{s} 'Task1_final.set'], 'filepath', [ROOT 'IE_Task/IE_sixRep_behav/EEG']);
        fs = EEG.srate;   types = cellfun(@(t) char(string(t)), {EEG.event.type}, 'UniformOutput', false);
        lats = [EEG.event.latency];   bnd = lats(strcmp(types, 'boundary'));
        [~, ro] = ismember(refLabels, {EEG.chanlocs.labels}');   if any(ro == 0), error('channel mismatch %s', X.subjects{s}); end
        for sc = 1:6
            if any(strcmp(excl(:, 1), X.subjects{s}) & cellfun(@(v) ismember(sc, v), excl(:, 2))), continue; end
            i0 = find(strcmp(types, sprintf('MS%d', sc)), 1);
            if isempty(i0), fprintf('  %s Scn%d: no MS marker, left out\n', X.subjects{s}, sc); continue; end
            for pt = 1:4
                q = (sc - 1) * 4 + pt;
                tg = G.LastGraspBeforeEntry(s, sc, pt);   te = Xt.ValidExitPunctureMatrix(s, sc, pt);
                X.GE(s, q) = te - tg;   X.exitT(s, q) = te;
                if isnan(tg) || isnan(te), continue; end
                lg = round(lats(i0) + tg * fs);   le = round(lats(i0) + te * fs);
                xg = cut(EEG, ro, lg, -0.7, 0.7, bnd);   xe = cut(EEG, ro, le, -0.7, 0.7, bnd);
                if isempty(xg) || isempty(xe), continue; end
                [pg, tt] = tfr(xg, fs, -0.7, foi, -0.5:0.05:0.5, refLabels);
                pe = tfr(xe, fs, -0.7, foi, -0.5:0.05:0.5, refLabels);
                wg = mean(pg(:, :, abs(tt) <= 0.5 + 1e-6), 3, 'omitnan');   we = mean(pe, 3, 'omitnan');
                for r = 1:2, X.specG(s, q, r, :) = mean(wg(roiIdx{r}, :), 1);   X.specE(s, q, r, :) = mean(we(roiIdx{r}, :), 1); end
                for w = 1:2
                    [pm, pw] = movement(EEG, ro, le, len(w), bnd, foi, refLabels);
                    if isempty(pm), continue; end
                    for r = 1:2, X.specM{w}(s, q, r, :) = mean(pm(roiIdx{r}, :), 1); end
                    X.welch{w}(s, q, :) = mean(pw(roiIdx{1}, :), 1);
                end
            end
        end
        fprintf('Task 1 %s done\n', X.subjects{s});
    end
end

function [pm, pw] = movement(EEG, ro, lat, len, bnd, foi, labels)
% movement window [exit - 0.5 - len, exit - 0.5]: mean multitaper spectrum (pm) and Welch spectrum (pw), channel x frequency
    pm = [];   pw = [];
    x = cut(EEG, ro, lat, -0.7 - len, -0.3, bnd);
    if isempty(x), return; end
    toi = -(0.5 + len):0.05:-0.55;
    P = tfr(x, EEG.srate, -0.7 - len, foi, toi, labels);
    pm = mean(P, 3, 'omitnan');
    if nargout > 1, pw = welch_pow(cut(EEG, ro, lat, -0.5 - len, -0.5, bnd), EEG.srate, foi); end
end

function x = cut(EEG, ro, lat, t1, t2, bnd)
% channels x samples from lat+t1 to lat+t2 (s); empty if outside the recording or across removed data
    a = lat + round(t1 * EEG.srate);   b = lat + round(t2 * EEG.srate);
    if a < 1 || b > EEG.pnts || any(bnd > a & bnd < b), x = []; return; end
    x = double(EEG.data(ro, a:b));
end

function [P, toi] = tfr(x, fs, t0, foi, toi, labels)
% mtmconvol with the settings of the movement-window scripts; P = channel x frequency x time
    data = [];   data.label = labels;   data.fsample = fs;   data.trial = {x};   data.time = {t0 + (0:size(x, 2) - 1) / fs};
    cfg = [];  cfg.output = 'pow';  cfg.method = 'mtmconvol';  cfg.taper = 'hann';  cfg.pad = 'nextpow2';  cfg.feedback = 'no';
    cfg.foi = foi;  cfg.t_ftimwin = 0.2 * ones(size(foi));  cfg.keeptrials = 'yes';  cfg.toi = toi;
    F = ft_freqanalysis(cfg, data);
    P = reshape(F.powspctrm(1, :, :, :), numel(labels), numel(foi), []);
end

% same function as in claude_ThetaAperiodic.m
function P = welch_pow(X, fs, f)
% Welch power spectrum of X [nCh x N]: 2 s Hann segments, 1 s step, zero padded to 1/0.25 Hz bins, returned at the frequencies f (multiples of 0.25 Hz)
    L = round(2 * fs);   hop = round(fs);   w = 0.5 - 0.5 * cos(2 * pi * (0:L - 1) / L);   nfft = round(4 * fs);   N = size(X, 2);
    st = 1:hop:N - L + 1;   P = zeros(size(X, 1), nfft / 2 + 1);
    for u = st
        Fx = fft(X(:, u:u + L - 1) .* w, nfft, 2);   P = P + abs(Fx(:, 1:nfft / 2 + 1)).^2;
    end
    P = P / (numel(st) * fs * sum(w.^2));   fa = (0:nfft / 2) * fs / nfft;
    [~, ia] = ismember(round(f * 4), round(fa * 4));   P = P(:, ia);
end
