"""Publication plots; all numerical estimates read from full-precision aggregate tables."""
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator
R=Path(__file__).parent; I=R/'inputs'; F=R/'figures';F.mkdir(exist_ok=True)
def read(n):return pd.read_csv(I/(n+'.csv'))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10.5,'axes.spines.top':False,'axes.spines.right':False,'axes.labelsize':10.5,'xtick.labelsize':10,'ytick.labelsize':10,'legend.fontsize':9.5,'pdf.fonttype':42,'svg.fonttype':'none'})
blue='#214c73'; ochre='#b07132'; gray='#9099a1'; dark='#34444f'; pale='#c8cdd1'
M=read('table_historical').set_index('item'); A=read('archive_annual_all').query('design == "archive"').sort_values('year'); P=read('province_all'); PA=read('province_annual'); Q=read('paired_metrics_annual'); QM=read('paired_metrics'); FS=read('fixed_support_province'); G=read('gallup_reconciled')
labels={'happy':'Not very/not at all happy','very_happy':'Below very happy','not_at_all_happy':'Not at all happy','fear_demonstration':'Fear of demonstrations','fear_voting':'Fear of voting','fear_public_office':'Fear of running for office','frequent_fear':'Frequent personal/family fear','fear_travel':'Fear of travel','low_local_influence':'Little/no local influence','unsafe_public_expression':'Unsafe public expression (retrospective)','family_victimization':'Respondent/family victimization','wrong_direction':'Wrong national direction','finances_worse':'Worsening finances','jobs_worse':'Worsening job opportunities','would_emigrate':'Willingness to emigrate*'}
items=['happy','very_happy','not_at_all_happy','fear_demonstration','fear_voting','fear_public_office','frequent_fear','fear_travel','low_local_influence','unsafe_public_expression','family_victimization','wrong_direction','finances_worse','jobs_worse','would_emigrate']
def save(fig,n):
 for ext in ['png','pdf','svg']:fig.savefig(F/f'{n}.{ext}',dpi=320,bbox_inches='tight',pad_inches=.08,facecolor='white')
 plt.close(fig)
def xlabel(ax):ax.set_xticks(range(2014,2020),[str(y)[2:] for y in range(2014,2020)]);ax.set_xlabel('Survey year (20xx)')
def err(ax,x,v,l,h,**kw):ax.errorbar(x,v,yerr=np.vstack([np.asarray(v)-np.asarray(l),np.asarray(h)-np.asarray(v)]),**kw)
def legend(fig,handles):fig.legend(handles=handles,loc='lower center',ncol=len(handles),frameon=False,bbox_to_anchor=(.5,-.015))
sexhandles=[Line2D([0],[0],color=blue,marker='o',label='Men'),Line2D([0],[0],color=ochre,marker='s',label='Women')]
unc=[Line2D([0],[0],color=blue,marker='o',label='Archived-cluster interval'),Line2D([0],[0],color=gray,lw=2,label='Province-block interval')]
# F1: levels, common scale, separate panels avoid legend collision.
fig,axs=plt.subplots(3,2,figsize=(7.1,6.6),sharex=True,sharey=True);fig.subplots_adjust(left=.11,right=.98,top=.93,bottom=.15,wspace=.19,hspace=.46)
for i,(ax,item,title) in enumerate(zip(axs.flat,['happy','very_happy','fear_demonstration','fear_voting','fear_public_office','frequent_fear'],['A. Very or somewhat happy','B. Very happy','C. Fear of demonstrations','D. Fear of voting','E. Fear of running for office','F. Frequent personal/family fear'])):
 z=A[A.item.eq(item)];
 for s,c,m in [('male',blue,'o'),('female',ochre,'s')]:ax.plot(z.year,z[s]*100,marker=m,color=c,lw=1.6,ms=4.5)
 ax.set_title(title,loc='left',fontweight='bold',fontsize=11);ax.set_ylim(0,100);ax.set_yticks([0,25,50,75,100]);ax.grid(axis='y',alpha=.18);ax.set_xticks(range(2014,2020),[str(y)[2:] for y in range(2014,2020)]);ax.tick_params(labelbottom=True)
 if i%2==0:ax.set_ylabel('Valid responses (%)')
 if i>=4:ax.set_xlabel('Survey year (20xx)')
legend(fig,sexhandles);save(fig,'annual')
# F2: annual gaps, both uncertainty conventions.
fig,axs=plt.subplots(3,2,figsize=(7.1,6.6),sharex=True,sharey=True);fig.subplots_adjust(left=.12,right=.98,top=.92,bottom=.15,wspace=.18,hspace=.46)
for i,(ax,item,title) in enumerate(zip(axs.flat,['happy','fear_demonstration','fear_voting','fear_public_office','frequent_fear'],['A. Unhappiness','B. Demonstration fear','C. Voting fear','D. Fear of running for office','E. Frequent personal/family fear'])):
 z=A[A.item.eq(item)].merge(PA[PA.item.eq(item)][['year','raw_lo','raw_hi']],on='year');sign=-1 if item=='happy' else 1;v=z.gap*sign*100;lo=np.minimum(sign*z.raw_lo,sign*z.raw_hi)*100;hi=np.maximum(sign*z.raw_lo,sign*z.raw_hi)*100
 err(ax,z.year,v,lo,hi,fmt='none',ecolor=gray,lw=2,capsize=2,alpha=.75);err(ax,z.year,v,v-196*z.jk_se,v+196*z.jk_se,fmt='o-',color=blue,ms=4,lw=1.3,capsize=2);ax.axhline(0,color=dark,ls='--',lw=.8);ax.set_title(title,loc='left',fontweight='bold',fontsize=10.5);ax.grid(axis='y',alpha=.15);ax.set_xticks(range(2014,2020),[str(y)[2:] for y in range(2014,2020)]);ax.tick_params(labelbottom=True)
 if i%2==0:ax.set_ylabel('Female − male (pp)')
 if i>=4:ax.set_xlabel('Survey year (20xx)')
axs.flat[-1].set_visible(False);legend(fig,unc);save(fig,'annual_gaps')
# F3: fixed support decomposition with direct paired increment.
fig,ax=plt.subplots(figsize=(7.1,2.8),layout='constrained');stages=['full_raw','supported_raw','demographics','education'];z=FS.set_index('stage').loc[stages];yy=np.arange(4);v=z.estimate*100;ax.errorbar(v,yy,xerr=np.vstack([v-z.lo*100,z.hi*100-v]),fmt='o',ms=6,color=blue,ecolor=gray,capsize=3,lw=1.7);ax.plot(v,yy,color=blue,lw=1,alpha=.55);ax.set_yticks(yy,[f'{a}  ({b:+.2f})' for a,b in zip(['Full sample, raw','Supported sample, raw','Demographic standardization','+ Education standardization'],v)]);ax.set_ylim(3.35,-.35);ax.axvline(0,color=dark,ls='--',lw=.9);ax.grid(axis='x',alpha=.2);ax.set_xlim(-5,3.8);ax.set_xlabel('Female − male general happiness (pp)');
s=FS.set_index('stage').loc['education_increment'];ax.set_title(f'Education increment: {s.estimate*100:+.2f} pp ({s.lo*100:+.2f}, {s.hi*100:+.2f})',fontsize=10.5,loc='left');save(fig,'fixed')
# F4: complete forest, adverse-oriented happiness only; migration deliberately marked preference.
fig,axs=plt.subplots(1,2,figsize=(7.4,6.5),sharey=True,sharex=True);fig.subplots_adjust(left=.37,right=.98,top=.93,bottom=.16,wspace=.12);yy=np.arange(len(items));sign=np.array([-1 if x in ['happy','very_happy'] else 1 for x in items]);z=M.loc[items]
for ax,mode,title,k,lo,hi in [(axs[0],'raw','A. Unstandardized','gap','lo','hi'),(axs[1],'standardized','B. Composition-standardized','std_gap','std_lo','std_hi')]:
 p=P[P['mode'].eq(mode)].set_index('item').loc[items];v=z[k].to_numpy()*sign*100;l=np.minimum(p.lo*sign,p.hi*sign)*100;h=np.maximum(p.lo*sign,p.hi*sign)*100;al=np.minimum(z[lo]*sign,z[hi]*sign)*100;ah=np.maximum(z[lo]*sign,z[hi]*sign)*100
 for j in [2,6,11,13]:ax.axhline(j+.5,color='#e7eaec',lw=.7,zorder=0)
 ax.hlines(yy,l,h,color=gray,lw=2.2);ax.hlines(yy,al,ah,color=blue,lw=2.0);ax.scatter(v,yy,color=blue,s=21,zorder=3);ax.axvline(0,color=dark,ls='--',lw=.8);ax.set_xlim(-10,18);ax.set_xticks([-10,0,10]);ax.grid(axis='x',alpha=.13);ax.set_title(title,fontsize=10.3,loc='left',fontweight='bold');ax.set_xlabel('Difference (pp)')
axs[0].set_yticks(yy,[labels[x] for x in items],fontsize=9.6);axs[0].invert_yaxis();axs[1].tick_params(labelleft=False);legend(fig,unc);save(fig,'forest')
# F5: paired annual contrasts + separate pooled sensitivity point; same y scale.
fig,axs=plt.subplots(3,2,figsize=(7.1,6.8),sharey=True,sharex=True);fig.subplots_adjust(left=.12,right=.98,top=.92,bottom=.16,wspace=.18,hspace=.46)
for i,(ax,item,title) in enumerate(zip(axs.flat,['demonstration','voting','public_office','personal_fear','financial_decline'],['A. Demonstration fear','B. Voting fear','C. Fear of running for office','D. Frequent personal/family fear','E. Financial deterioration'])):
 q=Q[(Q.item==item)&(Q.metric=='rd')].sort_values('year');p=QM[(QM.item==item)&(QM.metric=='rd')].iloc[0];err(ax,q.year,q.estimate*100,q.province_lo*100,q.province_hi*100,fmt='none',ecolor=gray,lw=2,capsize=2);err(ax,q.year,q.estimate*100,q.archive_lo*100,q.archive_hi*100,fmt='o-',color=blue,lw=1.2,ms=4,capsize=2);ax.axvline(2019.65,color=pale,lw=.8);err(ax,[2020.25],[p.estimate*100],[p.lo*100],[p.hi*100],fmt='D',color=ochre,ms=5,capsize=2,lw=1.8);ax.axhline(0,color=dark,ls='--',lw=.8);ax.set_title(title,fontsize=10.3,loc='left',fontweight='bold');ax.set_xticks([2014,2015,2016,2017,2018,2019,2020.25],['14','15','16','17','18','19','Mean']);ax.tick_params(labelbottom=True);ax.grid(axis='y',alpha=.16)
 if i%2==0:ax.set_ylabel('Difference of gaps (pp)')
 if i>=4:ax.set_xlabel('Wave / equal-wave mean')
axs.flat[-1].set_visible(False);legend(fig,unc+[Line2D([0],[0],color=ochre,marker='D',label='Period mean, province interval')]);save(fig,'paired')
# F6: full ladder, direct gap, separate interaction-change uncertainty.
fig,axs=plt.subplots(2,2,figsize=(7.1,5.65),layout='constrained');fig.get_layout_engine().set(w_pad=.06,h_pad=.08,wspace=.10,hspace=.12)
for i,(ax,o,title) in enumerate(zip(axs[0],['LS','hope'],['A. Current life evaluation','B. Future life evaluation'])):
 z=G[G.outcome.eq(o)];xx=np.array([2018.5,2021,2022,2023])[:len(z)]
 for sex,c,m in [('male',blue,'o'),('female',ochre,'s')]:
  ax.plot(xx[:3],z[sex].iloc[:3],color=c,marker=m,lw=1.6,ms=4,label=sex.title());ax.hlines(z[sex].iloc[0],2018,2019,color=c,lw=1.4)
  if len(z)>3:ax.scatter(xx[3],z[sex].iloc[3],marker=m,facecolors='white',edgecolors=c,s=35,zorder=3)
 ax.set_title(title,fontsize=10.5,loc='left',fontweight='bold');ax.set_ylim(0,10);ax.set_yticks(np.arange(0,11,2));ax.set_xticks([2018.5,2021,2022,2023],['18–19','21','22','23']);ax.grid(axis='y',alpha=.15);ax.legend(loc='upper right',frameon=False,fontsize=9)
axs[0,0].set_ylabel('Life evaluation (0–10)')
ax=axs[1,0]
for o,c,m,lab in [('LS',blue,'o','Current'),('hope',ochre,'s','Future')]:
 z=G[G.outcome.eq(o)];xx=np.array([2018.5,2021,2022,2023])[:len(z)];v=z.female_minus_male.to_numpy();ax.plot(xx[:3],v[:3],color=c,marker=m,lw=1.6,ms=4,label=lab);ax.hlines(v[0],2018,2019,color=c,lw=1.3)
 if len(z)>3:ax.scatter(xx[3],v[3],marker=m,facecolors='white',edgecolors=c,s=35,zorder=3)
ax.set_title('C. Gender gap by period',loc='left',fontsize=10.5,fontweight='bold');ax.axhline(0,color=gray,ls='--',lw=.8);ax.set_ylim(-.6,.18);ax.set_xticks([2018.5,2021,2022,2023],['18–19','21','22','23']);ax.set_ylabel('Female − male (points)');ax.set_xlabel('Fieldwork year (20xx)');ax.legend(frameon=False,loc='lower left',fontsize=9);ax.grid(axis='y',alpha=.15)
ax=axs[1,1];z=read('gallup_nominal_changes').set_index('outcome')
for j,(o,c,m) in enumerate([('LS',blue,'o'),('hope',ochre,'s')]):
 r=z.loc[o];ax.errorbar(r.female_minus_male_change,j,xerr=[[r.female_minus_male_change-r.nominal_lo],[r.nominal_hi-r.female_minus_male_change]],fmt=m,color=c,capsize=3,lw=1.7)
ax.axvline(0,color=gray,ls='--',lw=.8);ax.set_yticks([0,1],['Current','Future']);ax.invert_yaxis();ax.set_xlim(-.60,.12);ax.set_title('D. Change in gap, 2022 vs 2018–19',loc='left',fontsize=10.5,fontweight='bold');ax.set_xlabel('Change (points), nominal 95% interval');ax.grid(axis='x',alpha=.15);save(fig,'gallup')
# S1: shape-constrained bounds by instrument (full and narrower models).
fig,axs=plt.subplots(1,2,figsize=(7.1,3.05),sharey=True,sharex=True);fig.subplots_adjust(left=.25,right=.98,top=.87,bottom=.20,wspace=.18)
for ax,scale in zip(axs,['ASCL','ADSS']):
 arr=[]
 for file in ['score_bounds','unimodal_bounds','shared_bin_mean_bounds']:
  r=read(file).query('scale==@scale').iloc[0];arr.append([r.gap_min,r.gap_max])
 for j,(lo,hi) in enumerate(arr):ax.hlines(j,lo,hi,color=[gray,blue,ochre][j],lw=4);ax.scatter([lo,hi],[j,j],color=[gray,blue,ochre][j],s=16);ax.annotate(f'{lo:.2f} to {hi:.2f}',((lo+hi)/2,j),xytext=(0,-10),textcoords='offset points',ha='center',fontsize=9)
 ax.axvline(0,color=dark,lw=.8,ls='--');ax.set_xlim(-32,35);ax.set_title(scale,loc='left',fontweight='bold');ax.set_xlabel('Mean-score gap');ax.grid(axis='x',alpha=.15)
axs[0].set_yticks(range(3),['Unrestricted','Unimodal','Common bin means']);axs[0].set_ylim(2.6,-.6);save(fig,'bounds')
# S2: illustrative coverage scenarios only.
q=read('telephone_coverage_bounds').query('outcome in ["life_worse_than_expected","mental_health_decline_high_male"]');fig,axs=plt.subplots(1,2,figsize=(7.1,3.2),sharey=True,sharex=True);fig.subplots_adjust(left=.32,right=.98,top=.86,bottom=.2,wspace=.15)
for ax,o,title in zip(axs,['life_worse_than_expected','mental_health_decline_high_male'],['A. Worse than expected','B. Mental health decline*']):
 z=q[q.outcome==o].copy();yy=np.arange(len(z));ax.hlines(yy,z.gap_lower*100,z.gap_upper*100,lw=3,color=blue);ax.scatter(z.observed_gap*100,yy,s=14,color=ochre);ax.axvline(0,color=dark,lw=.8,ls='--');ax.set_title(title,fontsize=10.5,loc='left',fontweight='bold');ax.set_xlabel('Population gap (pp)');ax.set_xticks([-20,0,20,40]);ax.grid(axis='x',alpha=.15)
axs[0].set_yticks(range(6),['Rural ownership proxy','Mixed residence ownership','Urban ownership proxy','Idealized shared access','90% / 95% coverage','95% / 95% coverage'],fontsize=9.6);axs[0].invert_yaxis();save(fig,'coverage')
# S3: evidence map, no implied connection across samples; periods in calendar years.
fig,ax=plt.subplots(figsize=(7.1,3.75),layout='constrained');rows=[('SAP 2014–19: happiness, fears',2014,2019,blue),('SAP final wave: happiness, fears',2021.53,2021.59,blue),('Gallup: current/future ladder',2018,2019,ochre),('Gallup: current/future ladder',2021,2022,ochre),('Wani et al.: selected civic-fear sample',2022.42,2022.75,gray),('WHR: current ladder',2023,2023,ochre),('UNFPA: ASCL/ADSS/SHS',2023.85,2024.17,gray),('UN Women: hope (face-to-face)',2025.10,2025.25,gray),('UN Women: expectations (phone)',2026.25,2026.42,gray)];
for j,(lab,l,h,c) in enumerate(rows):
 if j in [0,2,3]:ax.scatter(np.arange(int(l),int(h)+1),np.full(int(h)-int(l)+1,j),color=c,s=27,marker='o')
 else:ax.hlines(j,l,h,color=c,lw=5);ax.scatter([(l+h)/2],[j],color=c,s=26)
ax.set_yticks(range(len(rows)),[r[0] for r in rows],fontsize=9.7);ax.invert_yaxis();ax.set_xticks(range(2014,2027,2));ax.set_xlim(2013.6,2026.9);ax.axvline(2021.62,ls='--',lw=.8,c=dark);ax.grid(axis='x',alpha=.16);ax.set_xlabel('Fieldwork year (vertical line: August 2021)');save(fig,'evidence_map')
# S4: Holm sensitivity curve.
fig,ax=plt.subplots(figsize=(7.1,3.0),layout='constrained');z=read('gallup_variance_grid');
for (fam,lab,c,ls) in [('all36','36 interactions',blue,'-'),('life18','18 current-life tests',ochre,'--'),('gender4','4 gender interactions',gray,'-.')]:
 q=z[z.family==fam];ax.plot(q.variance_inflation*100,q.p,label=lab,color=c,ls=ls,lw=1.8)
ax.axhline(.05,color=dark,ls=':',lw=1);ax.set_xlabel('Hypothetical common variance inflation (%)');ax.set_ylabel('Holm-adjusted p');ax.set_ylim(0,.35);ax.set_xlim(0,100);ax.legend(frameon=False,loc='upper left');ax.grid(alpha=.15);save(fig,'gallup_sensitivity')
