% claude_E4_Task1_difficulty_v2.m
% =====================================================================================================
% EXPERTS (IE), TASK 1: six scenarios of increasing difficulty, spectra and band power as a WORKLOAD MARKER
%
% Data : DataStructures/Exp_T1_AlphaPeak_wholeRep.mat (made by claude_Exp_BetaPeak_wholeRep.m)
%        PSD = RAW Welch spectrum of the whole repetition (go marker -> last valid needle exit), 4 s windows, 0.25 Hz,
%        expert x ROI (1 = left motor, 2 = right motor) x scenario (1...6 = difficulty) x frequency; dur = length in s.
%        Missing (NaN): IE02 scenarios 1 and 4, IE10 scenario 6 (no valid exits).
%        Motor = mean of the two ROIs.
% What : (1) spectrum of every difficulty, mean of the experts: absolute (dB) and relative to the expert's own mean over
%            the 6 scenarios (dB), which removes the large differences between experts
%        (2) band power per scenario, in dB relative to the expert's own mean over its scenarios:
%            low-frequency 4-8 Hz (what is called theta in the TFR analyses), alpha 8-15, beta 15-25 Hz; and the duration of the repetition
%            MIXED MODEL   value ~ difficulty + (1 | expert), difficulty 1...6 continuous (slope in dB per step);
%            Friedman test over the experts that have all 6 scenarios (no assumption of a straight line);
%            Holm correction over the 3 bands.
% NOTE : this is power of the WHOLE repetition, not an event-locked modulation: the Task 1 event-locked ERD/ERS arrays are
%        baseline-normalised (pre-event baseline), which this project does not use.
% Output: checks_matlab/E4_Task1_difficulty_v2.mat, tableE4_difficulty.csv, figs/E4_Task1_spectra.png, figs/E4_Task1_bands.png
% Nothing existing is overwritten.
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath '/home/acatalano/Desktop/Intuitive';   % claude_ helper functions

%% 1. SETTINGS
ROOT     = '/home/acatalano/Desktop/Intuitive/';
OUT      = [ROOT 'checks_matlab/'];
D        = [ROOT 'DataStructures/'];
fig_dir  = [OUT 'figs/'];
if ~exist(fig_dir, 'dir')
    mkdir(fig_dir);
end
SAVE_FIGS = true;
SIDED     = 'two-sided';
bandNames = {'Low frequency 4-8 Hz', 'Alpha 8-15 Hz', 'Beta 15-25 Hz'};
bandLim   = [4 8; 8 15; 15 25];
nB = 3;

%% 2. DATA
P = load([D 'Exp_T1_AlphaPeak_wholeRep.mat']);
subjects = P.subjects;
fAxis = P.fAxis(:)';
nS = numel(subjects);
nSc = size(P.PSD, 3);
PSD = squeeze(mean(P.PSD(:, 1:2, :, :), 2, 'omitnan'));            % expert x scenario x frequency (Motor)
fprintf('Scenarios available per expert:\n');
for s = 1:nS
    fprintf('  %-5s %d of %d\n', subjects{s}, nnz(~isnan(PSD(s, :, 1))), nSc);
end

dB = 10 * log10(PSD);
rel = dB - mean(dB, 2, 'omitnan');                                  % relative to the expert's own mean over its scenarios

% band power (mean of the spectrum in the band, then dB), relative to the expert's own mean
BP = nan(nS, nSc, nB);
for b = 1:nB
    fi = fAxis >= bandLim(b, 1) & fAxis < bandLim(b, 2) + (b == nB) * 0.01;
    v = 10 * log10(mean(PSD(:, :, fi), 3, 'omitnan'));
    BP(:, :, b) = v - mean(v, 2, 'omitnan');
end
DU = P.dur - mean(P.dur, 2, 'omitnan');                             % duration, s, relative to the expert's mean

%% 3. STATISTICS
[sg, sc] = ndgrid(1:nS, 1:nSc);
Y = cat(3, BP, DU);                                                 % 4th = duration
yNames = [bandNames, {'Duration of the repetition (s)'}];
res = struct();
for q = 1:4
    y = Y(:, :, q);
    ok = ~isnan(y);
    tbl = table(y(ok), sc(ok), categorical(sg(ok)), 'VariableNames', {'y', 'diff', 'expert'});
    lme = fitlme(tbl, 'y ~ diff + (1|expert)');
    cf = lme.Coefficients;
    ci = coefCI(lme);
    k = strcmp(cf.Name, 'diff');
    res(q).slope = cf.Estimate(k);
    res(q).ci = ci(k, :);
    res(q).p = cf.pValue(k);
    full = all(ok, 2);
    res(q).nFull = nnz(full);
    if nnz(full) >= 3
        res(q).pF = friedman(y(full, :), 1, 'off');
    else
        res(q).pF = NaN;
    end
    fprintf('%-32s slope %+.3f per step (95%% CI %+.3f to %+.3f), mixed model p = %.3f | Friedman (n = %d experts) p = %.3f\n', ...
        yNames{q}, res(q).slope, res(q).ci(1), res(q).ci(2), res(q).p, res(q).nFull, res(q).pF);
end
pb = [res(1:3).p];
[ps, ix] = sort(pb);
pH = nan(1, 3);
pH(ix) = min(1, cummax(ps .* (3:-1:1)));
for q = 1:3
    res(q).pHolm = pH(q);
end
res(4).pHolm = NaN;
fprintf('Holm over the 3 bands: %s\n', mat2str(round(pH, 3)));
T = table(yNames(:), [res.slope]', reshape([res.ci], 2, [])', [res.p]', [res.pHolm]', [res.pF]', [res.nFull]', ...
    'VariableNames', {'measure', 'slope_per_difficulty_step', 'ci_95', 'p_mixed_model', 'p_holm_3_bands', 'p_friedman', 'n_experts_all_6_scenarios'});
writetable(T, [OUT 'tableE4_difficulty.csv']);
save([OUT 'E4_Task1_difficulty_v2.mat'], 'BP', 'DU', 'res', 'yNames', 'subjects', 'fAxis', 'PSD');

%% 4. FIGURE 1: spectra of the six difficulties
cmap = [linspace(0.80, 0.05, nSc)', linspace(0.88, 0.15, nSc)', linspace(0.98, 0.55, nSc)'];   % light = easy, dark = hard
fr = fAxis >= 4 & fAxis <= 35;
f1 = claude_figure_right('Task 1 spectra by difficulty', 1200, 520);
set(f1, 'Color', 'w');
for v = 1:2
    subplot(1, 2, v);
    hold on;
    if v == 1
        A = dB;
        yl = 'Power (dB), mean of the experts';
        tt = 'absolute spectrum';
    else
        A = rel;
        yl = 'Power relative to the expert''s own mean (dB)';
        tt = 'relative to each expert''s own mean over the scenarios';
    end
    h = gobjects(1, nSc);
    for k = 1:nSc
        h(k) = plot(fAxis(fr), squeeze(mean(A(:, k, fr), 1, 'omitnan')), '-', 'Color', cmap(k, :), 'LineWidth', 1.8);
    end
    for e = unique(bandLim(:))'
        xline(e, ':', 'Color', [0.6 0.6 0.6]);
    end
    if v == 2
        yline(0, 'k-');
    end
    xlim([4 35]);
    xlabel('Frequency (Hz)');
    ylabel(yl);
    title(tt, 'FontSize', 10);
    if v == 1
        legend(h, arrayfun(@(k) sprintf('Scenario %d', k), 1:nSc, 'UniformOutput', false), 'Location', 'northeast');
    end
end
shrink_axes(f1);
sgtitle(sprintf('Experts, Task 1, Motor ROI, n = %d: whole-repetition spectrum for the six difficulties (light = easiest, dark = hardest)', nS), 'FontSize', 11);
if SAVE_FIGS
    exportgraphics(f1, [fig_dir 'E4_Task1_spectra.png'], 'Resolution', 200);
end

%% 5. FIGURE 2: band power and duration against difficulty (the 3 band panels share one y scale)
yb = [min(BP, [], 'all') max(BP, [], 'all')];
yb = yb + 0.05 * diff(yb) * [-1 1];
f2 = claude_figure_right('Task 1 band power by difficulty', 1500, 480);
set(f2, 'Color', 'w');
for q = 1:4
    subplot(1, 4, q);
    hold on;
    y = Y(:, :, q);
    for s = 1:nS
        plot(1:nSc, y(s, :), '-', 'Color', [0.78 0.78 0.78], 'LineWidth', 0.8);
    end
    mu = mean(y, 1, 'omitnan');
    se = std(y, 0, 1, 'omitnan') ./ sqrt(sum(~isnan(y), 1));
    errorbar(1:nSc, mu, se, 'ko', 'MarkerFaceColor', 'k', 'MarkerSize', 5, 'LineWidth', 1);
    yline(0, 'k:');
    xlim([0.5 nSc + 0.5]);
    if q <= 3
        ylim(yb);
        ylabel('Power relative to own mean (dB)');
        ptxt = sprintf('p = %.3f (%s), Holm over 3 bands %.3f', res(q).p, SIDED, res(q).pHolm);
    else
        ylabel('Duration relative to own mean (s)');
        ptxt = sprintf('p = %.3f (%s)', res(q).p, SIDED);
    end
    xlabel('Scenario (1 = easiest, 6 = hardest)');
    title({yNames{q}, sprintf('slope %+.2f per step (95%% CI %+.2f to %+.2f)', res(q).slope, res(q).ci(1), res(q).ci(2)), ptxt}, 'FontSize', 9);
end
shrink_axes(f2);
sgtitle(sprintf('Experts, Task 1, n = %d: does power change with difficulty? grey = one expert, black = mean +/- SEM; mixed model with expert as random effect', nS), 'FontSize', 11);
if SAVE_FIGS
    exportgraphics(f2, [fig_dir 'E4_Task1_bands.png'], 'Resolution', 200);
end
fprintf('Figures in %s\n', fig_dir);

%% Local functions
function shrink_axes(f)
% leaves room at the top of the figure so the main title does not overlap the panel titles
    ax = findobj(f, 'Type', 'axes');
    for k = 1:numel(ax)
        p = get(ax(k), 'Position');
        set(ax(k), 'Position', [p(1) p(2) * 0.88 + 0.02 p(3) p(4) * 0.78]);
    end
end
