#!/usr/bin/env python3
"""Independent aggregate/replicate-weight implementation; no imports from earlier analyses."""
import argparse, pathlib, hashlib, json, zipfile
import numpy as np
import pandas as pd

SPEC={2014:('W9_WGT3','strata','psu'),2015:('W10_WGT3','strata','M5'),2016:('W11_WGT5','strata','psu'),2017:('W12_RAKEDWGT2','strata','psu'),2018:('FINALWGTNOINT_W13','STRATA_W13','PSU_W13'),2019:('FINALWGTNOINT_W14','STRATA_W14','PSU_W14')}
ITEMS={'happy':('Z47',(1,2,3,4),(1,2)), 'very_happy':('Z47',(1,2,3,4),(1,)), 'not_at_all_happy':('Z47',(1,2,3,4),(4,)), 'frequent_fear':('X15B',(1,2,3,4,5),(1,2)), 'family_victimization':('X16',(1,2),(1,)), 'wrong_direction':('X4',(1,2,3),(2,)), 'low_local_influence':('X115',(1,2,3,4),(3,4)), 'unsafe_public_expression':('X71A_2',(1,2,3,4),(3,4)), 'fear_voting':('X26B',(1,2,3),(2,3)), 'fear_demonstration':('X26C',(1,2,3),(2,3)), 'fear_travel':('X26F',(1,2,3),(2,3)), 'finances_worse':('X14A',(1,2,3),(3,)), 'jobs_worse':('X14B',(1,2,3),(3,)), 'would_emigrate':('Z20',(1,2),(1,))}
ITEMS['fear_public_office']=('X26D',(1,2,3),(2,3))
EARLY={k:v for k,v in ITEMS.items() if k in ['family_victimization','wrong_direction','low_local_influence','fear_voting','fear_demonstration','fear_travel','finances_worse','jobs_worse','would_emigrate','frequent_fear']}
EARLY['often_fear_legacy']=('X15',(1,2,3,4),(1,)); EARLY['any_fear_legacy']=('X15',(1,2,3,4),(1,2)); EARLY['any_fear_current']=('X15B',(1,2,3,4,5),(1,2,3))
PUB={2014:(81.2,75.6),2015:(75.6,74.3),2016:(78.8,74.7),2017:(77.9,75.6),2018:(79.9,81.6),2019:(82.,80.7)}
PUBLISHED_RIGHT={2006:44,2007:42,2008:38,2009:42,2010:47,2011:46,2012:52,2013:57}

def mean(y,w):return float(np.sum(y*w)/np.sum(w))
def ratio(mat):
    p=mat[...,1]/mat[...,0]; return p[...,1]-p[...,0]
def cell_est(mat):
    # last axes cell, sex, denominator/numerator; fixed supported cells, recompute target per replicate
    with np.errstate(divide='ignore',invalid='ignore'):
        means=mat[...,1]/mat[...,0]
        total=mat[...,0].sum(axis=-1); shares=total/total.sum(axis=-1,keepdims=True)
        return np.sum(shares*(means[...,1]-means[...,0]),axis=-1)
def replicate(a,est):
    # a indexed by stratum and PSU, each row sufficient statistics for entire frame (including invalid items)
    t=np.stack(a.val); full=t.sum(axis=0); theta=est(full); vs=[]; nlonely=0; invalid=0
    for _,g in a.groupby('h',sort=False):
        n=len(g)
        if n==1:nlonely+=1;continue
        mat=np.stack(g.val); sh=mat.sum(axis=0); reps=full+sh/(n-1)-mat*n/(n-1)
        vals=est(reps)
        if not np.isfinite(vals).all():invalid+=int((~np.isfinite(vals)).sum());continue
        vs.append((n-1)/n*np.sum((vals-theta)**2))
    return theta, np.sqrt(sum(vs)+nlonely*np.mean(vs)) if vs and not invalid else np.nan,np.sqrt(sum(vs)) if not invalid else np.nan,nlonely,invalid

def aggregates(g, item, h, p, standard=False):
    col,valid,positive=item; z=g[g[col].isin(valid)].copy();z['den']=z.w;z['num']=z.w*z[col].isin(positive)
    if standard:
        z['age']=pd.cut(z.Z2,[17,24,34,44,54,120],labels=False).fillna(-1);z['marriage']=z.Z9.where(z.Z9.isin([1,2,3,4]),-1);z['educ']=np.select([z.edu.eq(1),z.edu.isin([2,3,4,5]),z.edu.eq(6)],[1,2,3],default=4)
        z['cell']=pd.factorize(pd.MultiIndex.from_frame(z[['age','M6B','marriage','educ']]))[0];z['sq']=z.w**2
        v=z.groupby(['cell','Z1']).agg(n=('w','size'),sw=('w','sum'),sq=('sq','sum')).unstack(fill_value=0)
        ok=v.index[(v.n[1]>=10)&(v.n[2]>=10)&(v.sw[1]**2/v.sq[1]>=5)&(v.sw[2]**2/v.sq[2]>=5)];keep=z.cell.isin(ok);coverage=z.loc[keep,'w'].sum()/z.w.sum();z=z[keep].copy();z['cell']=z.cell.map({c:i for i,c in enumerate(ok)});ncell=len(ok)
    else:coverage=1;ncell=1;z['cell']=0
    # use a full PSU frame, including zero-contribution PSUs
    frame=g[[h,p]].drop_duplicates().rename(columns={h:'h',p:'p'}); keys=pd.MultiIndex.from_frame(frame); z['psuid']=keys.get_indexer(pd.MultiIndex.from_frame(z[[h,p]]));assert (z.psuid>=0).all()
    mat=np.zeros((len(frame),ncell,2,2)); sex=z.Z1.to_numpy(int)-1; cell=z.cell.to_numpy(int); ps=z.psuid.to_numpy(int)
    np.add.at(mat,(ps,cell,sex,0),z.den);np.add.at(mat,(ps,cell,sex,1),z.num)
    if not standard:mat=mat[:,0,:,:]
    frame=frame.copy();frame['val']=list(mat);f=cell_est if standard else ratio;theta,se,sec,nlonely,invalid=replicate(frame,f); total=mat.sum(axis=0)
    if standard:
        shares=total[...,0].sum(axis=-1);shares/=shares.sum(); mm=(shares[:,None]*(total[...,1]/total[...,0])).sum(axis=0)
    else:mm=total[...,1]/total[...,0]
    return dict(male=mm[0],female=mm[1],gap=theta,jk_se=se,jk_se_lonely_certainty=sec,n_strata=frame.h.nunique(),n_psu=len(frame),lonely=nlonely,invalid_replicates=invalid,retained_weight=coverage,valid_n=len(z))

def main(path,out,prior_zip=None):
    out.mkdir(exist_ok=True,parents=True);r=pd.io.stata.StataReader(path);labels=r.variable_labels();vl=r.value_labels();weights=[c for c in labels if any(x in c.lower() for x in ['wgt','weight'])];cols=sorted(set(weights+['M8','M5','M7','M6B','Z1','Z2','Z9','edu','METHOD1','M23B','M23C','G1','strata','psu','STRATA_W13','PSU_W13','STRATA_W14','PSU_W14']+[v[0] for v in list(ITEMS.values())+list(EARLY.values())]));d=pd.read_stata(path,columns=cols,convert_categoricals=False)
    A=[];B=[];C=[];E=[];F=[];G=[];H=[];J=[];L=[]
    for yr,a in d.groupby('M8'):
        for w in weights:
            q=a[a[w].gt(0)];
            if q.empty:continue
            row=dict(year=yr,weight=w,n=len(q),sum_w=q[w].sum(),kish_n=q[w].sum()**2/(q[w]**2).sum(),female_share=mean(q.Z1.eq(2),q[w]),right_direction=mean(q.X4.eq(1),q[w]),wrong_direction=mean(q.X4.eq(2),q[w]));
            if yr>=2014:
                for sex,name in [(1,'male'),(2,'female')]:
                    t=q[q.Z1.eq(sex)];row[name+'_happy_all']=mean(t.Z47.isin([1,2]),t[w]);t=t[t.Z47.between(1,4)];row[name+'_happy_valid']=mean(t.Z47.isin([1,2]),t[w]);
                row['happy_all']=mean(q.Z47.isin([1,2]),q[w]);
            A.append(row)
        if yr in SPEC:
            w,h,p=SPEC[yr];g=a[a[w].gt(0)].copy().rename(columns={w:'w'});g['province_residence']=g.M7*10+g.M6B;g['all_stratum']=0;g['primary_nested']=pd.factorize(pd.MultiIndex.from_frame(g[[h,p]]))[0]
            # retain nominal source identifiers; M5 proxy not a confirmed PSU
            C.append(dict(year=yr,archive_n=len(a),selected_n=len(g),excluded_n=len(a)-len(g),excluded_men=int((a[~a[w].gt(0)].Z1==1).sum()),excluded_women=int((a[~a[w].gt(0)].Z1==2).sum()),method1_n=int(a.METHOD1.notna().sum()),randomwalk_n=int(a.METHOD1.eq(1).sum()),mismatch_method1=int((a[w].gt(0)!=a.METHOD1.eq(1)).sum()) if a.METHOD1.notna().all() else np.nan,selected_weight=w,stratum=h,psu=p,n_strata=g[h].nunique(),n_nested_psu=g.groupby([h,p]).ngroups,n_m5=g.M5.nunique(),n_province_residence=g.province_residence.nunique(),psu_cross_province=int((g.groupby(p).M7.nunique()>1).sum()),psu_cross_stratum=int((g.groupby(p)[h].nunique()>1).sum()),m5_cross_province=int((g.groupby('M5').M7.nunique()>1).sum()),max_psu_n=g.groupby([h,p]).size().max(),median_psu_n=g.groupby([h,p]).size().median(),sex_mixed_psu=int((g.groupby([h,p]).Z1.nunique()>1).sum()),female_weight_share=mean(g.Z1.eq(2),g.w)))
            for name,it in ITEMS.items():
                if not g[it[0]].isin(it[1]).any():continue
                for design,hh,pp in [('archive',h,p),('unstratified_archive','all_stratum','primary_nested'),('province_residence_m5','province_residence','M5')]:
                    B.append(dict(year=yr,item=name,design=design,**aggregates(g,it,hh,pp)))
                H.append(dict(year=yr,item=name,**aggregates(g,it,h,p,True)))
            # publication benchmark all respondents; do not select alternate weight to match outcome
            for s,pub in zip([1,2],PUB[yr]):
                q=g[g.Z1.eq(s)]; est=100*mean(q.Z47.isin([1,2]),q.w);J.append(dict(year=yr,sex=s,published=pub,reconstructed=est,delta_pp=est-pub,rounding_match=round(est,1)==pub))
            # common archive design check for national mood and alternate weight impacts
        if yr<2014:
            candidates=[f'W{yr-2005}_WGT'] if yr<2013 else ['W8_WGT1','W8_WGT2','W8_WGT3','W8_WGT4']
            for wc in candidates:
                g=a[a[wc].gt(0)].copy();g['w']=g[wc];
                for name,(col,valid,pos) in EARLY.items():
                    q=g[g[col].isin(valid)];
                    if len(q)==0:continue
                    m=q[q.Z1.eq(1)];f=q[q.Z1.eq(2)];
                    if m.empty or f.empty:continue
                    male=mean(m[col].isin(pos),m.w);female=mean(f[col].isin(pos),f.w);E.append(dict(year=yr,weight=wc,item=name,n=len(q),valid_weight=q.w.sum()/g.w.sum(),male=male,female=female,gap=female-male,overall=mean(q[col].isin(pos),q.w),overall_all=mean(g[col].isin(pos),g.w),status='quarantined_sample_count' if yr==2012 else 'candidate_coding_only'))
                L.append(dict(year=yr,weight=wc,archive_n=len(a),selected_n=len(g),published_right_direction_pct=PUBLISHED_RIGHT[yr],reconstructed_right_direction_pct=100*mean(g.X4.eq(1),g.w),rounding_match=round(100*mean(g.X4.eq(1),g.w))==PUBLISHED_RIGHT[yr]))
        if yr in [2016,2018]:
            for c in (['W11_GIZ_WGT1','W11_GIZ_WGT2'] if yr==2016 else ['GIZUNIFORMWGT_W13','GIZPROPORTIONALWGT_W13']):
                t=a[a[c].gt(0)];q=t[t.G1.between(1,5)];F.append(dict(year=yr,weight=c,n_weighted=len(t),n_item_nonmissing=int(t.G1.notna().sum()),n_valid=len(q),all_nonmissing=int(a.G1.notna().sum()),n_item_without_positive_weight=int((a.G1.notna()&~a[c].gt(0)).sum()),provinces=';'.join(str(i) for i in sorted(t.M7.unique())),weighted_female_share=mean(t.Z1.eq(2),t[c]),valid_weight=q[c].sum()/t[c].sum()))
                for s in [1,2]:
                    z=q[q.Z1.eq(s)];
                    for cat in range(1,6): G.append(dict(year=yr,weight=c,sex=s,category=cat,n=len(z),pct=100*mean(z.G1.eq(cat),z[c])))
        print(yr,flush=True)
    for filename,rows in [('weights_all',A),('raw_independent',B),('design_audit',C),('early_candidate',E),('giz_coverage',F),('giz_item_distribution',G),('standardized_independent',H),('publication_replication',J),('early_mood_benchmark',L)]:pd.DataFrame(rows).to_csv(out/(filename+'.csv'),index=False)
    def summary(df,keys):
        rows=[]
        for key,z in df.groupby(keys):
            if not isinstance(key,tuple):key=(key,)
            n=len(z);se=np.sqrt(np.sum(z.jk_se**2))/n if z.jk_se.notna().all() else np.nan;gap=z.gap.mean();rows.append(dict(zip(keys,key))|dict(waves=n,male=z.male.mean(),female=z.female.mean(),gap=gap,se=se,lo=gap-1.96*se,hi=gap+1.96*se,invalid=int(z.invalid_replicates.sum()),retained_weight=z.retained_weight.mean()))
        return pd.DataFrame(rows)
    b=pd.DataFrame(B);s=pd.DataFrame(H);raw=summary(b,['item','design']);std=summary(s,['item']);raw.to_csv(out/'raw_summary.csv',index=False);std.to_csv(out/'standardized_summary.csv',index=False);summary(b[b.year!=2014],['item','design']).to_csv(out/'raw_ex2014_summary.csv',index=False)
    if prior_zip:
        with zipfile.ZipFile(prior_zip) as z:
            pa=pd.read_csv(z.open('results/annual.csv'));ps=pd.read_csv(z.open('results/standardized.csv'))
        checks=[]
        for kind,x,y in [('raw',b[b.design=='archive'],pa),('standardized',s,ps)]:
            t=x.merge(y,on=['year','item'],suffixes=('_new','_old'));t['abs_delta']=abs(t.gap-t.gap_f_minus_m);t['se_ratio']=t.jk_se/t.se;t['kind']=kind;checks.append(t[['kind','year','item','gap','gap_f_minus_m','abs_delta','jk_se','se','se_ratio','invalid_replicates']]);
        pd.concat(checks).to_csv(out/'prior_comparison.csv',index=False)
    with open(path,'rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
    (out/'manifest.json').write_text(json.dumps({'source':path.name,'sha256':digest,'n':len(d),'weights':SPEC,'items':ITEMS,'early_items':EARLY,'software':{'numpy':np.__version__,'pandas':pd.__version__}},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=pathlib.Path);p.add_argument('--out',type=pathlib.Path,default=pathlib.Path('results'));p.add_argument('--prior',type=pathlib.Path);a=p.parse_args();main(a.input,a.out,a.prior)
