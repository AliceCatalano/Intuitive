% claude_IR22_IR25_filter.m
% =====================================================================================================
% IR22 and IR25: the same filtering as the other residents (claude_IR_nofilt_preprocess.m), nothing else.
%   input  : <subj>_Task_events_correct.set (events already corrected = skipped trials removed), in BASE below
%   steps  : resample to 250 Hz only if needed -> notch 45-50 Hz -> band-pass 2-40 Hz   (same calls and order as the others)
%   output : <subj>_Task_events_correct_downS_filt.set  (same folder; the input is never overwritten)
% Then, by hand: visual cleaning -> remove the bad channels BEFORE ICA -> ICA -> reject components -> afterICA.
%
% BAD CHANNELS found in the afterICA data (robust z > 3.5 against the subject's other channels):
%     IR22 : O2        IR25 : O2 and Oz        (check them by eye in the raw data; IR25 Oz/O2 also show a ~10 Hz peak)
%   Suggested order after this script:
%     1) pop_eegplot / visual cleaning of the filtered file
%     2) pop_select(EEG, 'nochannel', {'O2'})  (IR25: {'O2','Oz'})          <- before ICA, so the bad channel cannot
%                                                                               shape the decomposition
%     3) pop_runica, remove the components as for the others
%     4) interpolate the removed channels (pop_interp with the 32-channel chanlocs) or keep them as NaN in the ROI step
%     5) average reference EXCLUDING the bad channels if they were not interpolated (pop_reref(EEG, [], 'exclude', idx))
% =====================================================================================================
clear; clc;
restoredefaultpath;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';
eeglab nogui;

BASE     = '/home/acatalano/Desktop/Intuitive/IR_Task/EEG_alice/EEG_alice';   % folder with the *_events_correct.set files
SUBJECTS = {'IR04'};
TARGET_SRATE = 250;

for i = 1:numel(SUBJECTS)
    subj = SUBJECTS{i};
    f = dir(fullfile(BASE, '**', [subj '_Task_events.set']));        % also looks inside subfolders
    if isempty(f)
        fprintf('%s: %s_Task_events_correct.set NOT found under %s -> skipped\n', subj, subj, BASE);
        continue
    end
    inDir = f(1).folder;   inName = f(1).name;   [~, base] = fileparts(inName);
    outName = [base '_downS_filt.set'];
    if exist(fullfile(inDir, outName), 'file')
        fprintf('%s: %s already exists -> skipped (delete or rename it to run again)\n', subj, outName);
        continue
    end

    EEG = pop_loadset('filename', inName, 'filepath', inDir);
    fprintf('\n%s: loaded %s | %d channels | %g Hz | %.1f min | reference field: %s\n', subj, inName, EEG.nbchan, EEG.srate, EEG.pnts / EEG.srate / 60, EEG.ref);
    if EEG.nbchan ~= 32, warning('%s: %d channels, expected 32', subj, EEG.nbchan); end

    EEG = pop_eegfiltnew(EEG, 2, 40, [], 0, [], 0);    % band-pass 2-40 Hz

    EEG = pop_saveset(EEG, 'filename', outName, 'filepath', inDir);
    fprintf('%s: saved %s (srate %g Hz) in %s\n', subj, outName, EEG.srate, inDir);
end
