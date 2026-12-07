#!/usr/bin/env python3
"""Historical item-nonresponse identification bounds and additive reporting-bias scenarios.
Run from any directory with original ARDA Stata file as sole argument. No microdata exported.
Separate aggregate-only validation: --aggregate-only (uses released annual bounds and paired metrics).
"""
from pathlib import Path
import argparse, hashlib, json
from itertools import product
import numpy as np
import pandas as pd
from design_reference import SPEC
R=Path(__file__).resolve().parent
O=R/'measurement_robustness'; O.mkdir(exist_ok=True)
ITEMS={'demonstration':'X26C','voting':'X26B','public_office':'X26D'}
HASH='5de8a677451708c4870c0c653b0d49bf09e86b9838436af7f6e7168d4b28132f'
def encode(x,valid,pos):
 return np.where(x.isin(valid),x.isin(pos).astype(int),-1)
def endpoints(x):return np.where(x<0,0,x),np.where(x<0,1,x)
def calc(data):
 with data.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
 if digest!=HASH:raise ValueError(f'Unexpected source SHA-256: {digest}')
 d=pd.read_stata(data,columns=['M8','Z1','Z47',*ITEMS.values(),*[v[0] for v in SPEC.values()]],convert_categoricals=False)
 assert len(d)==129834
 rows=[]; check=[]; count=0
 for yr,(wt,_,__) in SPEC.items():
  g=d[d.M8.eq(yr)&d[wt].gt(0)&d.Z1.isin([1,2])];count+=len(g)
  for item,col in ITEMS.items():
   for s in [1,2]:
    z=g[g.Z1.eq(s)]; w=z[wt].to_numpy(float); W=w.sum(); a=encode(z[col],[1,2,3],[2,3]); u=encode(z.Z47,[1,2,3,4],[3,4]); v=(a>=0)&(u>=0); al,ah=endpoints(a);ul,uh=endpoints(u)
    # Direct per-record extremization of binary difference A-U.
    low=np.dot(w,al-uh)/W; high=np.dot(w,ah-ul)/W
    # Independent check: aggregate the nine response patterns, enumerate permissible completions.
    lo2=hi2=0.
    for aa,uu in product([-1,0,1],repeat=2):
     weight=w[(a==aa)&(u==uu)].sum()/W
     vals=[x-y for x in ([0,1] if aa==-1 else [aa]) for y in ([0,1] if uu==-1 else [uu])]
     lo2+=weight*min(vals);hi2+=weight*max(vals)
    assert np.allclose([low,high],[lo2,hi2],rtol=0,atol=1e-12)
    # Independent marginal decomposition: missing mass enters adverse/unhappy endpoints separately.
    ap=np.dot(w,a==1)/W; up=np.dot(w,u==1)/W; am=np.dot(w,a<0)/W; um=np.dot(w,u<0)/W
    assert np.allclose([low,high],[ap-up-um,ap+am-up],rtol=0,atol=1e-12)
    rows.append(dict(year=yr,item=item,sex='men' if s==1 else 'women',n=len(z),total_weight=W,joint_valid_n=int(v.sum()),joint_valid_weight=w[v].sum(),joint_adverse=np.average(a[v],weights=w[v]),joint_unhappy=np.average(u[v],weights=w[v]),joint_difference=np.average(a[v]-u[v],weights=w[v]),adverse_known_positive_share=ap,unhappy_known_positive_share=up,adverse_missing_share=am,unhappy_missing_share=um,lower=low,upper=high))
    check.append(max(abs(low-lo2),abs(high-hi2)))
 assert count==68200 and len(rows)==36
 pd.DataFrame(rows).to_csv(O/'sex_wave_components.csv',index=False)
 return dict(source_sha256=digest,archived_n=len(d),retained_n=count,sex_wave_item_cells=len(rows),max_pattern_check_error=max(check))
def summarize():
 d=pd.read_csv(O/'sex_wave_components.csv');rows=[]
 for (yr,item),g in d.groupby(['year','item'],sort=True):
  m=g.set_index('sex').loc['men']; f=g.set_index('sex').loc['women'];
  rows.append(dict(year=int(yr),item=item,joint_valid_estimate=f.joint_difference-m.joint_difference,lower=f.lower-m.upper,upper=f.upper-m.lower,joint_valid_weight_share=(f.joint_valid_weight+m.joint_valid_weight)/(f.total_weight+m.total_weight)))
 a=pd.DataFrame(rows); frozen=pd.read_csv(R/'inputs/paired_metrics_annual.csv').query('metric=="rd"')
 q=a.merge(frozen,on=['year','item']); assert len(q)==18;err=float(abs(q.joint_valid_estimate-q.estimate).max()); assert err<1e-12
 assert (a.lower<=a.upper).all() and (a.lower>0).all()
 a.to_csv(O/'nonresponse_annual.csv',index=False)
 s=a.groupby('item',sort=True).agg(joint_valid_estimate=('joint_valid_estimate','mean'),lower=('lower','mean'),upper=('upper','mean'),positive_annual_lower=('lower',lambda x:int((x>0).sum())),minimum_annual_lower=('lower','min'),waves=('year','count')).reset_index();s.to_csv(O/'nonresponse_summary.csv',index=False)
 p=pd.read_csv(R/'inputs/paired_metrics.csv').query('metric=="rd"');b=s.merge(p,on='item');assert len(b)==3 and np.max(np.abs(b.joint_valid_estimate-b.estimate))<1e-12
 # Net bias B = (observed minus reference gap in A) minus (same in U).
 # B is signed and may differ by wave; its equal-wave mean is the shift.
 # No validation data: no assumed plausible size or direction.
 # epsilon=D/4 is a balanced per-sex-item shift construction; verify feasibility at the tipping point.
 tip=[]; scenarios=[]
 for row in b.itertuples():
  e=row.estimate/4; z=d[d.item.eq(row.item)]; female=z.sex.eq('women'); pa=z.joint_adverse+np.where(female,-e,e); pu=z.joint_unhappy+np.where(female,e,-e)
  assert pa.between(0,1).all() and pu.between(0,1).all()
  tip.append(dict(item=row.item,estimate=row.estimate,province_lo=row.lo,province_hi=row.hi,net_bias_to_zero=row.estimate,net_bias_to_shift_lower_to_zero=row.lo,balanced_per_cell_shift_to_zero=e,balanced_shift_feasible=True))
  for bias in [-.10,-.05,0,.025,.05,.075,.10,.125,.15]:
   scenarios.append(dict(item=row.item,net_bias=bias,shifted_estimate=row.estimate-bias,shifted_province_lo=row.lo-bias,shifted_province_hi=row.hi-bias))
 pd.DataFrame(tip).to_csv(O/'reporting_bias_tipping.csv',index=False);pd.DataFrame(scenarios).to_csv(O/'reporting_bias_scenarios.csv',index=False)
 # Summary of original Holm families, by metric and direction, calculated from frozen p-values.
 h20=pd.read_csv(R/'inputs/paired_holm20.csv');h48=pd.read_csv(R/'critique_check/all_context_paired.csv'); out=[]
 for metric in ['rd','log_or','log_pr','cohen_h']:
  x=h20[h20.metric.eq(metric)];y=h48[h48.metric.eq(metric)]
  c=x[x.item.isin(ITEMS)];cc=y[y.item.isin(['fear_'+i for i in ITEMS])];f=x[x.item.eq('financial_decline')];econ=y[y.item.isin(['finances_worse','jobs_worse'])]
  out.append(dict(metric=metric,civic_holm20=int(((c.estimate>0)&(c.holm20<.05)).sum()),civic_holm48=int(((cc.estimate>0)&(cc.holm_all48<.05)).sum()),finance_holm20=int(((f.estimate<0)&(f.holm20<.05)).sum()),economic_holm48=int(((econ.estimate<0)&(econ.holm_all48<.05)).sum())))
 out=pd.DataFrame(out); assert out.civic_holm20.sum()==9 and out.civic_holm48.sum()==6 and out.economic_holm48.sum()==7;out.to_csv(O/'multiplicity_counts.csv',index=False)
 print(s.to_string(index=False)); print(pd.DataFrame(tip).to_string(index=False));print(out.to_string(index=False))
 return dict(annual_joint_estimates_reproduced=18,max_annual_error=err,all_18_annual_lower_positive=bool((a.lower>0).all()),three_period_regions_positive=bool((s.lower>0).all()),balanced_cell_shifts_feasible=True,holm_counts_verified=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('data',nargs='?',type=Path);p.add_argument('--aggregate-only',action='store_true');args=p.parse_args();checks={}
 if not args.aggregate_only:
  if args.data is None:p.error('data is required unless --aggregate-only')
  checks.update(calc(args.data))
 checks.update(summarize()); name='AGGREGATE_VALIDATION.json' if args.aggregate_only else 'VALIDATION.json';(O/name).write_text(json.dumps(checks,indent=2)+'\n')
