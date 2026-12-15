% claude_IR04_events.m
% =====================================================================================================
% IR04: bring the corrected events (S#_#, MS#_#, ME#_#) into a FILTERED dataset, the same way as the other residents.
%
% The corrected events are in   IR04/IR04-20261205T170407Z-1-001/IR04/IR04_Task_events.set   (UNFILTERED: raw band, 50 Hz and
% >60 Hz not attenuated). The old IR04_Task_downS_filt.set is filtered but has NO S/MS/ME events. Both have the same
% 1,283,910 samples at 250 Hz, the same channels and the same R markers at the same samples (checked), so they share one time base.
%
% MODE 1 (recommended): filter the EVENTS file itself. The events travel with the data, so the visual cleaning / channel
%        removal / ICA that you do afterwards on this file keep the events consistent (EEGLAB shifts the latencies and adds
%        'boundary' events when you reject data segments).
%        output: IR04_Task_events_correct_downS_filt.set  (the name the other residents have), in the IR04 folder.
%        Filter = the one of claude_IR22_IR25_filter.m: pop_eegfiltnew(EEG, 2, 40, [], 0, [], 0)  (band-pass 2-40 Hz).
%
% MODE 2: you already have a CLEANED dataset made from the file without events. The events can only be copied if no data
%        segment was removed from it (same number of samples, same single boundary at sample 0). The script checks this and
%        stops otherwise. If samples were removed, redo the cleaning on the output of MODE 1 instead.
%        output: <cleaned name>_withEvents.set
% =====================================================================================================
clear; clc;
restoredefaultpath;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';
eeglab nogui;

MODE      = 1;
BASE      = '/home/acatalano/Desktop/Intuitive/IR_Task/EEG_alice/EEG_alice/IR04/';
EV_DIR    = [BASE 'IR04-20261205T170407Z-1-001/IR04/'];
EV_FILE   = 'IR04_Task_events.set';
CLEANED   = '';        % MODE 2 only: file name of your cleaned dataset (in BASE), e.g. 'IR04_afterICA.set'

EEGev = pop_loadset('filename', EV_FILE, 'filepath', EV_DIR);
types = {EEGev.event.type};
nS = nnz(startsWith(types, 'S') & ~startsWith(types, 'St'));   nMS = nnz(startsWith(types, 'MS'));   nME = nnz(startsWith(types, 'ME'));
fprintf('%s: %d samples, %g Hz, %d channels | S %d, MS %d, ME %d | R %d | boundary %d\n', EV_FILE, EEGev.pnts, EEGev.srate, EEGev.nbchan, nS, nMS, nME, nnz(strcmp(types, 'R 64')), nnz(strcmp(types, 'boundary')));
assert(nMS == 29 && nME == 29, 'expected 29 MS and 29 ME');

if MODE == 1
    out = 'IR04_Task_events_correct_downS_filt.set';
    if exist([BASE out], 'file'), error('%s already exists: delete or rename it first', out); end
    EEG = pop_eegfiltnew(EEGev, 2, 40, [], 0, [], 0);          % band-pass 2-40 Hz, as the others
    EEG = pop_saveset(EEG, 'filename', out, 'filepath', BASE);
    fprintf('saved %s%s (filtered, with the corrected events)\n', BASE, out);
else
    EEGc = pop_loadset('filename', CLEANED, 'filepath', BASE);
    ok = EEGc.pnts == EEGev.pnts && EEGc.srate == EEGev.srate && EEGc.nbchan == EEGev.nbchan ...
         && nnz(strcmp({EEGc.event.type}, 'boundary')) <= 1;
    if ~ok
        error(['The cleaned dataset has %d samples (events file %d) or extra boundaries: data were removed, so the latencies ' ...
               'differ. Redo the cleaning on the MODE 1 output.'], EEGc.pnts, EEGev.pnts);
    end
    keep = startsWith({EEGev.event.type}, {'S', 'MS', 'ME'}) & ~strcmp({EEGev.event.type}, 'boundary');
    keep = keep & cellfun(@(t) ~isempty(regexp(t, '^(S|MS|ME)\d+_\d+$', 'once')), {EEGev.event.type});
    newEv = EEGev.event(keep);
    EEGc.event = [EEGc.event(:)', newEv(:)'];
    EEGc = eeg_checkset(EEGc, 'eventconsistency');
    out = [erase(CLEANED, '.set') '_withEvents.set'];
    EEGc = pop_saveset(EEGc, 'filename', out, 'filepath', BASE);
    fprintf('copied %d S/MS/ME events into %s%s\n', nnz(keep), BASE, out);
end
