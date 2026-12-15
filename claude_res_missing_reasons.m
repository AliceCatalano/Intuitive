% claude_res_missing_reasons.m
% WHY DOES A RESIDENT HAVE NO USABLE REPETITION? One line per resident, one grid per resident (scenario x repetition).
% Follows every repetition through the pipeline and stops at the first stage that lost it:
%   0 not performed   no needle entry times (never done, or the resident had already moved on)      GraspERD_Times_IR.mat RepStatus = 0
%   1 skip list       marked S/X (discard) in the annotation sheet                                   RepStatus = 1
%   2 no grasp file   needle times exist but GraspData_Res/grasp_IR_<resident>_sc#_rep##.mat is missing RepStatus = 2/3 -> no grasp events, no ERD
%   3 no MS/ME        the EEG has no go (MS) or end (ME) marker for the repetition                   EventInsertion_Log_IR_avgref.mat
%   4 duration        EEG duration (ME-MS) differs from the behavioural duration: events not placed  EventInsertion_Log_IR_avgref.mat
%   5 < 4 points      repetition kept, but one or more points have no ERD or no ERS value             ERD_ERS_Modulation_IR_ROI_bands_avgref.mat
%   6 4 points        usable
% For the repetitions of class 5 the missing point is classified: no grasp time, no exit time, event not inserted because of a
% boundary (removed data) inside the ERS window, or "grasp epoch lost" (ERD missing although a grasp time exists: the grasp epoch contains a boundary = removed data; pop_epoch rejects it. Checked on the 13 such cases of IR12, IR17 and IR24 in the *_graspERD_events.set files).
% NOTE: Epoching_Log_IR_avgref.mat only holds the last epoching run (IR22/IR25), so rejected epochs of the other residents are not in it.
clear; clc;
D = '/home/acatalano/Desktop/Intuitive/DataStructures/';
RESIDENTS = {'IR02','IR04','IR05', 'IR06', 'IR07', 'IR08', 'IR09', 'IR10', 'IR11', 'IR12', 'IR13', 'IR14', 'IR16', 'IR17', 'IR18', 'IR19', 'IR21', 'IR22', 'IR23', 'IR24', 'IR25'};

BAND = 1;   ROI = 1;                       % beta, Motor (the pattern is the same for every band and region)
G = load([D 'GraspERD_Times_IR.mat']);     R = load([D 'ERD_ERS_Modulation_IR_ROI_bands_avgref.mat']);   L = load([D 'EventInsertion_Log_IR_avgref.mat']);
LOG = L.LOG;   logSubj = LOG(:, 1);
cls = {'not performed', 'skip list', 'no grasp file', 'no MS/ME marker', 'duration mismatch', '< 4 points', '4 points'};
colr = [0.85 0.85 0.85; 0.55 0.35 0.65; 0.85 0.45 0.10; 0.20 0.45 0.75; 0.35 0.75 0.85; 0.95 0.80 0.20; 0.10 0.60 0.35];
f = figure('Color', 'w', 'Position', [50 50 1500 900]);
for k = 1:numel(RESIDENTS)
    s = RESIDENTS{k};   i = find(strcmp(G.subjects, s));   j = find(strcmp(R.subjects, s));
    C = nan(6, 10);   ptWhy = {};
    for sc = 1:6
        for tr = 1:10
            st = G.RepStatus(i, sc, tr);
            why = LOG(strcmp(logSubj, s) & cell2mat(LOG(:, 2)) == sc & cell2mat(LOG(:, 3)) == tr, 4);
            if st == 0, C(sc, tr) = 0;  continue; end
            if st == 1, C(sc, tr) = 1;  continue; end
            if st == 2 || st == 3, C(sc, tr) = 2;  continue; end
            if any(contains(why, 'no MS')), C(sc, tr) = 3; continue; end
            if any(contains(why, 'duration mismatch')), C(sc, tr) = 4; continue; end
            v = squeeze(R.Mod_6d(BAND, ROI, j, sc, tr, :));
            if all(~isnan(v)), C(sc, tr) = 6; else
                C(sc, tr) = 5;
                for p = find(isnan(v))'
                    if isnan(G.LastGraspBeforeEntry(i, sc, tr, p)), r = 'no grasp time';
                    elseif isnan(G.ExitTimes_Valid(i, sc, tr, p)), r = 'no exit time';
                    elseif any(contains(why, sprintf('_P%d not inserted', p))), r = 'boundary in ERS window';
                    else, r = 'grasp epoch lost (boundary)'; end
                    ptWhy{end+1} = sprintf('Sc%d rep%d P%d: %s', sc, tr, p, r); %#ok<SAGROW>
                end
            end
        end
    end
    n = arrayfun(@(c) nnz(C == c), 0:6);
    fprintf('\n%s: performed %d | skip list %d | no grasp file %d | no MS/ME %d | duration %d | <4 points %d | 4 points %d\n', s, nnz(C >= 1), n(2), n(3), n(4), n(5), n(6), n(7));
    if ~isempty(ptWhy), fprintf('    missing points: %s\n', strjoin(ptWhy, '; ')); end
    ax = subplot(4, 6, k);   imagesc(ax, C, [0 6]);   colormap(ax, colr);   title(s);   xlabel('repetition');   ylabel('scenario');
    set(ax, 'XTick', 1:10, 'YTick', 1:6);
end
ax = subplot(4, 6, numel(RESIDENTS) + 1);   axis(ax, 'off');   hold(ax, 'on');
for c = 1:7, patch(ax, [0 1 1 0], [-c -c -c + 0.8 -c + 0.8], colr(c, :)); text(ax, 1.2, -c + 0.4, cls{c}); end
xlim(ax, [0 5]);   ylim(ax, [-8 0]);
saveas(f, [D 'Figures_IR_FirstLast/IR_missing_reasons.png']);
