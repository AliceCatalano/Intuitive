% claude_Corr_Training.m
% =====================================================================================================
% Correlations between the EEG of the cluster channels and the behaviour, one value per subject.
% Same structure as Correlation_RestBehav_Residents.m: load, one section per question, corr, scatter + lsline.
%
% EEG: for every cluster that passed .05/6, four measures
%        grasp, movement, exit  = normalised band power, mean over the cluster channels
%        contrast               = the comparison that defined the cluster, in dB
%      Residents: Beta (movement vs grasp), Theta = 4-8 Hz (movement vs exit)
%      Experts  : Beta (movement vs grasp), Beta (movement vs exit)
% BEHAVIOUR: completion time, path length, accuracy score, performance score (PS), total repetitions
%
% A  CHANGE  residents: first repetition of scenario 6 - first repetition of scenario 1   (last - first)
%            experts  : last repetition of Task 2 - first repetition
%            EEG change against behaviour change, and (residents) against total repetitions
% B  START   residents: EEG of the first 2 repetitions of every scenario, against total repetitions
% C  LEVEL   EEG against behaviour, both averaged over all repetitions (and scenarios)
%
% A repetition needs at least 2 stitches with grasp -> exit >= 5 s. All repetitions, successful or not.
% "First" and "start" (residents): only the first 2 performed repetitions that are not in the skip list are used.
%   If neither has EEG, the scenario is left out: a later repetition is never taken instead.
% Behaviour and EEG are always averaged over the same repetitions.
% Spearman everywhere. 3 SD rule on the EEG values. Holm inside each group and question.
% =====================================================================================================
clear; close all; clc;

base_path = '/home/acatalano/Desktop/Intuitive/';
data_path = [base_path 'DataStructures/'];
out_path  = [base_path 'checks_matlab/'];
beh_path  = [base_path 'BehavioraldVRKData/'];
addpath(base_path);                          % claude_figure_right, claude_outlier_flag, claude_holm_adjust

MIN_GE  = 5;      % s
MIN_PTS = 2;      % stitches per repetition

measure_names = {'grasp', 'movement', 'exit', 'contrast'};
metric_names  = {'time', 'path', 'accuracy', 'PS'};

Results = table();
Values  = table();

%% 1. RESIDENTS: one row per scenario and repetition
T = load([data_path 'Topo_norm_IR.mat']);
C = load([out_path 'Res_Cluster_MoveGraspExit_v2.mat'], 'sigCh', 'bandNames');
M = readtable([out_path 'm_grasp.csv']);
P = load([data_path 'performanceStruct_IR_updated.mat']);
U = load([data_path 'Residents_PathLength_ExecTime.mat']);

chG = rescale_grasp(T, M, 'IR');

% cluster: band, and the window compared with the movement (1 = grasp, 3 = exit)
cluster(1).name  = 'Beta, movement vs grasp';
cluster(1).band  = find(strcmp(C.bandNames, 'Beta'));
cluster(1).other = 1;
cluster(1).chan  = C.sigCh{1, cluster(1).band};
cluster(2).name  = 'Theta (4-8 Hz), movement vs exit';
cluster(2).band  = find(strcmp(C.bandNames, 'Theta'));
cluster(2).other = 3;
cluster(2).chan  = C.sigCh{2, cluster(2).band};

E = stitch_measures(chG, T.chM, T.chE, cluster);      % subject x stitch x cluster x measure

scOf  = ceil((1:240) / 40);
repOf = mod(ceil((1:240) / 4) - 1, 10) + 1;

subjects = T.subjects(:);
nS = numel(subjects);
allID = strtok({P.GlobalData.ID}', '_');

EEG = nan(nS, 6, 10, 2, 4);       % subject x scenario x repetition x cluster x measure
BEH = nan(nS, 6, 10, 4);          % subject x scenario x repetition x metric
totalReps = nan(nS, 1);

% skip list (RepStatus == 1) and the first 2 repetitions that are not in it
G = load([data_path 'GraspERD_Times_IR.mat'], 'RepStatus', 'subjects');
if ~isequal(G.subjects(:), subjects)
    error('subject order differs between GraspERD_Times_IR and Topo_norm_IR');
end
firstTwo = false(nS, 6, 10);

for s = 1:nS
    row = find(strcmp(allID, subjects{s}));
    nDone = 0;
    for sc = 1:6
        q = find([P.GlobalData(row).Scenarios.ScenarioID] == sc);
        if isempty(q)
            continue
        end
        Trials = P.GlobalData(row).Scenarios(q).Trials;
        nDone = nDone + max([Trials.TrialID]);        % repetitions done before moving on (10 if never passed)

        skipped = find(squeeze(G.RepStatus(s, sc, :)) == 1);
        counted = setdiff([Trials.TrialID], skipped);
        firstTwo(s, sc, counted(1:min(2, numel(counted)))) = true;

        for k = 1:numel(Trials)
            r = Trials(k).TrialID;
            BEH(s, sc, r, 1) = U.ExecTime_Matrix(row, sc, r);
            BEH(s, sc, r, 2) = U.PathLength_Matrix(row, sc, r);
            f = dir(fullfile(beh_path, 'IR_metrics', '**', Trials(k).FileName));
            [acc, ps] = read_scores(f);
            BEH(s, sc, r, 3) = acc;
            BEH(s, sc, r, 4) = ps;
        end

        for r = 1:10
            use = scOf == sc & repOf == r & T.valid(s, :) & T.GE(s, :) >= MIN_GE;
            if nnz(use) >= MIN_PTS
                EEG(s, sc, r, :, :) = mean(E(s, use, :, :), 2, 'omitnan');
            end
        end
    end
    totalReps(s) = nDone;
end

%% 2. RESIDENTS A: change (scenario 6 first repetition - scenario 1 first repetition)
dEEG = nan(nS, 2, 4);
dBEH = nan(nS, 4);
fprintf('\nRepetition used as "first" (one of the first 2 not in the skip list):\n');
hasEEG = ~isnan(EEG(:, :, :, 1, 1));         % subject x scenario x repetition
for s = 1:nS
    r1 = find(firstTwo(s, 1, :) & hasEEG(s, 1, :), 1);
    r6 = find(firstTwo(s, 6, :) & hasEEG(s, 6, :), 1);
    if isempty(r1) || isempty(r6)
        fprintf('  %s: left out, no EEG in the first 2 repetitions of scenario 1 or 6\n', subjects{s});
        continue
    end
    fprintf('  %s: scenario 1 rep %d, scenario 6 rep %d\n', subjects{s}, r1, r6);
    dEEG(s, :, :) = EEG(s, 6, r6, :, :) - EEG(s, 1, r1, :, :);
    dBEH(s, :)    = reshape(BEH(s, 6, r6, :) - BEH(s, 1, r1, :), 1, 4);
end

x     = [dBEH totalReps];
names = {'change in time', 'change in path', 'change in accuracy', 'change in PS', 'total repetitions'};
[Results, Values] = correlate(Results, Values, 'Residents', 'A change', subjects, x, names, dEEG, cluster, measure_names, out_path);

%% 3. RESIDENTS B: EEG at the start of each scenario against total repetitions
startEEG = nan(nS, 6, 2, 4);
for s = 1:nS
    for sc = 1:6
        reps = find(firstTwo(s, sc, :) & hasEEG(s, sc, :));
        if isempty(reps)
            fprintf('  %s scenario %d: left out of B\n', subjects{s}, sc);
            continue
        end
        startEEG(s, sc, :, :) = mean(EEG(s, sc, reps, :, :), 3);
    end
end
startEEG = reshape(mean(startEEG, 2, 'omitnan'), nS, 2, 4);

[Results, Values] = correlate(Results, Values, 'Residents', 'B start', subjects, totalReps, {'total repetitions'}, ...
    startEEG, cluster, measure_names, out_path);

%% 4. RESIDENTS C: level, averaged over repetitions then over scenarios
BEH(repmat(~hasEEG, 1, 1, 1, 4)) = NaN;      % behaviour only from the repetitions that have EEG
levelEEG = reshape(mean(mean(EEG, 3, 'omitnan'), 2, 'omitnan'), nS, 2, 4);
levelBEH = reshape(mean(mean(BEH, 3, 'omitnan'), 2, 'omitnan'), nS, 4);

[Results, Values] = correlate(Results, Values, 'Residents', 'C level', subjects, levelBEH, metric_names, ...
    levelEEG, cluster, measure_names, out_path);

%% 5. EXPERTS, Task 2: one row per repetition
clear T C E EEG BEH cluster chG
T = load([data_path 'Topo_norm_IE.mat']);
C = load([out_path 'Exp_Cluster_MoveGraspExit_v2.mat'], 'sigCh', 'bandNames');
B = load([data_path 'Experts_Task2_PathLength_Times.mat']);
chG = rescale_grasp(T, M, 'IE');

cluster(1).name  = 'Beta, movement vs grasp';
cluster(1).band  = find(strcmp(C.bandNames, 'Beta'));
cluster(1).other = 1;
cluster(1).chan  = C.sigCh{1, cluster(1).band};
cluster(2).name  = 'Beta, movement vs exit';
cluster(2).band  = find(strcmp(C.bandNames, 'Beta'));
cluster(2).other = 3;
cluster(2).chan  = C.sigCh{2, cluster(2).band};

E = stitch_measures(chG, T.chM, T.chE, cluster);

subjects = T.subjects(:);
nS = numel(subjects);
idIE = {'IE01'; 'IE02'; 'IE03'; 'IE04'; 'IE05'; 'IE07'; 'IE08'; 'IE09'; 'IE10'; 'IE11'};   % rows of the matrices
repOf = ceil((1:80) / 4);

EEG = nan(nS, 20, 2, 4);
BEH = nan(nS, 20, 4);
for s = 1:nS
    row = find(strcmp(idIE, subjects{s}));
    files = dir(fullfile(beh_path, 'IE_metrics', [subjects{s} '_metrics'], '**', '*.json'));
    for r = 1:20
        BEH(s, r, 1) = B.ExecTime_Matrix(row, r);
        BEH(s, r, 2) = B.PathLength_Matrix(row, r);

        pattern = sprintf('^%s_4_%d_metrics', lower(subjects{s}), r);
        found = ~cellfun(@isempty, regexp(lower({files.name}), pattern, 'once'));
        k = find(found, 1, 'last');                   % the latest one if recorded twice
        [acc, ps] = read_scores(files(k));
        BEH(s, r, 3) = acc;
        BEH(s, r, 4) = ps;

        use = repOf == r & T.valid(s, :) & T.GE(s, :) >= MIN_GE;
        if nnz(use) >= MIN_PTS
            EEG(s, r, :, :) = mean(E(s, use, :, :), 2, 'omitnan');
        end
    end
end

%% 6. EXPERTS A: change (last - first repetition)
dEEG = nan(nS, 2, 4);
dBEH = nan(nS, 4);
for s = 1:nS
    reps = find(~isnan(EEG(s, :, 1, 1)));
    if numel(reps) < 2
        continue
    end
    first = reps(1);
    last  = reps(end);
    fprintf('  %s: first rep %d, last rep %d\n', subjects{s}, first, last);
    dEEG(s, :, :) = EEG(s, last, :, :) - EEG(s, first, :, :);
    dBEH(s, :)    = reshape(BEH(s, last, :) - BEH(s, first, :), 1, 4);
end

names = {'change in time', 'change in path', 'change in accuracy', 'change in PS'};
[Results, Values] = correlate(Results, Values, 'Experts', 'A change', subjects, dBEH, names, dEEG, cluster, measure_names, out_path);

%% 7. EXPERTS C: level
hasEEG = ~isnan(EEG(:, :, 1, 1));            % subject x repetition
BEH(repmat(~hasEEG, 1, 1, 4)) = NaN;         % behaviour only from the repetitions that have EEG
levelEEG = reshape(mean(EEG, 2, 'omitnan'), nS, 2, 4);
levelBEH = reshape(mean(BEH, 2, 'omitnan'), nS, 4);

[Results, Values] = correlate(Results, Values, 'Experts', 'C level', subjects, levelBEH, metric_names, ...
    levelEEG, cluster, measure_names, out_path);

%% 8. TABLES
% Holm correction inside each group and question
Results.p_holm = nan(height(Results), 1);
[g, ~] = findgroups(Results.group, Results.question);
for i = 1:max(g)
    k = find(g == i & ~isnan(Results.p));
    Results.p_holm(k) = claude_holm_adjust(Results.p(k));
end

disp(sortrows(Results, {'group', 'question', 'p'}));
writetable(Results, [out_path 'tableK_correlations.csv']);
writetable(Values,  [out_path 'tableK_subject_values.csv']);
fprintf('Saved tableK_correlations.csv and tableK_subject_values.csv\n');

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

function E = stitch_measures(chG, chM, chE, cluster)
% grasp, movement, exit power and the contrast of every stitch, mean over the cluster channels
W = {chG, double(chM), double(chE)};
E = nan(size(chG, 1), size(chG, 2), numel(cluster), 4);
for c = 1:numel(cluster)
    for w = 1:3
        E(:, :, c, w) = mean(W{w}(:, :, cluster(c).chan, cluster(c).band), 3);
    end
    % power is stored as (power - m) / m, so "+ 1" gives power / m and m cancels in the ratio
    E(:, :, c, 4) = 10 * log10((E(:, :, c, 2) + 1) ./ (E(:, :, c, cluster(c).other) + 1));
end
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

function [Results, Values] = correlate(Results, Values, group, question, subjects, x, xnames, eeg, cluster, measure_names, out_path)
% one figure per cluster: rows = EEG measures, columns = behaviour
for c = 1:numel(cluster)
    figName = sprintf('%s %s - %s', group, question, cluster(c).name);
    f = claude_figure_right(figName, 300 * max(numel(xnames), 2), 950);
    set(f, 'Color', 'w');

    for m = 1:4
        y = eeg(:, c, m);
        bad = claude_outlier_flag(y, 3);
        if any(bad)
            fprintf('%s | %s | %s: outlier removed: %s\n', figName, measure_names{m}, 'EEG', strjoin(subjects(bad)', ', '));
            y(bad) = NaN;
        end

        for b = 1:numel(xnames)
            valid = ~isnan(x(:, b)) & ~isnan(y);
            r = NaN;
            p = NaN;
            if sum(valid) >= 5
                [r, p] = corr(x(valid, b), y(valid), 'Type', 'Spearman');
            end

            subplot(4, numel(xnames), (m - 1) * numel(xnames) + b);
            scatter(x(valid, b), y(valid), 40, 'filled');
            lsline;
            grid on;
            xlabel(xnames{b});
            ylabel(measure_names{m});
            title(sprintf('r = %.2f, p = %.3f, n = %d', r, p, sum(valid)));

            newRow = table({group}, {question}, {cluster(c).name}, measure_names(m), xnames(b), sum(valid), r, p, ...
                'VariableNames', {'group', 'question', 'cluster', 'eeg', 'behaviour', 'n', 'r', 'p'});
            Results = [Results; newRow];

            newValues = table(repmat({group}, numel(subjects), 1), repmat({question}, numel(subjects), 1), ...
                repmat({cluster(c).name}, numel(subjects), 1), repmat(measure_names(m), numel(subjects), 1), ...
                repmat(xnames(b), numel(subjects), 1), subjects, x(:, b), y, ...
                'VariableNames', {'group', 'question', 'cluster', 'eeg', 'behaviour', 'subject', 'x_behaviour', 'y_eeg'});
            Values = [Values; newValues];
        end
    end
    sgtitle(figName);
    exportgraphics(f, fullfile(out_path, 'figs', ['K_' regexprep(figName, '[^A-Za-z0-9]+', '_') '.png']), 'Resolution', 150);
end
end
