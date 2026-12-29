% claude_E2_IAF_v2.m
% =====================================================================================================
% EXPERTS (IE), Task 2: ALPHA AND BETA AROUND THE EXPERT'S OWN PEAK, compared with the fixed bands (alpha 8-15, beta 15-25 Hz)
%
% OWN PEAKS  : FOOOF (claude_fooof_peak.m, same settings as the other peak scripts) on the raw Welch spectrum of the whole task
%              (mean over the 20 repetitions of the left and right motor ROI, DataStructures/Exp_T2_AlphaPeak_wholeRep.mat).
%              IAF = highest FOOOF peak with its centre in 8-15 Hz; beta peak = highest peak in 15-25 Hz.
%              No peak found -> the group median is used for that expert (printed).
% OWN BANDS  : alpha = IAF +/- ALPHA_HW Hz ;  beta = beta peak +/- BETA_HW Hz, its lower limit never below the upper alpha limit.
%              (change ALPHA_HW and BETA_HW below if you want another width)
% MODULATION : 10*log10( movement power / grasp power ) and ( movement / exit ), per point, then mean over the used points of
%              the expert; power = mean of the movement-window spectra (DataStructures/MovementWindow_IE_T2_end_4s.mat) over the
%              band. ROIs Motor and Frontal. A point is used if the three windows are valid and grasp -> exit >= 5 s.
% FIGURES    : figs/E2_IE01_fixed_vs_own.png      IE01 spectrum with the fixed bands (left) and its own bands (right)
%              figs/E2_fixed_vs_own_Motor.png     every expert: modulation with the fixed bands (x) against the own bands (y)
% TABLES     : tableE2_IAF.csv (peaks and limits), tableE2_modulation.csv (every expert, ROI, band, comparison)
% Nothing existing is overwritten.
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath '/home/acatalano/Desktop/Intuitive';   % claude_ helper functions
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath('/home/acatalano/Documents/MATLAB/fooof_mat/fooof_mat/');          % FOOOF (python wrapper)

%% 1. SETTINGS
ROOT      = '/home/acatalano/Desktop/Intuitive/';
OUT       = [ROOT 'checks_matlab/'];
D         = [ROOT 'DataStructures/'];
fig_dir   = [OUT 'figs/'];
if ~exist(fig_dir, 'dir')
    mkdir(fig_dir);
end
RUN_FOOOF = false;           % false: load the peaks saved by a previous run (E2_IAF_v2.mat)
ALPHA_HW  = 2;              % Hz, alpha = IAF +/- ALPHA_HW
BETA_HW   = 5;              % Hz, beta  = beta peak +/- BETA_HW (10 Hz wide, like the fixed 15-25)
MIN_GE    = 5;
FIT       = [4 35];
fixedLim  = [8 15; 15 25];  % fixed bands
bandNames = {'Alpha', 'Beta'};
roiNames  = {'Motor', 'Frontal'};
cmpNames  = {'movement vs grasp', 'movement vs exit'};
SAVE_FIGS = true;
SIDED     = 'two-sided';
who       = 'IE01';         % expert shown in the figure

%% 2. OWN PEAKS
Pk = load([D 'Exp_T2_AlphaPeak_wholeRep.mat']);          % PSD expert x ROI(L, R) x repetition x frequency
subjects = Pk.subjects;
nS = numel(subjects);
if RUN_FOOOF
    IAF = nan(nS, 1);
    BP  = nan(nS, 1);
    for s = 1:nS
        spec = squeeze(mean(mean(Pk.PSD(s, 1:2, :, :), 2, 'omitnan'), 3, 'omitnan'))';    % mean over L/R and repetitions
        o = claude_fooof_peak(Pk.fAxis, spec, FIT, fixedLim);
        IAF(s) = o.cf(1);
        BP(s)  = o.cf(2);
    end
    if all(isnan(IAF))
        error('FOOOF found no alpha peak for any expert: read the FOOOF ERROR lines above (path, python, or the call itself)');
    end
    save([OUT 'E2_IAF_v2.mat'], 'IAF', 'BP', 'subjects');
else
    L = load([OUT 'E2_IAF_v2.mat']);
    IAF = L.IAF;
    BP  = L.BP;
end
fprintf('\nOwn peaks (FOOOF, whole task, Motor L+R):\n');
for s = 1:nS
    fprintf('  %-5s alpha %5.2f Hz | beta %5.2f Hz\n', subjects{s}, IAF(s), BP(s));
end
medIAF = median(IAF, 'omitnan');
medBP  = median(BP, 'omitnan');
noPeak = [isnan(IAF) isnan(BP)];
IAF(isnan(IAF)) = medIAF;
BP(isnan(BP))   = medBP;
fprintf('IAF range %.2f to %.2f Hz (median %.2f); experts using the group median: alpha %d, beta %d\n', min(IAF), max(IAF), medIAF, nnz(noPeak(:, 1)), nnz(noPeak(:, 2)));

ownLim = nan(nS, 2, 2);                                  % expert x band x [lo hi]
ownLim(:, 1, :) = [IAF - ALPHA_HW, IAF + ALPHA_HW];
ownLim(:, 2, :) = [max(BP - BETA_HW, IAF + ALPHA_HW), BP + BETA_HW];
writetable(table(subjects(:), IAF, BP, ownLim(:, 1, 1), ownLim(:, 1, 2), ownLim(:, 2, 1), ownLim(:, 2, 2), noPeak(:, 1), noPeak(:, 2), ...
    'VariableNames', {'expert', 'IAF_Hz', 'beta_peak_Hz', 'alpha_lo', 'alpha_hi', 'beta_lo', 'beta_hi', 'alpha_peak_missing', 'beta_peak_missing'}), [OUT 'tableE2_IAF.csv']);

%% 3. MODULATION WITH FIXED AND OWN BANDS
W = load([D 'MovementWindow_IE_T2_end_4s.mat'], 'specG', 'specM', 'specE', 'valid', 'GE', 'foi', 'subjects');
if ~isequal(W.subjects(:), subjects(:))
    error('the subject lists differ between the peak file and the movement-window file');
end
foi  = W.foi(:)';
useP = W.valid & W.GE >= MIN_GE;
SP   = {W.specG, W.specM, W.specE};                      % expert x slot x ROI (Motor, Frontal) x frequency

MD = nan(nS, 2, 2, 2, 2);                               % expert x ROI x band x comparison x (1 = fixed, 2 = own)
for s = 1:nS
    for b = 1:2
        for v = 1:2
            if v == 1
                lim = fixedLim(b, :);
            else
                lim = squeeze(ownLim(s, b, :))';
            end
            fi = foi >= lim(1) & foi <= lim(2);
            for r = 1:2
                pw = nan(3, size(useP, 2));
                for w = 1:3
                    pw(w, :) = mean(double(squeeze(SP{w}(s, :, r, fi))), 2, 'omitnan');
                end
                pw(:, ~useP(s, :)) = NaN;
                MD(s, r, b, 1, v) = mean(10 * log10(pw(2, :) ./ pw(1, :)), 'omitnan');
                MD(s, r, b, 2, v) = mean(10 * log10(pw(2, :) ./ pw(3, :)), 'omitnan');
            end
        end
    end
end

rows = {};
fprintf('\nModulation in dB, mean of the experts (n = %d); p = Wilcoxon signed-rank, own vs fixed (%s)\n', nS, SIDED);
fprintf('%-8s %-6s %-18s %9s %9s %9s %8s\n', 'ROI', 'band', 'comparison', 'fixed', 'own', 'own-fixed', 'p');
for r = 1:2
    for b = 1:2
        for c = 1:2
            fx = MD(:, r, b, c, 1);
            ow = MD(:, r, b, c, 2);
            p  = signrank(ow, fx);
            fprintf('%-8s %-6s %-18s %+9.2f %+9.2f %+9.2f %8.3f\n', roiNames{r}, bandNames{b}, cmpNames{c}, mean(fx, 'omitnan'), mean(ow, 'omitnan'), mean(ow - fx, 'omitnan'), p);
            for s = 1:nS
                rows(end + 1, :) = {subjects{s}, roiNames{r}, bandNames{b}, cmpNames{c}, fx(s), ow(s)}; %#ok<AGROW>
            end
        end
    end
end
writetable(cell2table(rows, 'VariableNames', {'expert', 'roi', 'band', 'comparison', 'dB_fixed', 'dB_own'}), [OUT 'tableE2_modulation.csv']);

%% 4. FIGURE 1: the chosen expert, fixed bands (left) and own bands (right)
s0 = find(strcmp(subjects, who));
if isempty(s0)
    error('%s is not in the subject list', who);
end
used = useP(s0, :);
sp = nan(3, numel(foi));
for w = 1:3
    sp(w, :) = squeeze(mean(double(squeeze(SP{w}(s0, used, 1, :))), 1, 'omitnan'));
end
spdB = 10 * log10(sp);
cols = [0.2 0.45 0.8; 0 0 0; 0.85 0.3 0.2];             % grasp, movement, exit
bcol = [0.95 0.75 0.2; 0.3 0.7 0.4];                      % alpha, beta shading
yl = [min(spdB(:)) max(spdB(:))];
yl = yl + 0.05 * diff(yl) * [-1 1];
f1 = claude_figure_right('IE01 fixed vs own bands', 1200, 520);
set(f1, 'Color', 'w');
for v = 1:2
    subplot(1, 2, v);
    hold on;
    for b = 1:2
        if v == 1
            lim = fixedLim(b, :);
        else
            lim = squeeze(ownLim(s0, b, :))';
        end
        patch([lim(1) lim(2) lim(2) lim(1)], [yl(1) yl(1) yl(2) yl(2)], bcol(b, :), 'FaceAlpha', 0.25, 'EdgeColor', 'none');
    end
    h = gobjects(1, 3);
    for w = 1:3
        h(w) = plot(foi, spdB(w, :), '-', 'Color', cols(w, :), 'LineWidth', 1.5);
    end
    if v == 2
        xline(IAF(s0), 'k--');
    end
    xlim([2 35]);
    ylim(yl);
    xlabel('Frequency (Hz)');
    ylabel('Power (dB, Motor ROI)');
    if v == 1
        what = sprintf('fixed: alpha %g-%g Hz, beta %g-%g Hz', fixedLim(1, 1), fixedLim(1, 2), fixedLim(2, 1), fixedLim(2, 2));
    else
        what = sprintf('own: alpha %.1f-%.1f Hz (IAF %.1f), beta %.1f-%.1f Hz', ownLim(s0, 1, 1), ownLim(s0, 1, 2), IAF(s0), ownLim(s0, 2, 1), ownLim(s0, 2, 2));
    end
    title({what, sprintf('movement vs grasp: alpha %+.2f dB, beta %+.2f dB', MD(s0, 1, 1, 1, v), MD(s0, 1, 2, 1, v)), ...
        sprintf('movement vs exit: alpha %+.2f dB, beta %+.2f dB', MD(s0, 1, 1, 2, v), MD(s0, 1, 2, 2, v))}, 'FontSize', 9);
    if v == 1
        legend(h, {'grasp window', 'movement window', 'exit window'}, 'Location', 'northeast');
    end
end
shrink_axes(f1);
sgtitle(sprintf('%s (Task 2, Motor ROI): the same spectra with the fixed bands and with the expert''s own bands; yellow = alpha, green = beta', who), 'FontSize', 11);
if SAVE_FIGS
    exportgraphics(f1, [fig_dir 'E2_IE01_fixed_vs_own.png'], 'Resolution', 200);
end

%% 5. FIGURE 2: all experts, Motor ROI, fixed (x) against own (y)
f2 = claude_figure_right('Fixed vs own bands', 1000, 900);
set(f2, 'Color', 'w');
allv = squeeze(MD(:, 1, :, :, :));
lo = min(allv(:));
hi = max(allv(:));
lm = [lo hi] + 0.05 * (hi - lo) * [-1 1];
k = 0;
for b = 1:2
    for c = 1:2
        k = k + 1;
        subplot(2, 2, k);
        hold on;
        fx = MD(:, 1, b, c, 1);
        ow = MD(:, 1, b, c, 2);
        plot(lm, lm, 'k:');
        plot(fx, ow, 'o', 'MarkerFaceColor', [0.5 0.5 0.5], 'MarkerEdgeColor', 'k', 'MarkerSize', 7);
        plot(fx(s0), ow(s0), 'o', 'MarkerFaceColor', [0.85 0.2 0.2], 'MarkerEdgeColor', 'k', 'MarkerSize', 9);
        xlim(lm);
        ylim(lm);
        axis square;
        xlabel('Modulation with the fixed band (dB)');
        ylabel('Modulation with the own band (dB)');
        title({sprintf('%s, %s', bandNames{b}, cmpNames{c}), sprintf('own - fixed = %+.2f dB, p = %.3f (%s)', mean(ow - fx, 'omitnan'), signrank(ow, fx), SIDED)}, 'FontSize', 10);
    end
end
shrink_axes(f2);
sgtitle(sprintf('Experts (n = %d), Motor ROI: does the band definition change the modulation? dotted = no change, red = %s', nS, who), 'FontSize', 11);
if SAVE_FIGS
    exportgraphics(f2, [fig_dir 'E2_fixed_vs_own_Motor.png'], 'Resolution', 200);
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
