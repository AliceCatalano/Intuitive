function [expo, offs, r2] = claude_fooof_batch(f, SP, fitRange)
% FOOOF on many RAW spectra without MATLAB's Python interface: runs claude_fooof_batch.py with the venv Python (command line).
%   f  1 x nF frequency axis;  SP  nSpec x nF raw power;  fitRange [lo hi]
% Same FOOOF settings as claude_fooof_peak (width 1-12 Hz, 4 peaks, min height 0.05, threshold 2, fixed aperiodic).
    PY = '/home/acatalano/ros_env/bin/python';
    here = fileparts(mfilename('fullpath'));
    fin = [tempname '.csv'];   fout = [tempname '.csv'];
    writematrix([double(f(:)'); double(SP)], fin);
    cmd = sprintf('env -u LD_LIBRARY_PATH -u PYTHONHOME %s %s %s %s %g %g', PY, fullfile(here, 'claude_fooof_batch.py'), fin, fout, fitRange(1), fitRange(2));
    [st, msg] = system(cmd);
    if st ~= 0 || ~isfile(fout), error('FOOOF batch failed (status %d): %s', st, msg); end
    O = readmatrix(fout);   delete(fin);   delete(fout);
    expo = O(:, 1);   offs = O(:, 2);   r2 = O(:, 3);
end
