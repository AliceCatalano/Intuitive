% Fig C1: movement modulation two ways: mean of dB per point, and 10*log10(ratio of mean powers). Holm over 48 (residents), 24 (experts).
clear; close all; clc;
restoredefaultpath;
ROOT = '/home/acatalano/Desktop/Intuitive/';
addpath(ROOT);
OUT  = [ROOT 'checks_matlab/'];
FIG  = [OUT 'figs/'];
DS   = [ROOT 'DataStructures/'];
set(0, 'DefaultFigureVisible', 'off', 'DefaultFigureColor', 'w');
MOTOR = [15 20 10 13 19 9];
rows  = {'Motor alpha', 'Motor beta', 'Frontal alpha', 'Frontal beta'};
rule  = {'mean of dB per point (rule used now)', 'ratio of mean powers'};
refn  = {'grasp', 'exit'};
T = table();

for g = 1:2
    if g == 1
        W = load([DS 'MovementWindow_IR_end_4s.mat']);
        gname = 'Residents';
        cols  = {'Sc1', 'Sc2', 'Sc3', 'Sc4', 'Sc5', 'Sc6'};
    else
        W = load([DS 'MovementWindow_IE_T2_end_4s.mat']);
        gname = 'Experts';
        cols  = {'all 20 reps', 'first 3 reps', 'last 3 reps'};
    end
    [nS, nSlot] = size(W.GE);
    succ = true(nS, nSlot);
    if g == 1
        scOf  = ceil((1:nSlot) / 40);
        repOf = mod(ceil((1:nSlot) / 4) - 1, 10) + 1;
        succ  = false(nS, nSlot);
        txt = splitlines(strtrim(fileread([ROOT 'last3_successful_residents.csv'])));
        for k = 2:numel(txt)
            parts = strsplit(txt{k}, ',');
            sidx  = find(strcmp(strtrim(parts{1}), W.subjects));
            if isempty(sidx)
                continue
            end
            for sc = 1:6
                cellTxt = regexprep(parts{sc + 1}, '[^0-9\-NR]', '');
                if isempty(cellTxt) || strcmp(cellTxt, 'NR')
                    continue
                end
                reps = str2double(strsplit(cellTxt, '-'));
                succ(sidx, scOf == sc & ismember(repOf, reps)) = true;
            end
        end
        sel = arrayfun(@(sc) scOf == sc, 1:6, 'UniformOutput', false);
    else
        repOf = ceil((1:nSlot) / 4);
        sel = {repOf > 0, repOf <= 3, repOf >= 18};
    end
    useP = W.valid & (W.GE >= 5) & succ;
    nC = numel(sel);
    fiB = {W.foi >= 8 & W.foi < 15, W.foi >= 15 & W.foi < 25.01};

    R = nan(nS, 4, nC, 2, 2);                       % subject x ROI-band x column x reference x rule
    for b = 1:2
        Pg = mean(double(W.specG(:, :, :, fiB{b})), 4, 'omitnan');
        Pm = mean(double(W.specM(:, :, :, fiB{b})), 4, 'omitnan');
        Pe = mean(double(W.specE(:, :, :, fiB{b})), 4, 'omitnan');
        P  = {Pg, Pe};
        for r = 1:2
            row = (r - 1) * 2 + b;
            for s = 1:nS
                for c = 1:nC
                    q = useP(s, :) & sel{c};
                    if ~any(q)
                        continue
                    end
                    for k = 1:2
                        R(s, row, c, k, 1) = mean(10 * log10(Pm(s, q, r) ./ P{k}(s, q, r)), 'omitnan');
                        R(s, row, c, k, 2) = 10 * log10(mean(Pm(s, q, r), 'omitnan') / mean(P{k}(s, q, r), 'omitnan'));
                    end
                end
            end
        end
    end

    mu = reshape(mean(R, 1, 'omitnan'), 4, nC, 2, 2);
    nn = reshape(sum(~isnan(R), 1), 4, nC, 2, 2);
    hp = nan(size(mu));
    for u = 1:2
        pv = nan(4, nC, 2);
        for row = 1:4
            for c = 1:nC
                for k = 1:2
                    v = R(:, row, c, k, u);
                    v = v(~isnan(v));
                    if numel(v) >= 6
                        pv(row, c, k) = signrank(v);
                    end
                end
            end
        end
        ok = ~isnan(pv);
        adj = nan(size(pv));
        adj(ok) = claude_holm_adjust(pv(ok));
        hp(:, :, :, u) = adj;
        fprintf('%s, %s: %d tests, Holm < .05 in %d cells\n', gname, rule{u}, nnz(ok), nnz(adj < 0.05));
    end

    refs = 1;
    if g == 2
        refs = 1:2;
    end
    lim = [min(mu(:)) max(mu(:))];
    for k = refs
        f = figure('Position', [50 50 1500 520]);
        for u = 1:2
            subplot(1, 2, u);
            imagesc(mu(:, :, k, u), lim);
            colormap(f, parula);
            cb = colorbar;
            cb.Label.String = 'movement relative to reference (dB)';
            set(gca, 'XTick', 1:nC, 'XTickLabel', cols, 'YTick', 1:4, 'YTickLabel', rows);
            if g == 1
                xlabel('scene');
            else
                xlabel('repetitions');
            end
            ylabel('region and band');
            for row = 1:4
                for c = 1:nC
                    star = '';
                    if hp(row, c, k, u) < 0.05
                        star = ' *';
                    end
                    ink = 'k';
                    if mu(row, c, k, u) < mean(lim)
                        ink = 'w';
                    end
                    text(c, row, sprintf('%.2f%s', mu(row, c, k, u), star), 'HorizontalAlignment', 'center', 'FontSize', 11, 'Color', ink);
                end
            end
            title(rule{u});
        end
        sgtitle(sprintf('%s: movement vs %s, two ways of averaging (* = Holm p < 0.05)', gname, refn{k}), 'FontSize', 13);
        exportgraphics(f, sprintf('%sC1_%s_vs_%s.png', FIG, gname, refn{k}), 'Resolution', 200);
    end
    for row = 1:4
        for c = 1:nC
            for k = 1:2
                T = [T; table({gname}, rows(row), cols(c), refn(k), nn(row, c, k, 1), mu(row, c, k, 1), hp(row, c, k, 1), mu(row, c, k, 2), hp(row, c, k, 2), ...
                    'VariableNames', {'group', 'roi_band', 'column', 'reference', 'n', 'dB_meanlog', 'holm_meanlog', 'dB_ratio', 'holm_ratio'})]; %#ok<AGROW>
            end
        end
    end
end
writetable(T, [OUT 'tableC_averaging.csv']);
disp(T(T.holm_meanlog < 0.05 | T.holm_ratio < 0.05, :));
