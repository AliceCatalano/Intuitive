% claude_ThetaAperiodic.m
% =====================================================================================================
% STEP 2 of the "reset" plan: is the theta decrease across practice (cluster test, exit epoch) a real oscillation change, or is it
% the alpha tail / the 1/f slope?   GROUP = 'IR' residents | 'IE' experts Task 2
%
% Why a new spectrum: the time-frequency analysis uses 0.2 s Hann windows, whose frequency smoothing is several Hz, so 4-8 Hz (theta)
% and 8-15 Hz (alpha) are NOT separated there. Here the 4 s MOVEMENT window of every used suture point (the same window as in the
% movement-window scripts: [exit - 4.5, exit - 0.5] s) gets a Welch spectrum with 2 s Hann segments, 1 s step (0.5 Hz resolution),
% averaged over the used points of a repetition (power), then FOOOF (claude_fooof_peak.m, fixed aperiodic, 3-35 Hz) per repetition
% and ROI. Per repetition and ROI:
%   exponent, offset   aperiodic 1/f fit          rawTheta   log10 power 4-8 Hz of the raw spectrum
%   flatTheta/Alpha/Beta  mean of (log10 spectrum - aperiodic fit) inside 4-8 / 8-15 / 15-25 Hz = oscillatory power only
% Points: valid and grasp -> exit >= 5 s (as in the movement-window scripts); ALL repetitions (a practice trend needs them);
% a repetition needs >= 2 used points. The 3 SD outlier rule is NOT applied here (mixed models, per-repetition values).
%
% Mixed models (Person random, slope random; Scene fixed for the residents), Holm over all tests:
%   C practice within scene   y ~ Scene + zRep     + (1 + zRep | Person)    zRep = repetition within the scene, centred per person and scene
%   D position in the session y ~ sessRep          + (1 + sessRep | Person) sessRep = repetition counted over the whole session / 10, centred
%                                                    (the same contrast as the cluster test first vs last repetition of the session)
% If theta falls in D but the flattened theta does not, the effect is the 1/f slope (or alpha), not theta oscillations.
% Figures (DataStructures/Figures_<GROUP>_ThetaAperiodic/): TA1_spectra.png first vs last third of the session (spectra, per person
% normalised), TA2_slopes.png per-person slope of every measure in SD per 10 repetitions (D model), dot = person.
% RUN_COMPUTE = false loads the saved spectra. Needs the movement-window .mat for the point selection.
% =====================================================================================================
clear; close all; 
% no restoredefaultpath here: it can hide MATLAB's Python interface (the peak scripts that work with FOOOF do not call it)
addpath(fileparts(mfilename('fullpath')));
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;
addpath('/home/acatalano/Documents/MATLAB/fooof_mat/fooof_mat/');       % FOOOF python wrapper (the function fooof used by claude_fooof_peak.m)
GROUP       = 'IE';
RUN_COMPUTE = true;   SAVE_FIGS = true;
MOVE_LEN = 4;   EDGE = 0.5;   MIN_GE = 5;   MIN_PTS = 2;   FIT_RANGE = [3 35];
D = '/home/acatalano/Desktop/Intuitive/DataStructures/';
MOTOR = [15 20 10 13 19 9];   FRONTAL = [4 5 6];   roiIdx = {MOTOR, FRONTAL};   roiNames = {'Motor', 'Frontal'};
bandRng = [4 8; 8 15; 15 25];   bandNames = {'Theta', 'Alpha', 'Beta'};
foiW = 2:0.5:40;   nF = numel(foiW);
if strcmp(GROUP, 'IR')
    W = load([D sprintf('MovementWindow_IR_end_%gs.mat', MOVE_LEN)]);   NS = 6;   NR = 10;   gname = 'Residents';
    base_path = '/home/acatalano/Desktop/Intuitive/IR_Task/ERDS_avgref/';   fmt = '%s_IR_exitERS_events.set';   pat = '^Ext_S(\d+)_T(\d+)_P(\d+)$';
else
    W = load([D sprintf('MovementWindow_IE_T2_end_%gs.mat', MOVE_LEN)]);   NS = 1;   NR = 20;   gname = 'Experts (Task 2)';
    base_path = '/home/acatalano/Desktop/Intuitive/IE_Task/Task2/';        fmt = '%s_Task2_exitERS_events.set';   pat = '^Ext(\d+)_R(\d+)$';
end
subjects = W.subjects(:)';   nS = numel(subjects);   nSlot = size(W.GE, 2);
if strcmp(GROUP, 'IR'), scOf = ceil((1:nSlot) / 40);  repOf = mod(ceil((1:nSlot) / 4) - 1, 10) + 1;
else,                   scOf = ones(1, nSlot);        repOf = ceil((1:nSlot) / 4); end
out_file = [D sprintf('ThetaAperiodic_%s_spectra.mat', GROUP)];
fig_dir  = [D sprintf('Figures_%s_ThetaAperiodic', GROUP)];   if SAVE_FIGS && ~exist(fig_dir, 'dir'), mkdir(fig_dir); end

%% 1. WELCH SPECTRUM OF THE MOVEMENT WINDOW, per point and ROI
if RUN_COMPUTE
    EEGref = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', '/home/acatalano/Desktop/Intuitive/');
    refLabels = {EEGref.chanlocs.labels}';   nCh = numel(refLabels);
    specW = nan(nS, nSlot, 2, nF, 'single');
    for s = 1:nS
        fprintf('%s ... ', subjects{s});
        fname = sprintf(fmt, subjects{s});   if ~exist(fullfile(base_path, fname), 'file'), warning('%s missing', fname); continue; end
        EEG = pop_loadset('filename', fname, 'filepath', base_path);
        types = cellfun(@(t) char(string(t)), {EEG.event.type}, 'UniformOutput', false);
        lockTypes = unique(types(~cellfun(@isempty, regexp(types, pat, 'once'))));   if isempty(lockTypes), continue; end
        EEGep = pop_epoch(EEG, lockTypes, [-(EDGE + MOVE_LEN), EDGE], 'epochinfo', 'yes');
        [~, ro] = ismember(refLabels, {EEGep.chanlocs.labels}');   if any(ro == 0), error('Channel mismatch %s', subjects{s}); end
        i0 = find(EEGep.times >= -(EDGE + MOVE_LEN) * 1000 - 1e-6, 1);   N = round(MOVE_LEN * EEGep.srate);   fs = EEGep.srate;
        for ep = 1:EEGep.trials
            typ = EEGep.epoch(ep).eventtype;   lat = EEGep.epoch(ep).eventlatency;
            if ~iscell(typ), typ = {typ}; end;   if ~iscell(lat), lat = {lat}; end
            q = find(~cellfun(@isempty, regexp(typ, pat, 'once')));   if isempty(q), continue; end
            [~, kk] = min(abs(cellfun(@(x) x, lat(q))));   tok = str2double(regexp(typ{q(kk)}, pat, 'tokens', 'once'));
            if strcmp(GROUP, 'IR'), slot = (tok(1) - 1) * 40 + (tok(2) - 1) * 4 + tok(3); else, slot = (tok(2) - 1) * 4 + tok(1); end
            x = double(EEGep.data(ro, i0:i0 + N - 1, ep));   if any(isnan(x(:))), continue; end
            p = welch_pow(x, fs, foiW);                                     % [nCh x nF]
            for r = 1:2, specW(s, slot, r, :) = mean(p(roiIdx{r}, :), 1); end
        end
        fprintf('%d epochs\n', EEGep.trials);
    end
    save(out_file, 'specW', 'foiW', 'subjects', '-v7.3');
else
    load(out_file);
end

%% 2. PER REPETITION: mean spectrum over used points, FOOOF, band measures
useP = W.valid & (W.GE >= MIN_GE) & ~squeeze(isnan(specW(:, :, 1, 1)));
nMeas = 6;   measNames = {'exponent', 'offset', 'rawTheta', 'flatTheta', 'flatAlpha', 'flatBeta'};
M = nan(nS, NS, NR, 2, nMeas);   SpecRep = nan(nS, NS, NR, 2, nF);   R2 = nan(nS, NS, NR, 2);
% pass 1: mean spectrum per repetition and ROI
for s = 1:nS, for sc = 1:NS, for rp = 1:NR
    m = find(scOf == sc & repOf == rp & useP(s, :));   if numel(m) < MIN_PTS, continue; end
    for r = 1:2, SpecRep(s, sc, rp, r, :) = squeeze(mean(double(specW(s, m, r, :)), 2))'; end
end, end, end
% pass 2: FOOOF on all spectra at once (command-line Python, no MATLAB py. interface needed)
SPf = reshape(SpecRep, [], nF);   ok = all(SPf > 0 & ~isnan(SPf), 2);   ix = find(ok);
[ex, of, rr] = claude_fooof_batch(foiW, SPf(ix, :), FIT_RANGE);
fitm = foiW >= FIT_RANGE(1) & foiW <= FIT_RANGE(2);   ff = foiW(fitm);
for q = 1:numel(ix)
    [s, sc, rp, r] = ind2sub([nS NS NR 2], ix(q));   sp = SPf(ix(q), :);   if isnan(ex(q)), continue; end
    resid = log10(sp(fitm)) - (of(q) - ex(q) * log10(ff));
    R2(s, sc, rp, r) = rr(q);   M(s, sc, rp, r, 1:2) = [ex(q) of(q)];
    M(s, sc, rp, r, 3) = log10(mean(sp(foiW >= 4 & foiW < 8)));
    for b = 1:3, M(s, sc, rp, r, 3 + b) = mean(resid(ff >= bandRng(b, 1) & ff < bandRng(b, 2) + (b == 3) * 0.01)); end
end
fprintf('\n=== %s: ALL repetitions with >= %d used points: %d repetitions fitted, median FOOOF R2 = %.2f ===\n', gname, MIN_PTS, nnz(~isnan(M(:, :, :, 1, 1))), median(R2(:), 'omitnan'));

%% 3. TABLE AND MIXED MODELS
[si, sj, sk] = ind2sub([nS NS NR], find(any(any(~isnan(M), 5), 4)));
T = table(categorical(subjects(si))', categorical(sj), sk, 'VariableNames', {'Person', 'Scene', 'Rep'});
T.idx = [si sj sk];   T.zRep = nan(height(T), 1);   T.sess = T.zRep;
for s = 1:nS
    q = si == s;   if ~any(q), continue; end
    [~, o] = sortrows([sj(q) sk(q)]);   pos = find(q);   rk = nan(nnz(q), 1);   rk(o) = 1:nnz(q);   T.sess(pos) = rk / 10;   % session position / 10
    T.sess(pos) = T.sess(pos) - mean(T.sess(pos));
    for sc = 1:NS, u = q & sj == sc;   if any(u), T.zRep(u) = sk(u) - mean(sk(u)); end, end
end
mods = {'C practice in scene (zRep)', 'zRep'; 'D session position (sess)', 'sess'};
est = nan(2, nMeas, 2);   pr = est;   nObs = est;
slopesZ = nan(nS, 2, nMeas);                                     % per-person slope (SD per 10 repetitions of the session), model D
for m = 1:2
    pred = mods{m, 2};
    for r = 1:2, for me = 1:nMeas
        idx = sub2ind(size(M), T.idx(:, 1), T.idx(:, 2), T.idx(:, 3), r * ones(height(T), 1), me * ones(height(T), 1));
        T.y = M(idx);   Tm = T(~isnan(T.y), :);   nObs(r, me, m) = height(Tm);
        if height(Tm) < 30, continue; end
        if NS > 1 && m == 1, fixed = ['y ~ Scene + ' pred]; else, fixed = ['y ~ ' pred]; end
        lme = [];
        try
            lme = fitlme(Tm, [fixed ' + (1 + ' pred ' | Person)']);
        catch
            try, lme = fitlme(Tm, [fixed ' + (1 | Person)']); fprintf('   [random intercept only] %s %s %s\n', roiNames{r}, measNames{me}, mods{m, 1}); catch, end
        end
        if isempty(lme), continue; end
        c = lme.Coefficients;   i = strcmp(c.Name, pred);   est(r, me, m) = c.Estimate(i);   pr(r, me, m) = c.pValue(i);
        if m == 2
            for s = 1:nS
                q = Tm.idx(:, 1) == s;   if nnz(q) < 5, continue; end
                yz = Tm.y(q);   yz = (yz - mean(yz)) / std(yz);   xs = Tm.sess(q);   slopesZ(s, r, me) = (xs' * yz) / (xs' * xs);
            end
        end
    end, end
end
okp = ~isnan(pr);   hp = nan(size(pr));   hp(okp) = claude_holm_adjust(pr(okp));
fprintf('\n================ mixed models, slope of each measure per unit of predictor (C: per repetition, D: per 10 repetitions of the session), Holm over %d tests ================\n', nnz(okp));
for m = 1:2
    fprintf('\n--- %s ---\n%-8s', mods{m, 1}, 'ROI');   fprintf('%16s', measNames{:});   fprintf('\n');
    for r = 1:2
        fprintf('%-8s', roiNames{r});
        for me = 1:nMeas, fprintf('%16s', sprintf('%+.3f p=%.3f', est(r, me, m), hp(r, me, m))); end
        fprintf('\n');
    end
end
fprintf('\nReading: rawTheta falls in D but flatTheta does not -> the drop is the 1/f slope or alpha; both fall -> a theta oscillation change.\n');

%% 4. FIGURES
f1 = claude_figure_right([gname ' spectra first vs last third'], 1000, 450);
col = [0.00 0.45 0.74; 0.85 0.33 0.10];
for r = 1:2
    subplot(1, 2, r);  hold on;
    Z = nan(nS, 2, nF);
    for s = 1:nS
        q = find(T.idx(:, 1) == s);   if numel(q) < 6, continue; end
        [~, o] = sort(T.sess(q));   q = q(o);   n3 = floor(numel(q) / 3);
        for h = 1:2
            qq = q(ifelse(h == 1, 1:n3, numel(q) - n3 + 1:numel(q)));
            sp = nan(numel(qq), nF);   for u = 1:numel(qq), sp(u, :) = squeeze(SpecRep(T.idx(qq(u), 1), T.idx(qq(u), 2), T.idx(qq(u), 3), r, :))'; end
            Z(s, h, :) = mean(sp, 1, 'omitnan');
        end
    end
    Z = 10 * log10(Z ./ mean(Z, [2 3], 'omitnan'));   n = nnz(~isnan(Z(:, 1, 1)));
    for h = 1:2
        mu = squeeze(mean(Z(:, h, :), 1, 'omitnan'))';   e = squeeze(std(Z(:, h, :), 0, 1, 'omitnan'))' / sqrt(max(n, 1));
        fill([foiW fliplr(foiW)], [mu + e fliplr(mu - e)], col(h, :), 'FaceAlpha', 0.2, 'EdgeColor', 'none', 'HandleVisibility', 'off');
        plot(foiW, mu, 'Color', col(h, :), 'LineWidth', 1.8);
    end
    xline(4, ':', 'Color', [.6 .6 .6]);  xline(8, ':', 'Color', [.6 .6 .6]);  xline(15, ':', 'Color', [.6 .6 .6]);  xline(25, ':', 'Color', [.6 .6 .6]);
    xlim([2 40]);  grid on;  box on;  xlabel('Hz');  ylabel('dB re. person mean');  title(sprintf('%s (n = %d)', roiNames{r}, n));
    if r == 1, legend({'first third', 'last third'}); end
end
claude_same_ylim(f1);   sgtitle(sprintf('%s: movement-window spectrum, first vs last third of the repetitions (mean +/- SEM)', gname));
if SAVE_FIGS, exportgraphics(f1, [fig_dir '/TA1_spectra.png'], 'Resolution', 120); end
f2 = claude_figure_right([gname ' slopes'], 1100, 450);
for r = 1:2
    subplot(1, 2, r);  hold on;  mu = nan(1, nMeas);   se = mu;
    for me = 1:nMeas
        sl = squeeze(slopesZ(:, r, me));   sl = sl(~isnan(sl));   if isempty(sl), continue; end
        plot(me + 0.24 * (rand(numel(sl), 1) - 0.5), sl, '.', 'Color', [.6 .6 .6], 'MarkerSize', 10);   mu(me) = mean(sl);   se(me) = std(sl) / sqrt(numel(sl));
    end
    errorbar(1:nMeas, mu, se, '-o', 'Color', col(2, :), 'MarkerFaceColor', col(2, :), 'LineWidth', 1.8, 'MarkerSize', 7);
    for me = 1:nMeas, if hp(r, me, 2) < 0.05, text(me, mu(me) + se(me), '*', 'FontSize', 18, 'HorizontalAlignment', 'center'); end, end
    yline(0, 'k');  xticks(1:nMeas);  xticklabels(measNames);  xtickangle(30);  xlim([0.4 nMeas + 0.6]);  grid on;  box on;  ylabel('SD per 10 repetitions');  title(roiNames{r});
end
claude_same_ylim(f2, 0.05);   sgtitle(sprintf('%s: change over the session, per person (dot) and mean +/- SEM; * = Holm p < 0.05 of the mixed model D', gname));
if SAVE_FIGS, exportgraphics(f2, [fig_dir '/TA2_slopes.png'], 'Resolution', 120); end
fprintf('\nFigures: %s\n', fig_dir);

%% Local functions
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
function v = ifelse(c, a, b)
    if c, v = a; else, v = b; end
end
