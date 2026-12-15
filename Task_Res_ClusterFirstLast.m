% Task_Res_ClusterFirstLast.m
% RESIDENTS: cluster-based permutation test, FIRST vs LAST repetition, grasp (ERD) and exit (ERS) epochs.
% Same structure as Task_Res_ClusterBased.m (descriptives per subject -> grand average -> mean over time -> cluster test).
% Input: IR_norm_grasp.mat / IR_norm_exit.mat (Task_Res_TFR_claude.m): one normalised TFR per resident, 240 slots each,
%        slot = (scenario-1)*40 + (rep-1)*4 + point, empty slots are NaN.
% FIRST and LAST are taken INSIDE EACH SCENARIO: first and last repetition with data of that scenario, all its suture points.
% One cluster test per scenario, band and epoch. A resident needs at least 2 repetitions with data in the scenario.

clear, close all
restoredefaultpath;
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106';
ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0';
eeglab nogui;

base_path = '/home/acatalano/Desktop/Intuitive/IR_Task/ERDS_avgref';
out_file  = '/home/acatalano/Desktop/Intuitive/DataStructures/Task_ClusterFirstLast_Residents_avgref_perScenario.mat';
fig_dir   = '/home/acatalano/Desktop/Intuitive/DataStructures/Figures_IR_ClusterFirstLast_avgref_perScenario';
if ~exist(fig_dir, 'dir'), mkdir(fig_dir); end

bands       = {'Theta', 'Alpha', 'Beta', 'Gamma'};
freq_ranges = [4 8; 8 15; 15 25; 25 35];
nSc         = 6;

epochs     = {'grasp', 'exit'};
latency    = [-0.5 1.0; -2.0 0.0];   % ERD window (grasp-locked) | ERS window (exit-locked)

EEG = pop_loadset('filename', 'IR06_EO_downS_filt.set', 'filepath', '/home/acatalano/Desktop/Intuitive/');
Clusterstatistic = struct();

for e = 1:length(epochs)
    load(fullfile(base_path, ['IR_norm_' epochs{e} '.mat']));     % IR_norm_grasp / IR_norm_exit, subjects
    TFR_allSubj = eval(['IR_norm_' epochs{e}]);
    nSubj = length(TFR_allSubj);
    elec  = TFR_allSubj{1}.elec;

    first_rep = cell(nSubj,nSc);
    last_rep  = cell(nSubj,nSc);
    for i = 1:nSubj
        tf_sngl_subj = TFR_allSubj{i};

        % slots with data -> repetitions (4 slots each) with data
        hasData = any(~isnan(tf_sngl_subj.powspctrm(:,:,:)), [2 3]);        % [240 x 1]
        hasRep  = any(reshape(hasData, 4, []), 1);                          % [1 x 60]

        for sc = 1:nSc
            repData = find(hasRep((sc-1)*10 + (1:10))) + (sc-1)*10;         % repetitions of this scenario
            if numel(repData) < 2
                fprintf('%s: S%d left out (less than 2 repetitions with data)\n', subjects{i}, sc);
                continue
            end
            firstSlots = (repData(1)-1)*4 + (1:4);
            lastSlots  = (repData(end)-1)*4 + (1:4);
            firstSlots = firstSlots(hasData(firstSlots));                   % only the suture points with data
            lastSlots  = lastSlots(hasData(lastSlots));
            fprintf('%s: S%d first = R%d (%d points) | last = R%d (%d points)\n', subjects{i}, sc, ...
                repData(1)-(sc-1)*10, numel(firstSlots), repData(end)-(sc-1)*10, numel(lastSlots));

            cfg = [];
            cfg.variance      = 'no';
            cfg.jackknife     = 'no';
            cfg.keeptrials    = 'no';
            cfg.channel       = 'all';
            cfg.trials        = firstSlots;          % first repetition
            cfg.frequency     = 'all';
            cfg.latency       = latency(e,:);
            first_rep{i,sc} = ft_freqdescriptives(cfg, tf_sngl_subj);
            cfg.trials        = lastSlots;           % last repetition
            last_rep{i,sc}  = ft_freqdescriptives(cfg, tf_sngl_subj);
        end
    end
    clear TFR_allSubj tf_sngl_subj
    eval(['clear IR_norm_' epochs{e}]);

    fig = figure('Name', epochs{e}, 'Position', [50 50 1800 1100]);

    for sc = 1:nSc
        keep = ~cellfun(@isempty, first_rep(:,sc));      % residents with this scenario
        subj = sum(keep);

        cfg1 = [];
        cfg1.keepindividual = 'yes';
        GA_first = ft_freqgrandaverage(cfg1, first_rep{keep,sc});
        GA_first.elec = elec;
        GA_last  = ft_freqgrandaverage(cfg1, last_rep{keep,sc});
        GA_last.elec = elec;

        % mean over the time window
        GA_first_notime = GA_first;
        GA_last_notime  = GA_last;
        GA_first_notime.dimord = 'subj_chan_freq';
        GA_last_notime.dimord  = 'subj_chan_freq';
        GA_first_notime.powspctrm = mean(GA_first.powspctrm, 4, 'omitnan');
        GA_last_notime.powspctrm  = mean(GA_last.powspctrm, 4, 'omitnan');
        GA_first_notime = rmfield(GA_first_notime, 'time');
        GA_last_notime  = rmfield(GA_last_notime, 'time');

        %% cluster-based permutation test, one per band
        for b = 1:length(bands)
            cfg = [];
            cfg.channel          = 'EEG';
            cfg.frequency        = [freq_ranges(b,1) freq_ranges(b,2)];
            cfg.avgoverfreq      = 'yes';
            cfg.method           = 'montecarlo';
            cfg.statistic        = 'ft_statfun_depsamplesT';  % paired t-test
            cfg.correctm         = 'cluster';
            cfg.clusteralpha     = 0.05;
            cfg.clusterstatistic = 'maxsum';
            cfg.minnbchan        = 2;
            cfg.tail             = 0;
            cfg.clustertail      = 0;
            cfg.alpha            = 0.05;
            cfg.numrandomization = 1000;      % number of permutations

            cfg_neighb = [];
            cfg_neighb.method        = 'distance';
            cfg_neighb.neighbourdist = 1;     % electrodes on a unit sphere: 5-10 neighbours per channel (mean 8)
            cfg.neighbours       = ft_prepare_neighbours(cfg_neighb, GA_first_notime);

            design = zeros(2,2*subj);
            design(1,:)             = [1:subj 1:subj];
            design(2,1:subj)        = 1;
            design(2,subj+1:2*subj) = 2;

            cfg.design   = design;
            cfg.uvar     = 1;
            cfg.ivar     = 2;

            stat = ft_freqstatistics(cfg, GA_last_notime, GA_first_notime);   % last - first
            Clusterstatistic.(epochs{e}).(sprintf('Sc%d', sc)).(bands{b}) = stat;

            % channels of the SIGNIFICANT clusters only (p < 0.05)
            el = [];
            if isfield(stat, 'posclusters') && ~isempty(stat.posclusters)
                for k = find([stat.posclusters.prob] < cfg.alpha)
                    el = [el; find(stat.posclusterslabelmat == k)];
                    fprintf('  %s S%d %s: positive cluster p = %.3f\n', epochs{e}, sc, bands{b}, stat.posclusters(k).prob);
                end
            end
            if isfield(stat, 'negclusters') && ~isempty(stat.negclusters)
                for k = find([stat.negclusters.prob] < cfg.alpha)
                    el = [el; find(stat.negclusterslabelmat == k)];
                    fprintf('  %s S%d %s: negative cluster p = %.3f\n', epochs{e}, sc, bands{b}, stat.negclusters(k).prob);
                end
            end

            figure(fig);
            subplot(length(bands), nSc, (b-1)*nSc + sc);
            topoplot(stat.stat, EEG.chanlocs, 'gridscale', 100, 'headrad', 0.61, 'electrodes', 'off', 'maplimits', [-5 5], 'emarker2', {el, 'o', [0 0 0], 5, 1});
            colorbar;
            pp = 1;                                      % smallest cluster p, 1 = no cluster formed
            if isfield(stat, 'posclusters') && ~isempty(stat.posclusters)
                pp = min([pp stat.posclusters.prob]);
            end
            if isfield(stat, 'negclusters') && ~isempty(stat.negclusters)
                pp = min([pp stat.negclusters.prob]);
            end
            if pp == 1
                ptxt = 'no cluster';
            else
                ptxt = sprintf('smallest cluster p = %.3f', pp);
            end
            title({sprintf('S%d | %s | N = %d', sc, bands{b}, subj), [ptxt ' (one-sided per tail)']}, 'FontSize', 9);
        end
    end

    ax = findobj(fig, 'Type', 'axes');         % leave room at the top for the main title
    for k = 1:numel(ax)
        p = get(ax(k), 'Position');
        set(ax(k), 'Position', [p(1) p(2) * 0.92 p(3) p(4) * 0.88]);
    end
    sgtitle({sprintf('%s | last vs first repetition inside each scenario', epochs{e}), ...
        'black dots = channels of a cluster with p < 0.05 (one-sided per tail, p not doubled)'}, 'FontSize', 12);
    exportgraphics(fig, fullfile(fig_dir, sprintf('IR_ClusterFirstLast_%s_perScenario_avgref.png', epochs{e})), 'Resolution', 300);
end

save(out_file, 'Clusterstatistic', 'subjects', 'bands', 'freq_ranges', 'latency');
