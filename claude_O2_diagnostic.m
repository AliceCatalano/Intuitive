% claude_O2_diagnostic.m
% =====================================================================================================
% WHY IS O2 (and therefore the Visual ROI) SO LARGE?  EXPERTS (Task 2) and RESIDENTS.
% Diagnostic only: nothing is changed in the data.
%
% For every subject, power spectrum (Welch, 1 s Hamming windows, 50 % overlap, 1 Hz resolution) of the occipital
% channels O1, Oz, O2 and, for comparison, P3, Pz, P4, computed in two places:
%   A) the CONTINUOUS recording (<subj>_..._exitERS_events.set): the channel in general
%   B) the ERS WINDOW, -2..0 s before every needle exit (<subj>_..._exitERS_epochs.set): where Visual ERS explodes
%
% What separates the two explanations
%   BAD CONTACT (one channel, some subjects): O2 above its neighbours by about the same dB at all frequencies
%                (or most at low frequencies), present in the continuous data, only in a few subjects
%   MUSCLE (EMG, neck / head posture): O2 excess GROWS with frequency (largest 25-45 Hz), the 20-45 Hz slope of O2
%                is flatter than O1/Oz, the excess is larger in the ERS window than in the continuous data,
%                and it comes in BURSTS (many 1 s windows with RMS far above the channel's median)
%
% Printed per subject: O2 excess in dB over mean(O1,Oz) per band (A and B), slope 20-45 Hz of O2 and O1,
%   % of 1 s windows with RMS > 3 x median (O2 and O1), mean Visual beta ERS of that subject (ROI files).
% Figures (DataStructures/Figures_O2_diagnostic/):
%   O2_spectra_<group>.png      one panel per subject: O1, Oz, O2 (and P3/Pz/P4 thin) in the ERS window
%   O2_excess_by_band.png       O2 excess (dB) per band, every subject a dot, both groups, A and B
%   O2_excess_vs_VisualERS.png  per subject: O2 excess 25-45 Hz (ERS window) vs mean Visual beta ERS
% =====================================================================================================
clear; close all;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';
eeglab nogui;

D      = '/home/acatalano/Desktop/Intuitive/DataStructures/';
OUT    = [D 'Figures_O2_diagnostic/'];   if ~exist(OUT, 'dir'), mkdir(OUT); end
OCC    = {'O1', 'Oz', 'O2'};   CMP = {'P3', 'Pz', 'P4'};
BANDS  = {'Theta', [4 8]; 'Alpha', [8 15]; 'Beta', [15 25]; 'High', [25 45]};
SLOPE  = [20 45];          % Hz, range of the log-log slope
WIN_S  = 1;                % s, Welch window and burst window
BURST  = 3;                % a 1 s window is a burst if its RMS > BURST x the channel's median RMS
ERS_W  = [-2000 0];        % ms, ERS window inside the exit epochs

G(1).name = 'Experts';    G(1).subj = {'IE01','IE02','IE03','IE04','IE05','IE07','IE08','IE09','IE10','IE11'};
G(1).path = '/home/acatalano/Desktop/Intuitive/IE_Task/Task2/';
G(1).cont = '%s_Task2_exitERS_events.set';   G(1).epo = '%s_Task2_exitERS_epochs.set';
G(1).roi  = '/home/acatalano/Desktop/Intuitive/IE_Task/Task2/ERD_ERS_Modulation_Task2_ROI_bands.mat';
G(2).name = 'Residents';  G(2).subj = {'IR02','IR05','IR06','IR07','IR08','IR09','IR10','IR11','IR12','IR13', ...
                                       'IR14','IR16','IR17','IR18','IR19','IR21','IR22','IR23','IR24','IR25'};
G(2).path = '/home/acatalano/Desktop/Intuitive/IR_Task/ERDS_avgref/';
G(2).cont = '%s_IR_exitERS_events.set';      G(2).epo = '%s_IR_exitERS_epochs.set';
G(2).roi  = [D 'ERD_ERS_Modulation_IR_ROI_bands_avgref.mat'];

nB = size(BANDS, 1);
for g = 1:2
    nS = numel(G(g).subj);
    G(g).excA = nan(nS, nB);   G(g).excB = nan(nS, nB);       % O2 - mean(O1,Oz), dB
    G(g).slope = nan(nS, 2);                                   % [O2 O1], ERS window
    G(g).burst = nan(nS, 2);                                   % [O2 O1] % of 1 s windows, continuous
    G(g).psdB = [];                                            % [subj x chan x freq], ERS window, dB
    G(g).nEp = nan(nS, 1);
    % mean Visual beta ERS per subject (ROI files: ERS_all [band x roi x subj x slot], band 1 = Beta)
    Rf = load(G(g).roi, 'ERS_all', 'roi_names', 'subjects');
    iv = find(strcmp(Rf.roi_names, 'Visual'));
    G(g).visERS = nan(nS, 1);
    for s = 1:nS
        k = find(strcmp(Rf.subjects, G(g).subj{s}));
        if ~isempty(k), G(g).visERS(s) = mean(Rf.ERS_all(1, iv, k, :), 'all', 'omitnan'); end
    end

    for s = 1:nS
        sj = G(g).subj{s};
        % ---- A) continuous recording
        EEG = pop_loadset('filename', sprintf(G(g).cont, sj), 'filepath', G(g).path);
        labs = {EEG.chanlocs.labels};   chans = [OCC CMP];
        ic = cellfun(@(c) find(strcmpi(labs, c), 1), chans, 'UniformOutput', false);
        if any(cellfun(@isempty, ic)), warning('%s: missing %s', sj, strjoin(chans(cellfun(@isempty, ic)), ',')); continue; end
        ic = cell2mat(ic);   fs = EEG.srate;   nw = round(WIN_S * fs);
        X  = double(EEG.data(ic, :))';
        [P, f] = pwelch(X, hamming(nw), round(nw/2), nw, fs);              % [freq x chan]
        PdB = 10*log10(P);
        G(g).excA(s, :) = band_excess(PdB, f, BANDS);
        % bursts: RMS in consecutive 1 s windows
        nwin = floor(size(X, 1) / nw);
        rmsW = squeeze(sqrt(mean(reshape(X(1:nwin*nw, [3 1]), nw, nwin, 2).^2, 1)));   % [win x (O2,O1)]
        G(g).burst(s, :) = 100 * mean(rmsW > BURST * median(rmsW, 1), 1);

        % ---- B) ERS window of the exit epochs
        EP = pop_loadset('filename', sprintf(G(g).epo, sj), 'filepath', G(g).path);
        it = EP.times >= ERS_W(1) & EP.times < ERS_W(2);
        labsE = {EP.chanlocs.labels};
        icE = cellfun(@(c) find(strcmpi(labsE, c), 1), chans);
        Y = double(EP.data(icE, it, :));                                    % [chan x time x epoch]
        G(g).nEp(s) = size(Y, 3);
        Pe = zeros(numel(f), numel(chans));
        for e = 1:size(Y, 3)
            Pe = Pe + pwelch(Y(:, :, e)', hamming(nw), round(nw/2), nw, fs);
        end
        PedB = 10*log10(Pe / size(Y, 3));
        G(g).excB(s, :) = band_excess(PedB, f, BANDS);
        fs_ = f >= SLOPE(1) & f <= SLOPE(2);
        for c = 1:2                                                          % O2 (3rd), O1 (1st)
            cc = [3 1];   pp = polyfit(log10(f(fs_)), PedB(fs_, cc(c)) / 10, 1);   G(g).slope(s, c) = pp(1);
        end
        if isempty(G(g).psdB), G(g).psdB = nan(nS, numel(chans), numel(f)); G(g).f = f; G(g).chans = chans; end
        G(g).psdB(s, :, :) = PedB';
        fprintf('%s %s done (%d exit epochs)\n', G(g).name, sj, G(g).nEp(s));
    end
end

%% printed table
for g = 1:2
    fprintf('\n=========== %s: O2 excess over mean(O1,Oz) in dB  (A = continuous | B = ERS window -2..0 s) ===========\n', upper(G(g).name));
    fprintf('%-5s |', 'subj'); for b = 1:nB, fprintf(' %6s A/B     |', BANDS{b,1}); end
    fprintf(' slope O2/O1 | burst%% O2/O1 | Vis beta ERS\n');
    for s = 1:numel(G(g).subj)
        fprintf('%-5s |', G(g).subj{s});
        for b = 1:nB, fprintf(' %5.1f / %5.1f |', G(g).excA(s,b), G(g).excB(s,b)); end
        fprintf(' %5.2f/%5.2f | %5.1f/%5.1f  | %7.2f\n', G(g).slope(s,:), G(g).burst(s,:), G(g).visERS(s));
    end
    fprintf('median|'); for b = 1:nB, fprintf(' %5.1f / %5.1f |', median(G(g).excA(:,b),'omitnan'), median(G(g).excB(:,b),'omitnan')); end
    fprintf(' %5.2f/%5.2f | %5.1f/%5.1f  | %7.2f\n', median(G(g).slope,1,'omitnan'), median(G(g).burst,1,'omitnan'), median(G(g).visERS,'omitnan'));
    ok = ~isnan(G(g).excB(:,nB)) & ~isnan(G(g).visERS);
    if nnz(ok) >= 5
        [rho, p] = corr(G(g).excB(ok,nB), G(g).visERS(ok), 'Type', 'Spearman');
        fprintf('Spearman (O2 excess 25-45 Hz in ERS window) vs (Visual beta ERS): rho = %.2f, p = %.3f, n = %d\n', rho, p, nnz(ok));
    end
    fprintf('Excess grows with frequency (Theta -> High, ERS window) in %d of %d subjects\n', ...
        nnz(G(g).excB(:,nB) > G(g).excB(:,1) + 1), nnz(~isnan(G(g).excB(:,1))));
end
fprintf(['\nRead: MUSCLE if the excess grows with frequency, O2 slope is flatter (less negative) than O1, B > A and bursts are frequent;\n' ...
         '      BAD CONTACT if the excess is similar in all bands, present in A, and limited to a few subjects.\n']);

%% figures
cols = [0.85 0.33 0.10; 0.47 0.67 0.19; 0.00 0.45 0.74];   % red = O2, green = Oz, blue = O1
for g = 1:2
    nS = numel(G(g).subj);   nc = ceil(sqrt(nS));   nr = ceil(nS / nc);
    fig = figure('Position', [30 30 1500 950], 'Color', 'w');
    for s = 1:nS
        subplot(nr, nc, s); hold on;
        if isempty(G(g).psdB) || all(isnan(G(g).psdB(s,:,:)), 'all'), title(G(g).subj{s}); continue; end
        for c = 4:6, plot(G(g).f, squeeze(G(g).psdB(s, c, :)), '-', 'Color', [0.7 0.7 0.7], 'LineWidth', 0.6); end
        plot(G(g).f, squeeze(G(g).psdB(s, 1, :)), 'LineWidth', 1.3, 'Color', cols(3,:));
        plot(G(g).f, squeeze(G(g).psdB(s, 2, :)), 'LineWidth', 1.3, 'Color', cols(2,:));
        plot(G(g).f, squeeze(G(g).psdB(s, 3, :)), 'LineWidth', 1.8, 'Color', cols(1,:));
        xlim([2 45]); grid on; box on;
        title(sprintf('%s  (+%.1f dB at 25-45)', G(g).subj{s}, G(g).excB(s, nB)), 'FontSize', 9);
        if s == 1, legend({'P3','Pz','P4','O1','Oz','O2'}, 'FontSize', 6, 'Location', 'northeast'); end
    end
    sgtitle(sprintf('%s: power spectrum in the ERS window (-2..0 s before exit), dB; red = O2, grey = P3/Pz/P4', G(g).name), 'FontSize', 12);
    exportgraphics(fig, fullfile(OUT, sprintf('O2_spectra_%s.png', G(g).name)), 'Resolution', 130);
end

fig = figure('Position', [30 30 1300 520], 'Color', 'w');
gc = [0.15 0.25 0.45; 0.05 0.49 0.48];
for w = 1:2
    subplot(1, 2, w); hold on;   hd = gobjects(1, 2);
    for g = 1:2
        V = G(g).excA;  if w == 2, V = G(g).excB; end
        for b = 1:nB
            xj = b + (g - 1.5) * 0.3 + 0.05 * randn(size(V,1), 1);
            hd(g) = plot(xj, V(:, b), 'o', 'Color', gc(g,:), 'MarkerFaceColor', gc(g,:), 'MarkerSize', 4);
            plot(b + (g - 1.5) * 0.3 + [-0.12 0.12], median(V(:,b), 'omitnan') * [1 1], '-', 'Color', gc(g,:), 'LineWidth', 2.5);
        end
    end
    yline(0, 'k:'); xlim([0.5 nB+0.5]); xticks(1:nB); xticklabels(BANDS(:,1)); grid on; box on;
    ylabel('O2 - mean(O1, Oz)  [dB]');
    if w == 1, title('A) continuous recording'); else, title('B) ERS window -2..0 s'); end
    if w == 1, legend(hd, {'Experts', 'Residents'}, 'Location', 'northwest'); end
end
sgtitle('O2 excess over its occipital neighbours, every subject a dot, bar = median', 'FontSize', 12);
exportgraphics(fig, fullfile(OUT, 'O2_excess_by_band.png'), 'Resolution', 130);

fig = figure('Position', [30 30 700 550], 'Color', 'w'); hold on;
for g = 1:2
    plot(G(g).excB(:, nB), G(g).visERS, 'o', 'Color', gc(g,:), 'MarkerFaceColor', gc(g,:), 'MarkerSize', 6);
    for s = 1:numel(G(g).subj)
        text(G(g).excB(s, nB) + 0.1, G(g).visERS(s), G(g).subj{s}, 'FontSize', 7, 'Color', gc(g,:));
    end
end
grid on; box on; xlabel('O2 excess 25-45 Hz in the ERS window [dB]'); ylabel('mean Visual beta ERS (normalised units)');
legend({'Experts', 'Residents'}, 'Location', 'northwest');
title('Does the O2 excess explain the large Visual ERS?');
exportgraphics(fig, fullfile(OUT, 'O2_excess_vs_VisualERS.png'), 'Resolution', 130);
save([D 'O2_diagnostic.mat'], 'G', 'BANDS', 'SLOPE', 'BURST', 'ERS_W');
fprintf('\nFigures in %s, numbers in %sO2_diagnostic.mat\n', OUT, D);

%% ---------------------------------------------------------------------------------------------------
function e = band_excess(PdB, f, BANDS)
    % PdB [freq x chan], chan order O1 Oz O2 P3 Pz P4 -> O2 minus mean(O1, Oz), mean over the band
    e = nan(1, size(BANDS, 1));
    for b = 1:size(BANDS, 1)
        fb = f >= BANDS{b,2}(1) & f < BANDS{b,2}(2);
        e(b) = mean(PdB(fb, 3) - mean(PdB(fb, [1 2]), 2));
    end
end
