function claude_same_ylim(fig, pad)
% claude_same_ylim(fig [, pad])  one common y range for ALL the plotting axes of the figure (union of their current limits).
% Call it after everything is drawn and before saving. Axes with no data are ignored.
    if nargin < 2, pad = 0; end
    ax = findobj(fig, 'Type', 'axes');
    yl = nan(numel(ax), 2);
    for i = 1:numel(ax), yl(i, :) = get(ax(i), 'YLim'); end
    lo = min(yl(:, 1)); hi = max(yl(:, 2));
    if ~isfinite(lo) || ~isfinite(hi) || lo >= hi, return; end
    p = pad * (hi - lo);
    set(ax, 'YLim', [lo - p, hi + p]);
end
