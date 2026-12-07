"""Targeted descriptive battery-dependence check. No respondent records are exported."""
from pathlib import Path
from itertools import combinations
import argparse, numpy as np,pandas as pd
from design_reference import SPEC
R=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('data',type=Path);args=p.parse_args()
items={'voting':'X26B','demonstration':'X26C','public_office':'X26D'}
d=pd.read_stata(args.data,columns=['M8','Z1','Z47',*items.values(),*[v[0] for v in SPEC.values()]],convert_categoricals=False)
rows=[]
for year,(wt,_,__) in SPEC.items():
 a=d[d.M8.eq(year)&d[wt].gt(0)&d.Z1.isin([1,2])&d.Z47.isin([1,2,3,4])&d[list(items.values())].isin([1,2,3]).all(axis=1)]
 for sex,g in a.groupby('Z1'):
  w=g[wt].to_numpy(); x=g[list(items.values())].isin([2,3]).to_numpy(float); mu=np.average(x,axis=0,weights=w); v=x-mu; cov=(v*w[:,None]).T@v/w.sum(); cor=cov/np.sqrt(np.outer(cov.diagonal(),cov.diagonal()))
  for i,j in combinations(range(3),2):rows.append(dict(year=year,sex='men' if sex==1 else 'women',item1=list(items)[i],item2=list(items)[j],n=len(g),correlation=cor[i,j]))
a=pd.DataFrame(rows); a.to_csv(R/'inputs/battery_correlations_annual.csv',index=False); s=a.groupby(['sex','item1','item2']).correlation.agg(['mean','min','max','count']).reset_index();s.to_csv(R/'inputs/battery_correlations_summary.csv',index=False);print(s.to_string(index=False));assert len(a)==36 and (s['count']==6).all()
