"""Revision analyses. Original SAP microdata required; no row-level output.
Province deletions are sensitivity, not recovered sample design. Support fixed.
"""
from pathlib import Path
import argparse, json, hashlib
import numpy as np,pandas as pd
from scipy.stats import t,chi2,norm
from scipy.optimize import linprog,brentq
from design_reference import SPEC,ITEMS,replicate
R=Path(__file__).resolve().parent; I=R/'inputs'

def interval(v,loo):
 loo=np.asarray(loo); n=len(loo); bad=int((~np.isfinite(loo)).sum());
 if bad:return dict(estimate=v,se=np.nan,lo=np.nan,hi=np.nan,invalid=bad,loo_min=np.nan,loo_max=np.nan)
 se=np.sqrt((n-1)/n*np.sum((loo-loo.mean())**2)); c=t.ppf(.975,n-1);return dict(estimate=v,se=se,lo=v-c*se,hi=v+c*se,invalid=bad,loo_min=loo.min(),loo_max=loo.max())
def rates(m):return m[...,1]/m[...,0]
def dif(m):
 p=rates(m);return p[...,1]-p[...,0]
def std(m):
 with np.errstate(divide='ignore',invalid='ignore'):
  p=rates(m); shares=m[...,0].sum(axis=-1); shares=shares/shares.sum(axis=-1,keepdims=True);return np.sum(shares*(p[...,1]-p[...,0]),axis=-1)
def support(a):
 a=a.copy();a['age']=pd.cut(a.Z2,[17,24,34,44,54,120],labels=False).fillna(-1);a['marriage']=a.Z9.where(a.Z9.isin([1,2,3,4]),-1);a['educ']=np.select([a.edu.eq(1),a.edu.isin([2,3,4,5]),a.edu.eq(6)],[1,2,3],default=4); a['sq']=a.w*a.w
 cols=['age','M6B','marriage','educ']; a['cell']=pd.factorize(pd.MultiIndex.from_frame(a[cols]))[0];v=a.groupby(['cell','Z1']).agg(n=('w','size'),sw=('w','sum'),sq=('sq','sum')).unstack(fill_value=0);ok=v.index[(v.n[1]>=10)&(v.n[2]>=10)&(v.sw[1]**2/v.sq[1]>=5)&(v.sw[2]**2/v.sq[2]>=5)];a=a[a.cell.isin(ok)].copy();a['cell']=a.cell.map({c:i for i,c in enumerate(ok)});return a,len(ok)
def mat(a,provs,cell=False):
 p=pd.Index(provs).get_indexer(a.M7); assert (p>=0).all();s=a.Z1.to_numpy(int)-1;w=a.w.to_numpy(); y=a.y.to_numpy();
 if cell:
  k=a.cell.to_numpy(int); out=np.zeros((len(provs),int(k.max()+1),2,2)); np.add.at(out,(p,k,s,0),w);np.add.at(out,(p,k,s,1),w*y)
 else:
  out=np.zeros((len(provs),2,2));np.add.at(out,(p,s,0),w);np.add.at(out,(p,s,1),w*y)
 return out

def calc_pair(m):
 # shape ... sex, [den, adverse, unhappy, both happy and adverse]
 a=m[...,1]/m[...,0];u=m[...,2]/m[...,0]
 logit=lambda x:np.log(x/(1-x)); h=lambda x:2*np.arcsin(np.sqrt(x))
 return np.stack([(a[...,1]-a[...,0])-(u[...,1]-u[...,0]),(logit(a[...,1])-logit(a[...,0]))-(logit(u[...,1])-logit(u[...,0])),(np.log(a[...,1])-np.log(a[...,0]))-(np.log(u[...,1])-np.log(u[...,0])),(h(a[...,1])-h(a[...,0]))-(h(u[...,1])-h(u[...,0]))],axis=-1)

def run(data):
 cols=set(['M8','M7','M6B','Z1','Z2','Z9','edu','Z47']+[x[0] for x in ITEMS.values()]+[c for s in SPEC.values() for c in s]); d=pd.read_stata(data,columns=list(cols),convert_categoricals=False);provs=sorted(d.loc[d.M8.isin(SPEC),'M7'].dropna().unique());assert len(provs)==34
 annual=[]; pooled={};pairs={};pairannual=[]; co=[]; stages={};stageannual=[]; comparisons=[]; temporal={}; alternate={}
 pitems={'demonstration':'fear_demonstration','voting':'fear_voting','public_office':'fear_public_office','personal_fear':'frequent_fear','financial_decline':'finances_worse'}
 for yr,(wc,h,p) in SPEC.items():
  g=d[d.M8.eq(yr)&d[wc].gt(0)&d.Z1.isin([1,2])].copy();g['w']=g[wc];
  for item,(col,valid,pos) in ITEMS.items():
   a=g[g[col].isin(valid)].copy();
   if a.empty:continue
   a['y']=a[col].isin(pos).astype(float);m=mat(a,provs);q=m.sum(axis=0); raw=dif(q);rloo=dif(q-m);s,k=support(a);sm=mat(s,provs,True);sq=sm.sum(axis=0);st=std(sq);sloo=std(sq-sm)
   temporal.setdefault(item,[]).append((yr,rates(q),rates(q-m)));pooled.setdefault(item,[]).append((raw,rloo,st,sloo));annual.append(dict(year=yr,item=item,male=rates(q)[0],female=rates(q)[1],gap=raw,**{f'raw_{k}':v for k,v in interval(raw,rloo).items()},**{f'std_{k}':v for k,v in interval(st,sloo).items()},retained=s.w.sum()/a.w.sum()))
   if item=='happy':
    sm0=sm.sum(axis=1);dem=s.copy();dem['cell']=pd.factorize(pd.MultiIndex.from_frame(dem[['age','M6B','marriage']]))[0];dm=mat(dem,provs,True)
    arr=[(m,dif),(sm0,dif),(dm,std),(sm,std)];v=np.array([f(x.sum(0)) for x,f in arr]);loo=np.stack([f(x.sum(0)-x) for x,f in arr],axis=1);stages[yr]=(v,loo)
    for i,stage in enumerate(['full_raw','supported_raw','demographics','education']):stageannual.append(dict(year=yr,stage=stage,**interval(v[i],loo[:,i])))
  for name,item in pitems.items():
   col,valid,pos=ITEMS[item];a=g[g[col].isin(valid)&g.Z47.isin([1,2,3,4])].copy();
   if a.empty:continue
   a['adverse']=a[col].isin(pos).astype(float);a['unhappy']=a.Z47.isin([3,4]).astype(float);a['both']=(1-a.unhappy)*a.adverse
   # province and archived PSU sufficient stats, same response population
   m=np.zeros((len(provs),2,4));s=a.Z1.to_numpy(int)-1;ix=pd.Index(provs).get_indexer(a.M7); w=a.w.to_numpy();assert (ix>=0).all()
   for j,x in enumerate([np.ones(len(a)),a.adverse,a.unhappy,a.both]):np.add.at(m,(ix,s,j),w*np.asarray(x))
   q=m.sum(0);v=calc_pair(q);loo=calc_pair(q-m);pairs.setdefault(name,[]).append((v,loo));
   for threshold, codes in [('unhappy',[3,4]),('below_very_happy',[2,3,4]),('not_at_all_happy',[4])]:
    z=m.copy();z[:,:,2]=0;np.add.at(z,(ix,s,2),w*a.Z47.isin(codes).to_numpy()); zz=z.sum(0);alternate.setdefault((name,threshold),[]).append((yr,calc_pair(zz),calc_pair(zz-z)))
   frame=g[[h,p]].drop_duplicates().rename(columns={h:'h',p:'p'}); ix=pd.MultiIndex.from_frame(frame).get_indexer(pd.MultiIndex.from_frame(a[[h,p]]));assert (ix>=0).all();cm=np.zeros((len(frame),2,4));
   for j,x in enumerate([np.ones(len(a)),a.adverse,a.unhappy,a.both]):np.add.at(cm,(ix,s,j),w*np.asarray(x))
   frame['val']=list(cm)
   for i,metric in enumerate(['rd','log_or','log_pr','cohen_h']):
    theta,se,_,_,invalid=replicate(frame,lambda x:calc_pair(x)[...,i]);pairannual.append(dict(year=yr,item=name,metric=metric,estimate=v[i],archive_se=se,archive_lo=v[i]-1.96*se,archive_hi=v[i]+1.96*se,archive_invalid=invalid,**{f'province_{k}':x for k,x in interval(v[i],loo[:,i]).items()}))
   for s in range(2):
    a1,u,b=q[s,1:]/q[s,0];happy=1-u;ind=happy*a1;co.append(dict(year=yr,item=name,sex=['male','female'][s],happy=happy,adverse=a1,joint=b,independent=ind,lower=max(0,happy+a1-1),upper=min(happy,a1),excess=b-ind,fear_happy=b/happy,fear_unhappy=(a1-b)/u,conditional_difference=(a1-b)/u-b/happy))
  print('wave',yr,flush=True)
 def pool(xs,index):return np.mean([x[index] for x in xs],axis=0)
 results=[]
 for item,x in pooled.items():
  for mode,j in [('raw',0),('standardized',2)]:results.append(dict(item=item,mode=mode,waves=len(x),**interval(pool(x,j),pool(x,j+1))))
 pd.DataFrame(results).to_csv(I/'province_all.csv',index=False);pd.DataFrame(annual).to_csv(I/'province_annual.csv',index=False)
 ps=[]
 for name,x in pairs.items():
  v=pool(x,0);loo=pool(x,1)
  for i,metric in enumerate(['rd','log_or','log_pr','cohen_h']):ps.append(dict(item=name,metric=metric,waves=len(x),**interval(v[i],loo[:,i])))
 pd.DataFrame(ps).to_csv(I/'paired_metrics.csv',index=False);pd.DataFrame(pairannual).to_csv(I/'paired_metrics_annual.csv',index=False)
 alt=[]
 for (name,threshold),xs in alternate.items():
  for start in [2014,2015,2018]:
   q=[x for x in xs if x[0]>=start];v=pool(q,1);loo=pool(q,2)
   for i,metric in enumerate(['rd','log_or','log_pr','cohen_h']):alt.append(dict(item=name,threshold=threshold,start=start,waves=len(q),metric=metric,**interval(v[i],loo[:,i])))
 pd.DataFrame(alt).to_csv(I/'paired_threshold_period.csv',index=False)
 tr=[]
 for item,xs in temporal.items():
  years=np.array([x[0] for x in xs]); v=pool(xs,1) # not used for endpoint contrast
  first,last=xs[0],xs[-1];delta=last[1]-first[1];dl=last[2]-first[2]
  for label,value,rep in [('male',delta[0],dl[:,0]),('female',delta[1],dl[:,1]),('gap',delta[1]-delta[0],dl[:,1]-dl[:,0])]:tr.append(dict(item=item,first_year=first[0],last_year=last[0],contrast=label,**interval(value,rep)))
 pd.DataFrame(tr).to_csv(I/'endpoint_changes.csv',index=False)
 c=pd.DataFrame(co);c.to_csv(I/'cooccurrence_annual.csv',index=False);c.groupby(['item','sex']).mean(numeric_only=True).reset_index().drop(columns='year').to_csv(I/'cooccurrence_benchmark.csv',index=False)
 v=np.mean([x[0] for x in stages.values()],axis=0);loo=np.mean([x[1] for x in stages.values()],axis=0);out=[]
 for i,name in enumerate(['full_raw','supported_raw','demographics','education']):out.append(dict(stage=name,**interval(v[i],loo[:,i])))
 out.append(dict(stage='education_increment',**interval(v[3]-v[2],loo[:,3]-loo[:,2])))
 pd.DataFrame(out).to_csv(I/'fixed_support_province.csv',index=False);pd.DataFrame(stageannual).to_csv(I/'fixed_support_province_annual.csv',index=False)
 # Descriptive heterogeneity conditional on archived annual SEs, not causal trend test.
 a=pd.read_csv(I/'archive_annual_all.csv').query('design == "archive"').sort_values('year');hr=[]
 for name,z in a.groupby('item'):
  v=z.gap.to_numpy();w=1/z.jk_se.to_numpy()**2;Q=np.sum(w*(v-np.average(v,weights=w))**2);df=len(z)-1;hr.append(dict(item=name,waves=len(z),Q=Q,df=df,I2=max(0,1-df/Q),p=chi2.sf(Q,df),first_gap=v[0],last_gap=v[-1],male_change=z.male.iloc[-1]-z.male.iloc[0],female_change=z.female.iloc[-1]-z.female.iloc[0]))
 pd.DataFrame(hr).to_csv(I/'heterogeneity.csv',index=False)
 # Exact step-down p-values under common hypothetical SE multiplier, using printed estimates.
 z=pd.read_csv(I/'published_multiplicity.csv'); rows=[]
 def holm(p):
  idx=np.argsort(p);res=np.empty(len(p));res[idx]=np.minimum(1,np.maximum.accumulate(p[idx]*(len(p)-np.arange(len(p)))));return res
 for fam,zz in [('all36',z),('life18',z[z.outcome.eq('LS')]),('gender4',z[z.moderator.eq('gender')]),('nominal',z[(z.moderator=='gender')&(z.outcome=='LS')&(z.contrast==2)])]:
  zz=zz.reset_index(drop=True);ix=zz.index[(zz.outcome=='LS')&(zz.moderator=='gender')&(zz.contrast==2)][0];f=lambda v:holm(2*norm.sf(abs(zz.coef/zz.se)/np.sqrt(1+v)))[ix];tip=brentq(lambda v:f(v)-.05,0,10);rows.append(dict(family=fam,n=len(zz),p0=f(0),variance_inflation=tip,se_inflation=np.sqrt(1+tip)-1));
 pd.DataFrame(rows).to_csv(I/'gallup_variance_tipping.csv',index=False)
 grid=[]
 for inf in np.linspace(0,2,101):
  for fam,zz in [('all36',z),('life18',z[z.outcome=='LS']),('gender4',z[z.moderator=='gender'])]:
   zz=zz.copy();zz['p_adj']=holm(2*norm.sf(abs(zz.coef/zz.se)/np.sqrt(1+inf)));q=zz[(zz.outcome=='LS')&(zz.moderator=='gender')&(zz.contrast==2)].iloc[0];grid.append(dict(family=fam,variance_inflation=inf,p=q.p_adj))
 pd.DataFrame(grid).to_csv(I/'gallup_variance_grid.csv',index=False)
 # Shape-constrained discrete score LP: enumerate possible sex-specific modes.
 records=[];sb=[];common=[]
 for scale,bins,ww,mm in [('ASCL',[(22,51),(52,81),(82,110)],[.725,.273,.002],[.858,.142,0]),('ADSS',[(26,43),(44,60),(61,78)],[.26,.474,.266],[.336,.407,.257])]:
  delta=np.array(ww)-np.array(mm);ends=np.array(bins);common.append(dict(scale=scale,gap_min=float(np.sum(delta*np.where(delta>=0,ends[:,0],ends[:,1]))),gap_max=float(np.sum(delta*np.where(delta>=0,ends[:,1],ends[:,0])))));scores=np.arange(bins[0][0],bins[-1][1]+1);B=np.array([(scores>=lo)&(scores<=hi) for lo,hi in bins],float);base=np.diff(np.eye(len(scores)),axis=0)
  for sex,mass in [('female',ww),('male',mm)]:
   for mode in range(len(scores)):
    A=base.copy();A[:mode]*=-1
    l=linprog(scores,A_ub=A,b_ub=np.zeros(len(A)),A_eq=B,b_eq=mass,bounds=(0,None),method='highs');u=linprog(-scores,A_ub=A,b_ub=np.zeros(len(A)),A_eq=B,b_eq=mass,bounds=(0,None),method='highs')
    if l.success and u.success:
     assert np.max(abs(B@l.x-mass))<1e-7 and np.max(A@l.x)<1e-7;records.append(dict(scale=scale,sex=sex,mode=scores[mode],lo=l.fun,hi=-u.fun))
   
 b=pd.DataFrame(records);b.to_csv(I/'unimodal_modes.csv',index=False)
 for scale,g in b.groupby('scale'):
  f=g[g.sex=='female'];m=g[g.sex=='male'];sb.append(dict(scale=scale,female_min=f.lo.min(),female_max=f.hi.max(),male_min=m.lo.min(),male_max=m.hi.max(),gap_min=f.lo.min()-m.hi.max(),gap_max=f.hi.max()-m.lo.min(),female_feasible_modes=len(f),male_feasible_modes=len(m)))
 pd.DataFrame(sb).to_csv(I/'unimodal_bounds.csv',index=False);pd.DataFrame(common).to_csv(I/'shared_bin_mean_bounds.csv',index=False)
 # Verification against frozen primary estimates, including all 14 outcomes.
 p=pd.DataFrame(results);old=pd.read_csv(I/'table_historical.csv').set_index('item');new=p.pivot(index='item',columns='mode',values='estimate');assert np.max(abs(new.raw-old.gap))<1e-10;assert np.max(abs(new.standardized-old.std_gap))<1e-10
 oldp=pd.read_csv(I/'paired_summary.csv').set_index('item');newp=pd.DataFrame(ps).query('metric=="rd"').set_index('item');assert np.max(abs(newp.estimate.loc[oldp.index]-oldp.difference))<1e-10
 assert len(p)==30 and len(hr)==15 and len(b)>0
 checks={'raw_and_standardized_15_outcomes_reproduce':True,'four_paired_rd_reproduce':True,'province_count':len(provs),'invalid_province_replicates':int(p.invalid.sum()),'paired_invalid':int(pd.DataFrame(ps).invalid.sum()),'fixed_support_invalid':int(pd.DataFrame(out).invalid.sum()),'paired_annual_invalid':int(pd.DataFrame(pairannual).archive_invalid.sum()+pd.DataFrame(pairannual).province_invalid.sum()),'alternative_threshold_period_invalid':int(pd.DataFrame(alt).invalid.sum()),'input_sha256':hashlib.file_digest(open(data,'rb'),'sha256').hexdigest()}
 (R/'REANALYSIS_VALIDATION.json').write_text(json.dumps(checks,indent=2));print(checks)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('data',type=Path);run(p.parse_args().data)
