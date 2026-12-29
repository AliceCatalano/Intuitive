% Fig A1 (m ratio), A2 (cluster maps before/after), topographies with corrected grasp, Table A and the final p-values (residents 100000 permutations, experts all 1024).
clear; close all; clc;
restoredefaultpath;
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;
ROOT = '/home/acatalano/Desktop/Intuitive/';
OUT  = [ROOT 'checks_matlab/'];
FIG  = [OUT 'figs/'];
DS   = [ROOT 'DataStructures/'];
set(0, 'DefaultFigureVisible', 'off', 'DefaultFigureColor', 'w');

EEGref    = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', ROOT);
refLabels = {EEGref.chanlocs.labels}';
nCh       = numel(refLabels);
elec = [];
elec.label   = refLabels;
elec.chanpos = [[EEGref.chanlocs.X]' [EEGref.chanlocs.Y]' [EEGref.chanlocs.Z]'];
elec.elecpos = elec.chanpos;

pre    = {'Res', 'Exp'};
group  = {'IR', 'IE'};
gname  = {'Residents', 'Experts'};
bands  = {'Theta', 'Alpha', 'Beta'};
cname  = {'movement minus grasp', 'movement minus exit'};

%% Fig A1: m grasp / m shared
M = readtable([OUT 'm_grasp.csv']);
f = figure('Position', [50 50 1400 750]);
for g = 1:2
    S = load([DS 'Topo_norm_' group{g} '.mat'], 'mConst', 'subjects');
    Mg = M(strcmp(M.group, group{g}), :);
    [~, row] = ismember(S.subjects(:), Mg.subject);
    ratio = Mg.m_grasp(row) ./ S.mConst(:);
    subplot(2, 1, g);
    bar(ratio, 'FaceColor', [0.30 0.50 0.75]);
    hold on;
    yline(1, 'r--', 'LineWidth', 1.5);
    set(gca, 'XTick', 1:numel(ratio), 'XTickLabel', S.subjects);
    ylim([0.8 1.25]);
    ylabel('m grasp / m shared (ratio)');
    xlabel('subject');
    title(sprintf('%s: how much the grasp normalisation constant differed from the one used for movement and exit (mean %.3f)', gname{g}, mean(ratio)));
    legend({'ratio per subject', '1 = same constant'}, 'Location', 'northwest');
    fprintf('%s ratio: mean %.3f, min %.3f, max %.3f\n', gname{g}, mean(ratio), min(ratio), max(ratio));
end
exportgraphics(f, [FIG 'A1_m_ratio.png'], 'Resolution', 200);

%% Fig A2: saved result (top) vs shared m (bottom)
Old = cell(1, 2);
New = cell(1, 2);
for g = 1:2
    Old{g} = load([DS pre{g} '_Cluster_MoveGraspExit.mat']);
    New{g} = load([OUT pre{g} '_Cluster_MoveGraspExit_v2.mat']);
end
for b = 1:3
    lim = ceil(max(abs([Old{1}.tmap(:, b, :); Old{2}.tmap(:, b, :); New{1}.tmap(:, b, :); New{2}.tmap(:, b, :)]), [], 'all'));
    for g = 1:2
        f = figure('Position', [50 50 1000 900]);
        colormap(f, 'jet');
        for row = 1:2
            if row == 1
                R = Old{g};
                what = 'BEFORE (grasp m differs, one-sided p)';
            else
                R = New{g};
                what = 'AFTER (one m, two-sided p)';
            end
            for c = 1:2
                st = R.Results.(sprintf('c%d', c)).(bands{b});
                subplot(2, 2, (row - 1) * 2 + c);
                topoplot(squeeze(R.tmap(c, b, :)), EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'on', ...
                    'maplimits', [-lim lim], 'emarker2', {R.sigCh{c, b}, 'o', [0 0 0], 6, 1});
                title({what, cname{c}, ptext(st, R.sigCh{c, b})}, 'FontSize', 11);
            end
        end
        shrink(f);
        cb = colorbar('Position', [0.92 0.25 0.02 0.5]);
        cb.Label.String = 't value of the paired test (no unit)';
        top_title(f, sprintf('%s: %s power, movement compared with grasp and exit, before vs after fixing the normalisation', gname{g}, lower(bands{b})));
        annotation('textbox', [0 0.005 1 0.04], 'String', 'small dots = electrodes; large circles = channels of a cluster with p < 0.05; positive t = more power during movement', ...
            'EdgeColor', 'none', 'HorizontalAlignment', 'center', 'FontSize', 10);
        exportgraphics(f, sprintf('%sA2_%s_%s.png', FIG, gname{g}, bands{b}), 'Resolution', 200);
    end
end

%% Topographies with the corrected grasp column (same layout as claude_Topo_activation_norm.m)
for g = 1:2
    S = load([DS 'Topo_norm_' group{g} '.mat'], 'mConst');
    R = New{g};
    nS = size(R.V, 1);
    Mg = M(strcmp(M.group, group{g}), :);
    [~, row] = ismember(R.subjects(:), Mg.subject);
    ratio = Mg.m_grasp(row) ./ S.mConst(:);
    Vold = (R.V(:, 1, :, :) + 1) ./ ratio - 1;                 % grasp as it was before the fix
    Mmap = cat(1, reshape(mean(Vold, 1, 'omitnan'), 1, nCh, 3), reshape(mean(R.V, 1, 'omitnan'), 3, nCh, 3));
    rows = {'Grasp BEFORE fix', 'Grasp corrected', 'Movement', 'Exit'};
    f = figure('Position', [50 50 1000 1300]);
    colormap(f, 'jet');
    ax = gobjects(4, 3);
    for b = 1:3
        lim = [min(Mmap(:, :, b), [], 'all') max(Mmap(:, :, b), [], 'all')];
        for w = 1:4
            ax(w, b) = subplot(4, 3, (w - 1) * 3 + b);
            topoplot(Mmap(w, :, b), EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'on', 'maplimits', lim);
            title(sprintf('%s | %s', bands{b}, rows{w}), 'FontSize', 11);
        end
    end
    shrink(f);
    for b = 1:3
        bot = get(ax(4, b), 'Position');
        cb = colorbar(ax(4, b), 'southoutside');
        cb.Position = [bot(1) + 0.05 * bot(3), bot(2) - 0.035, 0.9 * bot(3), 0.010];
        cb.Label.String = 'normalised power (pow - m) / m';
    end
    top_title(f, sprintf('%s (n = %d): mean power at grasp, movement and exit, one scale per band; dots = electrodes', gname{g}, nS));
    exportgraphics(f, sprintf('%sA3_topography_%s.png', FIG, gname{g}), 'Resolution', 200);
end

%% Table A and final p-values: residents 100000 permutations (of 2 097 152), experts ALL 1024 permutations (exact)
NPERM = {100000, 'all'};
cfg_n = [];
cfg_n.method        = 'distance';
cfg_n.neighbourdist = 0.8;
T = table();
rng(1);
for g = 1:2
    R = New{g};
    keep = R.keep;
    n = nnz(keep);
    for c = 1:2
        other = R.comp(c).other;
        for b = 1:3
            Gm = [];
            Gm.label     = refLabels;
            Gm.freq      = mean([4 25]);
            Gm.dimord    = 'subj_chan_freq';
            Gm.elec      = elec;
            Gm.powspctrm = reshape(R.V(keep, 2, :, b), n, nCh, 1);
            Go = Gm;
            Go.powspctrm = reshape(R.V(keep, other, :, b), n, nCh, 1);
            cfg = [];
            cfg.method           = 'montecarlo';
            cfg.statistic        = 'ft_statfun_depsamplesT';
            cfg.correctm         = 'cluster';
            cfg.clusteralpha     = 0.05;
            cfg.clusterstatistic = 'maxsum';
            cfg.minnbchan        = 2;
            cfg.tail             = 0;
            cfg.clustertail      = 0;
            cfg.alpha            = 0.05;
            cfg.correcttail      = 'prob';
            cfg.numrandomization = NPERM{g};
            cfg.neighbours       = ft_prepare_neighbours(cfg_n, Gm);
            cfg.design           = [1:n 1:n; ones(1, n) 2 * ones(1, n)];
            cfg.uvar             = 1;
            cfg.ivar             = 2;
            big = ft_freqstatistics(cfg, Gm, Go);
            st  = R.Results.(sprintf('c%d', c)).(bands{b});
            T = [T; table(gname(g), cname(c), bands(b), numel(Old{g}.sigCh{c, b}), minp(Old{g}.Results.(sprintf('c%d', c)).(bands{b})), ...
                numel(R.sigCh{c, b}), minp(st), minp(big), minp(st) < 0.05 / 6, minp(big) < 0.05 / 6, 'VariableNames', ...
                {'group', 'comparison', 'band', 'old_nch', 'old_p_onesided', 'new_nch', 'new_p_1000', 'new_p_final', 'bonf_1000', 'bonf_final'})]; %#ok<AGROW>
        end
    end
end
disp(T);
writetable(T, [OUT 'tableA_clusters.csv']);

function p = minp(st)
    p = 1;
    if isfield(st, 'posclusters') && ~isempty(st.posclusters)
        p = min([p st.posclusters.prob]);
    end
    if isfield(st, 'negclusters') && ~isempty(st.negclusters)
        p = min([p st.negclusters.prob]);
    end
end

function s = ptext(st, sig)
    p = minp(st);
    if p == 1
        s = 'no cluster';
    else
        s = sprintf('smallest cluster p = %.3f (%d channels marked)', p, numel(sig));
    end
end

function shrink(f)
    % leaves room at the top of the figure for the main title
    ax = findobj(f, 'Type', 'axes');
    for k = 1:numel(ax)
        p = get(ax(k), 'Position');
        set(ax(k), 'Position', [p(1) p(2) * 0.90 + 0.02 p(3) p(4) * 0.90]);
    end
end

function top_title(f, s)
    annotation(f, 'textbox', [0 0.955 1 0.045], 'String', s, 'EdgeColor', 'none', 'HorizontalAlignment', 'center', 'FontSize', 12, 'FontWeight', 'bold');
end
