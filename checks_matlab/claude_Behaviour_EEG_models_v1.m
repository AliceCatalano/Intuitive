% claude_Behaviour_EEG_models_v1.m
% =====================================================================================================
% Is the behaviour of a repetition tied to its EEG?  One mixed model per dataset x behaviour x EEG feature:
%     behaviour ~ EEG_within + EEG_between + Scene + Rep + (1 + EEG_within | subject)
%     EEG_within  = value of the repetition minus that person's mean      EEG_between = that person's mean
% Datasets     Residents (Scene = suture 1-6, Rep = repetition within the suture)
%              Experts Task 2 (one suture, 20 repetitions: no Scene term)
%              Experts Task 1 (6 sutures, one repetition each: Scene only, Rep cannot be separated from it)
% Behaviour    log execution time | log path length | score (residents only)
% EEG features (FIXED before looking at the results), per repetition = mean over its used suture points:
%   betaMotor    beta 15-25 Hz, movement minus grasp, dB, Motor
%   betaFrontal  the same, Frontal
%   lowFreqF     4-8 Hz, movement minus exit, dB, Frontal            (the low-frequency contrast that was supported)
%   exponent     aperiodic exponent of the movement window, Motor    (Welch 2 s, FOOOF 3-35 Hz, per repetition)
%   alphaPeak    alpha peak frequency (8-15 Hz) of the same FOOOF fit, Motor (missing if FOOOF finds no peak)
% Points: three windows valid, grasp -> exit >= 5 s; a repetition needs >= 2 used points; ALL repetitions.
% 3 SD rule per feature on the subject means. Holm over the within-person tests of each dataset.
% No test between experts and residents (different tasks and repetition structure).
% Output: tableH_behaviour_models.csv, tableH_repetitions.csv (the data of the models), figs/H_forest_*.png
% MATLAB must be started with  LD_PRELOAD=/lib/x86_64-linux-gnu/libexpat.so.1  (FOOOF).
% =====================================================================================================
clear; close all; clc;
addpath '/home/acatalano/Desktop/Intuitive';
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;
addpath '/home/acatalano/Documents/MATLAB/fooof_mat/fooof_mat/';
ROOT = '/home/acatalano/Desktop/Intuitive/';   D = [ROOT 'DataStructures/'];   OUT = [ROOT 'checks_matlab/'];
MIN_GE = 5;   MIN_PTS = 2;
MOTOR = [15 20 10 13 19 9];   FRONTAL = [4 5 6];
foi = 2:0.5:40;
featNames = {'betaMotor', 'betaFrontal', 'lowFreqF', 'exponent', 'alphaPeak'};   nF = numel(featNames);
EEGref = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', ROOT);
refLabels = {EEGref.chanlocs.labels}';

%% 1. ONE TABLE PER DATASET: one row = one repetition (subject, scene, rep, 5 features, behaviour)
% ---- residents
W  = load([D 'MovementWindow_IR_end_4s.mat']);
SP = load([D 'ThetaAperiodic_IR_spectra.mat']);
if ~isequal(W.subjects(:), SP.subjects(:)), error('subject order differs (IR)'); end
scOf = ceil((1:240) / 40);   repOf = mod(ceil((1:240) / 4) - 1, 10) + 1;
T_IR = rep_table(W.specG, W.specM, W.specE, W.foi, SP.specW(:, :, 1, :), SP.foiW, W.valid & W.GE >= MIN_GE, scOf, repOf, W.subjects, MIN_PTS);
% time and path length: OUR computed matrices (the simulator clock is unreliable); rows = subjects in the order of performanceStruct
P = load([D 'performanceStruct_IR_updated.mat']);   U = load([D 'Residents_PathLength_ExecTime.mat']);
[~, row] = ismember(T_IR.subject, strtok({P.GlobalData.ID}', '_'));
ix = sub2ind(size(U.ExecTime_Matrix), row, T_IR.scene, T_IR.rep);
T_IR.time = U.ExecTime_Matrix(ix);   T_IR.path = U.PathLength_Matrix(ix);
T_IR.score = nan(height(T_IR), 1);                  % not used: the simulator score contains the simulator time

% ---- experts, Task 2
W  = load([D 'MovementWindow_IE_T2_end_4s.mat']);
SP = load([D 'ThetaAperiodic_IE_spectra.mat']);
if ~isequal(W.subjects(:), SP.subjects(:)), error('subject order differs (IE)'); end
scOf = ones(1, 80);   repOf = ceil((1:80) / 4);
T_E2 = rep_table(W.specG, W.specM, W.specE, W.foi, SP.specW(:, :, 1, :), SP.foiW, W.valid & W.GE >= MIN_GE, scOf, repOf, W.subjects, MIN_PTS);
B = load([D 'Experts_Task2_PathLength_Times.mat']);       % rows = IE01-05, IE07-11 (assumed: same order as the EEG files)
[~, si] = ismember(T_E2.subject, W.subjects(:));
T_E2.time = B.ExecTime_Matrix(sub2ind(size(B.ExecTime_Matrix), si, T_E2.rep));
T_E2.path = B.PathLength_Matrix(sub2ind(size(B.PathLength_Matrix), si, T_E2.rep));
T_E2.score = nan(height(T_E2), 1);

% ---- experts, Task 1: windows cut here from the continuous data
[specG, specM, specE, specW, GE, valid, subjects] = task1_windows(ROOT, D, refLabels, foi, {MOTOR, FRONTAL});
scOf = ceil((1:24) / 4);   repOf = ones(1, 24);
T_E1 = rep_table(specG, specM, specE, foi, specW, foi, valid & GE >= MIN_GE, scOf, repOf, subjects, MIN_PTS);
A = load([ROOT 'Path Length, Time, ERD, ERS/Experts_Task1_PathLength.mat']);   B = load([ROOT 'Path Length, Time, ERD, ERS/Experts_Task1_ExecTime.mat']);
[~, si] = ismember(T_E1.subject, subjects(:));
T_E1.time = B.ExecTime_Matrix(sub2ind(size(B.ExecTime_Matrix), si, T_E1.scene));
T_E1.path = A.PathLength_Matrix(sub2ind(size(A.PathLength_Matrix), si, T_E1.scene));
T_E1.score = nan(height(T_E1), 1);

%% 2. MODELS
sets = {'Residents', T_IR, true, true, {'time', 'path'}
        'Experts Task 2', T_E2, false, true, {'time', 'path'}
        'Experts Task 1', T_E1, true, false, {'time', 'path'}};
R = table();
for d = 1:size(sets, 1)
    [dsName, T, useScene, useRep, outs] = sets{d, :};
    fprintf('\n================ %s: %d repetitions, %d subjects ================\n', dsName, height(T), numel(unique(T.subject)));
    for f = 1:nF                                             % 3 SD rule on the subject means of each feature
        [g, ids] = findgroups(T.subject);   m = splitapply(@(x) mean(x, 'omitnan'), T.(featNames{f}), g);
        bad = claude_outlier_flag(m, 3);
        if any(bad)
            fprintf('  %s: outlier removed: %s\n', featNames{f}, strjoin(ids(bad)', ', '));
            T.(featNames{f})(ismember(T.subject, ids(bad))) = NaN;
        end
    end
    for o = 1:numel(outs)
        y = T.(outs{o});   if ~strcmp(outs{o}, 'score'), y = log(y); end
        for f = 1:nF
            x = T.(featNames{f});   ok = ~isnan(x) & isfinite(y);
            M = table(categorical(T.subject(ok)), categorical(T.scene(ok)), T.rep(ok), y(ok), x(ok), ...
                      'VariableNames', {'subject', 'Scene', 'Rep', 'y', 'x'});
            [g, ~] = findgroups(M.subject);
            mx = splitapply(@mean, M.x, g);   my = splitapply(@mean, M.y, g);
            M.xb = mx(g);   M.xw = M.x - M.xb;
            sdxw = std(M.xw);   sdyw = std(M.y - my(g));   sdxb = std(mx);
            fixed = 'y ~ xw + xb';
            if useScene, fixed = [fixed ' + Scene']; end
            if useRep, fixed = [fixed ' + Rep']; end
            model = 'random slope';
            try
                lme = fitlme(M, [fixed ' + (1 + xw | subject)'], 'FitMethod', 'REML');
            catch
                lme = fitlme(M, [fixed ' + (1 | subject)'], 'FitMethod', 'REML');   model = 'intercept only';
            end
            c = lme.Coefficients;   ci = coefCI(lme, 'DFMethod', 'satterthwaite');
            [~, ~, st] = fixedEffects(lme, 'DFMethod', 'satterthwaite');
            iw = find(strcmp(c.Name, 'xw'));   ib = find(strcmp(c.Name, 'xb'));
            kw = sdxw / sdyw;   kb = sdxb / sdyw;                % standardised coefficients
            R = [R; table({dsName}, outs(o), featNames(f), height(M), numel(unique(g)), {model}, ...
                 c.Estimate(iw), ci(iw, 1), ci(iw, 2), st.pValue(iw), c.Estimate(iw) * kw, ci(iw, 1) * kw, ci(iw, 2) * kw, ...
                 c.Estimate(ib) * kb, ci(ib, 1) * kb, ci(ib, 2) * kb, st.pValue(ib), ...
                 'VariableNames', {'dataset', 'behaviour', 'feature', 'n_rep', 'n_subj', 'model', ...
                 'b_within', 'lo_within', 'hi_within', 'p_within', 'std_within', 'std_lo', 'std_hi', ...
                 'std_between', 'std_between_lo', 'std_between_hi', 'p_between'})]; %#ok<AGROW>
        end
    end
end
R.p_holm_within = nan(height(R), 1);
for d = 1:size(sets, 1)
    i = find(strcmp(R.dataset, sets{d, 1}));   R.p_holm_within(i) = claude_holm_adjust(R.p_within(i));
end
disp(R(:, {'dataset', 'behaviour', 'feature', 'n_rep', 'n_subj', 'model', 'std_within', 'std_lo', 'std_hi', 'p_within', 'p_holm_within'}));
fprintf('\nBetween-person terms (little power, especially with 10 experts; reported, not leaned on):\n');
disp(R(:, {'dataset', 'behaviour', 'feature', 'n_subj', 'std_between', 'std_between_lo', 'std_between_hi', 'p_between'}));
writetable(R, [OUT 'tableH_behaviour_models.csv']);
T_IR.dataset = repmat({'Residents'}, height(T_IR), 1);   T_E2.dataset = repmat({'Experts Task 2'}, height(T_E2), 1);
T_E1.dataset = repmat({'Experts Task 1'}, height(T_E1), 1);
writetable([T_IR; T_E2; T_E1], [OUT 'tableH_repetitions.csv']);

%% 3. SANITY CHECK of the row order of the expert behaviour files: execution time against the EEG time of the last exit
E = load([D 'ExitERS_Times_IE.mat']);
last = max(E.ValidExitPunctureMatrix, [], 3);   B = load([ROOT 'Path Length, Time, ERD, ERS/Experts_Task1_ExecTime.mat']);
k = isfinite(last) & isfinite(B.ExecTime_Matrix);
fprintf('\nRow-order check, Task 1: correlation between execution time and time of the last exit = %.2f (should be close to 1)\n', corr(last(k), B.ExecTime_Matrix(k)));

%% 4. FOREST PLOTS: standardised within-person coefficients, the three datasets together
outs = {'time', 'path'};   ttl = {'log execution time', 'log path length'};
col = [0.85 0.33 0.10; 0.00 0.30 0.70; 0.30 0.65 0.90];   mk = {'o', 's', 'd'};   off = [0.22 0 -0.22];
fig = figure('Color', 'w', 'Position', [50 50 1500 650]);
lim = 1.1 * max(abs([R.std_lo; R.std_hi]));
for o = 1:2
    subplot(1, 2, o);   hold on;   h = gobjects(1, 3);
    for d = 1:3
        for f = 1:nF
            i = find(strcmp(R.dataset, sets{d, 1}) & strcmp(R.behaviour, outs{o}) & strcmp(R.feature, featNames{f}));
            if isempty(i), continue; end
            yy = nF + 1 - f + off(d);
            plot([R.std_lo(i) R.std_hi(i)], [yy yy], '-', 'Color', col(d, :), 'LineWidth', 1.6);
            h(d) = plot(R.std_within(i), yy, mk{d}, 'Color', col(d, :), 'MarkerFaceColor', col(d, :), 'MarkerSize', 7);
        end
    end
    xline(0, 'k');   xlim([-lim lim]);   ylim([0.5 nF + 0.5]);   yticks(1:nF);   yticklabels(flip(featNames));   grid on;   box on;
    title(ttl{o});   xlabel('standardised within-person coefficient (95 % CI)');
    if o == 1, legend(h(isgraphics(h)), sets(isgraphics(h), 1), 'Location', 'southoutside'); end
end
sgtitle({'Within-person: behaviour of a repetition and its EEG', 'different tasks and repetition structure: no test between groups'});
exportgraphics(fig, [OUT 'figs/H_forest_within.png'], 'Resolution', 200);
fprintf('Saved tableH_behaviour_models.csv, tableH_repetitions.csv, figs/H_forest_within.png\n');

%% ======================================================================================================
function T = rep_table(specG, specM, specE, foi, specW, foiW, useP, scOf, repOf, subjects, MIN_PTS)
% one row per subject x scene x repetition with >= MIN_PTS used points
    bi = foi >= 15 & foi <= 25.01;   li = foi >= 4 & foi < 8;
    bg = mean(double(specG(:, :, :, bi)), 4);   bm = mean(double(specM(:, :, :, bi)), 4);
    lm = mean(double(specM(:, :, :, li)), 4);   le = mean(double(specE(:, :, :, li)), 4);
    beta = 10 * log10(bm ./ bg);                   % subject x slot x roi
    low  = 10 * log10(lm ./ le);
    nF = numel(foiW);
    subj = {};  scene = [];  rep = [];  X = [];   SPEC = [];
    for s = 1:numel(subjects)
        for sc = unique(scOf)
            for r = unique(repOf)
                m = find(scOf == sc & repOf == r & useP(s, :));
                m = m(~isnan(beta(s, m, 1)));
                if numel(m) < MIN_PTS, continue; end
                sp = reshape(double(specW(s, m, 1, :)), numel(m), nF);
                sp = mean(sp(all(~isnan(sp), 2), :), 1);
                if isempty(sp) || any(isnan(sp)), sp = nan(1, nF); end
                subj{end+1, 1} = subjects{s};  scene(end+1, 1) = sc;  rep(end+1, 1) = r; %#ok<AGROW>
                X(end+1, :) = [mean(beta(s, m, 1)) mean(beta(s, m, 2)) mean(low(s, m, 2)) NaN NaN]; %#ok<AGROW>
                SPEC(end+1, :) = sp; %#ok<AGROW>
            end
        end
    end
    for i = 1:size(X, 1)                           % FOOOF: exponent and alpha peak of the Motor spectrum
        if any(isnan(SPEC(i, :))), continue; end
        o = claude_fooof_peak(foiW, SPEC(i, :), [3 35], [8 15]);
        X(i, 4) = o.exponent;   X(i, 5) = o.cf(1);
    end
    fprintf('%d repetitions | exponent in %d | alpha peak in %d\n', size(X, 1), nnz(~isnan(X(:, 4))), nnz(~isnan(X(:, 5))));
    T = table(subj, scene, rep, X(:, 1), X(:, 2), X(:, 3), X(:, 4), X(:, 5), ...
        'VariableNames', {'subject', 'scene', 'rep', 'betaMotor', 'betaFrontal', 'lowFreqF', 'exponent', 'alphaPeak'});
end

function [specG, specM, specE, specW, GE, valid, subjects] = task1_windows(ROOT, D, refLabels, foi, roiIdx)
% experts Task 1: same windows and spectra as for Task 2, cut from the continuous data with the times relative to the go marker MS
    G = load([D 'GraspERD_Times_IE.mat']);   X = load([D 'ExitERS_Times_IE.mat']);
    subjects = G.subjects(:)';   nS = numel(subjects);
    if ~isequal(subjects, X.subjects(:)'), error('Task 1 subject lists differ'); end
    excl = {'IE02', [1 4]; 'IE10', 6};
    nFq = numel(foi);
    specG = nan(nS, 24, 2, nFq);   specM = specG;   specE = specG;   specW = nan(nS, 24, 2, nFq);
    GE = nan(nS, 24);
    eegDir = [ROOT 'IE_Task/IE_sixRep_behav/EEG'];
    for s = 1:nS
        EEG = pop_loadset('filename', [subjects{s} 'Task1_final.set'], 'filepath', eegDir);
        fs = EEG.srate;   types = cellfun(@(t) char(string(t)), {EEG.event.type}, 'UniformOutput', false);
        lats = [EEG.event.latency];   bnd = lats(strcmp(types, 'boundary'));
        [~, ro] = ismember(refLabels, {EEG.chanlocs.labels}');   if any(ro == 0), error('channel mismatch %s', subjects{s}); end
        for sc = 1:6
            if any(strcmp(excl(:, 1), subjects{s}) & cellfun(@(v) ismember(sc, v), excl(:, 2))), continue; end
            i0 = find(strcmp(types, sprintf('MS%d', sc)), 1);
            if isempty(i0), fprintf('  %s Scn%d: no MS marker, left out\n', subjects{s}, sc); continue; end
            for pt = 1:4
                k = (sc - 1) * 4 + pt;
                tg = G.LastGraspBeforeEntry(s, sc, pt);   te = X.ValidExitPunctureMatrix(s, sc, pt);
                GE(s, k) = te - tg;
                if isnan(tg) || isnan(te), continue; end
                lg = round(lats(i0) + tg * fs);   le = round(lats(i0) + te * fs);
                g = cut(EEG, ro, lg, -0.7, 0.7, bnd);
                m = cut(EEG, ro, le, -4.7, 0.7, bnd);        % movement and exit windows
                if isempty(g) || isempty(m), continue; end
                [pg, tt] = tfr(g, fs, -0.7, foi, -0.5:0.05:0.5, refLabels);
                pm = tfr(m, fs, -4.7, foi, -4.5:0.05:0.5, refLabels);
                tm = -4.5:0.05:0.5;
                wg = mean(pg(:, :, abs(tt) <= 0.5 + 1e-6), 3, 'omitnan');
                wm = mean(pm(:, :, tm < -0.5 - 1e-6), 3, 'omitnan');
                we = mean(pm(:, :, tm >= -0.5 - 1e-6), 3, 'omitnan');
                for r = 1:2
                    specG(s, k, r, :) = mean(wg(roiIdx{r}, :), 1);
                    specM(s, k, r, :) = mean(wm(roiIdx{r}, :), 1);
                    specE(s, k, r, :) = mean(we(roiIdx{r}, :), 1);
                end
                mv = cut(EEG, ro, le, -4.5, -0.5, bnd);      % 2 s Welch of the movement window, as claude_ThetaAperiodic.m
                p = welch_pow(mv, fs, foi);
                for r = 1:2, specW(s, k, r, :) = mean(p(roiIdx{r}, :), 1); end
            end
        end
        fprintf('Task 1 windows: %s done\n', subjects{s});
    end
    valid = ~isnan(specG(:, :, 1, 1)) & ~isnan(specM(:, :, 1, 1)) & ~isnan(specE(:, :, 1, 1));
end

function x = cut(EEG, ro, lat, t1, t2, bnd)
% channels x samples from lat+t1 to lat+t2 (s); empty if outside the recording or across removed data
    a = lat + round(t1 * EEG.srate);   b = lat + round(t2 * EEG.srate);
    if a < 1 || b > EEG.pnts || any(bnd > a & bnd < b), x = []; return; end
    x = double(EEG.data(ro, a:b));
end

function [P, toi] = tfr(x, fs, t0, foi, toi, labels)
% mtmconvol with the settings of the movement-window scripts; P = channel x frequency x time
    data = [];   data.label = labels;   data.fsample = fs;   data.trial = {x};   data.time = {t0 + (0:size(x, 2) - 1) / fs};
    cfg = [];  cfg.output = 'pow';  cfg.method = 'mtmconvol';  cfg.taper = 'hann';  cfg.pad = 'nextpow2';  cfg.feedback = 'no';
    cfg.foi = foi;  cfg.t_ftimwin = 0.2 * ones(size(foi));  cfg.keeptrials = 'yes';  cfg.toi = toi;
    F = ft_freqanalysis(cfg, data);
    P = reshape(F.powspctrm(1, :, :, :), numel(labels), numel(foi), []);
end

% same function as in claude_ThetaAperiodic.m
function P = welch_pow(X, fs, f)
% Welch power spectrum of X [nCh x N]: 2 s Hann segments, 1 s step, zero padded to 1/0.25 Hz bins, returned at the frequencies f (multiples of 0.25 Hz)
    L = round(2 * fs);   hop = round(fs);   w = 0.5 - 0.5 * cos(2 * pi * (0:L - 1) / L);   nfft = round(4 * fs);   N = size(X, 2);
    st = 1:hop:N - L + 1;   P = zeros(size(X, 1), nfft / 2 + 1);
    for u = st
        Fx = fft(X(:, u:u + L - 1) .* w, nfft, 2);   P = P + abs(Fx(:, 1:nfft / 2 + 1)).^2;
    end
    P = P / (numel(st) * fs * sum(w.^2));   fa = (0:nfft / 2) * fs / nfft;
    [~, ia] = ismember(round(f * 4), round(fa * 4));   P = P(:, ia);
end
