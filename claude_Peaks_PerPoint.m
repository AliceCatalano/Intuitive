% claude_Peaks_PerPoint.m
% =====================================================================================================
% WHERE ARE THE ALPHA AND THE BETA PEAKS AROUND EACH SUTURE POINT?  (FOOOF, motor ROI)
% One spectrum per suture point and per event window, so that one repetition gives 8 spectra:
%        GRASP window  [-0.5 1.0] s around the last grasp  |  point 1  point 2  point 3  point 4
%        EXIT  window  [-2.0 0.0] s around the needle exit |  point 1  point 2  point 3  point 4
% (the same windows as the ERD / ERS analyses). On each spectrum FOOOF finds the alpha (8-15 Hz) and the beta
% (15-25 Hz) peak: highest peak inside the band, NaN when FOOOF finds none (helper claude_fooof_peak.m, same
% settings as the whole-repetition peak scripts and the trial-level FOOOF scripts).
%
% SPECTRA (computed here from the RAW epochs, not from the normalised TFR, whose 0.2 s windows smear 5 Hz)
%   multitaper (dpss, +/- TAPSMO Hz), linear trend removed, zero-padded to PAD_S s (0.25 Hz grid),
%   power averaged over the motor channels (MotorLeft + MotorRight) = ROI_CH.
%   No baseline: FOOOF models the 1/f itself (the power is relative to nothing).
%   A 1.5-2 s window gives a NOISY spectrum: one repetition = 'look', the averages below = what to trust.
%
% WHAT IS SHOWN: ONE FIGURE (2 x 4 panels) PER CONDITION, ALL SUBJECTS OVERLAID (one coloured curve per subject,
%   dot = the subject's own alpha / beta peak, thick black = mean of the subjects' curves)
%   SINGLE repetition   residents: the first successful repetition of scenario SINGLE_SC of every resident | experts: Task 2 rep 1
%   RESIDENTS  6 figures (one per scenario): every resident, mean of his 3 SUCCESSFUL repetitions (last3_successful_residents.csv)
%   EXPERTS T1 6 figures (one per scenario): every expert, his single repetition of that scenario
%   EXPERTS T2 2 figures: every expert, mean of the FIRST 3 repetitions | mean of the LAST 3 (reps 18-20)
%   The averaging is done on the power spectra (point by point, over the repetitions) BEFORE FOOOF.
%   Curve = spectrum minus the 1/f fit (log10 power above the aperiodic part), shaded = the two bands.
%
% SUMMARY FIGURES (on screen)
%   P1  peak frequency vs suture point: Residents | Experts T1 | Experts T2 first 3 | Experts T2 last 3
%   P2  peak frequency vs scenario: residents and experts of Task 1
% The 16 condition figures (only the 2 single-repetition ones open on screen) are saved in DataStructures/Figures_Peaks_PerPoint/<Residents|ExpTask1|ExpTask2|Single|Summary>.
% Caches: Peaks_PerPoint_spectra.mat (slow: spectra) and Peaks_PerPoint_fooof.mat (FOOOF), see USE_SAVED_*.
% IMPORTANT: start this script in a FRESH MATLAB (claude_fooof_peak.m has to select the Python that has FOOOF).
% =====================================================================================================
clear; close all; clc
restoredefaultpath;
addpath(fileparts(mfilename('fullpath')));                       % claude_figure_right.m, claude_fooof_peak.m
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0'; eeglab nogui;
addpath('/home/acatalano/Documents/MATLAB/fooof_mat/fooof_mat/');
ft_warning off;

%% 1. SETTINGS -----------------------------------------------------------------------------------------
USE_SAVED_SPECTRA = false;      % true: reuse Peaks_PerPoint_spectra.mat if it exists
USE_SAVED_FOOOF   = false;      % true: reuse Peaks_PerPoint_fooof.mat if it exists (set false after changing conditions / settings)
SAVE_FIGS         = true;
SINGLE_SC         = 1;         % scenario used for the single-repetition figure of the residents
EXCLUDE_RES = {};
ROI_CH      = [15 20 10 13 19 9];   % MotorLeft + MotorRight (channel indices of the reference montage)
TAPSMO      = 1.5;             % Hz, half-width of the multitaper smoothing
PAD_S       = 4;               % s, zero padding -> 0.25 Hz grid
FMIN = 2;  FMAX = 40;          % Hz
FIT         = [4 35];          % Hz, range fitted by FOOOF
bands(1).name = 'Alpha';  bands(1).rng = [8 15];
bands(2).name = 'Beta';   bands(2).rng = [15 25];
bandRng = reshape([bands.rng], 2, [])';
ev(1).name = 'graspERD';  ev(1).label = 'GRASP';  ev(1).win = [-0.5 1.0];
ev(2).name = 'exitERS';   ev(2).label = 'EXIT';   ev(2).win = [-2.0 0.0];
NS = 6;  NRp = 10;
D        = '/home/acatalano/Desktop/Intuitive/DataStructures/';
CSV_FILE = '/home/acatalano/Desktop/Intuitive/last3_successful_residents.csv';
fig_dir  = [D 'Figures_Peaks_PerPoint'];
cache_sp = [D 'Peaks_PerPoint_spectra.mat'];
cache_pk = [D 'Peaks_PerPoint_fooof.mat'];
grp(1).name = 'Residents';   grp(1).dir = '/home/acatalano/Desktop/Intuitive/IR_Task/ERDS_avgref/';
grp(1).file = @(s, e) sprintf('%s_IR_%s_FT.mat', s, e);          grp(1).nSlot = 240;
grp(2).name = 'Experts T1';  grp(2).dir = '/home/acatalano/Desktop/Intuitive/IE_Task/IE_sixRep_behav/EEG/';
grp(2).file = @(s, e) sprintf('%s_%s_FT.mat', s, e);              grp(2).nSlot = 24;
grp(3).name = 'Experts T2';  grp(3).dir = '/home/acatalano/Desktop/Intuitive/IE_Task/Task2/';
grp(3).file = @(s, e) sprintf('%s_Task2_%s_FT.mat', s, e);        grp(3).nSlot = 80;
clsName = {'Residents (3 successful)', 'Experts Task 1', 'Experts Task 2 first 3', 'Experts Task 2 last 3', 'single repetition'};
colRes = [0.85 0.33 0.10];   colExp = [0.00 0.45 0.74];
if SAVE_FIGS
    for dn = {'Residents', 'ExpTask1', 'ExpTask2', 'Single', 'Summary'}
        if ~exist(fullfile(fig_dir, dn{1}), 'dir'), mkdir(fullfile(fig_dir, dn{1})); end
    end
end

G = load([D 'GraspERD_Times_IR.mat']);   subjR = G.subjects(:)';   subjR = subjR(~ismember(subjR, EXCLUDE_RES));
subjE = {'IE01','IE02','IE03','IE04','IE05','IE07','IE08','IE09','IE10','IE11'};
SUBJ  = {subjR, subjE, subjE};
EEG_ref = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', '/home/acatalano/Desktop/Intuitive/');
roiLabels = {EEG_ref.chanlocs(ROI_CH).labels};

%% 2. SPECTRA OF EVERY SLOT (slow, cached) --------------------------------------------------------------
if USE_SAVED_SPECTRA && exist(cache_sp, 'file')
    S = load(cache_sp);   SPEC = S.SPEC;   freq = S.freq;
    fprintf('Spectra loaded from %s\n', cache_sp);
else
    SPEC = cell(3, 2);   freq = [];
    for g = 1:3
        for e = 1:2
            SPEC{g, e} = cell(numel(SUBJ{g}), 1);
            for s = 1:numel(SUBJ{g})
                f = fullfile(grp(g).dir, grp(g).file(SUBJ{g}{s}, ev(e).name));
                if ~exist(f, 'file'), warning('missing %s', f); continue; end
                fprintf('spectra  %-10s %-6s %s\n', grp(g).name, ev(e).label, SUBJ{g}{s});
                [P, fr] = slot_spectra(f, grp(g).nSlot, ev(e).win, roiLabels, TAPSMO, PAD_S, FMIN, FMAX);
                SPEC{g, e}{s} = single(P);   freq = fr;
            end
        end
    end
    save(cache_sp, 'SPEC', 'freq', 'SUBJ', '-v7.3');
end
freq = double(freq(:)');

%% 3. CONDITIONS TO SHOW -------------------------------------------------------------------------------
% cls 1 residents successful triple | 2 experts task 1 | 3 task 2 first 3 | 4 task 2 last 3 | 5 single repetition
C = struct('cls', {}, 'g', {}, 's', {}, 'sc', {}, 'reps', {}, 'dir', {}, 'name', {});
succ = read_success(CSV_FILE, subjR, NS, NRp);
for s = 1:numel(subjR)
    for sc = 1:NS
        reps = find(squeeze(succ(s, sc, :)))';
        if isempty(reps), continue; end
        C(end+1) = struct('cls', 1, 'g', 1, 's', s, 'sc', sc, 'reps', reps, 'dir', 'Residents', ...
            'name', sprintf('%s_S%d_succ%s', subjR{s}, sc, sprintf('-%d', reps))); %#ok<SAGROW>
    end
end
for s = 1:numel(subjE)
    for sc = 1:NS
        C(end+1) = struct('cls', 2, 'g', 2, 's', s, 'sc', sc, 'reps', 1, 'dir', 'ExpTask1', 'name', sprintf('%s_T1_S%d', subjE{s}, sc)); %#ok<SAGROW>
    end
    C(end+1) = struct('cls', 3, 'g', 3, 's', s, 'sc', 1, 'reps', 1:3,   'dir', 'ExpTask2', 'name', sprintf('%s_T2_first3', subjE{s})); %#ok<SAGROW>
    C(end+1) = struct('cls', 4, 'g', 3, 's', s, 'sc', 1, 'reps', 18:20, 'dir', 'ExpTask2', 'name', sprintf('%s_T2_last3', subjE{s}));  %#ok<SAGROW>
end
% single repetitions: residents = first successful repetition of scenario SINGLE_SC (differs per resident), experts = Task 2 rep 1
for s = 1:numel(subjR)
    reps = find(squeeze(succ(s, SINGLE_SC, :)))';
    if ~isempty(reps)
        C(end+1) = struct('cls', 5, 'g', 1, 's', s, 'sc', SINGLE_SC, 'reps', reps(1), 'dir', 'Single', 'name', sprintf('%s_S%d_rep%d', subjR{s}, SINGLE_SC, reps(1))); %#ok<SAGROW>
    end
end
for s = 1:numel(subjE)
    C(end+1) = struct('cls', 5, 'g', 3, 's', s, 'sc', 1, 'reps', 1, 'dir', 'Single', 'name', sprintf('%s_T2_rep1', subjE{s})); %#ok<SAGROW>
end
nC = numel(C);
fprintf('%d conditions (%d spectra to fit)\n', nC, nC * 8);

%% 4. FOOOF ON EVERY POINT x EVENT ---------------------------------------------------------------------
okCache = false;
if USE_SAVED_FOOOF && exist(cache_pk, 'file'), S = load(cache_pk);   okCache = isfield(S, 'nC') && S.nC == nC; end
if okCache
    CF = S.CF;   PW = S.PW;   NN = S.NN;   RES = S.RES;   FQ = S.FQ;
    fprintf('FOOOF results loaded from %s\n', cache_pk);
else
    CF = nan(nC, 2, 4, 2);   PW = nan(nC, 2, 4, 2);   NN = zeros(nC, 2, 4);   RES = cell(nC, 2, 4);   FQ = [];
    for k = 1:nC
        for e = 1:2
            Sp = SPEC{C(k).g, e}{C(k).s};
            if isempty(Sp), continue; end
            for p = 1:4
                sl = slot_of(C(k).g, C(k).sc, C(k).reps, p);
                M  = double(Sp(sl, :));   ok = ~any(isnan(M), 2);   NN(k, e, p) = nnz(ok);
                if ~any(ok), continue; end
                o = claude_fooof_peak(freq, mean(M(ok, :), 1), FIT, bandRng);
                CF(k, e, p, :) = o.cf;   PW(k, e, p, :) = o.pw;   RES{k, e, p} = o.resid;
                if ~isempty(o.freqs), FQ = o.freqs; end
            end
        end
        if mod(k, 20) == 0, fprintf('  FOOOF %d / %d conditions\n', k, nC); end
    end
    save(cache_pk, 'CF', 'PW', 'NN', 'RES', 'FQ', 'nC', '-v7.3');
end

%% 5. ONE FIGURE (2 x 4) PER CONDITION, ALL SUBJECTS OVERLAID -------------------------------------------
% figure key: residents / experts T1 -> (class, scenario) | experts T2 -> class | single -> group
cls = [C.cls];   gOf = [C.g];   sOf = [C.s];   scOf = [C.sc];
figs = struct('idx', {}, 'dir', {}, 'name', {}, 'title', {}, 'subj', {}, 'show', {});
for sc = 1:NS
    m = find(cls == 1 & scOf == sc);   if ~isempty(m), figs(end+1) = mkfig(m, 'Residents', sprintf('Residents_S%d_mean_of_3_successful', sc), sprintf('RESIDENTS - scenario %d - mean of the 3 successful repetitions', sc), subjR, C, false); end %#ok<SAGROW>
end
for sc = 1:NS
    m = find(cls == 2 & scOf == sc);   if ~isempty(m), figs(end+1) = mkfig(m, 'ExpTask1', sprintf('ExpTask1_S%d', sc), sprintf('EXPERTS TASK 1 - scenario %d', sc), subjE, C, false); end %#ok<SAGROW>
end
figs(end+1) = mkfig(find(cls == 3), 'ExpTask2', 'ExpTask2_first3', 'EXPERTS TASK 2 - mean of repetitions 1-3', subjE, C, false);
figs(end+1) = mkfig(find(cls == 4), 'ExpTask2', 'ExpTask2_last3',  'EXPERTS TASK 2 - mean of repetitions 18-20', subjE, C, false);
m = find(cls == 5 & gOf == 1);   if ~isempty(m), figs(end+1) = mkfig(m, 'Single', 'Single_Residents', sprintf('RESIDENTS - ONE repetition: first successful repetition of scenario %d of each resident', SINGLE_SC), subjR, C, true); end
m = find(cls == 5 & gOf == 3);   if ~isempty(m), figs(end+1) = mkfig(m, 'Single', 'Single_ExpertsT2_rep1', 'EXPERTS TASK 2 - ONE repetition: repetition 1', subjE, C, true); end
for q = 1:numel(figs)
    f = plot_fig(figs(q), CF, NN, RES, FQ, bandRng);
    if SAVE_FIGS, print(f, fullfile(fig_dir, figs(q).dir, [figs(q).name '.png']), '-dpng', '-r100'); end
    if ~figs(q).show, close(f); end
end
fprintf('%d condition figures saved in %s\n', numel(figs), fig_dir);

%% 6. SUMMARY ------------------------------------------------------------------------------------------
fprintf('\n================ FOOOF PEAKS: how often a peak is found, and its median frequency ================\n');
fprintf('(per condition x suture point; the spectra are averages over the repetitions of the condition)\n');
fprintf('%-26s %-6s %-6s %10s %14s\n', 'condition', 'event', 'band', 'peak found', 'median cf (Hz)');
for c = 1:4
    for e = 1:2
        for b = 1:2
            m = cls == c;   v = CF(m, e, :, b);   n = NN(m, e, :);   v = v(:);   n = n(:);
            fprintf('%-26s %-6s %-6s %9.0f%% %14.1f\n', clsName{c}, ev(e).label, bands(b).name, 100 * mean(~isnan(v(n > 0))), median(v, 'omitnan'));
        end
    end
end

% P1: peak vs suture point
f = claude_figure_right('P1 peak vs suture point', 1700, 1000);   set(f, 'Color', 'w');
rowL = {};
for e = 1:2, for b = 1:2, rowL{end+1} = sprintf('%s - %s (Hz)', ev(e).label, bands(b).name); end, end %#ok<SAGROW>
for c = 1:4
    nSb = numel(SUBJ{tern(c == 1, 1, tern(c == 2, 2, 3))});
    for e = 1:2
        for b = 1:2
            ax = subplot(4, 4, ((e - 1) * 2 + b - 1) * 4 + c);   hold(ax, 'on');
            Y = nan(nSb, 4);
            for s = 1:nSb
                m = find(cls == c & sOf == s);
                if isempty(m), continue; end
                for p = 1:4, Y(s, p) = mean(CF(m, e, p, b), 'omitnan'); end
            end
            col = tern(c == 1, colRes, colExp);
            plot(ax, 1:4, Y', '-o', 'Color', [col 0.35], 'MarkerSize', 3, 'LineWidth', 0.8);
            plot(ax, 1:4, median(Y, 1, 'omitnan'), '-o', 'Color', col, 'LineWidth', 2.5, 'MarkerFaceColor', col);
            yline(ax, bandRng(b, :), ':k');   set(ax, 'XLim', [0.7 4.3], 'XTick', 1:4, 'Box', 'off', 'FontSize', 9);
            ylim(ax, bandRng(b, :) + [-1 1]);
            nOk = sum(~isnan(Y), 1);   text(ax, 0.03, 0.96, sprintf('subjects with a peak: %s', strjoin(arrayfun(@num2str, nOk, 'UniformOutput', false), ' ')), 'Units', 'normalized', 'FontSize', 7, 'VerticalAlignment', 'top');
            if e == 1 && b == 1, title(ax, clsName{c}, 'FontSize', 10); end
            if c == 1, ylabel(ax, rowL{(e - 1) * 2 + b}); end
            if e == 2 && b == 2, xlabel(ax, 'suture point'); end
        end
    end
end
sgtitle('Peak frequency by suture point (thin = subject: mean over scenarios, thick = median of subjects; dotted = band edges)');
if SAVE_FIGS, print(f, fullfile(fig_dir, 'Summary', 'P1_peak_vs_point.png'), '-dpng', '-r110'); end

% P2: peak vs scenario (residents successful triples, experts Task 1)
f = claude_figure_right('P2 peak vs scenario', 1500, 800);   set(f, 'Color', 'w');
for e = 1:2
    for b = 1:2
        ax = subplot(2, 2, (b - 1) * 2 + e);   hold(ax, 'on');
        for c = 1:2
            nSb = numel(SUBJ{c});   Y = nan(nSb, NS);
            for s = 1:nSb
                for sc = 1:NS
                    m = find(cls == c & sOf == s & scOf == sc);
                    if ~isempty(m), Y(s, sc) = mean(reshape(CF(m, e, :, b), 1, []), 'omitnan'); end
                end
            end
            col = tern(c == 1, colRes, colExp);
            plot(ax, (1:NS) + (c - 1.5) * 0.1, Y', '-', 'Color', [col 0.25]);
            h(c) = plot(ax, (1:NS) + (c - 1.5) * 0.1, median(Y, 1, 'omitnan'), '-o', 'Color', col, 'LineWidth', 2.5, 'MarkerFaceColor', col); %#ok<SAGROW>
        end
        yline(ax, bandRng(b, :), ':k');   set(ax, 'Box', 'off', 'FontSize', 11, 'XTick', 1:NS);
        xlabel(ax, 'scenario');   ylabel(ax, 'peak frequency (Hz)');   title(ax, sprintf('%s window - %s peak', ev(e).label, bands(b).name));
        if e == 1 && b == 1, legend(ax, h, {'Residents (mean of the 3 successful)', 'Experts Task 1'}, 'Location', 'best'); end
    end
end
sgtitle('Peak frequency by scenario (mean over the 4 suture points; thin = subject, thick = median)');
if SAVE_FIGS, print(f, fullfile(fig_dir, 'Summary', 'P2_peak_vs_scenario.png'), '-dpng', '-r110'); end
fprintf('\nSummary figures saved in %s\n', fullfile(fig_dir, 'Summary'));

%% ---------------------------------------------------------------------
function sl = slot_of(g, sc, reps, pt)
    % slots of the points pt of the repetitions reps (vector) ; one row per repetition
    reps = reps(:);
    switch g
        case 1, sl = (sc - 1) * 40 + (reps - 1) * 4 + pt;      % residents: 6 scenarios x 10 reps x 4 points
        case 2, sl = (sc - 1) * 4 + pt + 0 * reps;             % experts task 1: 6 scenarios x 4 points
        case 3, sl = (reps - 1) * 4 + pt;                      % experts task 2: 20 reps x 4 points
    end
end

function succ = read_success(csvFile, subjects, NS, NRp)
    % succ(subject, scenario, rep) = true for the 3 successful repetitions of the scenario (the CSV has 'a-b-c' or NR)
    succ = false(numel(subjects), NS, NRp);
    txt = splitlines(strtrim(fileread(csvFile)));
    for k = 2:numel(txt)
        parts = strsplit(txt{k}, ',');
        s = find(strcmp(strtrim(parts{1}), subjects));
        if isempty(s), continue; end
        for sc = 1:NS
            c = regexprep(parts{sc + 1}, '[^0-9\-NR]', '');            % drop footnote symbols
            if isempty(c) || strcmp(c, 'NR'), continue; end
            succ(s, sc, str2double(strsplit(c, '-'))) = true;
        end
    end
end

function [P, fr] = slot_spectra(file, nSlot, win, roiLabels, TAPSMO, PAD_S, FMIN, FMAX)
    % ROI-averaged multitaper power spectrum of the window win of every slot with data: P [nSlot x freq]
    S = load(file);   data = S.data;
    if numel(data.trial) ~= nSlot, error('%s: %d slots instead of %d', file, numel(data.trial), nSlot); end
    miss = setdiff(roiLabels, data.label);
    if ~isempty(miss), error('%s: ROI channels missing: %s', file, strjoin(miss, ',')); end
    isOK = cellfun(@(x) ~all(isnan(x(:))), data.trial);
    cfg = [];   cfg.trials = find(isOK);   cfg.channel = roiLabels;   cfg.latency = win;
    d = ft_selectdata(cfg, data);
    cfg = [];   cfg.method = 'mtmfft';   cfg.output = 'pow';   cfg.taper = 'dpss';   cfg.tapsmofrq = TAPSMO;
    cfg.pad = PAD_S;   cfg.foilim = [FMIN FMAX];   cfg.keeptrials = 'yes';   cfg.polyremoval = 1;   cfg.feedback = 'no';
    fq = ft_freqanalysis(cfg, d);
    pw = reshape(mean(fq.powspctrm, 2, 'omitnan'), size(fq.powspctrm, 1), []);      % mean over the ROI channels -> [trial x freq]
    P = nan(nSlot, numel(fq.freq));   P(isOK, :) = pw;   fr = fq.freq;
end

function fg = mkfig(idx, dirName, name, ttl, subjNames, C, show)
    fg = struct('idx', idx(:)', 'dir', dirName, 'name', name, 'title', ttl, 'subj', {{}}, 'show', show);
    fg.subj = subjNames([C(idx).s]);                       % subject of every condition of the figure
end

function f = plot_fig(fg, CF, NN, RES, FQ, bandRng)
    % one 2 x 4 figure (event x point), one coloured curve per subject (= condition of fg.idx)
    idx = fg.idx;   n = numel(idx);
    pool = [];
    for k = idx, for e = 1:2, for p = 1:4, r = RES{k, e, p}; if ~isempty(r), pool = [pool r(:)']; end, end, end, end %#ok<AGROW>
    if isempty(pool), yl = [-0.3 0.6]; else, yl = [min(prctile(pool, 0.5), -0.1) - 0.03, prctile(pool, 99.5) + 0.12]; end
    if fg.show, f = claude_figure_right('condition', 1850, 780); else, f = figure('Visible', 'off', 'Position', [50 50 1850 780]); end
    set(f, 'Color', 'w');
    cols = hsv(max(n, 2)) * 0.85;   bandBg = [0.85 0.91 1; 1 0.90 0.85];   evL = {'GRASP', 'EXIT'};
    W = 0.185;   H = 0.36;   X0 = 0.045;   Y0 = [0.55 0.10];
    hl = gobjects(1, n);
    for e = 1:2
        for p = 1:4
            ax = axes(f, 'Position', [X0 + (p - 1) * (W + 0.012), Y0(e), W, H]);   hold(ax, 'on');
            for b = 1:2, patch(ax, bandRng(b, [1 2 2 1]), yl([1 1 2 2]), bandBg(b, :), 'EdgeColor', 'none'); end
            yline(ax, 0, ':k');
            M = nan(n, numel(FQ));   found = zeros(1, 2);   nData = 0;   cfAll = nan(n, 2);
            for i = 1:n
                k = idx(i);   r = RES{k, e, p};
                if isempty(r), continue; end
                nData = nData + 1;   M(i, :) = r(:)';
                h = plot(ax, FQ, r, '-', 'Color', [cols(i, :) 0.55], 'LineWidth', 1);   if ~isgraphics(hl(i)), hl(i) = h; end
                for b = 1:2
                    cf = CF(k, e, p, b);
                    if ~isnan(cf), cfAll(i, b) = cf;   plot(ax, cf, interp1(FQ, r, cf), 'o', 'MarkerFaceColor', cols(i, :), 'MarkerEdgeColor', 'k', 'MarkerSize', 5); end
                end
            end
            if nData > 0, plot(ax, FQ, mean(M, 1, 'omitnan'), 'k-', 'LineWidth', 2.5); end
            found = sum(~isnan(cfAll), 1);
            text(ax, 0.02, 0.98, sprintf('\\alpha %d/%d (med %.1f)   \\beta %d/%d (med %.1f)', found(1), nData, median(cfAll(:, 1), 'omitnan'), found(2), nData, median(cfAll(:, 2), 'omitnan')), ...
                'Units', 'normalized', 'VerticalAlignment', 'top', 'FontSize', 8, 'FontWeight', 'bold', 'BackgroundColor', 'none');
            set(ax, 'XLim', [FQ(1) FQ(end)], 'YLim', yl, 'Box', 'off', 'FontSize', 9);   uistack(findobj(ax, 'Type', 'patch'), 'bottom');
            title(ax, sprintf('%s - point %d', evL{e}, p), 'FontSize', 10);
            if p == 1, ylabel(ax, 'log10 power above 1/f'); end
            if e == 2, xlabel(ax, 'Hz'); end
        end
    end
    ok = isgraphics(hl);
    lg = legend(ancestor(hl(find(ok, 1)), 'axes'), hl(ok), fg.subj(ok), 'FontSize', 7, 'Box', 'off');   set(lg, 'Position', [0.935 0.25 0.06 0.5], 'Interpreter', 'none');
    annotation(f, 'textbox', [0.30 0.955 0.4 0.04], 'String', fg.title, 'EdgeColor', 'none', 'HorizontalAlignment', 'center', 'FontSize', 12, 'FontWeight', 'bold', 'Interpreter', 'none');
    annotation(f, 'textbox', [0.045 0.005 0.8 0.04], 'String', 'one curve per subject, dot = his alpha / beta peak, thick black = mean of the curves; text: peaks found / subjects with data (median Hz)', 'EdgeColor', 'none', 'FontSize', 8);
end

function out = tern(c, a, b)
    if c, out = a; else, out = b; end
end
