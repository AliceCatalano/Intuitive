% claude_Res_MovementWindow.m
% =====================================================================================================
% RESIDENTS: power during the WHOLE MOVEMENT between grasp and needle exit, compared with the short windows around the
% grasp and around the exit. One fixed window in every suture point, so every resident is seen in the same movement space.
% EVERYTHING IS COMPUTED SCENARIO BY SCENARIO, on the SUCCESSFUL repetitions only (the 3 of last3_successful_residents.csv,
% switch ONLY_SUCCESSFUL).
%
%   time axis of one suture point:
%       grasp window    [grasp - 0.5, grasp + 0.5]         around the last grasp before the needle entry
%       MOVEMENT window fixed length MOVE_LEN, the same in every point, placed by MOVE_ANCHOR:
%           'end'   : the MOVE_LEN s just BEFORE the exit window  [exit - 0.5 - MOVE_LEN, exit - 0.5]  (last part of the stitch)
%           'start' : the MOVE_LEN s just AFTER the grasp window  [grasp + 0.5, grasp + 0.5 + MOVE_LEN] (first part of the stitch)
%       exit window     [exit - 0.5, exit + 0.5]           around the needle exit
%   A point is used only if grasp -> exit lasts at least MOVE_LEN + 1 s: the three windows then never overlap.
%
%   Spectrum: same multitaper as the other TFRs (hann, 0.2 s window, 2:0.5:40 Hz, step 0.05 s), average reference data.
%   Power is RAW: the modulation is a ratio of two windows of the same point, so any per-subject scale factor cancels.
%       Bands   Alpha 8-15 Hz (15 excluded) | Beta 15-25 Hz        ROIs: Motor [15 20 10 13 19 9] joined, Frontal [4 5 6]
%       modGrasp = 10*log10( movement power / grasp-window power )   (dB, > 0: more power during the movement)
%       modExit  = 10*log10( movement power / exit-window power )
%   Value of a resident in a scenario = mean over its used points. 3 SD rule per band at subject level (claude_drop_outliers).
%   Test: Wilcoxon signed-rank of the residents' values against 0, per scenario x ROI x band x comparison;
%         Holm over all of them.
%   Figures (DataStructures/Figures_IR_MovementWindow_<anchor>_<len>s/):
%       MW1_spectra.png            spectra of the three windows, ROI x scenario
%       MW2_modulation_*.png       modulation per scenario, ROI x band (one figure per comparison)
%       MW3_topo_<band>.png        scalp maps of the modulation per channel, scenario by scenario (common colour scale)
%
% Input : <subj>_IR_graspERD_events.set , <subj>_IR_exitERS_events.set, GraspERD_Times_IR.mat, ExitERS_Times_IR.mat,
%         last3_successful_residents.csv
% RUN_COMPUTE = false loads the saved file and only redoes the selection, the statistics and the figures.
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath(fileparts(mfilename('fullpath')));
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;

%% 1. SETTINGS
RUN_COMPUTE     = false;
SAVE_FIGS       = true;
ONLY_SUCCESSFUL = true;     % true: only the 3 successful repetitions of each scenario (CSV) | false: every repetition
MOVE_LEN        = 4;        % s, length of the movement window
MOVE_ANCHOR     = 'end';    % 'end' = counted back from the exit | 'start' = counted from the grasp
MOVE_START      = 0.5;      % s after the grasp (anchor 'start' only)
EDGE            = 0.5;      % s, half width of the grasp and exit windows
base_path = '/home/acatalano/Desktop/Intuitive/IR_Task/ERDS_avgref';
D         = '/home/acatalano/Desktop/Intuitive/DataStructures/';
csv_file  = '/home/acatalano/Desktop/Intuitive/last3_successful_residents.csv';
out_file  = [D sprintf('MovementWindow_IR_%s_%gs.mat', MOVE_ANCHOR, MOVE_LEN)];
fig_dir   = [D sprintf('Figures_IR_MovementWindow_%s_%gs', MOVE_ANCHOR, MOVE_LEN)];
if SAVE_FIGS && ~exist(fig_dir, 'dir'), mkdir(fig_dir); end
MOTOR = [15 20 10 13 19 9];   FRONTAL = [4 5 6];   roiIdx = {MOTOR, FRONTAL};   roiNames = {'Motor', 'Frontal'};
bandNames = {'Theta','Alpha', 'Beta'};   bandLim = [4 8; 8 15; 15 25];   nB = 3;   % [lo, hi); beta includes 25 Hz
foi = 2:0.5:40;   nF = numel(foi);
fiB = false(nB, nF);   for b = 1:nB, fiB(b, :) = foi >= bandLim(b, 1) & foi < bandLim(b, 2) + (b == nB) * 0.01; end
NUM_SLOTS = 240;   NS = 6;   MIN_GE = 2 * EDGE + MOVE_LEN;
ATEND = strcmp(MOVE_ANCHOR, 'end');
EEGref = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', '/home/acatalano/Desktop/Intuitive/');
refLabels = {EEGref.chanlocs.labels}';   nCh = numel(refLabels);

%% 2. COMPUTE (epochs cut here from the events datasets, not saved)
if RUN_COMPUTE
    T  = load([D 'GraspERD_Times_IR.mat']);   X = load([D 'ExitERS_Times_IR.mat']);
    subjects = T.subjects(:)';   nS = numel(subjects);
    GE = nan(nS, NUM_SLOTS);                      % exit - grasp, same slot order as the other files
    for s = 1:nS
        for sc = 1:6, for rp = 1:10, for pt = 1:4
            GE(s, (sc-1)*40 + (rp-1)*4 + pt) = X.ValidExitTimes(s, sc, rp, pt) - T.LastGraspBeforeEntry(s, sc, rp, pt);
        end, end, end
    end
    specG = nan(nS, NUM_SLOTS, 2, nF, 'single');   specM = specG;   specE = specG;      % ROI spectra of the three windows
    chG = nan(nS, NUM_SLOTS, nCh, nB, 'single');   chM = chG;   chE = chG;               % band power per channel
    cond(1).name = 'graspERD';  cond(1).pattern = '^Grasp_S(\d+)_T(\d+)_P(\d+)$';
    cond(1).win = [-EDGE - 0.2, EDGE + 0.2 + ~ATEND * (MOVE_START + MOVE_LEN - EDGE)];
    cond(2).name = 'exitERS';   cond(2).pattern = '^Ext_S(\d+)_T(\d+)_P(\d+)$';
    cond(2).win = [-EDGE - 0.2 - ATEND * MOVE_LEN, EDGE + 0.2];
    for s = 1:nS
        fprintf('\n=== %s ===\n', subjects{s});
        for c = 1:2
            f = fullfile(base_path, sprintf('%s_IR_%s_events.set', subjects{s}, cond(c).name));
            if ~exist(f, 'file'), warning('%s not found', f); continue; end
            EEG = pop_loadset('filename', sprintf('%s_IR_%s_events.set', subjects{s}, cond(c).name), 'filepath', base_path);
            types = cellfun(@(t) char(string(t)), {EEG.event.type}, 'UniformOutput', false);
            lockTypes = unique(types(~cellfun(@isempty, regexp(types, cond(c).pattern, 'once'))));
            if isempty(lockTypes), continue; end
            EEGep = pop_epoch(EEG, lockTypes, cond(c).win, 'epochinfo', 'yes');
            epSlot = nan(EEGep.trials, 1);
            for ep = 1:EEGep.trials
                typ = EEGep.epoch(ep).eventtype;   lat = EEGep.epoch(ep).eventlatency;
                if ~iscell(typ), typ = {typ}; end
                if ~iscell(lat), lat = {lat}; end
                idx = find(~cellfun(@isempty, regexp(typ, cond(c).pattern, 'once')));
                if isempty(idx), continue; end
                [~, k] = min(abs(cellfun(@(x) x, lat(idx))));
                tok = regexp(typ{idx(k)}, cond(c).pattern, 'tokens', 'once');
                epSlot(ep) = (str2double(tok{1}) - 1) * 40 + (str2double(tok{2}) - 1) * 4 + str2double(tok{3});
            end
            data = eeglab2fieldtrip(EEGep, 'preprocessing', 'none');
            cfg = [];  cfg.output = 'pow';  cfg.method = 'mtmconvol';  cfg.taper = 'hann';  cfg.pad = 'nextpow2';
            cfg.foi = foi;  cfg.t_ftimwin = 0.2 * ones(size(foi));  cfg.keeptrials = 'yes';  cfg.channel = 'EEG';
            if c == 1, cfg.toi = -EDGE:0.05:(EDGE + ~ATEND * (MOVE_START + MOVE_LEN - EDGE));
            else,      cfg.toi = -(EDGE + ATEND * MOVE_LEN):0.05:EDGE; end
            TFR = ft_freqanalysis(cfg, data);
            [~, ro] = ismember(refLabels, TFR.label);
            if any(ro == 0), error('Channel mismatch for %s', subjects{s}); end
            P  = TFR.powspctrm(:, ro, :, :);                                  % trial x chan x freq x time
            tt = round(TFR.time * 100);
            for ep = 1:EEGep.trials
                k = epSlot(ep);   if isnan(k), continue; end
                Pc = reshape(P(ep, :, :, :), nCh, nF, []);                     % chan x freq x time
                if c == 1
                    wm = mean(Pc(:, :, tt <= round(EDGE * 100)), 3, 'omitnan');
                    [specG, chG] = putw(specG, chG, s, k, wm, roiIdx, fiB);
                    if ~ATEND
                        wm = mean(Pc(:, :, tt > round(MOVE_START * 100)), 3, 'omitnan');
                        [specM, chM] = putw(specM, chM, s, k, wm, roiIdx, fiB);
                    end
                else
                    wm = mean(Pc(:, :, tt >= -round(EDGE * 100)), 3, 'omitnan');
                    [specE, chE] = putw(specE, chE, s, k, wm, roiIdx, fiB);
                    if ATEND
                        wm = mean(Pc(:, :, tt < -round(EDGE * 100)), 3, 'omitnan');
                        [specM, chM] = putw(specM, chM, s, k, wm, roiIdx, fiB);
                    end
                end
            end
            fprintf('  [%s] %d epochs\n', cond(c).name, EEGep.trials);
        end
    end
    valid = squeeze(~isnan(specG(:, :, 1, 1)) & ~isnan(specM(:, :, 1, 1)) & ~isnan(specE(:, :, 1, 1)));
    save(out_file, 'specG', 'specM', 'specE', 'chG', 'chM', 'chE', 'GE', 'valid', 'foi', 'subjects', 'MOVE_LEN', 'MOVE_ANCHOR', 'EDGE', '-v7.3');
else
    load(out_file);   nS = numel(subjects);
end

%% 3. WHICH POINTS ARE USED: successful repetitions, long enough
longEnough = GE >= MIN_GE;
scOf = ceil((1:NUM_SLOTS) / 40);   repOf = mod(ceil((1:NUM_SLOTS) / 4) - 1, 10) + 1;
succ = true(nS, NUM_SLOTS);
if ONLY_SUCCESSFUL
    succ = false(nS, NUM_SLOTS);
    txt = splitlines(strtrim(fileread(csv_file)));
    for k = 2:numel(txt)
        parts = strsplit(txt{k}, ',');   sidx = find(strcmp(strtrim(parts{1}), subjects));
        if isempty(sidx), continue; end
        for sc = 1:NS
            cellTxt = regexprep(parts{sc + 1}, '[^0-9\-NR]', '');
            if isempty(cellTxt) || strcmp(cellTxt, 'NR'), continue; end
            reps = str2double(strsplit(cellTxt, '-'));
            succ(sidx, scOf == sc & ismember(repOf, reps)) = true;
        end
    end
end
useP = valid & longEnough & succ;                              % [subj x slot]
fprintf('\n=== repetitions used: %s ===\n', ternary(ONLY_SUCCESSFUL, 'only the successful ones (CSV)', 'ALL repetitions'));
fprintf('Movement window %.1f s, anchor %s: a point needs grasp -> exit >= %.1f s\n', MOVE_LEN, MOVE_ANCHOR, MIN_GE);
fprintf('\nPoints used per resident and scenario (successful reps with all three windows, long enough) | in brackets: dropped for being too short\n');
scLab = arrayfun(@(x) sprintf('Sc%d', x), 1:NS, 'UniformOutput', false);
fprintf('%-6s', 'subj');  fprintf('%11s', scLab{:});  fprintf('\n');
for s = 1:nS
    fprintf('%-6s', subjects{s});
    for sc = 1:NS
        m = scOf == sc;   fprintf('%6d (%2d)', nnz(useP(s, m)), nnz(valid(s, m) & succ(s, m) & ~longEnough(s, m)));
    end
    fprintf('\n');
end
fprintf('Total used %d | too short %d | successful with all windows %d\n', nnz(useP), nnz(valid & succ & ~longEnough), nnz(valid & succ));

%% 4. MODULATION PER POINT, THEN PER RESIDENT AND SCENARIO
Pg = nan(nS, NUM_SLOTS, 2, nB);   Pm = Pg;   Pe = Pg;
for b = 1:nB
    Pg(:, :, :, b) = mean(double(specG(:, :, :, fiB(b, :))), 4, 'omitnan');
    Pm(:, :, :, b) = mean(double(specM(:, :, :, fiB(b, :))), 4, 'omitnan');
    Pe(:, :, :, b) = mean(double(specE(:, :, :, fiB(b, :))), 4, 'omitnan');
end
cmp  = {'movement vs grasp window', 'movement vs exit window'};   cshort = {'grasp', 'exit'};
MODP = {10 * log10(Pm ./ Pg), 10 * log10(Pm ./ Pe)};                              % [subj x slot x roi x band]
MODC = {10 * log10(double(chM) ./ double(chG)), 10 * log10(double(chM) ./ double(chE))};   % [subj x slot x chan x band]
res  = nan(nS, NS, 2, nB, 2);                  % subject x scenario x roi x band x comparison
resC = nan(nS, NS, nCh, nB, 2);                % subject x scenario x channel x band x comparison
for k = 1:2
    A = MODP{k};   A(~repmat(useP, [1 1 2 nB])) = NaN;
    Sx.Mod_all = permute(A, [4 3 1 2]);                              % band x roi x subj x slot
    [~, isOut] = claude_drop_outliers(Sx, cmp{k}, subjects);         % 3 SD rule, subject level, per band
    for b = 1:nB
        for sc = 1:NS
            m = scOf == sc;
            for r = 1:2, res(:, sc, r, b, k) = mean(A(:, m, r, b), 2, 'omitnan'); end
            C = MODC{k}(:, m, :, b);   C(~repmat(useP(:, m), [1 1 nCh])) = NaN;
            resC(:, sc, :, b, k) = mean(C, 2, 'omitnan');
        end
        res(isOut(:, b), :, :, b, k) = NaN;   resC(isOut(:, b), :, :, b, k) = NaN;
    end
end
pv = nan(NS, 2, nB, 2);
for k = 1:2, for b = 1:nB, for r = 1:2, for sc = 1:NS
    v = res(:, sc, r, b, k);   v = v(~isnan(v));
    if numel(v) >= 6, pv(sc, r, b, k) = signrank(v); end
end, end, end, end
padj = nan(size(pv));   okp = ~isnan(pv);   padj(okp) = claude_holm_adjust(pv(okp));
fprintf('\n================ modulation in dB per scenario: mean over residents [n] and Holm p (Wilcoxon vs 0, Holm over %d tests) ================\n', nnz(okp));
for k = 1:2
    fprintf('\n--- %s ---\n', cmp{k});
    fprintf('%-8s %-6s', 'ROI', 'band');  fprintf('%24s', scLab{:});  fprintf('\n');
    for r = 1:2, for b = 1:nB
        fprintf('%-8s %-6s', roiNames{r}, bandNames{b});
        for sc = 1:NS
            v = res(:, sc, r, b, k);   v = v(~isnan(v));
            if isempty(v), fprintf('%24s', '--'); else
                fprintf('%24s', sprintf('%6.2f [%2d] p=%.3f', mean(v), numel(v), padj(sc, r, b, k))); end
        end
        fprintf('\n');
    end, end
end

% 4.1 DIFFERENCE ACROSS THE 6 SCENARIOS (one-way repeated measures per ROI x band x comparison; residents with a missing scenario are left out)
fprintf('\n================ across scenarios: rmANOVA (Greenhouse-Geisser) and Friedman, Holm over the 12 families (2 comparisons x 2 ROIs x 3 bands) ================\n');
pA = nan(2, nB, 2);   pF = pA;   nA = pA;   Fst = pA;
for k = 1:2, for b = 1:nB, for r = 1:2
    Y = squeeze(res(:, :, r, b, k));   Y = Y(all(~isnan(Y), 2), :);   nA(r, b, k) = size(Y, 1);
    if size(Y, 1) < 6, continue; end
    [Fst(r, b, k), pA(r, b, k)] = rm1(Y);   pF(r, b, k) = friedman(Y, 1, 'off');
end, end, end
okA = ~isnan(pA);   hA = nan(size(pA));   hF = hA;   hA(okA) = claude_holm_adjust(pA(okA));   hF(okA) = claude_holm_adjust(pF(okA));
for k = 1:2
    fprintf('\n--- %s ---\n%-8s %-6s %4s %8s %12s %12s\n', cmp{k}, 'ROI', 'band', 'n', 'F', 'p(GG) Holm', 'Friedman Holm');
    for r = 1:2, for b = 1:nB
        fprintf('%-8s %-6s %4d %8.2f %12.3f %12.3f\n', roiNames{r}, bandNames{b}, nA(r, b, k), Fst(r, b, k), hA(r, b, k), hF(r, b, k));
    end, end
end

% 4.2 SAME ACROSS-SCENE QUESTION, TWO WAYS: (a) successful reps only vs ALL repetitions, (b) rmANOVA vs LINEAR MIXED MODEL
%     rmANOVA drops every resident who lacks one scene. The mixed model  mod ~ Scene + (1 | Resident)  keeps every resident
%     with at least one scene: each resident gets his own baseline (random intercept), the Scene effect is estimated from the
%     scenes each resident has. Scene is categorical (6 levels); the test is the F test of the Scene term (anova(lme)).
useAll = valid & longEnough;                      % ALL repetitions, no success criterion (still: three windows, >= 5 s)
sel = {'successful reps only', useP; 'ALL repetitions', useAll};
fprintf('\n================ across scenarios, rmANOVA vs mixed model, successful vs all repetitions (Holm over the 12 families of each version) ================\n');
for q = 1:2
    resQ = nan(nS, NS, 2, nB, 2);
    for k = 1:2
        A = MODP{k};   A(~repmat(sel{q, 2}, [1 1 2 nB])) = NaN;
        Sx.Mod_all = permute(A, [4 3 1 2]);
        [~, isOutQ] = claude_drop_outliers(Sx, [cmp{k} ', ' sel{q, 1}], subjects);
        for b = 1:nB, for sc = 1:NS
            m = scOf == sc;   for r = 1:2, resQ(:, sc, r, b, k) = mean(A(:, m, r, b), 2, 'omitnan'); end
        end, end
        for b = 1:nB, resQ(isOutQ(:, b), :, :, b, k) = NaN; end
    end
    pR = nan(2, nB, 2);   pM = pR;   nR = pR;   nM = pR;   nObs = pR;   FM = pR;   FR = pR;
    for k = 1:2, for b = 1:nB, for r = 1:2
        Y = squeeze(resQ(:, :, r, b, k));
        Yc = Y(all(~isnan(Y), 2), :);   nR(r, b, k) = size(Yc, 1);
        if size(Yc, 1) >= 6, [FR(r, b, k), pR(r, b, k)] = rm1(Yc); end
        [si, sj] = find(~isnan(Y));   T = table(Y(~isnan(Y)), categorical(sj), categorical(si), 'VariableNames', {'mod', 'Scene', 'Resident'});
        nM(r, b, k) = numel(unique(si));   nObs(r, b, k) = height(T);
        if nM(r, b, k) >= 6
            lme = fitlme(T, 'mod ~ Scene + (1 | Resident)');   an = anova(lme);
            i = strcmp(an.Term, 'Scene');   FM(r, b, k) = an.FStat(i);   pM(r, b, k) = an.pValue(i);
        end
    end, end, end
    ok = ~isnan(pR);   hR = nan(size(pR));   hR(ok) = claude_holm_adjust(pR(ok));
    ok = ~isnan(pM);   hM = nan(size(pM));   hM(ok) = claude_holm_adjust(pM(ok));
    for k = 1:2
        fprintf('\n--- %s | %s ---\n%-8s %-6s | %5s %7s %9s | %9s %5s %7s %9s\n', sel{q, 1}, cmp{k}, 'ROI', 'band', 'n', 'F', 'rmANOVA p', 'residents', 'obs', 'F', 'mixed p');
        for r = 1:2, for b = 1:nB
            fprintf('%-8s %-6s | %5d %7.2f %9.3f | %9d %5d %7.2f %9.3f\n', roiNames{r}, bandNames{b}, nR(r, b, k), FR(r, b, k), hR(r, b, k), ...
                nM(r, b, k), nObs(r, b, k), FM(r, b, k), hM(r, b, k));
        end, end
    end
end

%% 5. FIGURES
col =[0.00 0.45 0.74; 0.85 0.33 0.10; 0.47 0.67 0.19];   % grasp, movement, exit
% 5.1 spectra, ROI x scenario
f1 = claude_figure_right('Movement window: spectra', 1900, 700);
W = {specG, specM, specE};
for r = 1:2, for sc = 1:NS
    subplot(2, NS, (r - 1) * NS + sc);  hold on;
    S = nan(nS, nF, 3);   m = scOf == sc;
    for w = 1:3, for s = 1:nS
        u = useP(s, m);   if ~any(u), continue; end
        a = reshape(double(W{w}(s, m, r, :)), nnz(m), nF);   S(s, :, w) = mean(a(u, :), 1, 'omitnan');
    end, end
    S = 10 * log10(S ./ mean(S, [2 3], 'omitnan'));   n = sum(~isnan(S(:, 1, 1)));
    for w = 1:3
        mu = mean(S(:, :, w), 1, 'omitnan');   e = std(S(:, :, w), 0, 1, 'omitnan') / sqrt(max(n, 1));
        fill([foi fliplr(foi)], [mu + e fliplr(mu - e)], col(w, :), 'FaceAlpha', 0.2, 'EdgeColor', 'none', 'HandleVisibility', 'off');
        plot(foi, mu, 'Color', col(w, :), 'LineWidth', 1.8);
    end
    xline(8, ':', 'Color', [.6 .6 .6]);  xline(15, ':', 'Color', [.6 .6 .6]);  xline(25, ':', 'Color', [.6 .6 .6]);
    xlim([2 40]);  grid on;  box on;  title(sprintf('%s Sc%d (n = %d)', roiNames{r}, sc, n), 'FontSize', 10);
    if sc == 1, ylabel('Power (dB re. resident mean)'); end
    if r == 2, xlabel('Hz'); end
    if r == 1 && sc == 1, legend({'grasp', 'movement', 'exit'}, 'Location', 'northeast'); end
end, end
claude_same_ylim(f1);
sgtitle(sprintf('Residents, successful repetitions: spectrum around the grasp, during the movement (%.1f s) and around the exit; mean +/- SEM', MOVE_LEN));
if SAVE_FIGS, exportgraphics(f1, [fig_dir '/MW1_spectra.png'], 'Resolution', 120); end
% 5.2 modulation per scenario: ROI x band, one figure per comparison
for k = 1:2
    f2 = claude_figure_right(['Movement window: modulation ' cshort{k}], 1400, 750);
    for r = 1:2, for b = 1:nB
        subplot(2, nB, (r - 1) * nB + b);  hold on;
        mu = nan(1, NS);   se = nan(1, NS);
        for sc = 1:NS
            v = res(:, sc, r, b, k);   v = v(~isnan(v));   if isempty(v), continue; end
            plot(sc + 0.24 * (rand(numel(v), 1) - 0.5), v, '.', 'Color', [.6 .6 .6], 'MarkerSize', 10);   % one dot per resident
            mu(sc) = mean(v);   se(sc) = std(v) / sqrt(numel(v));
        end
        okm = ~isnan(mu);
        errorbar(find(okm), mu(okm), se(okm), '-o', 'Color', col(2, :), 'MarkerFaceColor', col(2, :), 'LineWidth', 1.8, 'MarkerSize', 7);
        for sc = find(okm)
            if padj(sc, r, b, k) < 0.05, text(sc, mu(sc) + se(sc) + 0.15, '*', 'HorizontalAlignment', 'center', 'FontSize', 18); end
        end
        yline(0, 'k');  xticks(1:NS);  xlim([0.4 NS + 0.6]);  grid on;  box on;  xlabel('Scenario');  ylabel('Modulation (dB)');
        title(sprintf('%s - %s', roiNames{r}, bandNames{b}));
    end, end
    claude_same_ylim(f2, 0.05);
    sgtitle(sprintf('Residents, successful repetitions: %s (dot = resident, * = Holm p < 0.05)', cmp{k}));
    if SAVE_FIGS, exportgraphics(f2, [fig_dir '/MW2_modulation_' cshort{k} '.png'], 'Resolution', 120); end
end
% 5.3 topographies: rows = comparison, columns = scenario, one figure per band, one colour scale for all
mm = mean(resC, 1, 'omitnan');
CL = [min(mm, [], 'all') max(mm, [], 'all')];
if ~all(isfinite(CL)) || CL(2) == 0
    CL = [-1 1];
elseif CL(1) >= 0
    CL = [0 CL(2)];                      % no negative value in any map: the scale starts at 0
else
    CL = max(abs(CL)) * [-1 1];          % values of both signs: symmetric scale
end
fprintf('\nTopographies: common colour scale %.2f to %.2f dB\n', CL(1), CL(2));
for b = 1:nB
    f3 = claude_figure_right(['Movement window: topographies ' bandNames{b}], 1900, 650);   set(f3, 'Color', 'w');
    for k = 1:2, for sc = 1:NS
        subplot(2, NS, (k - 1) * NS + sc);
        v = squeeze(mean(resC(:, sc, :, b, k), 1, 'omitnan'))';   n = nnz(~isnan(resC(:, sc, 1, b, k)));
        topoplot(v, EEGref.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'off', 'maplimits', CL);
        title(sprintf('%s Sc%d (n = %d)', cshort{k}, sc, n), 'FontSize', 11);
    end, end
    shrink_axes(f3);
    colormap(f3, 'jet');   cb = colorbar('Position', [0.93 0.2 0.012 0.6]);   cb.Label.String = 'Modulation (dB)';
    sgtitle(sprintf('Residents, successful repetitions - %s - movement vs grasp window (top) and vs exit window (bottom)', bandNames{b}));
    if SAVE_FIGS, print(f3, fullfile(fig_dir, sprintf('MW3_topo_%s.png', bandNames{b})), '-dpng', '-r110'); end
end
fprintf('\nFigures: %s\n', fig_dir);

%% Local functions
function shrink_axes(f)
% leaves room at the top of the figure so the main title does not overlap the panel titles
    ax = findobj(f, 'Type', 'axes');
    for k = 1:numel(ax)
        p = get(ax(k), 'Position');
        set(ax(k), 'Position', [p(1) p(2) * 0.88 p(3) p(4) * 0.88]);
    end
end

function [A, B] = putw(A, B, s, k, wm, roiIdx, fiB)
% store one window of one point: ROI spectra into A [subj x slot x roi x freq], band power per channel into B [subj x slot x chan x band]
    for r = 1:numel(roiIdx), A(s, k, r, :) = mean(wm(roiIdx{r}, :), 1); end
    for b = 1:size(fiB, 1), B(s, k, :, b) = mean(wm(:, fiB(b, :)), 2); end
end
function out = ternary(c, a, b)
    if c, out = a; else, out = b; end
end

function [F, pGG] = rm1(Y)
% one-way repeated measures, Y [subjects x levels] complete; F test with Greenhouse-Geisser correction
    n = size(Y, 1);   C = null(ones(1, size(Y, 2)));   Z = Y * C;   p = size(Z, 2);   Sg = cov(Z);
    F = (n * sum(mean(Z, 1).^2) / p) / (trace(Sg) / p);
    ep = min(1, max(1 / p, trace(Sg)^2 / (p * trace(Sg * Sg))));
    pGG = fcdf(F, ep * p, ep * p * (n - 1), 'upper');
end
