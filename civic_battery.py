"""Full civic battery, all-response and valid denominators, and joint three-item check.
Original Stata source only. No person-level output. Province-block t(33) sensitivity, not recovered design.
"""
from pathlib import Path
import argparse
import numpy as np,pandas as pd
from scipy.stats import t
from stress_test import WEIGHTS,COLS,metrics,interval
HERE=Path(__file__).resolve().parent/'inputs'

def main(path,release):
 d=pd.read_stata(path,columns=['M8','M7','Z1','Z47',*COLS.values(),*WEIGHTS.values()],convert_categoricals=False)
 pvs=sorted(d.loc[d.M8.isin(WEIGHTS),'M7'].unique());n=len(pvs);assert n==34
 rows=[];results=[];annual=[];pool={}
 for yr,w in WEIGHTS.items():
  a=d[d.M8.eq(yr)&d[w].gt(0)&d.Z1.isin([1,2])].copy();a['w']=a[w]
  for name,col in COLS.items():
   for s in [1,2]:
    z=a[a.Z1.eq(s)];v=z[z[col].isin([1,2,3])];rows.append(dict(year=yr,item=name,sex=['male','female'][s-1],any_valid=np.average(v[col].isin([2,3]),weights=v.w),severe_valid=np.average(v[col].eq(3),weights=v.w),severe_all=np.average(z[col].eq(3),weights=z.w),valid_n=len(v),all_n=len(z)))
   for frame in ['pair_valid','four_items_valid']:
    keep=a.Z47.isin([1,2,3,4]) & a[col].isin([1,2,3]);
    if frame=='four_items_valid':
     for c in COLS.values():keep &= a[c].isin([1,2,3])
    z=a[keep].copy();m=np.zeros((n,2,4));p=pd.Index(pvs).get_indexer(z.M7);s=z.Z1.to_numpy(int)-1;w0=z.w.to_numpy();assert (p>=0).all()
    for i,y in enumerate([np.ones(len(z)),z[col].isin([2,3]),z[col].eq(3),z.Z47.isin([3,4])]):np.add.at(m,(p,s,i),w0*np.asarray(y))
    def calc(q):
     a,b,u=(q[...,1]/q[...,0],q[...,2]/q[...,0],q[...,3]/q[...,0]);return np.stack([metrics(a[...,1],a[...,0])-metrics(u[...,1],u[...,0]),metrics(b[...,1],b[...,0])-metrics(u[...,1],u[...,0])],axis=-1)
    q=m.sum(0);v=calc(q);loo=np.stack([calc(q-m[i]) for i in range(n)]);pool.setdefault((name,frame),[]).append((v,loo));annual.append(dict(year=yr,item=name,frame=frame,n=len(z),retained_weight=z.w.sum()/a.w.sum(),paired_any_rd=v[0,0],paired_severe_rd=v[0,1]))
 for (name,frame),s in pool.items():
  v,se,lo,hi=interval(np.mean([x[0] for x in s],axis=0),np.mean([x[1] for x in s],axis=0))
  for i,key in enumerate(['rd','log_or','log_pr','cohen_h']):
   for j,threshold in enumerate(['any_fear','a_lot_of_fear']):results.append(dict(item=name,frame=frame,metric=key,threshold=threshold,estimate=v[i,j],se=se[i,j],lo=lo[i,j],hi=hi[i,j]))
 pd.DataFrame(rows).to_csv(HERE/'civic_battery_annual.csv',index=False);pd.DataFrame(annual).to_csv(HERE/'civic_joint_complete_annual.csv',index=False);pd.DataFrame(results).to_csv(HERE/'civic_battery_metrics.csv',index=False)
 q=pd.read_csv(release/'inputs/paired_metrics.csv').query('item != "public_office"')[['item','metric','estimate','se','lo','hi']];q=pd.concat([q,pd.DataFrame(results).query('item=="public_office" and frame=="pair_valid" and threshold=="any_fear"')[q.columns]],ignore_index=True);p=2*t.sf(abs(q.estimate/q.se),33);o=np.argsort(p);adj=np.empty(len(p));adj[o]=np.minimum(1,np.maximum.accumulate(p[o]*(len(p)-np.arange(len(p)))));q['nominal_p_t33']=p;q['holm20']=adj;q.to_csv(HERE/'paired_holm20.csv',index=False)
 print(pd.DataFrame(results).query('item=="public_office" and frame=="pair_valid"').to_string(index=False));print(q.to_string(index=False));print(pd.DataFrame(annual).query('frame=="four_items_valid"').groupby('item').agg(retention=('retained_weight','mean'),rd=('paired_any_rd','mean')).to_string())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('data',type=Path);p.add_argument('release',type=Path);a=p.parse_args();main(a.data,a.release)
