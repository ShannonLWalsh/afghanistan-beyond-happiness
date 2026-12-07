"""Reconstruct additional X26D marginal archived-cluster estimates; keep original 14 rows unchanged."""
from pathlib import Path
import sys
import pandas as pd,numpy as np
from design_reference import SPEC,ITEMS,aggregates
R=Path(__file__).resolve().parent; I=R/'inputs'
item='fear_public_office'; it=ITEMS[item]
def main(path):
 cols=set(['M8','M7','M6B','Z1','Z2','Z9','edu','X26D']+[c for s in SPEC.values() for c in s]); d=pd.read_stata(path,columns=list(cols),convert_categoricals=False)
 raw=[];std=[]
 for y,(wc,h,p) in SPEC.items():
  g=d[d.M8.eq(y)&d[wc].gt(0)&d.Z1.isin([1,2])].copy().rename(columns={wc:'w'})
  for z,arr in [(False,raw),(True,std)]:arr.append(dict(year=y,item=item,design='archive',**aggregates(g,it,h,p,z)))
 a=pd.DataFrame(raw);b=pd.DataFrame(std);assert a.invalid_replicates.sum()+b.invalid_replicates.sum()==0
 def ci(d):
  gap=d.gap.mean();se=np.sqrt((d.jk_se**2).sum())/len(d);return gap,gap-1.96*se,gap+1.96*se
 gap,lo,hi=ci(a);st,sl,sh=ci(b)
 row=dict(item=item,waves=6,male=a.male.mean(),female=a.female.mean(),gap=gap,lo=lo,hi=hi,std_gap=st,std_lo=sl,std_hi=sh,std_retained_weight=b.retained_weight.mean())
 def append(name,z,after=None):
  p=I/f'{name}.csv';orig=pd.read_csv(p);orig=orig[orig.item.ne(item)]; z=z[orig.columns];
  if after is None:out=pd.concat([orig,z],ignore_index=True)
  else:
   idx=orig.index[orig.item.eq(after)][-1]; pos=orig.index.get_loc(idx)+1;out=pd.concat([orig.iloc[:pos],z,orig.iloc[pos:]],ignore_index=True)
  out.to_csv(p,index=False)
 append('table_historical',pd.DataFrame([row]),'fear_voting');append('archive_annual_all',a);append('figure_annual_data',a)
 b.to_csv(I/'public_office_archive_standardized.csv',index=False)
 print(row)
if __name__=='__main__':main(sys.argv[1])
