% claude_Report_ERDERS_figs.m
% =====================================================================================================
% ERD, ERS and MODULATION per ROI, EXPERTS (Task 2) and RESIDENTS, for the analysis report.
% Plots only: loads the saved results, nothing is recomputed (runs in seconds).
%
% Same layout as plot_ERDERS_ROI (claude_Task_Res_ERDERS_ROI.m) and Task12_Exp_ERD_ERS_ROI.m:
%   rows = ROI, columns = ERD | ERS | Modulation, one figure per group x band x x-axis,
%   curve = mean +/- SD across subjects (subject means first), drawn where >= MIN_N subjects have a value.
% DIFFERENCE: every panel has its OWN y range. With one range per column the Visual ROI (driven by O2 in a
%   few subjects, values up to ~15) flattened MotorLeft, MotorRight and Frontal.
%
% Input : IE_Task/Task2/ERD_ERS_Modulation_Task2_ROI_bands.mat   ERD_all [band x roi x subj x 80], slot = (rep-1)*4 + pt
%         DataStructures/ERD_ERS_Modulation_IR_ROI_bands_avgref.mat   ERD_6d [band x roi x subj x scenario x rep x pt]
% Output: DataStructures/Figures_Report_ERDERS/
%         IE_<band>_by_repetition.png, IE_<band>_by_suture_point.png
%         IR_<band>_by_scenario.png, IR_<band>_by_repetition.png, IR_<band>_by_suture_point.png
%         IEvsIR_<band>_by_suture_point.png   (both groups on the same axes)
% =====================================================================================================
clear; close all;
D     = '/home/acatalano/Desktop/Intuitive/DataStructures/';
OUT   = [D 'Figures_Report_ERDERS/'];   if ~exist(OUT, 'dir'), mkdir(OUT); end
MIN_N = 3;                                                     % subjects needed to draw a point
metrics = {'ERD', 'ERS', 'Modulation |ERS-ERD|'};

%% 1. load both groups -> [band x roi x subj x scenario x rep x point]
E = load('/home/acatalano/Desktop/Intuitive/IE_Task/Task2/ERD_ERS_Modulation_Task2_ROI_bands.mat');
R = load([D 'ERD_ERS_Modulation_IR_ROI_bands_avgref.mat']);
roi_names = R.roi_names;   BANDS = R.BANDS;   nB = numel(BANDS);   nR = numel(roi_names);
if ~isequal(E.roi_names(:), R.roi_names(:)), error('ROI order differs between experts and residents'); end

nE = size(E.ERD_all, 3);
toE = @(X) permute(reshape(X, nB, nR, nE, 1, 4, 20), [1 2 3 4 6 5]);   % 80 slots -> [1 scenario x 20 reps x 4 points]

G(1).name = 'Experts (Task 2)';   G(1).tag = 'IE';   G(1).col = [0.15 0.25 0.45];
G(1).data = {toE(E.ERD_all), toE(E.ERS_all), toE(E.Mod_all)};
G(1).axes = struct('name', {'by repetition', 'by suture point'}, 'keep', {3, 4}, 'xlab', {'Repetition', 'Suture point'});
G(2).name = 'Residents';          G(2).tag = 'IR';   G(2).col = [0.05 0.49 0.48];
G(2).data = {R.ERD_6d, R.ERS_6d, R.Mod_6d};
G(2).axes = struct('name', {'by scenario', 'by repetition', 'by suture point'}, 'keep', {2, 3, 4}, ...
                   'xlab', {'Scenario', 'Repetition', 'Suture point'});

%% 2. one figure per group x band x x-axis
for g = 1:2
    for b = 1:nB
        for a = 1:numel(G(g).axes)
            ad  = G(g).axes(a);
            fig = figure('Position', [50 50 1300 900], 'Color', 'w');
            for r = 1:nR
                for m = 1:3
                    subplot(nR, 3, (r-1)*3 + m);
                    M = subj_by(G(g).data{m}, b, r, ad.keep);          % [subj x n]
                    [mn, sd, nn] = summarize(M, MIN_N);
                    draw_curve(mn, sd, G(g).col);
                    x = 1:numel(mn);   xlim([0.5 numel(mn)+0.5]);   xticks(x);
                    if ad.keep == 3, xticklabels(arrayfun(@(k) sprintf('%d\\newline(n=%d)', k, nn(k)), x, 'UniformOutput', false));
                    else, xticklabels(arrayfun(@(k) sprintf('%d', k), x, 'UniformOutput', false)); end
                    grid on; box on;                                   % y range: MATLAB default, per panel
                    if r == 1, title(metrics{m}, 'FontSize', 11, 'FontWeight', 'bold'); end
                    if m == 1, ylabel(roi_names{r}, 'FontSize', 10, 'FontWeight', 'bold'); end
                    if r == nR, xlabel(ad.xlab, 'FontSize', 9); end
                end
            end
            sgtitle(sprintf('%s - %s (%d-%d Hz) %s: mean \\pm SD across subjects (n >= %d), each panel its own y scale', ...
                G(g).name, BANDS(b).name, BANDS(b).fmin, BANDS(b).fmax, ad.name, MIN_N), 'FontSize', 12);
            exportgraphics(fig, fullfile(OUT, sprintf('%s_%s_%s.png', G(g).tag, BANDS(b).name, strrep(ad.name, ' ', '_'))), 'Resolution', 150);
        end
    end
end

%% 3. experts vs residents by suture point, same axes
for b = 1:nB
    fig = figure('Position', [50 50 1300 900], 'Color', 'w');
    for r = 1:nR
        for m = 1:3
            subplot(nR, 3, (r-1)*3 + m);
            h = gobjects(1, 2);
            for g = 1:2
                [mn, sd] = summarize(subj_by(G(g).data{m}, b, r, 4), MIN_N);
                h(g) = draw_curve(mn, sd, G(g).col);
            end
            xlim([0.5 4.5]); xticks(1:4); grid on; box on;
            if r == 1, title(metrics{m}, 'FontSize', 11, 'FontWeight', 'bold'); end
            if r == 1 && m == 3, legend(h, {'Experts', 'Residents'}, 'Location', 'best', 'FontSize', 8); end
            if m == 1, ylabel(roi_names{r}, 'FontSize', 10, 'FontWeight', 'bold'); end
            if r == nR, xlabel('Suture point', 'FontSize', 9); end
        end
    end
    sgtitle(sprintf('Experts vs Residents - %s (%d-%d Hz) by suture point: mean \\pm SD across subjects, each panel its own y scale', ...
        BANDS(b).name, BANDS(b).fmin, BANDS(b).fmax), 'FontSize', 12);
    exportgraphics(fig, fullfile(OUT, sprintf('IEvsIR_%s_by_suture_point.png', BANDS(b).name)), 'Resolution', 150);
end
fprintf('Figures saved in %s\n', OUT);

%% ---------------------------------------------------------------------------------------------------
function M = subj_by(X, b, r, keep)
    % X = [band x roi x subj x scenario x rep x point]; subject mean over every dimension except 'keep' (2..4 of D)
    sz = size(X);   sz(end+1:6) = 1;
    D4 = reshape(X(b, r, :, :, :, :), sz(3), sz(4), sz(5), sz(6));      % [subj x scenario x rep x point]
    M  = reshape(mean(D4, setdiff(2:4, keep), 'omitnan'), sz(3), size(D4, keep));
end

function [mn, sd, n] = summarize(M, minN)
    n  = sum(~isnan(M), 1);
    mn = mean(M, 1, 'omitnan');   sd = std(M, 0, 1, 'omitnan');
    mn(n < minN) = NaN;           sd(n < minN) = NaN;
end

function h = draw_curve(mn, sd, col)
    x = 1:numel(mn);   ok = ~isnan(mn);   hold on;
    if ~any(ok), h = plot(NaN, NaN, 'o-', 'Color', col); return; end   % keep a handle for the legend
    xv = x(ok);  m = mn(ok);  s = sd(ok);  s(isnan(s)) = 0;
    fill([xv fliplr(xv)], [m+s fliplr(m-s)], col, 'FaceAlpha', 0.15, 'EdgeColor', 'none');
    h = plot(xv, m, 'o-', 'LineWidth', 2.0, 'Color', col, 'MarkerFaceColor', col, 'MarkerSize', 4);
end
