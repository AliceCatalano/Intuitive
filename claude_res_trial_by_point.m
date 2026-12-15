function out = claude_res_trial_by_point(Mod6, performed, subjects, isOut, bandIdx, bandName, roiNames, mode)
% CLAUDE_RES_TRIAL_BY_POINT  Residents: first vs last trial x suture point, one test per scenario and ROI.
%
%   out = claude_res_trial_by_point(Mod6, performed, subjects, isOut, bandIdx, bandName, roiNames, mode)
%
%   Mod6      [band x ROI x resident x scenario x rep x point]  (outliers already NaN-ed by claude_drop_outliers)
%   performed [resident x scenario x rep] logical: repetition performed and not in the skip list
%   isOut     [resident x band] logical: removed by the 3 SD rule
%   mode      'complete' (default): first = EARLIEST repetition with all 4 points, last = LATEST repetition with all 4 points
%                                   (needs >= 2 such repetitions) -> balanced -> two-way repeated-measures ANOVA
%             'any'     : first = EARLIEST performed repetition with a value (even with < 4 points), last = latest
%                         repetition with all 4 points -> unbalanced -> linear mixed model (needs fitlme)
%
%   Question: is the beta modulation different between the first and the last trial (TRIAL = practice) and does it
%   depend on the suture point (POINT = task phase)?  If TRIAL is not significant the first/last change is not there;
%   if POINT is significant the modulation depends on the suture point, not on practice.
%
%   Model (mode 'complete'): Trial (2) x Point (4), repeated measures on both factors, Greenhouse-Geisser p for the
%   effects with > 2 levels (Point, Trial x Point). Holm over all 3 effects x nROI x 6 scenarios tests.
%   Shapiro-Wilk is printed on the last-minus-first differences at each point.
%   Every resident left out of a test is printed with the reason.
%   Needs the Statistics and Machine Learning Toolbox (fcdf, fitlme for mode 'any').
    if nargin < 8, mode = 'complete'; end
    [~, nROI, nS, NS, nRep, nP] = size(Mod6);
    out = struct('roi', {}, 'sc', {}, 'n', {}, 'effect', {}, 'F', {}, 'p', {});
    allP = [];   allIdx = [];
    fprintf('\n================ %s: trial (first/last) x suture point, per scenario | mode = %s ================\n', bandName, mode);
    for r = 1:nROI
        fprintf('\n--- %s ---\n', roiNames{r});
        for sc = 1:NS
            Y = nan(nS, 2, nP);   used = false(nS, 1);   why = cell(nS, 1);   repUsed = nan(nS, 2);
            for s = 1:nS
                if isOut(s, bandIdx), why{s} = 'outlier (> 3 SD)'; continue; end
                v = squeeze(Mod6(bandIdx, r, s, sc, :, :));            % [rep x point]
                if nRep == 1, v = reshape(v, 1, []); end
                perf = squeeze(performed(s, sc, :))';
                hasAny  = perf & any(~isnan(v), 2)';
                hasFull = perf & all(~isnan(v), 2)';
                if nnz(perf) == 0,    why{s} = 'no performed repetition';                       continue; end
                if nnz(hasAny) == 0,  why{s} = sprintf('%d performed, none with a value', nnz(perf)); continue; end
                full = find(hasFull);   any_ = find(hasAny);
                switch mode
                    case 'complete'
                        if numel(full) < 2
                            why{s} = sprintf('%d performed, only %d with all %d points', nnz(perf), numel(full), nP); continue;
                        end
                        fk = full(1);   lk = full(end);
                    case 'any'
                        if isempty(full) || any_(1) == full(end)
                            why{s} = sprintf('%d performed, no later repetition with all %d points', nnz(perf), nP); continue;
                        end
                        fk = any_(1);   lk = full(end);
                end
                Y(s, 1, :) = v(fk, :);   Y(s, 2, :) = v(lk, :);   used(s) = true;   repUsed(s, :) = [fk lk];
            end
            n = nnz(used);
            fprintf('Sc%d: n = %d', sc, n);
            if any(~used & ~cellfun(@isempty, why)), fprintf('   | left out: ');
                lo = find(~used & ~cellfun(@isempty, why))';
                names = reshape(subjects(lo), 1, []);   reasons = reshape(why(lo), 1, []);   % same orientation for cellfun
                fprintf('%s', strjoin(cellfun(@(a, b) sprintf('%s (%s)', a, b), names, reasons, 'UniformOutput', false), '; '));
            end
            fprintf('\n');
            if n < 6, fprintf('     too few residents for the test\n'); continue; end
            Yu = Y(used, :, :);
            switch mode
                case 'complete'
                    [eff, F, p] = rm2x4(Yu);
                case 'any'
                    [eff, F, p] = mixed2x4(Yu, subjects(used));
            end
            % normality of the last-minus-first difference at each point
            sw = nan(1, nP);   for k = 1:nP, [~, sw(k)] = claude_shapiro_wilk(squeeze(Yu(:, 2, k) - Yu(:, 1, k))); end
            fprintf('     mean first = %.2f, mean last = %.2f | ', mean(Yu(:, 1, :), 'all', 'omitnan'), mean(Yu(:, 2, :), 'all', 'omitnan'));
            for e = 1:3, fprintf('%s: F = %.2f, p = %.4f | ', eff{e}, F(e), p(e)); end
            fprintf('\n     Shapiro p of (last - first) at points 1-%d: %s\n', nP, mat2str(round(sw, 3)));
            for e = 1:3
                out(end + 1) = struct('roi', roiNames{r}, 'sc', sc, 'n', n, 'effect', eff{e}, 'F', F(e), 'p', p(e)); %#ok<AGROW>
            end
        end
    end
    % Holm over all effects of this band
    if ~isempty(out)
        padj = claude_holm_adjust([out.p]');
        fprintf('\n%s: Holm over %d tests (3 effects x ROIs x scenarios). Raw p < 0.05 shown:\n', bandName, numel(out));
        for k = 1:numel(out)
            if out(k).p < 0.05
                fprintf('   %-8s Sc%d n=%2d  %-12s F = %5.2f  p = %.4f  Holm p = %.3f\n', out(k).roi, out(k).sc, out(k).n, out(k).effect, out(k).F, out(k).p, padj(k));
            end
        end
        for k = 1:numel(out), out(k).pHolm = padj(k); end
    end
end

function [names, F, p] = rm2x4(Y)
% Y [n x 2 x k]: two-way repeated measures (Trial x Point), GG correction for the factors with > 2 levels
    names = {'Trial', 'Point', 'Trial x Point'};   F = nan(3, 1);   p = nan(3, 1);
    [F(1), p(1)] = oneway_rm(mean(Y, 3));                    % trial: n x 2
    [F(2), p(2)] = oneway_rm(squeeze(mean(Y, 2)));           % point: n x k
    [F(3), p(3)] = oneway_rm(squeeze(Y(:, 2, :) - Y(:, 1, :)));   % interaction = the last-first difference is the same at every point
end

function [F, p] = oneway_rm(X)
% X [n x k]: one-way repeated-measures F with Greenhouse-Geisser epsilon (epsilon = 1 when k = 2)
    [n, k] = size(X);   g = mean(X(:));   cm = mean(X, 1);   rm = mean(X, 2);
    ssEff = n * sum((cm - g).^2);   ssErr = sum(sum((X - rm - cm + g).^2));
    df1 = k - 1;   df2 = (n - 1) * (k - 1);   F = (ssEff / df1) / (ssErr / df2);
    eps = 1;
    if k > 2
        S = cov(X);   Sc = S - mean(S, 1) - mean(S, 2) + mean(S(:));
        eps = trace(Sc)^2 / (df1 * sum(Sc(:).^2));   eps = min(max(eps, 1 / df1), 1);
    end
    p = fcdf(F, eps * df1, eps * df2, 'upper');
end

function [names, F, p] = mixed2x4(Y, subj)
% unbalanced version: only the cells that exist enter (the Y NaNs are dropped)
    names = {'Trial', 'Point', 'Trial x Point'};   F = nan(3, 1);   p = nan(3, 1);
    [n, ~, k] = size(Y);   rows = [];
    for s = 1:n, for t = 1:2, for q = 1:k
        if ~isnan(Y(s, t, q)), rows = [rows; s t q Y(s, t, q)]; end %#ok<AGROW>
    end, end, end
    T = table(categorical(rows(:, 1)), categorical(rows(:, 2)), categorical(rows(:, 3)), rows(:, 4), 'VariableNames', {'s', 'trial', 'point', 'val'});
    lme = fitlme(T, 'val ~ trial*point + (1|s)', 'DummyVarCoding', 'effects');
    A = anova(lme);   [~, ix] = ismember({'trial', 'point', 'trial:point'}, A.Term);
    for e = 1:3, if ix(e) > 0, F(e) = A.FStat(ix(e));   p(e) = A.pValue(ix(e)); end, end
end
