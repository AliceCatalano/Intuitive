% claude_ModMinMax_tests_v2.m
% =====================================================================================================
% MIN/MAX MODULATION |ERS - ERD| (beta 15-25 Hz, alpha 8-15 Hz): the numbers of the atlas, from the saved ROI files.
%   ERD = minimum in [-0.5, 1.0] s around the grasp | ERS = maximum in [-2.0, 0.0] s before the exit
% Residents (all repetitions, 3 successful ones), experts Task 2 and Task 1. 3 SD outlier rule (claude_drop_outliers).
% PART 1: by scenario / repetition and by suture point: mean +- SD over subjects, Friedman test (subjects with all levels),
%         Holm over the 4 band x ROI tests of each table.
% PART 2: experts Task 2, first 3 (reps 1-3) vs last 3 (reps 18-20): paired test per band x ROI (Holm over 4) and the
%         Period x Repetition ANOVA.
% Nothing is recomputed from the EEG; no file is modified. Also writes checks_matlab/tableG_minmax.csv
% =====================================================================================================
clear; clc; close all;
addpath '/home/acatalano/Desktop/Intuitive';
ROOT = '/home/acatalano/Desktop/Intuitive/';   D = [ROOT 'DataStructures/'];
T = table();

%% RESIDENTS
R = load([D 'ERD_ERS_Modulation_IR_ROI_bands_avgref.mat']);
[R, isOut] = claude_drop_outliers(R, 'residents', R.subjects);
M = R.Mod_6d;                                    % band x roi x subj x scenario x rep x point
[nB, nR, nS, ~, ~, ~] = size(M);
slot = reshape(permute(M, [1 2 3 4 6 5]), nB, nR, nS, 6, 4, []);       % ... x scenario x point x rep
T = [T; levels_table('Residents, all reps', 'scenario', R, reshape(mean(mean(M, 6, 'omitnan'), 5, 'omitnan'), nB, nR, nS, 6))];
T = [T; levels_table('Residents, all reps', 'suture point', R, reshape(mean(mean(slot, 6, 'omitnan'), 4, 'omitnan'), nB, nR, nS, 4))];

L = load([D 'ERD_ERS_Modulation_IR_Last3_avgref.mat']);
X = L.Mod_last3;   P = L.Mod_last3_pt;           % band x roi x subj x scenario (x point)
for b = 1:nB
    X(b, :, isOut(:, b), :) = NaN;   P(b, :, isOut(:, b), :, :) = NaN;
end
T = [T; levels_table('Residents, 3 successful', 'scenario', L, X)];
T = [T; levels_table('Residents, 3 successful', 'suture point', L, reshape(mean(P, 4, 'omitnan'), nB, nR, nS, 4))];

%% EXPERTS TASK 2 (slot = (rep-1)*4 + point) and TASK 1 (slot = (scenario-1)*4 + point)
E2 = load([ROOT 'IE_Task/Task2/ERD_ERS_Modulation_Task2_ROI_bands.mat']);
[E2, ~] = claude_drop_outliers(E2, 'experts T2', E2.subjects);
E1 = load([ROOT 'IE_Task/IE_sixRep_behav/EEG/ERD_ERS_Modulation_Task1_ROI_bands.mat']);
[E1, ~] = claude_drop_outliers(E1, 'experts T1', E1.subjects);
sets = {E2, 'Experts Task 2', 'repetition', 20; E1, 'Experts Task 1', 'scenario', 6};
for k = 1:2
    S = sets{k, 1};   nL = sets{k, 4};
    [nB, nR, nS, ~] = size(S.Mod_all);
    Y = reshape(S.Mod_all, nB, nR, nS, 4, nL);   % point x level
    T = [T; levels_table(sets{k, 2}, sets{k, 3}, S, reshape(mean(Y, 4, 'omitnan'), nB, nR, nS, nL))];
    T = [T; levels_table(sets{k, 2}, 'suture point', S, reshape(mean(Y, 5, 'omitnan'), nB, nR, nS, 4))];
end

%% HOLM within each table (dataset x factor)
T.p_holm = nan(height(T), 1);
[g, ~] = findgroups(strcat(T.dataset, '|', T.factor));
for k = 1:max(g)
    i = find(g == k);   T.p_holm(i) = holm(T.p(i));
end
writetable(T, [ROOT 'checks_matlab/tableG_minmax.csv']);
fprintf('\n=== PART 1: level means (over subjects) and Friedman test ===\n');
disp(T);

%% PART 2: experts Task 2, first 3 vs last 3
fprintf('\n=== PART 2: experts Task 2, first 3 vs last 3 repetitions ===\n');
[nB, nR, nS, ~] = size(E2.Mod_all);
Y = reshape(mean(reshape(E2.Mod_all, nB, nR, nS, 4, 20), 4, 'omitnan'), nB, nR, nS, 20);
F = table();
for b = 1:nB
    for r = 1:nR
        V = reshape(Y(b, r, :, [1:3 18:20]), nS, 6);
        f = mean(V(:, 1:3), 2, 'omitnan');   l = mean(V(:, 4:6), 2, 'omitnan');   d = l - f;   ok = ~isnan(d);
        [~, pSW] = claude_shapiro_wilk(d(ok));
        if pSW < 0.05, test = 'Wilcoxon'; p = signrank(l(ok), f(ok)); else, test = 'paired t'; [~, p] = ttest(l(ok), f(ok)); end
        F = [F; table({E2.BANDS(b).name}, E2.roi_names(r), nnz(ok), mean(f(ok)), mean(l(ok)), {test}, p, ...
             'VariableNames', {'band', 'roi', 'n', 'first3', 'last3', 'test', 'p'})]; %#ok<AGROW>
        C = V(all(~isnan(V), 2), :);   n = size(C, 1);
        Ca = null(ones(1, 2));   Cb = null(ones(1, 3));
        K = {kron(Ca, ones(3, 1) / sqrt(3)), kron(ones(2, 1) / sqrt(2), Cb), kron(Ca, Cb)};
        nm = {'Period', 'Repetition', 'Period x Repetition'};
        fprintf('ANOVA %s %s (n = %d):', E2.BANDS(b).name, E2.roi_names{r}, n);
        for e = 1:3
            Z = C * K{e};   q = size(Z, 2);   Sg = cov(Z);
            Fv = (n * sum(mean(Z, 1).^2) / q) / (trace(Sg) / q);
            ep = min(1, max(1 / q, trace(Sg)^2 / (q * trace(Sg * Sg))));
            fprintf('  %s F(%d,%d) = %.2f p(GG) = %.4f |', nm{e}, q, q * (n - 1), Fv, fcdf(Fv, ep * q, ep * q * (n - 1), 'upper'));
        end
        fprintf('\n');
    end
end
F.p_holm = holm(F.p);
disp(F);
writetable(F, [ROOT 'checks_matlab/tableG_experts_first3last3.csv']);

%% ======================================================================================================
function T = levels_table(dataset, factor, S, V)
% V: band x roi x subject x level
    T = table();
    [nB, nR, nS, nL] = size(V);
    for b = 1:nB
        for r = 1:nR
            X = reshape(V(b, r, :, :), nS, nL);
            C = X(all(~isnan(X), 2), :);
            p = NaN;   chi = NaN;
            if size(C, 1) >= 3
                [p, tbl] = friedman(C, 1, 'off');   chi = tbl{2, 5};
            end
            n = sum(~isnan(X), 1);
            T = [T; table({dataset}, {factor}, {S.BANDS(b).name}, S.roi_names(r), size(C, 1), ...
                 {strjoin(compose('%.2f', mean(X, 1, 'omitnan')), ' ')}, {strjoin(compose('%.2f', std(X, 0, 1, 'omitnan')), ' ')}, ...
                 {strjoin(compose('%d', n), ' ')}, chi, p, ...
                 'VariableNames', {'dataset', 'factor', 'band', 'roi', 'n_complete', 'mean_per_level', 'sd_per_level', 'n_per_level', 'chi2', 'p'})]; %#ok<AGROW>
        end
    end
end

function a = holm(p)
    a = nan(size(p));   ok = find(~isnan(p));   [s, i] = sort(p(ok));   m = numel(s);
    a(ok(i)) = min(1, cummax(s(:) .* (m:-1:1)'));
end
