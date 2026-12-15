function [S, isOut] = claude_drop_outliers(S, label, subjects, K)
% [S, isOut] = claude_drop_outliers(S, label [, subjects, K])
% Same outlier rule in every ERD/ERS/modulation script (claude_outlier_flag: > K SD from the group mean, K = 3).
% S: struct with ERD_all, ERS_all, Mod_all [band x roi x subj x slot] (and optionally ERD_6d, ERS_6d, Mod_6d
%    [band x roi x subj x scenario x rep x point]).
% Per band, the value tested is each subject's modulation averaged over all ROIs and all slots. A flagged subject is set to
% NaN for THAT band in every metric (ERD, ERS, modulation), in every ROI, so it disappears from all the plots of that band.
% The saved result files are never modified: the removal is applied after loading.
    if nargin < 3, subjects = {}; end
    if nargin < 4, K = 3; end
    M  = S.Mod_all;   nB = size(M, 1);   nS = size(M, 3);
    isOut = false(nS, nB);
    for b = 1:nB
        v = squeeze(mean(reshape(M(b, :, :, :), size(M, 2), nS, []), [1 3], 'omitnan'));   % [nS x 1]
        isOut(:, b) = claude_outlier_flag(v, K);
        if any(isOut(:, b))
            if isempty(subjects), nm = strjoin(arrayfun(@num2str, find(isOut(:, b))', 'UniformOutput', false), ', ');
            else, nm = strjoin(subjects(isOut(:, b)), ', '); end
            fprintf('  [%s] band %d: outlier removed (> %g SD from the group mean): %s\n', label, b, K, nm);
        end
    end
    if ~any(isOut(:)), fprintf('  [%s] no outlier subjects (> %g SD)\n', label, K); end
    for f = {'ERD_all', 'ERS_all', 'Mod_all', 'ERD_6d', 'ERS_6d', 'Mod_6d'}
        if ~isfield(S, f{1}), continue; end
        X = S.(f{1});
        for b = 1:nB
            for s = find(isOut(:, b))'
                idx = repmat({':'}, 1, ndims(X));   idx{1} = b;   idx{3} = s;   X(idx{:}) = NaN;
            end
        end
        S.(f{1}) = X;
    end
end
