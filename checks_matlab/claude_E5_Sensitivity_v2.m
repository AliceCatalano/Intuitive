% claude_E5_Sensitivity_v2.m
% =====================================================================================================
% SENSITIVITY: what can n = 10 experts (and n = 21 residents) detect, and effect sizes WITH CONFIDENCE INTERVALS for the
% results that were null (theta and alpha, movement vs grasp and movement vs exit); beta is shown for comparison.
%
% Input : checks_matlab/Exp_Cluster_MoveGraspExit_v2.mat and Res_Cluster_MoveGraspExit_v2.mat  (V = subject x window x channel x band,
%         windows 1 = grasp (one m), 2 = movement, 3 = exit; the same numbers that went into the cluster tests)
% Value : per ROI (Motor [15 20 10 13 19 9], Frontal [4 5 6]) the mean over its channels, then the paired difference
%         movement minus grasp, and movement minus exit, one number per person.
% Effect size : dz = mean(difference) / SD(difference)  (paired Cohen's d)
%         95% confidence interval of dz from the non-central t distribution (exact for a paired t-test).
% Sensitivity : smallest dz that a two-sided paired t-test detects with 80% power, alpha = 0.05 and alpha = 0.05 / 6
%         (sampsizepwr). The cluster test over 32 channels is stricter than a single t-test, so these values are a best case.
% Output: tableE5_effect_sizes.csv, E5_Sensitivity_v2.mat, figs/E5_Sensitivity.png
% Nothing existing is overwritten.
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath '/home/acatalano/Desktop/Intuitive';   % claude_ helper functions

%% 1. SETTINGS
ROOT     = '/home/acatalano/Desktop/Intuitive/';
OUT      = [ROOT 'checks_matlab/'];
fig_dir  = [OUT 'figs/'];
if ~exist(fig_dir, 'dir')
    mkdir(fig_dir);
end
SAVE_FIGS = true;
SIDED     = 'two-sided';
MOTOR = [15 20 10 13 19 9];   FRONTAL = [4 5 6];
roiIdx   = {MOTOR, FRONTAL};
roiNames = {'Motor', 'Frontal'};
cmpNames = {'movement vs grasp', 'movement vs exit'};
cmpOther = [1 3];                       % window of the comparison condition
groups   = {'Experts', 'Residents'};
files    = {'Exp_Cluster_MoveGraspExit_v2.mat', 'Res_Cluster_MoveGraspExit_v2.mat'};

%% 2. EFFECT SIZES
rows = {};
G = struct();
for g = 1:2
    L = load([OUT files{g}]);
    bandNames = L.bandNames;
    keep = L.keep(:);
    n = nnz(keep);
    G(g).n = n;
    G(g).mdes05 = sampsizepwr('t', [0 1], [], 0.8, n);
    G(g).mdes05b = sampsizepwr('t', [0 1], [], 0.8, n, 'Alpha', 0.05 / 6);
    fprintf('\n%s: n = %d, smallest detectable dz at 80%% power: %.2f (alpha .05), %.2f (alpha .05/6)\n', groups{g}, n, G(g).mdes05, G(g).mdes05b);
    G(g).dz = nan(numel(bandNames), 2, 2);
    G(g).lo = G(g).dz;
    G(g).hi = G(g).dz;
    G(g).p  = G(g).dz;
    for b = 1:numel(bandNames)
        for c = 1:2
            for r = 1:2
                mv = squeeze(mean(L.V(keep, 2, roiIdx{r}, b), 3, 'omitnan'));
                ot = squeeze(mean(L.V(keep, cmpOther(c), roiIdx{r}, b), 3, 'omitnan'));
                d  = mv - ot;
                d  = d(~isnan(d));
                nn = numel(d);
                dz = mean(d) / std(d);
                t  = dz * sqrt(nn);
                [~, p] = ttest(d);
                % exact CI: non-central t parameter whose cdf at the observed t is 0.975 / 0.025
                fU = @(lam) nctcdf(t, nn - 1, lam) - 0.025;
                fL = @(lam) nctcdf(t, nn - 1, lam) - 0.975;
                lamL = fzero(fL, [t - 30, t + 30]);
                lamU = fzero(fU, [t - 30, t + 30]);
                G(g).dz(b, c, r) = dz;
                G(g).lo(b, c, r) = lamL / sqrt(nn);
                G(g).hi(b, c, r) = lamU / sqrt(nn);
                G(g).p(b, c, r)  = p;
                rows(end + 1, :) = {groups{g}, nn, bandNames{b}, cmpNames{c}, roiNames{r}, dz, lamL / sqrt(nn), lamU / sqrt(nn), p, G(g).mdes05}; %#ok<AGROW>
                fprintf('  %-6s %-18s %-8s dz %+5.2f (95%% CI %+5.2f to %+5.2f)  paired t p = %.3f\n', bandNames{b}, cmpNames{c}, roiNames{r}, dz, lamL / sqrt(nn), lamU / sqrt(nn), p);
            end
        end
    end
end
writetable(cell2table(rows, 'VariableNames', {'group', 'n', 'band', 'comparison', 'roi', 'dz', 'ci_low', 'ci_high', 'p_paired_t_uncorrected', 'smallest_dz_80pct_power'}), [OUT 'tableE5_effect_sizes.csv']);
save([OUT 'E5_Sensitivity_v2.mat'], 'G', 'bandNames', 'groups', 'roiNames', 'cmpNames');

%% 3. FIGURE: forest plot, one panel per group, same x scale
lab = {};
for b = 1:numel(bandNames)
    for c = 1:2
        for r = 1:2
            lab{end + 1} = sprintf('%s | %s | %s', bandNames{b}, cmpNames{c}, roiNames{r}); %#ok<AGROW>
        end
    end
end
nRow = numel(lab);
xl = max(abs([G(1).lo(:); G(1).hi(:); G(2).lo(:); G(2).hi(:)]));
xl = ceil(xl * 2) / 2;
f = claude_figure_right('Sensitivity', 1500, 780);
set(f, 'Color', 'w');
for g = 1:2
    subplot(1, 2, g);
    hold on;
    patch([-G(g).mdes05 G(g).mdes05 G(g).mdes05 -G(g).mdes05], [0 0 nRow + 1 nRow + 1], [0.9 0.9 0.9], 'EdgeColor', 'none');
    k = 0;
    for b = 1:numel(bandNames)
        for c = 1:2
            for r = 1:2
                k = k + 1;
                y = nRow + 1 - k;
                lo = G(g).lo(b, c, r);
                hi = G(g).hi(b, c, r);
                if lo > 0 || hi < 0
                    col = [0.8 0.2 0.2];
                else
                    col = [0.2 0.2 0.2];
                end
                plot([lo hi], [y y], '-', 'Color', col, 'LineWidth', 1.8);
                plot(G(g).dz(b, c, r), y, 'o', 'MarkerFaceColor', col, 'MarkerEdgeColor', col, 'MarkerSize', 6);
            end
        end
    end
    xline(0, 'k-');
    xlim([-xl xl]);
    ylim([0.5 nRow + 0.5]);
    set(gca, 'YTick', 1:nRow, 'YTickLabel', fliplr(lab), 'FontSize', 8);
    xlabel('Effect size dz (paired Cohen''s d) with 95% confidence interval');
    title({sprintf('%s, n = %d', groups{g}, G(g).n), ...
        sprintf('grey band: |dz| < %.2f (80%% power, alpha .05, %s)', G(g).mdes05, SIDED), ...
        sprintf('|dz| < %.2f with alpha .05/6', G(g).mdes05b)}, 'FontSize', 10);
    set(gca, 'Position', [0.20 + (g - 1) * 0.50, 0.12, 0.28, 0.68]);          % fixed room for the long y labels and the 3-line title
end
sgtitle('Which effects could these samples detect? Red = interval excludes 0, dark = interval includes 0 (the null results)', 'FontSize', 11);
if SAVE_FIGS
    exportgraphics(f, [fig_dir 'E5_Sensitivity.png'], 'Resolution', 200);
end
fprintf('Figure in %s\n', fig_dir);

%% Local functions
function shrink_axes(f)
% leaves room at the top of the figure so the main title does not overlap the panel titles
    ax = findobj(f, 'Type', 'axes');
    for k = 1:numel(ax)
        p = get(ax(k), 'Position');
        set(ax(k), 'Position', [p(1) p(2) * 0.88 + 0.02 p(3) p(4) * 0.85]);
    end
end
