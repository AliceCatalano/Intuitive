% Figs B1-B3: what the 0.2 s Hann window can and cannot separate, and how often FOOOF finds a theta peak.
clear; close all; clc;
restoredefaultpath;
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';  ft_defaults;
ROOT = '/home/acatalano/Desktop/Intuitive/';
OUT  = [ROOT 'checks_matlab/'];
FIG  = [OUT 'figs/'];
DS   = [ROOT 'DataStructures/'];
set(0, 'DefaultFigureVisible', 'off', 'DefaultFigureColor', 'w');
fs    = 250;
bands = {'Theta', 'Alpha', 'Beta'};
lim   = [4 8; 8 15; 15 25];

%% B1: frequency response of the window
w = window('hann', round(0.2 * fs));
NFFT = 8192;
H  = abs(fft(w, NFFT)) / sum(w);
fr = (0:NFFT - 1)' * fs / NFFT;
x  = [-flipud(fr(2:700)); fr(1:700)];
y  = 20 * log10([flipud(H(2:700)); H(1:700)] + eps);
enbw = fs * sum(w.^2) / sum(w)^2;
x3   = 2 * fr(find(H < sqrt(0.5), 1));
f = figure('Position', [50 50 1200 650]);
hold on;
col = [0.85 0.90 1.00; 0.88 1.00 0.88; 1.00 0.92 0.80];
for b = 1:3
    patch([lim(b, 1) lim(b, 2) lim(b, 2) lim(b, 1)], [-50 -50 3 3], col(b, :), 'EdgeColor', 'none');
end
h1 = plot(x + 10, y, 'k', 'LineWidth', 1.8);
h2 = xline(10, 'r--', 'LineWidth', 1.5);
h3 = yline(-3, 'b:', 'LineWidth', 1.5);
xlim([0 30]);
ylim([-50 3]);
xlabel('frequency (Hz)');
ylabel('response (dB)');
for b = 1:3
    text(mean(lim(b, :)), 0.5, bands{b}, 'HorizontalAlignment', 'center', 'FontSize', 12);
end
legend([h1 h2 h3], {'response to a pure 10 Hz rhythm', '10 Hz', sprintf('-3 dB (full width %.1f Hz)', x3)}, 'Location', 'southeast');
title(sprintf('A pure 10 Hz rhythm seen through the 0.2 s window also appears in theta and beta (noise bandwidth %.1f Hz)', enbw));
exportgraphics(f, [FIG 'B1_hann_response.png'], 'Resolution', 200);
fprintf('-3 dB width %.2f Hz, noise bandwidth %.2f Hz\n', x3, enbw);

%% B2: where the power of each analysis band comes from, with the real mtmconvol settings
f0 = (1:0.1:45)';                       % true input frequencies, 1/f power spectrum
t  = (0:574) / fs - 0.8;                % grasp epoch length
data = [];
data.label = arrayfun(@(k) sprintf('f%03d', k), (1:numel(f0))', 'UniformOutput', false);
data.fsample = fs;
data.time  = {t, t};
data.trial = {cos(2 * pi * f0 * t), sin(2 * pi * f0 * t)};
cfg            = [];
cfg.output     = 'pow';
cfg.taper      = 'hann';
cfg.pad        = 'nextpow2';
cfg.foi        = 2:0.5:40;
cfg.method     = 'mtmconvol';
cfg.t_ftimwin  = 0.2 * ones(size(cfg.foi));
cfg.toi        = -0.4:0.05:1.0;
cfg.keeptrials = 'no';
TFR = ft_freqanalysis(cfg, data);
R = mean(TFR.powspctrm, 3, 'omitnan');  % true frequency x analysis frequency
src = [1 4; 4 8; 8 15; 15 25; 25 45];
share = zeros(3, 5);
for b = 1:3
    ib = TFR.freq >= lim(b, 1) & TFR.freq < lim(b, 2);
    c  = mean(R(:, ib), 2) ./ f0;
    for k = 1:5
        share(b, k) = 100 * sum(c(f0 >= src(k, 1) & f0 < src(k, 2))) / sum(c);
    end
end
disp(array2table(share, 'RowNames', bands, 'VariableNames', {'below4', 'f4_8', 'f8_15', 'f15_25', 'above25'}));
f = figure('Position', [50 50 1000 650]);
h = bar(share, 'stacked');
for b = 1:3
    base = 0;
    for k = 1:5
        if share(b, k) >= 5
            text(b, base + share(b, k) / 2, sprintf('%.0f%%', share(b, k)), 'HorizontalAlignment', 'center', 'FontSize', 11, 'Color', 'w', 'FontWeight', 'bold');
        end
        base = base + share(b, k);
    end
end
set(gca, 'XTickLabel', {'Theta (4-8 Hz)', 'Alpha (8-15 Hz)', 'Beta (15-25 Hz)'});
ylabel('share of the band''s power (%)');
xlabel('analysis band');
ylim([0 100]);
legend(h, {'from below 4 Hz', 'from 4-8 Hz', 'from 8-15 Hz', 'from 15-25 Hz', 'from above 25 Hz'}, 'Location', 'eastoutside');
title({'Where each band''s power really comes from', '(0.2 s window, input power falling as 1/f, 1-45 Hz)'});
exportgraphics(f, [FIG 'B2_band_leakage.png'], 'Resolution', 200);

%% B3: theta peak found by FOOOF in the movement window, per repetition
foiW = 2:0.5:40;
nF   = numel(foiW);
pct  = zeros(2, 2);
cnt  = zeros(2, 2);
tot  = zeros(2, 2);
group = {'IR', 'IE'};
for g = 1:2
    S = load([DS 'ThetaAperiodic_' group{g} '_spectra.mat']);
    if g == 1
        W = load([DS 'MovementWindow_IR_end_4s.mat'], 'GE', 'valid');
    else
        W = load([DS 'MovementWindow_IE_T2_end_4s.mat'], 'GE', 'valid');
    end
    [nS, nSlot] = size(W.GE);
    if g == 1
        NS = 6;  NR = 10;  scOf = ceil((1:nSlot) / 40);  repOf = mod(ceil((1:nSlot) / 4) - 1, 10) + 1;
    else
        NS = 1;  NR = 20;  scOf = ones(1, nSlot);        repOf = ceil((1:nSlot) / 4);
    end
    useP = W.valid & (W.GE >= 5) & ~squeeze(isnan(S.specW(:, :, 1, 1)));
    for r = 1:2
        SP = [];
        for s = 1:nS
            for sc = 1:NS
                for rp = 1:NR
                    m = find(scOf == sc & repOf == rp & useP(s, :));
                    if numel(m) < 2
                        continue
                    end
                    SP = [SP; squeeze(mean(double(S.specW(s, m, r, :)), 2))']; %#ok<AGROW>
                end
            end
        end
        fin  = [tempname '.csv'];
        fout = [tempname '.csv'];
        writematrix([foiW; SP], fin);
        cmd = sprintf('env -u LD_LIBRARY_PATH -u PYTHONHOME /home/acatalano/ros_env/bin/python -I %sclaude_fooof_thetapeak_v2.py %s %s 3 35', OUT, fin, fout);
        [st, msg] = system(cmd);
        if st ~= 0
            error('FOOOF failed: %s', msg);
        end
        found = readmatrix(fout);
        cnt(g, r) = sum(found);
        tot(g, r) = numel(found);
        pct(g, r) = 100 * cnt(g, r) / tot(g, r);
        fprintf('%s roi %d: theta peak in %d of %d (%.0f%%)\n', group{g}, r, cnt(g, r), tot(g, r), pct(g, r));
    end
end
f = figure('Position', [50 50 900 600]);
h = bar(pct);
for g = 1:2
    for r = 1:2
        text(h(r).XEndPoints(g), h(r).YEndPoints(g) + 3, sprintf('%d / %d', cnt(g, r), tot(g, r)), 'HorizontalAlignment', 'center', 'FontSize', 11);
    end
end
set(gca, 'XTickLabel', {'Residents', 'Experts'});
ylim([0 100]);
ylabel('repetitions with a theta peak (%)');
xlabel('group (each shown on its own, not compared)');
legend(h, {'Motor', 'Frontal'}, 'Location', 'northwest');
title({'How often there is a theta peak at all', '(FOOOF, movement window, one spectrum per repetition)'});
exportgraphics(f, [FIG 'B3_theta_peak.png'], 'Resolution', 200);
