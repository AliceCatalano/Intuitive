% Activation maps, 3 x 3 (rows = grasp, movement, exit; columns = theta, alpha, beta), corrected grasp; from the saved v2 values.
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

for g = 1:2
    R = load([OUT pre{g} '_Cluster_MoveGraspExit_v2.mat'], 'V');
    nS = size(R.V, 1);
    Mmap = reshape(mean(R.V, 1, 'omitnan'), 3, nCh, 3);        % moment x channel x band
    rows = {'Grasp', 'Movement', 'Exit'};
    f = figure('Position', [50 50 1000 1050]);
    colormap(f, 'jet');
    ax = gobjects(3, 3);
    for b = 1:3
        lim = [min(Mmap(:, :, b), [], 'all') max(Mmap(:, :, b), [], 'all')];
        for w = 1:3
            ax(w, b) = subplot(3, 3, (w - 1) * 3 + b);
            topoplot(Mmap(w, :, b), EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'on', 'maplimits', lim);
            title(sprintf('%s | %s', bands{b}, rows{w}), 'FontSize', 12);
        end
    end
    for k = 1:9
        p = get(ax(k), 'Position');
        set(ax(k), 'Position', [p(1) p(2) * 0.88 + 0.06 p(3) p(4) * 0.88]);
    end
    for b = 1:3
        bot = get(ax(3, b), 'Position');
        cb = colorbar(ax(3, b), 'southoutside');
        cb.Position = [bot(1) + 0.05 * bot(3), bot(2) - 0.04, 0.9 * bot(3), 0.012];
        cb.Label.String = '(pow - m) / m';
    end
    if g == 1
        s = sprintf('Residents (n = %d): activation at grasp, movement and exit, mean of the 6 scenes, successful repetitions', nS);
    else
        s = sprintf('Experts (n = %d): activation at grasp, movement and exit, mean of the 20 repetitions', nS);
    end
    annotation('textbox', [0 0.95 1 0.045], 'String', s, 'EdgeColor', 'none', 'HorizontalAlignment', 'center', 'FontSize', 13, 'FontWeight', 'bold');
    exportgraphics(f, sprintf('%sA4_activation_%s.png', FIG, gname{g}), 'Resolution', 200);
end
