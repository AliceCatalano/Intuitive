clear; close all;
restoredefaultpath;
addpath '/home/acatalano/Documents/MATLAB/fieldtrip-20250106'; ft_defaults;
addpath '/home/acatalano/Matlab/eeglab_current/eeglab2026.0.0'; eeglab nogui;

D='/home/acatalano/Desktop/Intuitive/DataStructures/';
OUT=[D 'Figures_claude_figs/'];          % PNGs are saved here (created if missing)
if ~exist(OUT,'dir'), mkdir(OUT); end
E1 = load('/home/acatalano/Desktop/Intuitive/IE_Task/Modulation_Experts.mat');
E2=load('/home/acatalano/Desktop/Intuitive/IE_Task/Task2/ERD_ERS_Modulation_Task2_ROI_bands.mat');
% ORIGINAL: R=load([D 'ERD_ERS_Modulation_IR_ROI_bands.mat']);
R=load([D 'ERD_ERS_Modulation_IR_ROI_bands_avgref.mat']);
% ORIGINAL: F=load([D 'Task_FOOOF_Residents.mat']);
F=load([D 'Task_FOOOF_Residents_avgref.mat']);
% ORIGINAL: C=load([D 'Task_ClusterFirstLast_Residents.mat']);
C=load([D 'Task_ClusterFirstLast_Residents_avgref.mat']);      % Clusterstatistic.(grasp|exit).(Theta|Alpha|Beta|Gamma)

[E2, ~] = claude_drop_outliers(E2, 'experts T2');   [R, ~] = claude_drop_outliers(R, 'residents', R.subjects);   % > 3 SD from the group mean, same rule everywhere
rn=E2.roi_names; cE=[0.15 0.35 0.7]; cR=[0.85 0.4 0.1];
NS=6;NR=10;NP=4;
mk=@() figure('Visible','on','Position',[50 50 1400 700],'Color','w');
sv=@(f,n) print(f,[OUT n],'-dpng','-r110');

% (Fig 1, Fig 1b and Fig 2b were removed: they put experts and residents on the same axes / bars. The two groups perform
%  different tasks, so they are not compared directly. Fig 2 below keeps every group on its own panels.)

%% Fig 2: ERS beta / modulation beta, left motor. Every group on its OWN panels (no direct expert-vs-resident overlay)
%   columns: 1 experts Task 2 per repetition | 2 residents per scenario | 3 experts Task 1 per scenario
%            4 residents per suture point    | 5 experts Task 2 per suture point        (rows: ERS, modulation)
f = mk();
ee = squeeze(E2.ERS_all(1, 1, :, :));
em = squeeze(E2.Mod_all(1, 1, :, :));
ex = @(A) squeeze(mean(reshape(A, 10,  4,  20), 2, 'omitnan')); % experts T2: subj x rep
rs = squeeze(R.ERS_all(1, 1, :, :));
rm = squeeze(R.Mod_all(1, 1, :, :));
sc = @(A) squeeze(mean(mean(reshape(A, 21, 4, 10, 6), 2, 'omitnan'), 3, 'omitnan')); % residents: subj x scenario
pt = @(A) squeeze(mean(mean(reshape(A, 21, 4, 10, 6), 3, 'omitnan'), 4, 'omitnan')); % residents: subj x point
sem = @(A) std(A, 0, 1, 'omitnan')./sqrt(sum(~isnan(A), 1));
% Experts TASK 1 (6 scenarios done once, 4 points each = 24 slots; slot = (scenario-1)*4 + point)
T1 = load('/home/acatalano/Desktop/Intuitive/IE_Task/IE_sixRep_behav/EEG/ERD_ERS_Modulation_Task1_ROI_bands.mat');
t1 = @(A) squeeze(mean(reshape(A, 10, 4, 6), 2, 'omitnan'));   % experts T1: subj x scenario
[T1, ~] = claude_drop_outliers(T1, 'experts T1');
t1s = squeeze(T1.ERS_all(1, 1, :, :));  t1m = squeeze(T1.Mod_all(1, 1, :, :));
pe = @(A) squeeze(mean(reshape(A, 10, 4, 20), 3, 'omitnan'));  % experts T2: subj x point
rowLab = {'ERS', 'Modulation'};
for m = 1:2
    if m == 1, dE2 = ee; dR = rs; dT1 = t1s; else, dE2 = em; dR = rm; dT1 = t1m; end
    k0 = (m-1)*5;
    subplot(2, 5, k0+1); errorbar(1:20, mean(ex(dE2), 1, 'omitnan'), sem(ex(dE2)), '-o', 'Color', cE, 'LineWidth', 1.4);
    title(sprintf('Experts T2: %s beta, left motor, per repetition', rowLab{m}), 'FontSize', 8); xlabel('Repetition'); ylabel(rowLab{m}); grid on;
    subplot(2, 5, k0+2); errorbar(1:6, mean(sc(dR), 1, 'omitnan'), sem(sc(dR)), '-o', 'Color', cR, 'LineWidth', 1.4);
    title(sprintf('Residents: %s beta, per scenario', rowLab{m}), 'FontSize', 8); xlabel('Scenario'); xticks(1:6); grid on;
    subplot(2, 5, k0+3); errorbar(1:6, mean(t1(dT1), 1, 'omitnan'), sem(t1(dT1)), '-s', 'Color', cE, 'LineWidth', 1.4);
    title(sprintf('Experts T1: %s beta, per scenario', rowLab{m}), 'FontSize', 8); xlabel('Scenario'); xticks(1:6); grid on;
    subplot(2, 5, k0+4); errorbar(1:4, mean(pt(dR), 1, 'omitnan'), sem(pt(dR)), '-o', 'Color', cR, 'LineWidth', 1.4);
    title(sprintf('Residents: %s beta, per suture point', rowLab{m}), 'FontSize', 8); xlabel('Suture point'); xticks(1:4); grid on;
    subplot(2, 5, k0+5); errorbar(1:4, mean(pe(dE2), 1, 'omitnan'), sem(pe(dE2)), '-s', 'Color', cE, 'LineWidth', 1.4);
    title(sprintf('Experts T2: %s beta, per suture point', rowLab{m}), 'FontSize', 8); xlabel('Suture point'); xticks(1:4); grid on;
end
sgtitle('Learning and within-suture behaviour, left motor ROI, beta (mean +- SEM over subjects; every group on its own panels)');
claude_same_ylim(f);   % one y range for every panel of the figure
sv(f,'fig2_learning.png');

%% Fig 3: resident mean spectra successful vs not, Grasp and Exit
f = mk(); gc = {[0.1 0.5 0.2],[0.8 0.2 0.2]}; freq=F.freq;
[pp,rr,ss]=ndgrid(1:NP,1:NR,1:NS); slotSc=ss(:)'; slotRp=rr(:)';
succ=nan(21,240); for s=1:21, for k=1:240, succ(s,k)=F.Success(s,slotSc(k),slotRp(k)); end,end
SP={F.Spec_grasp,F.Spec_exit}; el={'Grasp','Exit'};
for e=1:2, for r=1:4
  subplot(2,4,(e-1)*4+r); hold on;
  for g=1:2
    sm=nan(21,numel(freq));
    for s=1:21, sel=succ(s,:)==(g==1); sp=squeeze(SP{e}(s,r,sel,:)); if ~isempty(sp)&&any(~isnan(sp(:))), sm(s,:)=mean(log10(sp),1,'omitnan'); end, end
    mu=mean(sm,1,'omitnan'); se=std(sm,0,1,'omitnan')./sqrt(sum(~isnan(sm(:,1))));
    fill([freq fliplr(freq)],[mu+se fliplr(mu-se)],gc{g},'FaceAlpha',0.2,'EdgeColor','none','HandleVisibility','off'); plot(freq,mu,'Color',gc{g},'LineWidth',1.6);
  end
  xlim([4 35]); grid on; title(sprintf('%s | %s',el{e},rn{r})); xlabel('Hz'); ylabel('log10 power');
  if r==1&&e==1, legend({'Successful (PS>=75)','Not successful'},'Location','southwest'); end
end,end
sgtitle('Residents: mean spectrum, successful vs not successful repetitions (shading = SEM over subjects)');
sv(f,'fig3_spectra.png'); close(f);

%% Fig 4: dominant / alpha / beta peak frequency distribution, residents
f=mk(); 
for e=1:2, FD={F.FOOOF_grasp,F.FOOOF_exit}; 
  for r=1:4
    subplot(2,4,(e-1)*4+r); v=squeeze(FD{e}.dom_cf(:,r,:)); r2=squeeze(FD{e}.r_squared(:,r,:));
    histogram(v(~isnan(v)),4:1:35,'FaceColor',cR); xlabel('Dominant peak frequency (Hz)'); ylabel('# slots'); grid on; title(sprintf('%s | %s',el{e},rn{r}));
  end
end
sgtitle('Residents: distribution of the dominant FOOOF peak frequency (two humps: alpha and beta)');
sv(f,'fig4_peakhist.png'); close(f);

%% Fig 5: cluster topographies (last - first), residents
EEG=pop_loadset('filename','IR06_EO_downS_filt.set','filepath','/home/acatalano/Desktop/Intuitive/');
f=figure('Visible','off','Position',[50 50 1800 800],'Color','w');
% ORIGINAL: only {'graspERD','Alpha'},{'exitERS','Theta'},{'exitERS','Alpha'} (significant in the old analysis), negative clusters only
cl={}; for ep={'grasp','exit'}, for bd=C.bands, cl{end+1}={ep{1},bd{1}}; end, end %#ok<SAGROW>
for i=1:numel(cl)
  s=C.Clusterstatistic.(cl{i}{1}).(cl{i}{2}); el_=[];
  if isfield(s,'posclusters') && ~isempty(s.posclusters), for k=find([s.posclusters.prob]<0.05), el_=[el_; find(s.posclusterslabelmat==k)]; end, end
  if isfield(s,'negclusters') && ~isempty(s.negclusters), for k=find([s.negclusters.prob]<0.05), el_=[el_; find(s.negclusterslabelmat==k)]; end, end
  subplot(2,numel(C.bands),i); topoplot(s.stat,EEG.chanlocs,'gridscale',100,'headrad',0.61,'electrodes','off','maplimits',[-5 5],'emarker2',{el_,'o',[0 0 0],5,1});
  colorbar; title(sprintf('%s | %s',cl{i}{1},cl{i}{2}));
end
sgtitle('Residents: t-map of last minus first repetition (black dots = channels of the significant cluster)');
sv(f,'fig5_clusters.png'); close(f);

%% Fig 6: EXPERTS - aperiodic-corrected spectrum ("log power - 1/f"), where are the peaks
% Same code as FIGURE 2 of Task2_fooof.m. One line per expert = mean over the slots of
% log10(power) minus its straight-line fit in log-log (the 1/f part); triangle = peak.
% Top row: Exit epoch (-2..0 s), bottom row: Grasp epoch (-0.5..1 s). Solid = alpha peak (8-15 Hz), dashed = other.
% NOTE: loads two big files (about 1.7 GB), it takes a while.
bpE = '/home/acatalano/Desktop/Intuitive/IE_Task/Task2/';
load([bpE 'Task2exit_ps_allExp_struct.mat']);      % Task2_exit_allExp  (fourierspctrm)
load([bpE 'Task2grasp_ps_allExp_struct.mat']);     % Task2_grasp_allExp
subjE = E2.subjects;  nSubjE = numel(subjE);  NUM_SLOTS_E = 80;
ROIch = {[15 20 10],[13 19 9],[29 30 31],[4 5 6]};   % MotorLeft, MotorRight, Visual, Frontal (reference montage)
freq_axis = Task2_exit_allExp{1}.freq;  freq_axis_even = linspace(freq_axis(1),freq_axis(end),length(freq_axis));
tE = Task2_exit_allExp{1}.time;  tG = Task2_grasp_allExp{1}.time;
winE = {find(tE>=-2.0,1,'first'):find(tE<=0.0,1,'last'), find(tG>=-0.5,1,'first'):find(tG<=1.0,1,'last')};
TFe = {Task2_exit_allExp, Task2_grasp_allExp};  epN = {'Exit','Grasp'};
colE = lines(nSubjE);
f = figure('Visible','on','Position',[50 50 1400 700],'Color','w');
for e = 1:2
  for r = 1:4
    subplot(2,4,(e-1)*4+r); hold on;
    for s = 1:nSubjE
      specs = nan(NUM_SLOTS_E,length(freq_axis_even));
      for slot = 1:NUM_SLOTS_E
        pow_s = squeeze(mean(abs(TFe{e}{s}.fourierspctrm(slot,ROIch{r},:,:)).^2,2,'omitnan'));
        spec_s = mean(pow_s(:,winE{e}),2,'omitnan')';
        if any(spec_s<=0)||any(isnan(spec_s)), continue; end
        spec_even = interp1(freq_axis,spec_s,freq_axis_even,'linear');
        log_f = log10(freq_axis_even(:)); log_s = log10(spec_even(:));
        valid = ~isnan(log_s)&~isinf(log_s); if sum(valid)<5, continue; end
        p = polyfit(log_f(valid),log_s(valid),1);
        specs(slot,:) = log_s' - polyval(p,log_f)';
      end
      mean_spec = mean(specs,1,'omitnan'); if all(isnan(mean_spec)), continue; end
      [~,pk] = max(mean_spec); ls = '-'; if e==1 && ~(freq_axis_even(pk)>=8&&freq_axis_even(pk)<15), ls = '--'; end
      plot(freq_axis_even,mean_spec,ls,'Color',[colE(s,:) 0.85],'LineWidth',1.5);
      scatter(freq_axis_even(pk),mean_spec(pk),60,colE(s,:),'v','filled');
    end
    xline(8,'k:'); xline(15,'k:'); xline(25,'k:'); yline(0,'k--','LineWidth',0.8);
    xlabel('Hz'); ylabel('Log power - 1/f'); grid on; xlim([freq_axis_even(1) freq_axis_even(end)]);
    title(sprintf('%s | %s',rn{r},epN{e}),'Interpreter','none');
  end
end
sgtitle('EXPERTS: aperiodic-corrected spectrum (one line per expert) - triangle = peak; Exit row: solid = alpha peak, dashed = other');
sv(f,'fig6_spectraCorrected_experts.png'); clear Task2_exit_allExp Task2_grasp_allExp TFe;

%% Fig 7: RESIDENTS - same plot (spectra stored by Task_Res_FOOOF.m, already averaged over ROI channels and window)
freqR = F.freq(:)'; freqR_even = linspace(freqR(1),freqR(end),numel(freqR));
nSubjR = numel(F.subjects); colR = turbo(nSubjR); SPr = {F.Spec_exit, F.Spec_grasp};
f = figure('Visible','on','Position',[50 50 1400 700],'Color','w');
for e = 1:2
  for r = 1:4
    subplot(2,4,(e-1)*4+r); hold on; nPl = 0;
    for s = 1:nSubjR
      specs = nan(size(F.Spec_grasp,3),numel(freqR_even));
      for slot = 1:size(F.Spec_grasp,3)
        spec_s = squeeze(SPr{e}(s,r,slot,:))';
        if any(spec_s<=0)||any(isnan(spec_s)), continue; end
        spec_even = interp1(freqR,spec_s,freqR_even,'linear');
        log_f = log10(freqR_even(:)); log_s = log10(spec_even(:));
        valid = ~isnan(log_s)&~isinf(log_s); if sum(valid)<5, continue; end
        p = polyfit(log_f(valid),log_s(valid),1);
        specs(slot,:) = log_s' - polyval(p,log_f)';
      end
      mean_spec = mean(specs,1,'omitnan'); if all(isnan(mean_spec)), continue; end
      [~,pk] = max(mean_spec); ls = '-'; if e==1 && ~(freqR_even(pk)>=8&&freqR_even(pk)<15), ls = '--'; end
      plot(freqR_even,mean_spec,ls,'Color',[colR(s,:) 0.85],'LineWidth',1.2);
      scatter(freqR_even(pk),mean_spec(pk),60,colR(s,:),'v','filled'); nPl = nPl+1;
    end
    xline(8,'k:'); xline(15,'k:'); xline(25,'k:'); yline(0,'k--','LineWidth',0.8);
    xlabel('Hz'); ylabel('Log power - 1/f'); grid on; xlim([freqR_even(1) freqR_even(end)]);
    title(sprintf('%s | %s (n=%d)',rn{r},epN{e},nPl),'Interpreter','none');
  end
end
sgtitle('RESIDENTS: aperiodic-corrected spectrum (one line per resident) - triangle = peak; Exit row: solid = alpha peak, dashed = other');
sv(f,'fig7_spectraCorrected_residents.png');
disp('done');
