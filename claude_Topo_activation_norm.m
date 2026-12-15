% claude_Topo_activation_norm.m
% =====================================================================================================
% BRAIN ACTIVATION TOPOGRAPHIES (total-power normalised)
% One figure per group: columns = Theta 4-8, Alpha 8-15, Beta 15-25 Hz ; rows = GRASP, MOVEMENT, EXIT window.
%   grasp window     [grasp - 0.5, grasp + 0.5]
%   movement window  4 s before the exit window   [exit - 4.5, exit - 0.5]
%   exit window      [exit - 0.5, exit + 0.5]
% A point is used only if grasp -> exit lasts >= 5 s (the three windows never overlap).
%
% GROUP = 'IR'  residents, SUCCESSFUL repetitions only (last3_successful_residents.csv).
%               resident value = mean over its points in each scene, then mean over its scenes
% GROUP = 'IE'  experts Task 2, ALL 20 repetitions.  expert value = mean over its points
% Map = mean over the subjects, per channel. 3 SD rule per band at subject level.
%
% Power: (pow - m) / m, m = mean power of the subject over all trials,
% channels, frequencies and times (no baseline)..
% The band is taken AFTER the normalisation.
%   GRASP    read from the TFR you already saved (IR_norm_grasp.mat / Task2_norm_grasp_allExp.mat), window -0.5 .. +0.5 s
%   EXIT     NEW epoch [-0.7 0.7] s around the exit event, cut from <subj>_..._exitERS_events.set (the continuous dataset with events)
%   MOVEMENT NEW epoch [-4.7 0.7] s around the exit event (it has to contain the exit event at 0 to find the slot);
%            the TFR covers -4.5 .. -0.55 s, i.e. the window [exit - 4.5, exit - 0.5]
%   EXIT and MOVEMENT: TFR as in your pipeline (hann, 0.2 s, 2:0.5:40 Hz, step 0.05 s), normalised with ONE m per subject.
%   The TFRs are SAVED, one file per subject: DataStructures/Topo_TFR/Topo_TFR_<GROUP>_<subject>.mat
%       PE [slot x chan x freq x time] exit, PM movement, freq, timeE, timeM, m.   A rerun loads them (no new epoching / TFR).
%   The grasp TFR keeps its own saved m.
% Figure: columns = bands, rows = moments; one colour scale per band, shared by grasp, movement and exit.
% Saved in DataStructures/Figures_<GROUP>_Topo/
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath(fileparts(mfilename('fullpath')));
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;

%% 1. SETTINGS
GROUP       = 'IR';      % 'IR' residents | 'IE' experts Task 2
RUN_COMPUTE = true;      % false: load the saved band values
SAVE_FIGS   = true;

EDGE   = 0.5;            % s, half width of the grasp and exit windows
MIN_GE = 5;              % s, minimum grasp -> exit
foi    = 2:0.5:40;

bandNames = {'Theta', 'Alpha', 'Beta'};
bandLim   = [4 8; 8 15; 15 25.01];
nB        = 3;

D = '/home/acatalano/Desktop/Intuitive/DataStructures/';
out_file = [D sprintf('Topo_norm_%s.mat', GROUP)];
fig_dir  = [D sprintf('Figures_%s_Topo', GROUP)];
if SAVE_FIGS && ~exist(fig_dir, 'dir')
    mkdir(fig_dir);
end
tfr_dir = [D 'Topo_TFR/'];               % one TFR file per subject (exit and movement epochs)
if ~exist(tfr_dir, 'dir')
    mkdir(tfr_dir);
end

EEGref    = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', '/home/acatalano/Desktop/Intuitive/');
refLabels = {EEGref.chanlocs.labels}';
nCh       = numel(refLabels);

if strcmp(GROUP, 'IR')
    base_path = '/home/acatalano/Desktop/Intuitive/IR_Task/ERDS_avgref';
    exit_name = '%s_IR_exitERS_events.set';
    pattern   = '^Ext_S(\d+)_T(\d+)_P(\d+)$';
    graspFile = [base_path '/IR_norm_grasp.mat'];
    graspVar  = 'IR_norm_grasp';
    csv_file  = '/home/acatalano/Desktop/Intuitive/last3_successful_residents.csv';
    NUM_SLOTS = 240;
    NS        = 6;
    gname     = 'Residents';
else
    base_path = '/home/acatalano/Desktop/Intuitive/IE_Task/Task2';
    exit_name = '%s_Task2_exitERS_events.set';
    pattern   = '^Ext(\d+)_R(\d+)$';
    graspFile = [base_path '/Task2_norm_grasp_allExp.mat'];
    graspVar  = 'Task2_norm_grasp_allExp';
    NUM_SLOTS = 80;
    NS        = 1;
    gname     = 'Experts (Task 2)';
end

%% 2. COMPUTE
if RUN_COMPUTE

    % exit time minus grasp time of every slot
    if strcmp(GROUP, 'IR')
        T = load([D 'GraspERD_Times_IR.mat']);
        X = load([D 'ExitERS_Times_IR.mat']);
        subjects = T.subjects(:)';
        nS = numel(subjects);
        GE = nan(nS, NUM_SLOTS);
        for s = 1:nS
            for sc = 1:6
                for rp = 1:10
                    for pt = 1:4
                        slot = (sc-1)*40 + (rp-1)*4 + pt;
                        GE(s, slot) = X.ValidExitTimes(s, sc, rp, pt) - T.LastGraspBeforeEntry(s, sc, rp, pt);
                    end
                end
            end
        end
    else
        T = load([D 'GraspERD_Times_IE_T2.mat']);
        X = load([D 'ExitERS_Times_IE_T2.mat']);
        subjects = T.subjects(:)';
        nS = numel(subjects);
        GE = nan(nS, NUM_SLOTS);
        for s = 1:nS
            for rp = 1:20
                for pt = 1:4
                    slot = (rp-1)*4 + pt;
                    GE(s, slot) = X.ValidExitTimes(s, rp, pt) - T.LastGraspBeforeEntry(s, rp, pt);
                end
            end
        end
    end

    % band power per slot and channel: [subject x slot x channel x band]
    chG = nan(nS, NUM_SLOTS, nCh, nB, 'single');
    chM = chG;
    chE = chG;
    mConst = nan(nS, 1);

    G = load(graspFile, 'subjects', graspVar);       % saved normalised grasp TFRs

    for s = 1:nS
        fprintf('\n=== %s ===\n', subjects{s});

        % ---- GRASP window, from the saved normalised TFR
        k = find(strcmp(G.subjects, subjects{s}));
        if isempty(k)
            warning('%s is not in the saved grasp TFR', subjects{s});
            continue
        end
        TG = G.(graspVar){k};
        [~, ro] = ismember(refLabels, TG.label);
        if any(ro == 0)
            error('Channel mismatch (grasp) for %s', subjects{s});
        end
        inWin = round(TG.time * 100) >= -round(EDGE * 100) & round(TG.time * 100) <= round(EDGE * 100);
        powG  = mean(TG.powspctrm(:, ro, :, inWin), 4, 'omitnan');            % slot x chan x freq
        for b = 1:nB
            inBand = TG.freq >= bandLim(b, 1) & TG.freq < bandLim(b, 2);
            chG(s, :, :, b) = mean(powG(:, :, inBand), 3);
        end

        % ---- EXIT and MOVEMENT TFR of this subject: computed once, saved, then loaded
        tfr_file = fullfile(tfr_dir, sprintf('Topo_TFR_%s_%s.mat', GROUP, subjects{s}));
        if ~exist(tfr_file, 'file')
            EEG = pop_loadset('filename', sprintf(exit_name, subjects{s}), 'filepath', base_path);
            types     = event_types(EEG);
            lockTypes = unique(types(~cellfun(@isempty, regexp(types, pattern, 'once'))));

            [Pe, slotE, freq, timeE] = epoch_power(EEG, lockTypes, [-0.7 0.7], -0.5:0.05:0.5,   foi, pattern, GROUP, refLabels);
            [Pm, slotM, ~,    timeM] = epoch_power(EEG, lockTypes, [-4.7 0.7], -4.5:0.05:-0.55, foi, pattern, GROUP, refLabels);

            % total-power normalisation, one m for both epochs
            m = mean([Pe(:); Pm(:)], 'omitnan');

            % one slot per point (NaN where the point has no epoch)
            PE = nan(NUM_SLOTS, nCh, numel(freq), numel(timeE), 'single');
            PM = nan(NUM_SLOTS, nCh, numel(freq), numel(timeM), 'single');
            for ep = 1:size(Pe, 1)
                if ~isnan(slotE(ep))
                    PE(slotE(ep), :, :, :) = (Pe(ep, :, :, :) - m) ./ m;
                end
            end
            for ep = 1:size(Pm, 1)
                if ~isnan(slotM(ep))
                    PM(slotM(ep), :, :, :) = (Pm(ep, :, :, :) - m) ./ m;
                end
            end
            save(tfr_file, 'PE', 'PM', 'freq', 'timeE', 'timeM', 'm', '-v7.3');
            fprintf('  %d exit epochs, %d movement epochs -> saved %s\n', size(Pe, 1), size(Pm, 1), tfr_file);
        end

        TF = load(tfr_file);
        mConst(s) = TF.m;
        powE = mean(TF.PE, 4, 'omitnan');                                      % slot x chan x freq
        powM = mean(TF.PM, 4, 'omitnan');
        for b = 1:nB
            inBand = TF.freq >= bandLim(b, 1) & TF.freq < bandLim(b, 2);
            chE(s, :, :, b) = mean(powE(:, :, inBand), 3);
            chM(s, :, :, b) = mean(powM(:, :, inBand), 3);
        end
    end

    valid = ~isnan(chG(:, :, 1, 1)) & ~isnan(chM(:, :, 1, 1)) & ~isnan(chE(:, :, 1, 1));
    save(out_file, 'chG', 'chM', 'chE', 'GE', 'valid', 'subjects', 'bandNames', 'mConst', '-v7.3');
else
    load(out_file);
    nS = numel(subjects);
end

%% 3. WHICH POINTS ARE USED
longEnough = GE >= MIN_GE;
scOf  = ceil((1:NUM_SLOTS) / 40);
repOf = mod(ceil((1:NUM_SLOTS) / 4) - 1, 10) + 1;

if strcmp(GROUP, 'IR')
    succ = false(nS, NUM_SLOTS);
    txt  = splitlines(strtrim(fileread(csv_file)));
    for k = 2:numel(txt)
        parts = strsplit(txt{k}, ',');
        sidx  = find(strcmp(strtrim(parts{1}), subjects));
        if isempty(sidx)
            continue
        end
        for sc = 1:NS
            cellTxt = regexprep(parts{sc + 1}, '[^0-9\-NR]', '');
            if isempty(cellTxt) || strcmp(cellTxt, 'NR')
                continue
            end
            reps = str2double(strsplit(cellTxt, '-'));
            succ(sidx, scOf == sc & ismember(repOf, reps)) = true;
        end
    end
    selTxt = 'SUCCESSFUL repetitions only';
else
    scOf = ones(1, NUM_SLOTS);
    succ = true(nS, NUM_SLOTS);
    selTxt = 'ALL 20 repetitions';
end

useP = valid & longEnough & succ;
fprintf('\n=== %s, %s: %d points used from %d subjects ===\n', gname, selTxt, nnz(useP), nnz(any(useP, 2)));
for s = 1:nS
    fprintf('%-6s %3d points\n', subjects{s}, nnz(useP(s, :)));
end

%% 4. VALUE OF EACH SUBJECT: mean over its points (per scene, then over scenes), per channel
W = {chG, chM, chE};
wNames = {'Grasp', 'Movement', 'Exit'};

V = nan(nS, 3, nCh, nB);                 % subject x window x channel x band
for s = 1:nS
    for w = 1:3
        for b = 1:nB
            perScene = nan(NS, nCh);
            for sc = 1:NS
                use = useP(s, :) & scOf == sc;
                if any(use)
                    x = reshape(W{w}(s, use, :, b), nnz(use), nCh);
                    perScene(sc, :) = mean(x, 1, 'omitnan');
                end
            end
            V(s, w, :, b) = mean(perScene, 1, 'omitnan');
        end
    end
end

% 3 SD rule per band
for b = 1:nB
    v = squeeze(mean(V(:, :, :, b), [2 3], 'omitnan'));
    isOut = claude_outlier_flag(v, 3);
    if any(isOut)
        fprintf('  [%s] outlier removed (> 3 SD): %s\n', bandNames{b}, strjoin(subjects(isOut), ', '));
        V(isOut, :, :, b) = NaN;
    end
end
fprintf('  subjects per band (theta, alpha, beta): %s\n', mat2str(squeeze(sum(~isnan(V(:, 1, 1, :)), 1))'));

Mmap = squeeze(mean(V, 1, 'omitnan'));   % window x channel x band

%% 5. FIGURE: columns = bands, rows = moments. One colour scale per band (same for the 3 moments), colour bar under each band
f = claude_figure_right(['Activation topographies ' gname], 1100, 1100);
set(f, 'Color', 'w');
colormap(f, 'jet');
ax = gobjects(3, nB);
for b = 1:nB
    lim = [min(Mmap(:, :, b), [], 'all') max(Mmap(:, :, b), [], 'all')];
    for w = 1:3
        ax(w, b) = subplot(3, nB, (w - 1) * nB + b);
        topoplot(Mmap(w, :, b), EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'off', 'maplimits', lim);
        title(sprintf('%s | %s (n = %d)', bandNames{b}, wNames{w}, nnz(~isnan(V(:, w, 1, b)))), 'FontSize', 12);
    end
end

for b = 1:nB
    bot = get(ax(3, b), 'Position');
    cb = colorbar(ax(3, b), 'southoutside');
    cb.Position = [bot(1) + 0.1 * bot(3), bot(2) - 0.05, 0.8 * bot(3), 0.014];
    cb.Label.String = '(pow - m) / m';
end
annotation('textbox', [0 0.96 1 0.035], 'String', sprintf('%s, %s', gname, selTxt), 'EdgeColor', 'none', 'HorizontalAlignment', 'center', 'FontSize', 13);

if SAVE_FIGS
    print(f, fullfile(fig_dir, sprintf('Topo_norm_%s.png', GROUP)), '-dpng', '-r130');
    fprintf('Figure saved in %s\n', fig_dir);
end


%% Local functions
function types = event_types(EEG)
    % event types as char (same as claude_Task_Res_EpochsERDERS.m)
    types = cell(1, numel(EEG.event));
    for k = 1:numel(EEG.event)
        t = EEG.event(k).type;
        if ischar(t)
            types{k} = t;
        elseif isstring(t)
            types{k} = char(t);
        else
            types{k} = '';
        end
    end
end

function [P, epSlot, freq, times] = epoch_power(EEG, lockTypes, epochWin, toi, foi, pattern, GROUP, refLabels)
    % epochs around the lock events and TFR (hann, 0.2 s). P = [trial x chan x freq x time], epSlot = slot of every trial
    EEGep = pop_epoch(EEG, lockTypes, epochWin, 'epochinfo', 'yes');

    epSlot = nan(EEGep.trials, 1);
    for ep = 1:EEGep.trials
        epSlot(ep) = slot_of_epoch(EEGep, ep, pattern, GROUP);
    end

    % FieldTrip data built by hand
    data = [];
    data.label   = {EEGep.chanlocs.labels}';
    data.fsample = EEGep.srate;
    data.trial   = cell(1, EEGep.trials);
    data.time    = cell(1, EEGep.trials);
    for ep = 1:EEGep.trials
        data.trial{ep} = double(EEGep.data(:, :, ep));
        data.time{ep}  = EEGep.times / 1000;
    end

    cfg            = [];
    cfg.output     = 'pow';
    cfg.method     = 'mtmconvol';
    cfg.taper      = 'hann';
    cfg.pad        = 'nextpow2';
    cfg.foi        = foi;
    cfg.t_ftimwin  = 0.2 * ones(size(foi));
    cfg.toi        = toi;
    cfg.keeptrials = 'yes';
    cfg.channel    = 'all';
    TFR = ft_freqanalysis(cfg, data);

    [~, ro] = ismember(refLabels, TFR.label);
    if any(ro == 0)
        error('Channel mismatch');
    end
    P     = TFR.powspctrm(:, ro, :, :);
    freq  = TFR.freq;
    times = TFR.time;
end

function slot = slot_of_epoch(EEGep, ep, pattern, GROUP)
    % slot of an epoch from its lock event (the matching event closest to latency 0)
    slot = nan;
    typ = EEGep.epoch(ep).eventtype;
    lat = EEGep.epoch(ep).eventlatency;
    if ~iscell(typ), typ = {typ}; end
    if ~iscell(lat), lat = {lat}; end

    for k = 1:numel(typ)                 % event types of any class -> char
        if isstring(typ{k})
            typ{k} = char(typ{k});
        elseif ~ischar(typ{k})
            typ{k} = '';
        end
    end

    idx = find(~cellfun(@isempty, regexp(typ, pattern, 'once')));
    if isempty(idx)
        return
    end
    [~, k] = min(abs(cellfun(@(x) x, lat(idx))));
    tok = str2double(regexp(typ{idx(k)}, pattern, 'tokens', 'once'));
    if strcmp(GROUP, 'IR')
        slot = (tok(1) - 1) * 40 + (tok(2) - 1) * 4 + tok(3);
    else
        slot = (tok(2) - 1) * 4 + tok(1);
    end
end
