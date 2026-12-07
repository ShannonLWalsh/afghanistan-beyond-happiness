"""Final targeted checks on original historical records, independently of reanalysis.py.
No row-level data written. All calculations exploratory. Province deletion conditional, not survey design.
"""
from pathlib import Path
import argparse,json
import numpy as np,pandas as pd
from scipy.stats import t
HERE=Path(__file__).resolve().parent/'inputs'
WEIGHTS={2014:'W9_WGT3',2015:'W10_WGT3',2016:'W11_WGT5',2017:'W12_RAKEDWGT2',2018:'FINALWGTNOINT_W13',2019:'FINALWGTNOINT_W14'}
COLS={'demonstration':'X26C','voting':'X26B','public_office':'X26D'}
def metrics(f,m):
 return np.array([f-m,np.log(f/(1-f))-np.log(m/(1-m)),np.log(f/m),2*(np.arcsin(np.sqrt(f))-np.arcsin(np.sqrt(m)))])
def interval(v,loo):
 loo=np.array(loo);n=len(loo);se=np.sqrt((n-1)/n*np.sum((loo-loo.mean(axis=0))**2,axis=0));k=t.ppf(.975,n-1);return v,se,v-k*se,v+k*se

def main(path,release):
 d=pd.read_stata(path,columns=['M8','M7','M6B','Z1','Z2','Z9','edu','Z47',*COLS.values(),*WEIGHTS.values()],convert_categoricals=False)
 provinces=sorted(d.loc[d.M8.isin(WEIGHTS),'M7'].unique());n=len(provinces);assert n==34
 rows=[];severe=[];summary=[];pool={};pool_sev={}
 for year,weight in WEIGHTS.items():
  g=d[d.M8.eq(year)&d[weight].gt(0)&d.Z1.isin([1,2])].copy();g['w']=g[weight];g['unhappy']=g.Z47.isin([3,4]).astype(float);g['age']=pd.cut(g.Z2,[17,24,34,44,54,120],labels=False).fillna(-1);g['marital']=g.Z9.where(g.Z9.isin([1,2,3,4]),-1);g['education']=np.select([g.edu.eq(1),g.edu.isin([2,3,4,5]),g.edu.eq(6)],[1,2,3],default=4)
  for name,col in COLS.items():
   a=g[g.Z47.isin([1,2,3,4])&g[col].isin([1,2,3])].copy();a['fear']=a[col].isin([2,3]).astype(float);a['severe']=a[col].eq(3).astype(float);a['w2']=a.w*a.w
   cell=['age','M6B','marital','education']; counts=a.groupby(cell+['Z1'],dropna=False).agg(n=('w','size'),sw=('w','sum'),sw2=('w2','sum')).unstack(fill_value=0);ok=counts.index[(counts.n[1]>=10)&(counts.n[2]>=10)&(counts.sw[1]**2/counts.sw2[1]>=5)&(counts.sw[2]**2/counts.sw2[2]>=5)];keep=pd.MultiIndex.from_frame(a[cell]).isin(ok);b=a[keep].copy()
   # Direct calculation on each geographically deleted respondent dataset, no prior estimator imported.
   def estimate(z,standard):
    if standard:
     c=z.assign(fear_w=z.w*z.fear,unhappy_w=z.w*z.unhappy).groupby(cell+['Z1'],dropna=False)[['w','fear_w','unhappy_w']].sum().unstack();w=c.w;target=w.sum(axis=1)/w.sum().sum();f=((c.fear_w/w).mul(target,axis=0)).sum();u=((c.unhappy_w/w).mul(target,axis=0)).sum();assert (w>0).all().all()
    else:
     f=z.groupby('Z1').apply(lambda q:np.average(q.fear,weights=q.w),include_groups=False);u=z.groupby('Z1').apply(lambda q:np.average(q.unhappy,weights=q.w),include_groups=False)
    return np.array([f[2]-f[1],u[2]-u[1],(f[2]-f[1])-(u[2]-u[1])])
   def sev(z):
    p=z.groupby('Z1').apply(lambda q:np.average(q.severe,weights=q.w),include_groups=False);u=z.groupby('Z1').apply(lambda q:np.average(q.unhappy,weights=q.w),include_groups=False);return metrics(p[2],p[1])-metrics(u[2],u[1])
   for label,z,std in [('joint_valid_raw',a,False),('joint_supported_raw',b,False),('joint_supported_standardized',b,True)]:
    v=estimate(z,std);loo=np.array([estimate(z[z.M7.ne(p)],std) for p in provinces]);pool.setdefault((name,label),[]).append((v,loo));rows.append(dict(year=year,item=name,stage=label,n=len(z),retained_weight=z.w.sum()/a.w.sum(),fear_gap=v[0],unhappy_gap=v[1],paired_gap=v[2]))
   v=sev(a);loo=np.array([sev(a[a.M7.ne(p)]) for p in provinces]);pool_sev.setdefault(name,[]).append((v,loo))
  print('wave',year,flush=True)
 for (name,label),z in pool.items():
  v=np.mean([v for v,l in z],axis=0);loo=np.mean([l for v,l in z],axis=0);a,b,c,e=interval(v,loo)
  for i,key in enumerate(['fear_gap','unhappy_gap','paired_gap']):summary.append(dict(item=name,stage=label,contrast=key,estimate=a[i],se=b[i],lo=c[i],hi=e[i]))
 for name,z in pool_sev.items():
  a,b,c,e=interval(np.mean([v for v,l in z],axis=0),np.mean([l for v,l in z],axis=0));
  for i,key in enumerate(['rd','log_or','log_pr','cohen_h']):severe.append(dict(item=name,metric=key,estimate=a[i],se=b[i],lo=c[i],hi=e[i]))
 pd.DataFrame(rows).to_csv(HERE/'joint_support_annual.csv',index=False);pd.DataFrame(summary).to_csv(HERE/'joint_support_summary.csv',index=False);pd.DataFrame(severe).to_csv(HERE/'severe_fear_sensitivity.csv',index=False)
 q=pd.read_csv(release/'inputs/paired_metrics.csv').query('item != "public_office"');pv=2*t.sf(abs(q.estimate/q.se),33);o=np.argsort(pv);adj=np.empty(len(pv));adj[o]=np.minimum(1,np.maximum.accumulate(pv[o]*(len(pv)-np.arange(len(pv)))));q['nominal_p_t33']=pv;q['holm16']=adj;q.to_csv(HERE/'paired_holm16.csv',index=False)
 x=pd.DataFrame(summary);z=x.query('stage=="joint_valid_raw" and contrast=="paired_gap" and item!="public_office"').set_index('item');y=q.query('metric=="rd"').set_index('item');assert np.max(abs(z.estimate-y.loc[z.index,'estimate']))<1e-10
 print(x.to_string(index=False));print(pd.DataFrame(severe).to_string(index=False));print('independent RD reproduced')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('data',type=Path);p.add_argument('release',type=Path);a=p.parse_args();main(a.data,a.release)
