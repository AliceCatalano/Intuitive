% claude_Mixed_Cluster.m
% =====================================================================================================
% Mixed models: is the EEG of the cluster channels related to the behaviour?
%
% EEG FEATURE (one per model): the contrast of a cluster that passed .05/6, in dB, mean over the cluster channels
%   residents: betaGrasp = Beta, movement vs grasp     thetaExit = 4-8 Hz, movement vs exit
%   experts  : betaGrasp = Beta, movement vs grasp     betaExit  = Beta, movement vs exit      (Task 2)
%
% MODELS, one per feature and outcome
%   split   y ~ EEG_w + EEG_b + Scene + Rep + (1 + EEG_w | subject)
%   simple  y ~ EEG + Scene + Rep + (1 | subject)
%           EEG_w = repetition minus the subject's mean (within), EEG_b = the subject's mean (between)
%           outcomes: time (s), path, accuracy, PS. Completion time is a covariate for path only.
%           experts: one scenario, so no Scene
%           if the random slope gives an error or a warning: intercept only, marked in the column random_part
%   passed  (residents) one row per attempt from the 3rd, passed = 1 on the attempt that completed the 3 successes
%           passed ~ Attempt + Scene + EEG_w + EEG_b + (1 | subject), logistic
%           EEG from the first 2 repetitions not in the skip list. Second version: + their PS.
%
% Data rules: a repetition needs >= 2 stitches with grasp -> exit >= 5 s; a subject whose mean feature is beyond 3 SD is removed
%             from the models of that feature; Holm per group over the within, between and passed tests of the MAIN models
%             (split, and passed without PS). The simple and "+PS" versions are reported uncorrected.
% Output: tableL_mixed.csv, tableL_repetitions.csv, tableL_attempts.csv, figs/L_*.png
% =====================================================================================================
clear; close all; clc;

base_path = '/home/acatalano/Desktop/Intuitive/';
data_path = [base_path 'DataStructures/'];
out_path  = [base_path 'checks_matlab/'];
fig_path  = [out_path 'figs/'];
beh_path  = [base_path 'BehavioraldVRKData/'];
csv_file  = [base_path 'last3_successful_residents.csv'];
addpath(base_path);                          % claude_figure_right, claude_outlier_flag, claude_holm_adjust

MIN_GE   = 5;      % s
MIN_PTS  = 2;      % stitches per repetition
outcomes = {'time', 'path', 'accuracy', 'PS'};

M = readtable([out_path 'm_grasp.csv']);
Results = table();

%% 1. RESIDENTS: one row per repetition with EEG
T = load([data_path 'Topo_norm_IR.mat']);
C = load([out_path 'Res_Cluster_MoveGraspExit_v2.mat'], 'sigCh', 'bandNames');
P = load([data_path 'performanceStruct_IR_updated.mat']);
U = load([data_path 'Residents_PathLength_ExecTime.mat']);
G = load([data_path 'GraspERD_Times_IR.mat'], 'RepStatus', 'subjects');

subjects = T.subjects(:);
nS = numel(subjects);
if ~isequal(G.subjects(:), subjects)
    error('subject order differs between GraspERD_Times_IR and Topo_norm_IR');
end
allID = strtok({P.GlobalData.ID}', '_');

featIR = {'betaGrasp', 'thetaExit'};
beta   = find(strcmp(C.bandNames, 'Beta'));
theta  = find(strcmp(C.bandNames, 'Theta'));
chG    = rescale_grasp(T, M, 'IR');
X = cat(3, contrast_dB(T.chM, chG,   C.sigCh{1, beta},  beta), ...
           contrast_dB(T.chM, T.chE, C.sigCh{2, theta}, theta));      % subject x stitch x feature

scOf  = ceil((1:240) / 40);
repOf = mod(ceil((1:240) / 4) - 1, 10) + 1;

Reps = table();
counted = cell(nS, 6);        % performed repetitions that are not in the skip list
for s = 1:nS
    row = find(strcmp(allID, subjects{s}));
    for sc = 1:6
        q = find([P.GlobalData(row).Scenarios.ScenarioID] == sc);
        if isempty(q)
            continue
        end
        Trials = P.GlobalData(row).Scenarios(q).Trials;
        skipped = find(squeeze(G.RepStatus(s, sc, :)) == 1);
        counted{s, sc} = setdiff([Trials.TrialID], skipped);

        for k = 1:numel(Trials)
            r = Trials(k).TrialID;
            use = scOf == sc & repOf == r & T.valid(s, :) & T.GE(s, :) >= MIN_GE;
            if nnz(use) < MIN_PTS
                continue
            end
            eeg = mean(X(s, use, :), 2, 'omitnan');
            f = dir(fullfile(beh_path, 'IR_metrics', '**', Trials(k).FileName));
            [acc, ps] = read_scores(f);
            newRow = table(subjects(s), sc, r, U.ExecTime_Matrix(row, sc, r), U.PathLength_Matrix(row, sc, r), acc, ps, ...
                eeg(1), eeg(2), 'VariableNames', [{'subject', 'Scene', 'Rep'}, outcomes, featIR]);
            Reps = [Reps; newRow];
        end
    end
end
fprintf('Residents: %d repetitions from %d subjects\n', height(Reps), numel(unique(Reps.subject)));

%% 2. RESIDENTS: repetition models
[Reps, removedIR] = remove_outliers(Reps, featIR, 'Residents');
Results = fit_repetitions(Results, Reps, 'Residents', featIR, outcomes, true);

%% 3. RESIDENTS: one row per attempt, from the 3rd to the one that passed (or the last one)
passRep = read_pass_repetition(csv_file, subjects);     % subject x scenario, NaN = never passed (NR)

Att = table();
for s = 1:nS
    row = find(strcmp(allID, subjects{s}));
    for sc = 1:6
        attempts = counted{s, sc};
        if isempty(attempts)
            continue
        end
        if ~isnan(passRep(s, sc))
            attempts = union(attempts, passRep(s, sc));
            attempts = attempts(attempts <= passRep(s, sc));
        end

        % EEG and PS of the first 2 counted repetitions (only those with EEG)
        two = counted{s, sc}(1:min(2, numel(counted{s, sc})));
        first = Reps(strcmp(Reps.subject, subjects{s}) & Reps.Scene == sc & ismember(Reps.Rep, two), :);
        if isempty(first)
            fprintf('  %s scenario %d: left out of "passed", no EEG in the first 2 repetitions\n', subjects{s}, sc);
            continue
        end

        for a = 3:numel(attempts)
            passed = double(attempts(a) == passRep(s, sc));
            newRow = table(subjects(s), sc, a, passed, mean(first.PS, 'omitnan'), ...
                mean(first.betaGrasp, 'omitnan'), mean(first.thetaExit, 'omitnan'), ...
                'VariableNames', [{'subject', 'Scene', 'Attempt', 'passed', 'score'}, featIR]);
            Att = [Att; newRow];
        end
    end
end
fprintf('Attempts: %d rows, %d scenarios passed\n', height(Att), sum(Att.passed));

%% 4. RESIDENTS: passing models
Results = fit_passing(Results, Att, featIR, removedIR);

%% 5. EXPERTS, Task 2: one row per repetition with EEG
clear T C X chG
T = load([data_path 'Topo_norm_IE.mat']);
C = load([out_path 'Exp_Cluster_MoveGraspExit_v2.mat'], 'sigCh', 'bandNames');
B = load([data_path 'Experts_Task2_PathLength_Times.mat']);

subjects = T.subjects(:);
idIE = {'IE01'; 'IE02'; 'IE03'; 'IE04'; 'IE05'; 'IE07'; 'IE08'; 'IE09'; 'IE10'; 'IE11'};   % rows of the matrices
featIE = {'betaGrasp', 'betaExit'};
beta   = find(strcmp(C.bandNames, 'Beta'));
chG    = rescale_grasp(T, M, 'IE');
X = cat(3, contrast_dB(T.chM, chG,   C.sigCh{1, beta}, beta), ...
           contrast_dB(T.chM, T.chE, C.sigCh{2, beta}, beta));
repOf = ceil((1:80) / 4);

RepsE = table();
for s = 1:numel(subjects)
    row = find(strcmp(idIE, subjects{s}));
    files = dir(fullfile(beh_path, 'IE_metrics', [subjects{s} '_metrics'], '**', '*.json'));
    for r = 1:20
        use = repOf == r & T.valid(s, :) & T.GE(s, :) >= MIN_GE;
        if nnz(use) < MIN_PTS
            continue
        end
        eeg = mean(X(s, use, :), 2, 'omitnan');
        pattern = sprintf('^%s_4_%d_metrics', lower(subjects{s}), r);
        found = ~cellfun(@isempty, regexp(lower({files.name}), pattern, 'once'));
        k = find(found, 1, 'last');                   % the latest one if recorded twice
        [acc, ps] = read_scores(files(k));
        newRow = table(subjects(s), 4, r, B.ExecTime_Matrix(row, r), B.PathLength_Matrix(row, r), acc, ps, ...
            eeg(1), eeg(2), 'VariableNames', [{'subject', 'Scene', 'Rep'}, outcomes, featIE]);
        RepsE = [RepsE; newRow];
    end
end
fprintf('Experts: %d repetitions from %d subjects\n', height(RepsE), numel(unique(RepsE.subject)));

%% 6. EXPERTS: repetition models
[RepsE, ~] = remove_outliers(RepsE, featIE, 'Experts');
Results = fit_repetitions(Results, RepsE, 'Experts', featIE, outcomes, false);

%% 7. CORRECTION AND TABLES
Results.p_holm = nan(height(Results), 1);
main = strcmp(Results.model, 'split') | strcmp(Results.model, 'passed');
for g = {'Residents', 'Experts'}
    k = find(main & strcmp(Results.group, g{1}) & ~isnan(Results.p));
    Results.p_holm(k) = claude_holm_adjust(Results.p(k));
    fprintf('%s: %d tests in the Holm family\n', g{1}, numel(k));
end

disp(Results(:, {'group', 'model', 'outcome', 'feature', 'term', 'b', 'p', 'p_holm', 'random_part'}));
writetable(Results, [out_path 'tableL_mixed.csv']);
writetable(Reps,    [out_path 'tableL_repetitions.csv']);
writetable(Att,     [out_path 'tableL_attempts.csv']);

%% 8. FIGURES
plot_data(Reps,  'Residents', featIR, outcomes, fig_path);
plot_data(RepsE, 'Experts',   featIE, outcomes, fig_path);
plot_slopes(Results, 'Residents', fig_path);
plot_slopes(Results, 'Experts',   fig_path);
plot_errors(Reps,  'Residents', featIR{1}, true,  fig_path);
plot_errors(RepsE, 'Experts',   featIE{1}, false, fig_path);
plot_attempts(Att, featIR, fig_path);
fprintf('Saved tableL_mixed.csv and the figures L_*.png\n');

%% ======================================================================================================
function chG = rescale_grasp(T, M, group)
% put the grasp power on the same normalisation constant as movement and exit (as in the cluster scripts)
M = M(strcmp(M.group, group), :);
[~, row] = ismember(T.subjects(:), M.subject);
chG = double(T.chG);
for s = 1:numel(T.subjects)
    chG(s, :, :, :) = (chG(s, :, :, :) + 1) * M.m_grasp(row(s)) / T.mConst(s) - 1;
end
end

function c = contrast_dB(chM, chOther, channels, band)
% movement against another window, one value per stitch; power is stored as (power - m) / m, so "+ 1" removes m in the ratio
move  = mean(double(chM(:, :, channels, band)), 3);
other = mean(double(chOther(:, :, channels, band)), 3);
c = 10 * log10((move + 1) ./ (other + 1));
end

function [acc, ps] = read_scores(f)
% accuracy score and performance score from one metrics file (NaN if missing)
acc = NaN;
ps  = NaN;
if isempty(f)
    return
end
J = jsondecode(fileread(fullfile(f(1).folder, f(1).name)));
if ~isfield(J, 'scores')
    return
end
if isfield(J.scores, 'accuracy_score')
    acc = J.scores.accuracy_score;
end
if isfield(J.scores, 'final_score_percent')
    ps = J.scores.final_score_percent;
end
end

function passRep = read_pass_repetition(csv_file, subjects)
% repetition that completed the 3 successes (last number of the triplet), NaN for NR
passRep = nan(numel(subjects), 6);
txt = splitlines(strtrim(fileread(csv_file)));
for k = 2:numel(txt)
    parts = strsplit(txt{k}, ',');
    s = find(strcmp(strtrim(parts{1}), subjects));
    if isempty(s)
        continue
    end
    for sc = 1:6
        cellTxt = regexprep(parts{sc + 1}, '[^0-9\-NR]', '');
        if isempty(cellTxt) || strcmp(cellTxt, 'NR')
            continue
        end
        reps = str2double(strsplit(cellTxt, '-'));
        passRep(s, sc) = reps(end);
    end
end
end

function [Reps, removed] = remove_outliers(Reps, features, group)
% 3 SD rule on the subject averages of each feature
removed = cell(1, numel(features));
[g, ids] = findgroups(Reps.subject);
for f = 1:numel(features)
    m = splitapply(@(x) mean(x, 'omitnan'), Reps.(features{f}), g);
    bad = claude_outlier_flag(m, 3);
    removed{f} = ids(bad);
    if any(bad)
        fprintf('%s %s: outlier removed: %s\n', group, features{f}, strjoin(ids(bad)', ', '));
        Reps.(features{f})(ismember(Reps.subject, ids(bad))) = NaN;
    end
end
end

function [w, b] = within_between(x, subject)
% b = mean of the subject, w = value minus that mean
g = findgroups(subject);
m = splitapply(@mean, x, g);
b = m(g);
w = x - b;
end

function D = model_data(Reps, feature, outcome)
% the rows and columns used by one model
ok = ~isnan(Reps.(feature)) & ~isnan(Reps.(outcome));
if strcmp(outcome, 'path')
    ok = ok & ~isnan(Reps.time);
end
R = Reps(ok, :);

D = table();
D.subject = categorical(R.subject);
D.Scene   = categorical(R.Scene);
D.Rep     = R.Rep;
D.y       = R.(outcome);
D.EEG     = R.(feature);
[D.EEG_w, D.EEG_b] = within_between(D.EEG, D.subject);
if strcmp(outcome, 'path')
    D.time = R.time;
    [D.time_w, D.time_b] = within_between(D.time, D.subject);
end
end

function [lme, random_part] = fit_split(D, useScene, outcome)
% split model, with the random slope if it can be fitted
fixed = 'y ~ EEG_w + EEG_b + Rep';
if useScene
    fixed = [fixed ' + Scene'];
end
if strcmp(outcome, 'path')
    fixed = [fixed ' + time_w + time_b'];
end

random_part = 'intercept and slope';
lastwarn('');
try
    lme = fitlme(D, [fixed ' + (1 + EEG_w | subject)'], 'FitMethod', 'REML');
    problem = lastwarn;
catch err
    problem = err.message;
end
if ~isempty(problem)
    fprintf('    random slope not fitted (%s): intercept only\n', problem);
    random_part = 'INTERCEPT ONLY';
    lme = fitlme(D, [fixed ' + (1 | subject)'], 'FitMethod', 'REML');
end
end

function Results = fit_repetitions(Results, Reps, group, features, outcomes, useScene)
for f = 1:numel(features)
    for o = 1:numel(outcomes)
        D = model_data(Reps, features{f}, outcomes{o});
        fprintf('%s | %s | %s: %d repetitions\n', group, outcomes{o}, features{f}, height(D));

        % split model
        [lme, random_part] = fit_split(D, useScene, outcomes{o});
        sdWithin  = std(centred(D.y, D.subject));
        sdBetween = std(splitapply(@mean, D.y, findgroups(D.subject)));
        sdEEGb    = std(splitapply(@mean, D.EEG, findgroups(D.subject)));
        Results = add_term(Results, lme, group, 'split', outcomes{o}, features{f}, 'EEG_w', 'within',  std(D.EEG_w) / sdWithin, random_part, D);
        Results = add_term(Results, lme, group, 'split', outcomes{o}, features{f}, 'EEG_b', 'between', sdEEGb / sdBetween,      random_part, D);

        % simple model
        fixed = 'y ~ EEG + Rep';
        if useScene
            fixed = [fixed ' + Scene'];
        end
        if strcmp(outcomes{o}, 'path')
            fixed = [fixed ' + time'];
        end
        lme = fitlme(D, [fixed ' + (1 | subject)'], 'FitMethod', 'REML');
        Results = add_term(Results, lme, group, 'simple', outcomes{o}, features{f}, 'EEG', 'blend', std(D.EEG) / std(D.y), 'intercept', D);
    end
end
end

function w = centred(x, subject)
[w, ~] = within_between(x, subject);
end

function Results = add_term(Results, lme, group, model, outcome, feature, coefName, term, toStd, random_part, D)
% one line of the result table: slope, 95 % interval, p; std = slope in SD units
ci = coefCI(lme, 'DFMethod', 'satterthwaite');
[~, ~, st] = fixedEffects(lme, 'DFMethod', 'satterthwaite');
i = find(strcmp(lme.CoefficientNames, coefName));
b = lme.Coefficients.Estimate(i);
newRow = table({group}, {model}, {outcome}, {feature}, {term}, height(D), numel(unique(D.subject)), ...
    b, ci(i, 1), ci(i, 2), st.pValue(i), b * toStd, ci(i, 1) * toStd, ci(i, 2) * toStd, {random_part}, ...
    'VariableNames', {'group', 'model', 'outcome', 'feature', 'term', 'n_rows', 'n_subj', ...
    'b', 'lo', 'hi', 'p', 'std', 'std_lo', 'std_hi', 'random_part'});
Results = [Results; newRow];
end

function Results = fit_passing(Results, Att, features, removed)
for f = 1:numel(features)
    ok = ~isnan(Att.(features{f})) & ~isnan(Att.score) & ~ismember(Att.subject, removed{f});
    A = Att(ok, :);

    D = table();
    D.subject = categorical(A.subject);
    D.Scene   = categorical(A.Scene);
    D.Attempt = A.Attempt;
    D.passed  = A.passed;

    % within / between from ONE value per scenario, so that long scenarios do not weigh more in the subject mean
    [gs, scenSubject] = findgroups(D.subject, D.Scene);
    [w, b] = within_between(splitapply(@(x) x(1), A.(features{f}), gs), scenSubject);
    D.EEG_w = w(gs);
    D.EEG_b = b(gs);
    [w, b] = within_between(splitapply(@(x) x(1), A.score, gs), scenSubject);
    D.score_w = w(gs);
    D.score_b = b(gs);
    fprintf('Residents | passed | %s: %d attempts, %d passes\n', features{f}, height(D), sum(D.passed));

    formulas = {'passed ~ Attempt + Scene + EEG_w + EEG_b + (1 | subject)', ...
                'passed ~ Attempt + Scene + score_w + score_b + EEG_w + EEG_b + (1 | subject)'};
    models = {'passed', 'passed + PS'};
    for v = 1:2
        glme = fitglme(D, formulas{v}, 'Distribution', 'Binomial', 'Link', 'logit', 'FitMethod', 'Laplace');
        ci = coefCI(glme);
        names = {'EEG_w', 'EEG_b'};
        terms = {'within', 'between'};
        for t = 1:2
            i = find(strcmp(glme.CoefficientNames, names{t}));
            newRow = table({'Residents'}, models(v), {'passed'}, features(f), terms(t), height(D), numel(unique(D.subject)), ...
                glme.Coefficients.Estimate(i), ci(i, 1), ci(i, 2), glme.Coefficients.pValue(i), NaN, NaN, NaN, {'intercept'}, ...
                'VariableNames', {'group', 'model', 'outcome', 'feature', 'term', 'n_rows', 'n_subj', ...
                'b', 'lo', 'hi', 'p', 'std', 'std_lo', 'std_hi', 'random_part'});
            Results = [Results; newRow];
        end
    end
end
end

function plot_data(Reps, group, features, outcomes, fig_path)
% the raw data behind the models: WITHIN (each subject's mean removed, one line per subject) and BETWEEN (one dot per subject)
for type = {'within', 'between'}
    fig = claude_figure_right([group ' ' type{1}], 1600, 750);
    set(fig, 'Color', 'w');
    for f = 1:numel(features)
        for o = 1:numel(outcomes)
            subplot(numel(features), numel(outcomes), (f - 1) * numel(outcomes) + o);
            hold on;
            grid on;
            D = model_data(Reps, features{f}, outcomes{o});

            if strcmp(type{1}, 'within')
                y = centred(D.y, D.subject);
                ids = unique(D.subject);
                for s = 1:numel(ids)
                    k = D.subject == ids(s);
                    plot(D.EEG_w(k), y(k), '.', 'Color', [0.6 0.6 0.6]);
                    if nnz(k) >= 3
                        p = polyfit(D.EEG_w(k), y(k), 1);
                        xx = [min(D.EEG_w(k)) max(D.EEG_w(k))];
                        plot(xx, polyval(p, xx), '-');
                    end
                end
                xlabel([features{f} ' - subject mean (dB)']);
                ylabel([outcomes{o} ' - subject mean']);
            else
                g = findgroups(D.subject);
                x = splitapply(@mean, D.EEG, g);
                y = splitapply(@mean, D.y, g);
                scatter(x, y, 40, 'filled');
                lsline;
                xlabel([features{f} ', subject mean (dB)']);
                ylabel([outcomes{o} ', subject mean']);
            end
        end
    end
    sgtitle([group ', ' type{1} ' subjects: raw data, not adjusted for scenario, repetition or time']);
    exportgraphics(fig, [fig_path 'L_' group '_' type{1} '.png'], 'Resolution', 150);
end
end

function plot_slopes(Results, group, fig_path)
% all slopes of the split models with their 95 % interval, in SD units
fig = claude_figure_right([group ' slopes'], 1200, 650);
set(fig, 'Color', 'w');
terms = {'within', 'between'};
for t = 1:2
    R = Results(strcmp(Results.group, group) & strcmp(Results.model, 'split') & strcmp(Results.term, terms{t}), :);
    n = height(R);
    subplot(1, 2, t);
    hold on;
    grid on;
    for i = 1:n
        plot([R.std_lo(i) R.std_hi(i)], [i i], 'k-', 'LineWidth', 1.5);
        plot(R.std(i), i, 'ko', 'MarkerFaceColor', 'k');
    end
    xline(0, 'r');
    ylim([0.5 n + 0.5]);
    yticks(1:n);
    yticklabels(strcat(R.outcome, {' | '}, R.feature));
    xlabel('slope in SD units (95 % interval)');
    title([terms{t} ' subjects']);
end
sgtitle([group ': an interval that crosses the red line = no clear relation']);
exportgraphics(fig, [fig_path 'L_' group '_slopes.png'], 'Resolution', 150);
end

function plot_errors(Reps, group, feature, useScene, fig_path)
% errors of the time and path models (first feature): to see whether the long values distort the fit
fig = claude_figure_right([group ' model errors'], 1000, 700);
set(fig, 'Color', 'w');
names = {'time', 'path'};
for o = 1:2
    D = model_data(Reps, feature, names{o});
    lme = fit_split(D, useScene, names{o});
    res = residuals(lme);

    subplot(2, 2, 2 * o - 1);
    histogram(res);
    xlabel(['error of ' names{o}]);
    ylabel('repetitions');

    subplot(2, 2, 2 * o);
    scatter(fitted(lme), res, 15, 'filled');
    yline(0, 'r');
    grid on;
    xlabel(['predicted ' names{o}]);
    ylabel('error');
end
sgtitle([group ': model errors. Good = symmetric around 0, same spread from left to right']);
exportgraphics(fig, [fig_path 'L_' group '_errors.png'], 'Resolution', 150);
end

function plot_attempts(Att, features, fig_path)
% starting EEG against the number of attempts, one dot per resident and scenario
[g, subj, scene] = findgroups(Att.subject, Att.Scene);
attempts = splitapply(@max, Att.Attempt, g);
passed   = splitapply(@max, Att.passed, g) == 1;

fig = claude_figure_right('Residents attempts', 1100, 500);
set(fig, 'Color', 'w');
for f = 1:numel(features)
    eeg = splitapply(@mean, Att.(features{f}), g);
    subplot(1, numel(features), f);
    hold on;
    grid on;
    scatter(eeg(passed),  attempts(passed),  35, 'filled');
    scatter(eeg(~passed), attempts(~passed), 35);
    xlabel([features{f} ' in the first 2 repetitions (dB)']);
    ylabel('attempts');
    legend({'passed', 'never passed (NR)'}, 'Location', 'best');
end
sgtitle(sprintf('Residents: %d scenarios of %d residents', numel(subj), numel(unique(subj(~isnan(scene))))));
exportgraphics(fig, [fig_path 'L_Residents_attempts.png'], 'Resolution', 150);
end
