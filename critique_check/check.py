"""Targeted reviewer checks. Run with original SAP Stata file and extracted corrected release. No individual data written."""
import sys, pathlib, numpy as np,pandas as pd
from scipy.stats import t
from statsmodels.stats.multitest import multipletests
release=pathlib.Path(sys.argv[2]); sys.path.insert(0,str(release)); from reanalysis import calc_pair,interval
from design_reference import SPEC,ITEMS
out=pathlib.Path(__file__).parent
cols=['M8','M7','Z1','Z47',*{x[0] for x in ITEMS.values()},*[s[0] for s in SPEC.values()]]
d=pd.read_stata(sys.argv[1],columns=list(dict.fromkeys(cols)),convert_categoricals=False)
provs=sorted(d[d.M8.isin(SPEC)].M7.dropna().unique());assert len(provs)==34
pool={}; base=[]; annual=[]; hap=[]; rates=[]
for yr,(w,_,_) in SPEC.items():
 g=d[d.M8.eq(yr)&d[w].gt(0)&d.Z1.isin([1,2])].copy();g['w']=g[w]; vals=[]
 for s in [1,2]:
  z=g[g.Z1.eq(s)];valid=z.Z47.isin([1,2,3,4]);yes=z.Z47.isin([1,2]);vals.append((np.average(yes,weights=z.w),np.average(yes[valid],weights=z.w[valid])))
 base.append(dict(year=yr,men_all=vals[0][0],women_all=vals[1][0],gap_all=vals[1][0]-vals[0][0],men_valid=vals[0][1],women_valid=vals[1][1],gap_valid=vals[1][1]-vals[0][1]))
 for item,(col,valid,pos) in ITEMS.items():
  if item in ['very_happy','not_at_all_happy']:continue
  a=g[g[col].isin(valid)&g.Z47.isin([1,2,3,4])].copy();
  if a.empty:continue
  m=np.zeros((34,2,4));s=a.Z1.to_numpy(int)-1;ix=pd.Index(provs).get_indexer(a.M7);w=a.w.to_numpy();assert (ix>=0).all()
  for j,x in enumerate([np.ones(len(a)),a[col].isin(pos),a.Z47.isin([3,4]),np.zeros(len(a))]):np.add.at(m,(ix,s,j),w*np.asarray(x))
  q=m.sum(0)
  if item=='happy':
   def gap(x): p=x[...,1]/x[...,0];return p[...,1]-p[...,0]
   hap.append((yr,gap(q),gap(q-m)));continue
  v=calc_pair(q);loo=calc_pair(q-m);pool.setdefault(item,[]).append((v,loo))
  p=q[:,1:3]/q[:,0,None]; am,um=p[0];af,uf=p[1];r=uf/um;pred=am*(r-1)
  rates.append(dict(year=yr,item=item,male_adverse=am,female_adverse=af,male_unhappy=um,female_unhappy=uf,expected_equal_pr_gap=pred,actual_gap=af-am,implied_female_adverse=am*r,paired_rd=v[0],paired_log_pr=v[2]))
  for i,key in enumerate(['rd','log_or','log_pr','cohen_h']):annual.append(dict(year=yr,item=item,metric=key,**interval(v[i],loo[:,i])))
rows=[]
for item,l in pool.items():
 v=np.mean([a[0] for a in l],axis=0);loo=np.mean([a[1] for a in l],axis=0)
 for i,key in enumerate(['rd','log_or','log_pr','cohen_h']):rows.append(dict(item=item,metric=key,waves=len(l),**interval(v[i],loo[:,i])))
r=pd.DataFrame(rows);r['nominal_p']=2*t.sf(abs(r.estimate/r.se),33);r['holm_all48']=multipletests(r.nominal_p,method='holm')[1];r.to_csv(out/'all_context_paired.csv',index=False);pd.DataFrame(annual).to_csv(out/'all_context_annual.csv',index=False);pd.DataFrame(rates).to_csv(out/'paired_base_rate.csv',index=False);pd.DataFrame(base).to_csv(out/'happiness_denominators.csv',index=False)
# Check known contrasts against frozen data.
prev=pd.read_csv(release/'inputs/paired_metrics.csv');mp={'demonstration':'fear_demonstration','voting':'fear_voting','public_office':'fear_public_office','personal_fear':'frequent_fear','financial_decline':'finances_worse'};prev['item']=prev.item.map(mp);m=prev.merge(r,on=['item','metric']);assert len(m)==20 and np.max(np.abs(m.estimate_x-m.estimate_y))<1e-10 and np.max(np.abs(m.se_x-m.se_y))<1e-10
hrows=[]
for start in [2014,2015,2016,2017,2018,2019]:
 a=[x for x in hap if x[0]>=start];hrows.append(dict(start=start,**interval(np.mean([x[1] for x in a]),np.mean([x[2] for x in a],axis=0))))
for y in [2014,2015]:
 a=next(x for x in hap if x[0]==y);b=hap[-1];hrows.append(dict(start=f'change_{y}_2019',**interval(b[1]-a[1],b[2]-a[2])))
pd.DataFrame(hrows).to_csv(out/'happiness_period_province.csv',index=False)
print(r[r.metric=='rd'][['item','estimate','lo','hi','holm_all48']].to_string(index=False));print(r[r.item.str.contains('fear_demonstration|fear_voting|fear_public_office')][['item','metric','estimate','holm_all48']].to_string(index=False)); print(pd.DataFrame(base)); print(pd.DataFrame(hrows));s=pd.DataFrame(rates);print(s[s.item.isin(mp.values())].groupby('item')[['expected_equal_pr_gap','actual_gap','implied_female_adverse']].mean());print('all 20 prior estimates and SEs reproduced')
