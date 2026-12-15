"""Figures for EEG_story_deck.pptx, from the saved MATLAB result files."""
import h5py, numpy as np, scipy.io as sio, warnings
from scipy import stats as st
from scipy.interpolate import griddata
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
warnings.filterwarnings('ignore')
R='/home/acatalano/Desktop/Intuitive/'; D=R+'DataStructures/'; OUT=D+'Figures_story/'
BLUE,RED,GREY='#2f5fa8','#d9541e','#9aa5b1'
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.grid':True,'grid.alpha':0.25,'font.size':13})
def load(p):
    f=h5py.File(p); M=np.array(f['Mod_all']).T
    return M,[''.join(map(chr,f[r][()].ravel())) for r in f['subjects'][()].ravel()]
E2,_=load(R+'IE_Task/Task2/ERD_ERS_Modulation_Task2_ROI_bands.mat'); IR,subs=load(D+'ERD_ERS_Modulation_IR_ROI_bands_avgref.mat')
# 1 experts
fig,ax=plt.subplots(2,2,figsize=(13,7.6),gridspec_kw={'width_ratios':[1,2.6]},sharey='row')
for r,(nm,txt) in enumerate([('Motor','Wilcoxon p = 0.38'),('Frontal','paired t p = 0.11')]):
    X=np.nanmean(E2[0,r].reshape(10,20,4),2)
    f_,l_=np.nanmean(X[:,:3],1),np.nanmean(X[:,17:],1)
    a=ax[r,0]; a.plot([0,1],np.stack([f_,l_]),color=GREY,lw=1,marker='o',ms=4); a.plot([0,1],[f_.mean(),l_.mean()],color=BLUE,lw=4,marker='o',ms=9)
    a.set_xticks([0,1]); a.set_xticklabels(['first 3','last 3']); a.set_xlim(-0.3,1.3); a.set_ylabel(f'{nm}\nbeta modulation'); a.set_title(txt,loc='left')
    mu=np.nanmean(X,0); se=np.nanstd(X,0,ddof=1)/np.sqrt((~np.isnan(X)).sum(0)); b=ax[r,1]
    b.errorbar(range(1,21),mu,se,color=BLUE,marker='o',capsize=3,lw=2); b.set_xticks(range(1,21,1)); b.tick_params(axis='x',labelsize=10); b.set_title('all 20 repetitions (mean ± SEM)',loc='left')
    for s_,e_ in [(0.5,3.5),(17.5,20.5)]: b.axvspan(s_,e_,color=BLUE,alpha=0.07)
ax[1,1].set_xlabel('repetition')
fig.tight_layout(); fig.savefig(OUT+'S1_experts_beta.png',dpi=130); plt.close()
# first/last residents (same selection as claude_Res_Modulation_FirstLast_plot.m)
P=sio.loadmat(D+'performanceStruct_IR_updated.mat',squeeze_me=True,struct_as_record=False)['GlobalData']
RS=sio.loadmat(D+'GraspERD_Times_IR.mat')['RepStatus']
perf=np.zeros((21,6,10),bool)
for g in np.atleast_1d(P):
    n=g.ID.split('_')[0]
    if n in subs:
        for S in np.atleast_1d(g.Scenarios):
            for t in np.atleast_1d(S.Trials):
                if 1<=int(t.TrialID)<=10: perf[subs.index(n),S.ScenarioID-1,int(t.TrialID)-1]=True
perf&=RS!=1
T=np.nanmean(IR[0].reshape(2,21,6,10,4),4)   # beta: roi, subj, sc, rep
F=np.full((2,21,6),np.nan); L=F.copy(); NR=np.full((21,6),np.nan)
for s in range(21):
    if subs[s]=='IR14': continue            # beta outlier (> 3 SD)
    for sc in range(6):
        reps=[t for t in range(10) if perf[s,sc,t] and not np.isnan(T[:,s,sc,t]).all()]
        if len(reps)>=2: F[:,s,sc]=T[:,s,sc,reps[0]]; L[:,s,sc]=T[:,s,sc,reps[-1]]; NR[s,sc]=perf[s,sc].sum()
fig,ax=plt.subplots(1,2,figsize=(13,5.6),sharey=True)
for r,(nm,txt) in enumerate([('Motor','repetition p = 0.57  ·  scenario p = 0.09'),('Frontal','repetition p = 0.04 (Holm 0.18)  ·  scenario p = 0.007')]):
    a=ax[r]
    for V,off,col,lab in [(F[r],-0.12,GREY,'first repetition'),(L[r],0.12,RED,'last repetition')]:
        n=(~np.isnan(V)).sum(0); a.errorbar(np.arange(1,7)+off,np.nanmean(V,0),np.nanstd(V,0,ddof=1)/np.sqrt(n),fmt='o-',color=col,lw=2.5,ms=8,capsize=4,label=lab)
    a.set_title(f'{nm}\n{txt}',loc='left'); a.set_xlabel('scenario'); a.set_xticks(range(1,7))
ax[0].set_ylabel('beta modulation (mean ± SEM)'); ax[0].legend(frameon=False)
fig.tight_layout(); fig.savefig(OUT+'S2_residents_beta.png',dpi=130); plt.close()
# too few repetitions?
x=np.nanmean(NR,1); fig,ax=plt.subplots(1,2,figsize=(13,5.4),sharey=True)
for r,nm in enumerate(['Motor','Frontal']):
    y=np.nanmean(L[r]-F[r],1); ok=~np.isnan(x)&~np.isnan(y); rho,p=st.spearmanr(x[ok],y[ok]); a=ax[r]
    a.scatter(x[ok],y[ok],s=70,color=RED,alpha=0.8); a.axhline(0,color='k',lw=1)
    a.set_title(f'{nm}: Spearman rho = {rho:.2f}, p = {p:.2f}, n = {ok.sum()}',loc='left'); a.set_xlabel('repetitions per scenario (resident average)')
    print('REPS',nm,round(float(rho),2),round(float(p),3),ok.sum(),round(float(x[ok].min()),1),round(float(x[ok].max()),1))
ax[0].set_ylabel('beta modulation, last − first')
fig.tight_layout(); fig.savefig(OUT+'S3_residents_repcount.png',dpi=130); plt.close()
# 4 scalp maps
ch=sio.loadmat(R+'IR06_EO_downS_filt.set',squeeze_me=True,struct_as_record=False)
ch=ch['EEG'].chanlocs if 'EEG' in ch else ch['chanlocs']
pos={str(c.labels):(float(c.radius)*np.sin(np.radians(float(c.theta))),float(c.radius)*np.cos(np.radians(float(c.theta)))) for c in ch}
def get(fn,root,ep,band):
    d=sio.loadmat(D+f'Task_ClusterFirstLast_{fn}.mat',squeeze_me=True,struct_as_record=False)
    o=getattr(getattr(d[root],ep),band); m=np.ravel(o.mask).astype(bool)
    ps=[float(c.prob) for k in ['posclusters','negclusters'] if k in o._fieldnames for c in np.atleast_1d(getattr(o,k)) if hasattr(c,'prob') and c.prob<0.05]
    return [str(v) for v in np.ravel(o.label)],np.ravel(o.stat).astype(float),m,ps
fig,ax=plt.subplots(2,3,figsize=(12,8.2))
for i,(grp,fn,root,ep) in enumerate([('Residents','Residents_avgref','Clusterstatistic','exit'),('Experts','Experts_N3','Results','exitERS')]):
    for j,band in enumerate(['Theta','Alpha','Beta']):
        lab,t,m,ps=get(fn,root,ep,band); xy=np.array([pos[l] for l in lab]); a=ax[i,j]
        R0=max(0.5,np.hypot(*xy.T).max())*1.04
        gx,gy=np.meshgrid(np.linspace(-R0,R0,200),np.linspace(-R0,R0,200))
        z=griddata(xy,t,(gx,gy),method='cubic'); zn=griddata(xy,t,(gx,gy),method='nearest'); z=np.where(np.isnan(z),zn,z); z[np.hypot(gx,gy)>R0]=np.nan
        im=a.imshow(z,extent=[-R0,R0,-R0,R0],origin='lower',cmap='RdBu_r',vmin=-4.5,vmax=4.5)
        a.add_patch(plt.Circle((0,0),R0,fill=False,lw=2)); a.plot([-0.06,0,0.06],[R0,R0+0.07,R0],'k',lw=2)
        a.plot(xy[~m,0],xy[~m,1],'.',color='k',ms=3); a.plot(xy[m,0],xy[m,1],'o',color='k',ms=8,mec='w')
        a.set_title(f'{band}\n'+(f'decrease, p = {min(ps):.3f}' if ps else 'no cluster'),fontweight='bold' if ps else 'normal')
        a.set_xlim(-R0*1.1,R0*1.1); a.set_ylim(-R0*1.1,R0*1.18); a.axis('off')
        if j==0: a.text(-R0*1.3,0,grp,rotation=90,va='center',ha='center',fontsize=15,fontweight='bold')
cb=fig.colorbar(im,ax=ax,shrink=0.6); cb.set_label('t value, late − early (blue = lower later)')
fig.savefig(OUT+'S4_exit_maps.png',dpi=130,bbox_inches='tight'); plt.close()
