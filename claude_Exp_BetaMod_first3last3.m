% claude_Exp_BetaMod_first3last3.m
% EXPERTS, Task 2, BETA modulation: first 3 (reps 1-3) vs last 3 (reps 18-20). Value of a repetition = mean of its suture points.
%   1) Shapiro-Wilk on the last-minus-first differences, then paired t (normal) or Wilcoxon (not normal), per ROI
%   2) repeated-measures ANOVA Period (first/last) x Repetition (3), per ROI
%   3) repeated-measures ANOVA Period (first/last) x ROI (Motor, Frontal)
% p(GG) = Greenhouse-Geisser corrected (equal to p when the effect has 1 degree of freedom).
clear; clc;
S = load('/home/acatalano/Desktop/Intuitive/IE_Task/Task2/ERD_ERS_Modulation_Task2_ROI_bands.mat');
[S, ~] = claude_drop_outliers(S, 'experts T2', S.subjects);
b = 1;                                   % beta
n = numel(S.subjects);   nR = numel(S.roi_names);
first = 1:3;   last = 18:20;
V = nan(n, 6, nR);                       % columns: first1 first2 first3 last1 last2 last3
for r = 1:nR
    X = reshape(S.Mod_all(b, r, :, :), n, 4, 20);              % slot = (rep-1)*4 + point
    X = reshape(mean(X, 2, 'omitnan'), n, 20);
    V(:, :, r) = X(:, [first last]);
end

fprintf('=== 1) first 3 vs last 3 ===\n');
for r = 1:nR
    f = mean(V(:, 1:3, r), 2, 'omitnan');   l = mean(V(:, 4:6, r), 2, 'omitnan');   d = l - f;
    ok = ~isnan(d);
    [~, pSW] = claude_shapiro_wilk(d(ok));
    [~, pT] = ttest(l(ok), f(ok));   pW = signrank(l(ok), f(ok));
    if pSW < 0.05, used = 'Wilcoxon'; else, used = 'paired t'; end
    fprintf('%-8s n=%2d  first %.2f  last %.2f | Shapiro p=%.3f -> %s | t p=%.3f, Wilcoxon p=%.3f\n', ...
        S.roi_names{r}, nnz(ok), mean(f(ok)), mean(l(ok)), pSW, used, pT, pW);
end

fprintf('\n=== 2) Period x Repetition, per ROI ===\n');
for r = 1:nR
    rm2(V(:, :, r), 2, 3, S.roi_names{r}, {'Period', 'Repetition', 'Period x Repetition'});
end

fprintf('\n=== 3) Period x ROI ===\n');
W = nan(n, 2 * nR);                      % columns: first(ROI1 ROI2) last(ROI1 ROI2)
for r = 1:nR
    W(:, r)      = mean(V(:, 1:3, r), 2, 'omitnan');
    W(:, nR + r) = mean(V(:, 4:6, r), 2, 'omitnan');
end
rm2(W, 2, nR, 'both ROIs', {'Period', 'ROI', 'Period x ROI'});

function rm2(Y, a, b, label, names)
% two-way repeated measures; Y [subjects x a*b], factor B runs fastest. Subjects with a missing cell are left out.
    Y = Y(all(~isnan(Y), 2), :);   n = size(Y, 1);
    Ca = null(ones(1, a));   Cb = null(ones(1, b));
    C = {kron(Ca, ones(b, 1) / sqrt(b)), kron(ones(a, 1) / sqrt(a), Cb), kron(Ca, Cb)};
    fprintf('%s (n = %d)\n', label, n);
    for e = 1:3
        Z = Y * C{e};   p = size(Z, 2);   Sg = cov(Z);
        F = (n * sum(mean(Z, 1).^2) / p) / (trace(Sg) / p);
        ep = min(1, max(1 / p, trace(Sg)^2 / (p * trace(Sg * Sg))));
        fprintf('   %-20s F(%d,%d) = %6.2f  p = %.4f  p(GG) = %.4f\n', names{e}, p, p * (n - 1), F, ...
            fcdf(F, p, p * (n - 1), 'upper'), fcdf(F, ep * p, ep * p * (n - 1), 'upper'));
    end
end
