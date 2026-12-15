function out = claude_outlier_flag(v, K)
% claude_outlier_flag(v [, K])  plain rule used in EVERY script: a subject is an outlier if its value is more than K (default 3)
% standard deviations from the mean of the group. v = one value per subject (NaN ignored, never flagged).
% Note: with n subjects the largest possible z is (n-1)/sqrt(n), so with n <= 10 nobody can exceed 3 SD.
    if nargin < 2, K = 3; end
    v = v(:);   out = false(size(v));
    ok = ~isnan(v);   if nnz(ok) < 3, return; end
    out(ok) = abs(v(ok) - mean(v(ok))) > K * std(v(ok));
end
