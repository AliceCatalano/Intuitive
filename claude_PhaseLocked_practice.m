% claude_PhaseLocked_practice.m
% =====================================================================================================
% STEP 3 of the "reset" plan: WHERE in the stitch does practice change the EEG? New events: the needle ENTRY, and the phases it creates.
% The theta / alpha effects were found in the exit epoch [-2.5, +0.5] s, which contains the needle passage (entry -> exit). Here every
% suture point is cut into four phases, each with its own spectrum:
%     APPROACH  the 4 s before the entry window            [entry - 0.5 - 4, entry - 0.5], not before grasp + 0.5
%     ENTRY     [entry - 0.5, entry + 0.5]
%     PASSAGE   from the entry window to the exit window   [entry + 0.5, min(exit - 0.5, entry + 0.5 + 4)]
%     EXIT      [exit - 0.5, exit + 0.5]
% A point is used only if the approach and the passage each last >= 1 s (so grasp -> entry >= 2 s and entry -> exit >= 2 s) and no
% boundary (removed data) lies inside it. Phases longer than 4 s are cut to 4 s (the part nearest the entry window).
% !! ALL repetitions are used (a practice trend needs them), not only the successful ones. !!
% Spectrum: Welch, Hann segments of min(2 s, window), 50 % overlap; power of Theta 4-8, Alpha 8-15, Beta 15-25 Hz, Motor and Frontal.
% Measures per point: RAW = log10 band power;  REL = RAW minus the mean RAW of the four phases of the same point (removes slow drifts
% of the whole recording: if a phase is special, REL shows it). Per repetition: mean over its used points (>= 2 needed).
% Mixed models as in claude_ThetaAperiodic.m (Person random incl. slope, Scene fixed for residents), Holm within each model x measure family:
%   C practice within scene  (zRep)      D position in the session (sess = repetition counted over the session / 10)
% Output: console tables (slope and Holm p), figures PL1_slopes_raw.png / PL2_slopes_rel.png in DataStructures/Figures_<GROUP>_PhaseLocked/.
% GROUP = 'IR' residents | 'IE' experts Task 2.  RUN_COMPUTE = false reloads the saved band powers.
% =====================================================================================================
clear; close all; clc;
restoredefaultpath;
addpath(fileparts(mfilename('fullpath')));
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';  eeglab nogui;
GROUP = 'IE';   RUN_COMPUTE = true;   SAVE_FIGS = true;
EDGE = 0.5;   CAP = 4;   MIN_PH = 1;   MIN_PTS = 2;
D = '/home/acatalano/Desktop/Intuitive/DataStructures/';
MOTOR = [15 20 10 13 19 9];   FRONTAL = [4 5 6];   roiIdx = {MOTOR, FRONTAL};   roiNames = {'Motor', 'Frontal'};
bands = [4 8; 8 15; 15 25];   bandNames = {'Theta', 'Alpha', 'Beta'};   phNames = {'approach', 'entry', 'passage', 'exit'};
if strcmp(GROUP, 'IR')
    NS = 6;   NR = 10;   gname = 'Residents';   nSlot = 240;
    base_path = '/home/acatalano/Desktop/Intuitive/IR_Task/ERDS_avgref/';   fmt = '%s_IR_exitERS_events.set';   pat = '^Ext_S(\d+)_T(\d+)_P(\d+)$';
    G = load([D 'GraspERD_Times_IR.mat']);   X = load([D 'ExitERS_Times_IR.mat']);   subjects = G.subjects(:)';
    toSlot = @(A) reshape(permute(A, [1 4 3 2]), size(A, 1), 240);          % [s sc rep pt] -> [s slot]
    tG = toSlot(G.LastGraspBeforeEntry);   tN = toSlot(G.EntryTimes_Valid);   tX = toSlot(X.ValidExitTimes);
    scOf = ceil((1:nSlot) / 40);   repOf = mod(ceil((1:nSlot) / 4) - 1, 10) + 1;
else
    NS = 1;   NR = 20;   gname = 'Experts (Task 2)';   nSlot = 80;
    base_path = '/home/acatalano/Desktop/Intuitive/IE_Task/Task2/';        fmt = '%s_Task2_exitERS_events.set';   pat = '^Ext(\d+)_R(\d+)$';
    G = load([D 'GraspERD_Times_IE_T2.mat']);   X = load([D 'ExitERS_Times_IE_T2.mat']);   N = load([D 'NeedlePassageTimes_IE_T2.mat']);   subjects = G.subjects(:)';
    toSlot = @(A) reshape(permute(A, [1 3 2]), size(A, 1), 80);             % [s rep pt] -> [s slot]
    tG = toSlot(G.LastGraspBeforeEntry);   tN = toSlot(N.EntryTimes);   tX = toSlot(X.ValidExitTimes);
    scOf = ones(1, nSlot);   repOf = ceil((1:nSlot) / 4);
end
nS = numel(subjects);
out_file = [D sprintf('PhaseLocked_%s_bandpower.mat', GROUP)];
fig_dir  = [D sprintf('Figures_%s_PhaseLocked', GROUP)];   if SAVE_FIGS && ~exist(fig_dir, 'dir'), mkdir(fig_dir); end

%% 1. PHASE WINDOWS CUT FROM THE CONTINUOUS DATA (relative to the exit event, with the times of grasp and entry from the behaviour)
if RUN_COMPUTE
    EEGref = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', '/home/acatalano/Desktop/Intuitive/');
    refLabels = {EEGref.chanlocs.labels}';
    bp = nan(nS, nSlot, 4, 2, 3, 'single');                                 % subject x slot x phase x roi x band : log10 power
    for s = 1:nS
        fprintf('%s ... ', subjects{s});
        fname = sprintf(fmt, subjects{s});   if ~exist(fullfile(base_path, fname), 'file'), warning('%s missing', fname); continue; end
        EEG = pop_loadset('filename', fname, 'filepath', base_path);   fs = EEG.srate;
        [~, ro] = ismember(refLabels, {EEG.chanlocs.labels}');   if any(ro == 0), error('Channel mismatch %s', subjects{s}); end
        types = cellfun(@(t) char(string(t)), {EEG.event.type}, 'UniformOutput', false);   lats = [EEG.event.latency];
        bnd = lats(strcmp(types, 'boundary'));   nUsed = 0;
        for e = find(~cellfun(@isempty, regexp(types, pat, 'once')))
            tok = str2double(regexp(types{e}, pat, 'tokens', 'once'));
            if strcmp(GROUP, 'IR'), slot = (tok(1) - 1) * 40 + (tok(2) - 1) * 4 + tok(3); else, slot = (tok(2) - 1) * 4 + tok(1); end
            dX = tX(s, slot) - tN(s, slot);   dG = tN(s, slot) - tG(s, slot);          % entry -> exit, grasp -> entry (s)
            if isnan(dX) || isnan(dG) || dX < 2 * EDGE + MIN_PH || dG < 2 * EDGE + MIN_PH, continue; end
            exitS = lats(e);   entS = exitS - dX * fs;                                 % samples
            w = [entS - (EDGE + min(CAP, dG - 2 * EDGE) + 0) * fs, entS - EDGE * fs;   % approach
                 entS - EDGE * fs, entS + EDGE * fs;                                    % entry
                 entS + EDGE * fs, exitS - EDGE * fs - max(0, dX - 2 * EDGE - CAP) * fs;% passage (first CAP s)
                 exitS - EDGE * fs, exitS + EDGE * fs];                                 % exit
            w = round(w);   if any(w(:) < 1) || any(w(:) > EEG.pnts), continue; end
            if any(bnd > w(1, 1) & bnd < w(4, 2)), continue; end                        % removed data inside the point
            for ph = 1:4
                x = double(EEG.data(ro, w(ph, 1):w(ph, 2)));
                bpw = bandpow(x, fs, bands);                                            % [nCh x 3]
                for r = 1:2, bp(s, slot, ph, r, :) = log10(mean(bpw(roiIdx{r}, :), 1)); end
            end
            nUsed = nUsed + 1;
        end
        fprintf('%d points\n', nUsed);
    end
    save(out_file, 'bp', 'subjects', '-v7.3');
else
    load(out_file);
end

%% 2. PER REPETITION
ok = ~squeeze(any(isnan(bp(:, :, :, 1, 1)), 3));                            % all four phases present
BPraw = double(bp);   BPrel = BPraw - mean(BPraw, 3);                          % rel: minus the mean of the 4 phases of the same point
Y = nan(nS, NS, NR, 4, 2, 3, 2);                                            % subject x scene x rep x phase x roi x band x (raw, rel)
for s = 1:nS, for sc = 1:NS, for rp = 1:NR
    m = find(scOf == sc & repOf == rp & ok(s, :));   if numel(m) < MIN_PTS, continue; end
    Y(s, sc, rp, :, :, :, 1) = reshape(mean(BPraw(s, m, :, :, :), 2), 1, 1, 1, 4, 2, 3);
    Y(s, sc, rp, :, :, :, 2) = reshape(mean(BPrel(s, m, :, :, :), 2), 1, 1, 1, 4, 2, 3);
end, end, end
fprintf('\n=== %s: ALL repetitions with >= %d used points: %d repetitions; points used %d of %d with a valid exit ===\n', gname, MIN_PTS, ...
    nnz(~isnan(Y(:, :, :, 1, 1, 1, 1))), nnz(ok), nnz(~isnan(tX)));
Yf = reshape(Y, nS, NS, NR, []);

%% 3. MIXED MODELS
[si, sj, sk] = ind2sub([nS NS NR], find(any(~isnan(Yf), 4)));
T = table(categorical(subjects(si))', categorical(sj), sk, 'VariableNames', {'Person', 'Scene', 'Rep'});
T.idx = [si sj sk];   T.zRep = nan(height(T), 1);   T.sess = T.zRep;
for s = 1:nS
    q = si == s;   if ~any(q), continue; end
    [~, o] = sortrows([sj(q) sk(q)]);   pos = find(q);   rk = nan(nnz(q), 1);   rk(o) = 1:nnz(q);   T.sess(pos) = rk / 10 - mean(rk / 10);
    for sc = 1:NS, u = q & sj == sc;   if any(u), T.zRep(u) = sk(u) - mean(sk(u)); end, end
end
mods = {'C practice in scene (zRep)', 'zRep'; 'D session position (sess)', 'sess'};   tN_ = {'RAW', 'REL'};
est = nan(4, 2, 3, 2, 2);   pr = est;   slopesZ = nan(nS, 4, 2, 3, 2);          % phase x roi x band x type x model ; per person (model D)
for m = 1:2
    pred = mods{m, 2};
    for ph = 1:4, for r = 1:2, for b = 1:3, for ty = 1:2
        col_ = sub2ind([4 2 3 2], ph, r, b, ty);
        T.y = Yf(sub2ind(size(Yf), T.idx(:, 1), T.idx(:, 2), T.idx(:, 3), col_ * ones(height(T), 1)));
        Tm = T(~isnan(T.y), :);   if height(Tm) < 30, continue; end
        if NS > 1 && m == 1, fixed = ['y ~ Scene + ' pred]; else, fixed = ['y ~ ' pred]; end
        lme = [];
        try
            lme = fitlme(Tm, [fixed ' + (1 + ' pred ' | Person)']);
        catch
            try, lme = fitlme(Tm, [fixed ' + (1 | Person)']); catch, end
        end
        if isempty(lme), continue; end
        c = lme.Coefficients;   i = strcmp(c.Name, pred);   est(ph, r, b, ty, m) = c.Estimate(i);   pr(ph, r, b, ty, m) = c.pValue(i);
        if m == 2
            for s = 1:nS
                q = Tm.idx(:, 1) == s;   if nnz(q) < 5, continue; end
                yz = Tm.y(q);   if std(yz) == 0, continue; end
                yz = (yz - mean(yz)) / std(yz);   xs = Tm.sess(q);   slopesZ(s, ph, r, b, ty) = (xs' * yz) / (xs' * xs);
            end
        end
    end, end, end, end
end
hp = nan(size(pr));
for m = 1:2, for ty = 1:2                                                    % Holm within model x measure family (24 tests)
    v = pr(:, :, :, ty, m);   h = nan(size(v));   o = ~isnan(v);   h(o) = claude_holm_adjust(v(o));   hp(:, :, :, ty, m) = h;
end, end
fprintf('\nSlope of log10 band power (per repetition for C, per 10 repetitions of the session for D) and Holm p, 24 tests per table\n');
for m = 1:2, for ty = 1:2
    fprintf('\n--- model %s | %s ---\n%-18s', mods{m, 1}, tN_{ty}, 'phase / ROI');   fprintf('%20s', bandNames{:});   fprintf('\n');
    for ph = 1:4, for r = 1:2
        fprintf('%-18s', [phNames{ph} ' ' roiNames{r}]);
        for b = 1:3, fprintf('%20s', sprintf('%+.3f p=%.3f', est(ph, r, b, ty, m), hp(ph, r, b, ty, m))); end
        fprintf('\n');
    end, end
end, end
fprintf('\nReading: a phase that is negative in RAW and REL changes more than the rest of the stitch; negative in RAW only = the whole recording drifts.\n');

%% 4. FIGURES: per-person slopes (model D, SD per 10 repetitions), x = phase, one panel per band x ROI
col = [0.85 0.33 0.10];
for ty = 1:2
    fh = claude_figure_right([gname ' phase slopes ' tN_{ty}], 1100, 750);
    for b = 1:3, for r = 1:2
        subplot(3, 2, (b - 1) * 2 + r);  hold on;  mu = nan(1, 4);   se = mu;
        for ph = 1:4
            sl = squeeze(slopesZ(:, ph, r, b, ty));   sl = sl(~isnan(sl));   if isempty(sl), continue; end
            plot(ph + 0.24 * (rand(numel(sl), 1) - 0.5), sl, '.', 'Color', [.6 .6 .6], 'MarkerSize', 10);   mu(ph) = mean(sl);   se(ph) = std(sl) / sqrt(numel(sl));
        end
        errorbar(1:4, mu, se, '-o', 'Color', col, 'MarkerFaceColor', col, 'LineWidth', 1.8, 'MarkerSize', 7);
        for ph = 1:4, if hp(ph, r, b, ty, 2) < 0.05, text(ph, mu(ph) + se(ph), '*', 'FontSize', 18, 'HorizontalAlignment', 'center'); end, end
        yline(0, 'k');  xticks(1:4);  xticklabels(phNames);  xlim([0.4 4.6]);  grid on;  box on;  ylabel('SD per 10 reps');  title(sprintf('%s - %s', roiNames{r}, bandNames{b}));
    end, end
    claude_same_ylim(fh, 0.05);
    sgtitle(sprintf('%s: change over the session per phase, %s log power (dot = person, * = Holm p < 0.05, mixed model D)', gname, tN_{ty}));
    if SAVE_FIGS, exportgraphics(fh, [fig_dir sprintf('/PL%d_slopes_%s.png', ty, lower(tN_{ty}))], 'Resolution', 120); end
end
fprintf('\nFigures: %s\n', fig_dir);

%% Local functions
function B = bandpow(X, fs, bands)
% mean Welch power inside each band for X [nCh x N]; Hann segments of min(2 s, N), 50 % overlap, zero padded to 0.25 Hz bins
    N = size(X, 2);   L = min(round(2 * fs), N);   hop = max(1, round(L / 2));   w = 0.5 - 0.5 * cos(2 * pi * (0:L - 1) / L);   nfft = round(4 * fs);
    st = 1:hop:N - L + 1;   P = zeros(size(X, 1), nfft / 2 + 1);
    for u = st
        seg = X(:, u:u + L - 1);   seg = (seg - mean(seg, 2)) .* w;   Fx = fft(seg, nfft, 2);   P = P + abs(Fx(:, 1:nfft / 2 + 1)).^2;
    end
    P = P / (numel(st) * fs * sum(w.^2));   fa = (0:nfft / 2) * fs / nfft;   B = zeros(size(X, 1), size(bands, 1));
    for b = 1:size(bands, 1), B(:, b) = mean(P(:, fa >= bands(b, 1) & fa < bands(b, 2)), 2); end
end
