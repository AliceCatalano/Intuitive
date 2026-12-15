% claude_Topo_activation.m
% =====================================================================================================
% BRAIN ACTIVATION TOPOGRAPHIES: band power on the scalp in three moments of the suture point.
%   one figure per group, 3 rows = Theta 4-8, Alpha 8-15, Beta 15-25 Hz ; 3 columns = GRASP, MOVEMENT, EXIT window
%   grasp window     [grasp - 0.5, grasp + 0.5]  around the last grasp before the needle entry
%   movement window  4 s ending 0.5 s before the exit window  [exit - 0.5 - 4, exit - 0.5]
%   exit window      [exit - 0.5, exit + 0.5]    around the needle exit
%   A point is used only if the three windows are valid and grasp -> exit >= 5 s (the windows never overlap).
% GROUP = 'IR'  RESIDENTS: SUCCESSFUL repetitions only (the 3 per scene of last3_successful_residents.csv).
%         value of a resident in a scene = mean power over its used points; resident value = mean over the scenes it has;
%         map = mean over residents of 10*log10(power) per channel.
% GROUP = 'IE'  EXPERTS Task 2: ALL 20 repetitions (no success criterion); expert value = mean power over its used points.
% Measure: band power per channel in dB, average reference, NO baseline normalisation (global per-subject mean is not used either:
% raw dB, as in the rest of the project). 3 SD rule per band at subject level (claude_outlier_flag: mean over channels and windows).
% Spectrum: FieldTrip mtmconvol, 0.2 s Hann, 2:0.5:40 Hz (as claude_Res_MovementWindow.m).
% Topographies: topoplot, jet, ONE colour scale per band (row), shared by the three windows so the columns can be compared.
% Output: DataStructures/Figures_<GROUP>_Topo/Topo_activation_<GROUP>.png ; saved band powers DataStructures/Topo_<GROUP>.mat
% RUN_COMPUTE = false reloads the saved band powers (only the selection and the figure are redone).
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath(fileparts(mfilename('fullpath')));
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;

%% 1. SETTINGS
GROUP = 'IE';   RUN_COMPUTE = true;   SAVE_FIGS = true;
MOVE_LEN = 4;   EDGE = 0.5;   MIN_GE = 2 * EDGE + MOVE_LEN;
D = '/home/acatalano/Desktop/Intuitive/DataStructures/';
out_file = [D sprintf('Topo_%s.mat', GROUP)];
fig_dir  = [D sprintf('Figures_%s_Topo', GROUP)];   
if SAVE_FIGS && ~exist(fig_dir, 'dir'), mkdir(fig_dir); end
bandNames = {'Theta', 'Alpha', 'Beta'};   
bandLim = [4 8; 8 15; 15 25];   nB = 3;
foi = 2:0.5:40;   
nF = numel(foi);
fiB = false(nB, nF);   
for b = 1:nB, fiB(b, :) = foi >= bandLim(b, 1) & foi < bandLim(b, 2) + (b == nB) * 0.01; end
EEGref = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', '/home/acatalano/Desktop/Intuitive/');
refLabels = {EEGref.chanlocs.labels}';   
nCh = numel(refLabels);
if strcmp(GROUP, 'IR')
    base_path = '/home/acatalano/Desktop/Intuitive/IR_Task/ERDS_avgref';   NUM_SLOTS = 240;   NS = 6;   gname = 'Residents';
    csv_file = '/home/acatalano/Desktop/Intuitive/last3_successful_residents.csv';
    pats = {'^Grasp_S(\d+)_T(\d+)_P(\d+)$', '^Ext_S(\d+)_T(\d+)_P(\d+)$'};   fn = '%s_IR_%s_events.set';
else
    base_path = '/home/acatalano/Desktop/Intuitive/IE_Task/Task2';   NUM_SLOTS = 80;   NS = 1;   gname = 'Experts (Task 2)';
    pats = {'^G(\d+)_R(\d+)$', '^Ext(\d+)_R(\d+)$'};   fn = '%s_Task2_%s_events.set';
end
condName = {'graspERD', 'exitERS'};

%% 2. COMPUTE: band power per channel in the three windows, per slot
if RUN_COMPUTE
    if strcmp(GROUP, 'IR')
        T = load([D 'GraspERD_Times_IR.mat']);   X = load([D 'ExitERS_Times_IR.mat']);   subjects = T.subjects(:)';   nS = numel(subjects);
        GE = nan(nS, NUM_SLOTS);
        for s = 1:nS, for sc = 1:6, for rp = 1:10, for pt = 1:4
            GE(s, (sc-1)*40 + (rp-1)*4 + pt) = X.ValidExitTimes(s, sc, rp, pt) - T.LastGraspBeforeEntry(s, sc, rp, pt);
        end, end, end, end
    else
        T = load([D 'GraspERD_Times_IE_T2.mat']);   
        X = load([D 'ExitERS_Times_IE_T2.mat']);   subjects = T.subjects(:)';   
        nS = numel(subjects);
        GE = nan(nS, NUM_SLOTS);
        for s = 1:nS
            for rp = 1:20
                for pt = 1:4
                    GE(s, (rp-1)*4 + pt) = X.ValidExitTimes(s, rp, pt) - T.LastGraspBeforeEntry(s, rp, pt);
                end
            end
        end
    end
    chG = nan(nS, NUM_SLOTS, nCh, nB, 'single');   chM = chG;   chE = chG;
    win = {[-EDGE - 0.2, EDGE + 0.2], [-EDGE - 0.2 - MOVE_LEN, EDGE + 0.2]};
    for s = 1:nS
        fprintf('%s ... ', subjects{s});
        for c = 1:2
            fname = sprintf(fn, subjects{s}, condName{c});
            if ~exist(fullfile(base_path, fname), 'file'), warning('%s not found', fname); continue; end
            EEG = pop_loadset('filename', fname, 'filepath', base_path);
            types = cellfun(@(t) char(string(t)), {EEG.event.type}, 'UniformOutput', false);
            lockTypes = unique(types(~cellfun(@isempty, regexp(types, pats{c}, 'once'))));   
            if isempty(lockTypes), continue; end
            EEGep = pop_epoch(EEG, lockTypes, win{c}, 'epochinfo', 'yes');
            epSlot = nan(EEGep.trials, 1);
            for ep = 1:EEGep.trials
                typ = EEGep.epoch(ep).eventtype;   lat = EEGep.epoch(ep).eventlatency;
                if ~iscell(typ), typ = {typ}; end;   if ~iscell(lat), lat = {lat}; end
                idx = find(~cellfun(@isempty, regexp(typ, pats{c}, 'once')));   
                if isempty(idx), continue; end
                [~, k] = min(abs(cellfun(@(x) x, lat(idx))));   
                tok = regexp(typ{idx(k)}, pats{c}, 'tokens', 'once');
                if strcmp(GROUP, 'IR')
                    epSlot(ep) = (str2double(tok{1}) - 1) * 40 + (str2double(tok{2}) - 1) * 4 + str2double(tok{3});
                else
                    epSlot(ep) = (str2double(tok{2}) - 1) * 4 + str2double(tok{1}); 
                end
            end
            data = eeglab2fieldtrip(EEGep, 'preprocessing', 'none');
            cfg = [];  cfg.output = 'pow';  
            cfg.method = 'mtmconvol';  
            cfg.taper = 'hann'; 
            cfg.pad = 'nextpow2';
            cfg.foi = foi;  
            cfg.t_ftimwin = 0.2 * ones(size(foi));  
            cfg.keeptrials = 'yes';  cfg.channel = 'EEG';
            if c == 1
                cfg.toi = -EDGE:0.05:EDGE; 
            else
                cfg.toi = -(EDGE + MOVE_LEN):0.05:EDGE; 
            end
            TFR = ft_freqanalysis(cfg, data);
            [~, ro] = ismember(refLabels, TFR.label);   
            if any(ro == 0), error('Channel mismatch %s', subjects{s}); end
            P = TFR.powspctrm(:, ro, :, :);   tt = round(TFR.time * 100);
            for ep = 1:EEGep.trials
                k = epSlot(ep);   if isnan(k), continue; end
                Pc = reshape(P(ep, :, :, :), nCh, nF, []);
                if c == 1
                    wm = mean(Pc(:, :, tt <= round(EDGE * 100)), 3, 'omitnan');   for b = 1:nB, chG(s, k, :, b) = mean(wm(:, fiB(b, :)), 2); end
                else
                    wm = mean(Pc(:, :, tt >= -round(EDGE * 100)), 3, 'omitnan');  for b = 1:nB, chE(s, k, :, b) = mean(wm(:, fiB(b, :)), 2); end
                    wm = mean(Pc(:, :, tt < -round(EDGE * 100)), 3, 'omitnan');   for b = 1:nB, chM(s, k, :, b) = mean(wm(:, fiB(b, :)), 2); end
                end
            end
        end
        fprintf('done\n');
    end
    valid = ~isnan(chG(:, :, 1, 1)) & ~isnan(chM(:, :, 1, 1)) & ~isnan(chE(:, :, 1, 1));
    save(out_file, 'chG', 'chM', 'chE', 'GE', 'valid', 'subjects', 'bandNames', 'MOVE_LEN', 'EDGE', '-v7.3');
else
    load(out_file);   nS = numel(subjects);
end

%% 3. WHICH POINTS ARE USED
longEnough = GE >= MIN_GE;
scOf = ceil((1:NUM_SLOTS) / 40);   repOf = mod(ceil((1:NUM_SLOTS) / 4) - 1, 10) + 1;
if strcmp(GROUP, 'IR')
    succ = false(nS, NUM_SLOTS);   txt = splitlines(strtrim(fileread(csv_file)));
    for k = 2:numel(txt)
        parts = strsplit(txt{k}, ',');   sidx = find(strcmp(strtrim(parts{1}), subjects));   if isempty(sidx), continue; end
        for sc = 1:NS
            cellTxt = regexprep(parts{sc + 1}, '[^0-9\-NR]', '');   if isempty(cellTxt) || strcmp(cellTxt, 'NR'), continue; end
            reps = str2double(strsplit(cellTxt, '-'));   succ(sidx, scOf == sc & ismember(repOf, reps)) = true;
        end
    end
    selTxt = 'SUCCESSFUL repetitions only';
else
    scOf = ones(1, NUM_SLOTS);   succ = true(nS, NUM_SLOTS);   selTxt = 'ALL 20 repetitions';
end
useP = valid & longEnough & succ;
fprintf('\n=== %s, %s: %d points used from %d subjects (%d valid points too short) ===\n', gname, selTxt, nnz(useP), nnz(any(useP, 2)), nnz(valid & succ & ~longEnough));
for s = 1:nS, fprintf('%-6s %3d points\n', subjects{s}, nnz(useP(s, :))); end

%% 4. SUBJECT VALUES: mean power over used points (per scene, then over scenes), dB, per channel
W = {chG, chM, chE};   wNames = {'Grasp', 'Movement', 'Exit'};
V = nan(nS, 3, nCh, nB);                                          % subject x window x channel x band, dB
for s = 1:nS, for w = 1:3, for b = 1:nB
    perScene = nan(NS, nCh);
    for sc = 1:NS
        m = useP(s, :) & scOf == sc;   
        if ~any(m), continue; end
        perScene(sc, :) = squeeze(mean(double(W{w}(s, m, :, b)), 2, 'omitnan'));
    end
    V(s, w, :, b) = 10 * log10(mean(perScene, 1, 'omitnan'));
end, end, end
V(~any(useP, 2), :, :, :) = NaN;
for b = 1:nB                                                      % 3 SD rule per band
    v = squeeze(mean(V(:, :, :, b), [2 3], 'omitnan'));   o = claude_outlier_flag(v, 3);
    if any(o), fprintf('  [%s] outlier removed (> 3 SD): %s\n', bandNames{b}, strjoin(subjects(o), ', ')); V(o, :, :, b) = NaN; end
end
fprintf('  subjects per band (theta, alpha, beta): %s\n', mat2str(squeeze(sum(~isnan(V(:, 1, 1, :)), 1))'));

%% 5. FIGURE
M = squeeze(mean(V, 1, 'omitnan'));                               % window x channel x band
f = claude_figure_right(['Activation topographies ' gname], 1300, 1100);   set(f, 'Color', 'w');
for b = 1:nB
    lim = [min(M(:, :, b), [], 'all') max(M(:, :, b), [], 'all')];
    for w = 1:3
        ax = subplot(nB, 3, (b - 1) * 3 + w);
        topoplot(squeeze(M(w, :, b)), EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'off', 'maplimits', lim);
        title(sprintf('%s | %s (n = %d)', bandNames{b}, wNames{w}, nnz(~isnan(V(:, w, 1, b)))), 'FontSize', 12);
        if w == 3, cb = colorbar('Position', [0.92 ax.Position(2) + 0.02 0.012 ax.Position(4) - 0.04],); cb.Label.String = 'Power (dB)'; end
    end
end
colormap(f, 'jet');
%sgtitle(sprintf('%s, %s: band power (dB), mean over subjects. Grasp +/-0.5 s | movement 4 s before exit | exit +/-0.5 s. One colour scale per row', gname, selTxt));
if SAVE_FIGS, print(f, fullfile(fig_dir, sprintf('Topo_activation_%s.png', GROUP)), '-dpng', '-r130'); fprintf('Figure: %s\n', fig_dir); end
