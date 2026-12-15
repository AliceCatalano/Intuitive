% Fig D1: every resident's practice slope (dB per repetition within scene), sorted, with SE; same rows as claude_BrainBehaviour_mixed.m.
clear; close all; clc;
restoredefaultpath;
ROOT = '/home/acatalano/Desktop/Intuitive/';
OUT  = [ROOT 'checks_matlab/'];
FIG  = [OUT 'figs/'];
DS   = [ROOT 'DataStructures/'];
set(0, 'DefaultFigureVisible', 'off', 'DefaultFigureColor', 'w');
W = load([DS 'MovementWindow_IR_end_4s.mat']);
subjects = W.subjects(:)';
nS = numel(subjects);
nSlot = size(W.GE, 2);
scOf  = ceil((1:nSlot) / 40);
repOf = mod(ceil((1:nSlot) / 4) - 1, 10) + 1;
useP  = W.valid & (W.GE >= 5);
fiB = {W.foi >= 8 & W.foi < 15, W.foi >= 15 & W.foi < 25.01};
Y = nan(nS, 6, 10, 2, 2, 2);                        % resident x scene x rep x roi x band x reference
for b = 1:2
    Pg = mean(double(W.specG(:, :, :, fiB{b})), 4, 'omitnan');
    Pm = mean(double(W.specM(:, :, :, fiB{b})), 4, 'omitnan');
    Pe = mean(double(W.specE(:, :, :, fiB{b})), 4, 'omitnan');
    Mod = {10 * log10(Pm ./ Pg), 10 * log10(Pm ./ Pe)};
    for s = 1:nS
        for sc = 1:6
            for rp = 1:10
                m = find(scOf == sc & repOf == rp & useP(s, :));
                if numel(m) < 2
                    continue
                end
                for r = 1:2
                    for k = 1:2
                        Y(s, sc, rp, r, b, k) = mean(Mod{k}(s, m, r), 'omitnan');
                    end
                end
            end
        end
    end
end
Time = nan(nS, 6, 10);
P = load([DS 'performanceStruct_IR_updated.mat']);
for g = 1:numel(P.GlobalData)
    s = find(strcmp(subjects, strtok(P.GlobalData(g).ID, '_')));
    if isempty(s)
        continue
    end
    for q = 1:numel(P.GlobalData(g).Scenarios)
        sc = P.GlobalData(g).Scenarios(q).ScenarioID;
        Tr = P.GlobalData(g).Scenarios(q).Trials;
        for i = 1:numel(Tr)
            if Tr(i).TrialID <= 10
                Time(s, sc, Tr(i).TrialID) = Tr(i).Time;
            end
        end
    end
end
row = ~isnan(Time) & any(~isnan(reshape(Y, nS, 6, 10, [])), 4);
fprintf('rows: %d repetitions\n', nnz(row));

roiName  = {'Motor', 'Frontal'};
bandName = {'alpha', 'beta'};
refName  = {'grasp', 'exit'};
T = table();
Dr = table();                    % summary: 95% interval of the mean slope and the drift it allows over one scene
NSTEP = 9;                       % steps between the first and the last of the 10 attempts of a scene
f = figure('Position', [50 50 1900 950]);
panel = 0;
for r = 1:2
    for b = 1:2
        for k = 1:2
            panel = panel + 1;
            sl = nan(nS, 1);
            se = nan(nS, 1);
            for s = 1:nS
                x = [];
                y = [];
                scv = [];
                for sc = 1:6
                    rp = find(squeeze(row(s, sc, :)))';
                    if isempty(rp)
                        continue
                    end
                    z = rp - mean(rp);                                   % centred on all rows of the scene, as in the model
                    v = reshape(Y(s, sc, rp, r, b, k), 1, []);
                    ok = ~isnan(v);
                    if ~any(ok)
                        continue
                    end
                    x = [x z(ok)]; %#ok<AGROW>
                    y = [y v(ok) - mean(v(ok))]; %#ok<AGROW>
                    scv = [scv sc * ones(1, nnz(ok))]; %#ok<AGROW>
                end
                if numel(x) < 5
                    continue
                end
                sl(s) = (x * y') / (x * x');
                df = numel(x) - numel(unique(scv)) - 1;
                se(s) = sqrt(sum((y - sl(s) * x).^2) / df / (x * x'));
                T = [T; table(subjects(s), roiName(r), bandName(b), refName(k), sl(s), se(s), ...
                    'VariableNames', {'subject', 'roi', 'band', 'reference', 'slope_dB_per_rep', 'se'})]; %#ok<AGROW>
            end
            ok = ~isnan(sl);
            [v, o] = sort(sl(ok));
            e = se(ok);
            e = e(o);
            n = numel(v);
            sem = std(v) / sqrt(n);
            subplot(2, 4, panel);
            hold on;
            p1 = patch([0 n + 1 n + 1 0], mean(v) + sem * [-1 -1 1 1], [1.0 0.75 0.55], 'EdgeColor', 'none');
            p2 = plot([0 n + 1], mean(v) * [1 1], 'Color', [0.85 0.33 0.10], 'LineWidth', 2);
            p3 = errorbar(1:n, v, e, 'o', 'Color', [0.35 0.35 0.35], 'MarkerFaceColor', [0.35 0.35 0.35], 'CapSize', 3);
            p4 = yline(0, 'k--');
            xlim([0 n + 1]);
            ylim([-0.5 0.5]);
            xlabel('residents, sorted by slope');
            ylabel('slope (dB per repetition)');
            title(sprintf('%s %s, vs %s (+%d / -%d)', roiName{r}, bandName{b}, refName{k}, nnz(v > 0), nnz(v < 0)));
            fprintf('%s %s vs %s: mean %+.3f SEM %.3f | n+ %d n- %d | outside +-0.5: %d\n', roiName{r}, bandName{b}, refName{k}, mean(v), sem, nnz(v > 0), nnz(v < 0), nnz(abs(v) > 0.5));
            ci95 = mean(v) + tinv(0.975, n - 1) * sem * [-1 1];
            fprintf('    95%% interval of the mean slope %+.3f to %+.3f dB per repetition -> over %d steps %+.2f to %+.2f dB\n', ci95(1), ci95(2), NSTEP, NSTEP * ci95(1), NSTEP * ci95(2));
            Dr = [Dr; table(roiName(r), bandName(b), refName(k), mean(v), sem, ci95(1), ci95(2), NSTEP * ci95(1), NSTEP * ci95(2), ...
                'VariableNames', {'roi', 'band', 'reference', 'mean_slope', 'sem', 'ci_low', 'ci_high', 'drift_low_dB', 'drift_high_dB'})]; %#ok<AGROW>
        end
    end
end
lg = legend([p3 p2 p1 p4], {'one resident +/- SE', 'mean of residents', 'mean +/- SEM', 'zero (no change)'}, 'Orientation', 'horizontal');
lg.Position = [0.3 0.005 0.4 0.03];
sgtitle('Residents: does movement modulation change with repetition? One slope per resident; same y scale in all panels', 'FontSize', 13);
exportgraphics(f, [FIG 'D1_slopes.png'], 'Resolution', 200);
writetable(T, [OUT 'tableD_slopes.csv']);
writetable(Dr, [OUT 'tableD_drift.csv']);
