"""Exploratory transfer study; original cycle membership, amplitude and bins preserved."""
from retention_analysis import cycles, aggregate, simulate, T, BASE
from symmetry_refinement import refine
import numpy as np
import pandas as pd
from scipy.signal import sawtooth
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_absolute_error
import zipfile
CONDS=[('sinusoid_in_range','cosine',.20,.35),('triangle_in_range','triangle',.20,.35),('asymmetric_in_range','asymmetric',.20,.35),('flattened_in_range','flattened',.20,.35),('sinusoid_slow','cosine',.12,.19),('sinusoid_fast','cosine',.36,.55),('triangle_fast','triangle',.36,.55)]
TRAIN=range(10000,10600); EVAL=range(40000,40200)
NAMES=[f'{k}_{i}' for i in (1,2) for k in ('period','amplitude','rise','symmetry')]
TARGETS=['damping_ratio','natural_frequency_hz']
def shifted(seed,shape,lo,hi):
    rng=np.random.default_rng(seed); z=rng.uniform(.005,.04); f=rng.uniform(lo,hi); a=rng.uniform(1,2); p=rng.uniform(0,2*np.pi); b=rng.uniform(-.3,.3); n=rng.uniform(.025,.075)
    w=2*np.pi*f; theta=w*np.sqrt(1-z*z)*T+p
    carrier={'cosine':lambda:np.cos(theta),'triangle':lambda:-sawtooth(theta,.5),'asymmetric':lambda:-sawtooth(theta,.65),'flattened':lambda:np.tanh(2*np.cos(theta))/np.tanh(2)}[shape]()
    return a*np.exp(-z*w*T)*carrier+b+rng.normal(0,n,len(T)),[z,f]
def extract(x):
    o=cycles(x); v=o.copy(); anchors=sorted(set([(int(a),False) for a in o.start]+[(int(a),False) for a in o.end]+[(int(a),True) for a in o.peak])); rr={}
    for j,(a,p) in enumerate(anchors):
        rr[a,p]=refine(x,a,anchors[j-1][0] if j else None,anchors[j+1][0] if j+1<len(anchors) else None,50,p)
    valid=0; rpmap={}
    for k,z in o.iterrows():
        a,p,b=int(z.start),int(z.peak),int(z.end); ra,rp,rb=rr[a,False],rr[p,True],rr[b,False]
        if not a<p<b or None in (ra,rp,rb) or not ra<rp<rb:
            v.loc[k,['rise','symmetry']]=np.nan; continue
        valid+=1; rpmap[k]=rp; v.loc[k,'rise']=rp-ra; v.loc[k,'symmetry']=1-abs(2*rp-ra-rb)/(rb-ra)
    # Period remains original: preceding peak may lie outside central selection.
    # Refine only rise/symmetry; isolate shape measurement changes and preserve availability.
    old=aggregate(o)[4:]; new=aggregate(v)[4:]
    return old,new,len(o),valid

def collect(seeds,gen,label):
    rows=[]; audit=[]
    for seed in seeds:
        x,y=gen(seed); a,b,n,m=extract(x); rows.append((y,a,b)); audit.append(dict(condition=label,recording=seed,cycles=n,refined_valid=m))
    return tuple(np.stack(v) for v in zip(*rows)),audit

def main():
    (y,a,b),audit=collect(TRAIN,simulate,'train'); groups={}
    for label,shape,lo,hi in CONDS:
        groups[label],d=collect(EVAL,lambda seed:shifted(seed,shape,lo,hi),label);audit+=d
    with zipfile.ZipFile(BASE/'oscillation-generalization-results (1).zip') as z: archived=pd.read_csv(z.open('predictions.csv'))
    rows=[]; predictions=[]; stats=[]; verification=[]; features=[]
    for label,ids,xx,zz in [('train',TRAIN,a,b)]+[(k,EVAL,v[1],v[2]) for k,v in groups.items()]:
        for method,mat in [('original',xx),('refined',zz)]:
            features.extend(dict(condition=label,recording=i,method=method,**dict(zip(NAMES,r))) for i,r in zip(ids,mat))
    for name,train,variant,ix in [('FG_original',a,1,list(range(8))),('FG_refined',b,2,list(range(8))),('FG_amp_period',a,1,[0,1,4,5]),('FG_no_symmetry',a,1,[0,1,2,4,5,6]),('FG_refined_no_symmetry',b,2,[0,1,2,4,5,6]),('FG_refined_symmetry_only',np.column_stack([b[:,j] if j in (3,7) else a[:,j] for j in range(8)]),3,list(range(8)))]:
        train=train[:,ix]; fill=np.nanmedian(train,axis=0); imp=lambda v:np.where(np.isfinite(v),v,fill); sc=StandardScaler().fit(imp(train));
        for model in [Ridge(alpha=1),RandomForestRegressor(n_estimators=200,random_state=0,n_jobs=2)]:
            model.fit(sc.transform(imp(train)),y); typ=type(model).__name__
            if typ=='Ridge':
                for j,k in enumerate(ix):stats.append(dict(method=name,feature=NAMES[k],mean=sc.mean_[j],sd=sc.scale_[j],weight=model.coef_[0,j],original_weight=model.coef_[0,j]/sc.scale_[j]))
            for label,v in groups.items():
                yy=v[0]; zz=(v[variant] if variant!=3 else np.column_stack([v[2][:,j] if j in (3,7) else v[1][:,j] for j in range(8)]))[:,ix]; p=model.predict(sc.transform(imp(zz)))
                for j,target in enumerate(TARGETS):
                    if name=='FG_original' and typ=='Ridge':
                        r=archived.query('method=="FG8" and model=="Ridge" and condition==@label and target==@target').sort_values('recording'); np.testing.assert_array_equal(r.recording,list(EVAL)); err=np.max(abs(r.pred.to_numpy()-p[:,j])); verification.append(dict(condition=label,target=target,max_abs_diff=err)); np.testing.assert_allclose(r.pred,p[:,j],atol=1e-10,rtol=0)
                    rows.append(dict(method=name,model=typ,condition=label,target=target,r2=r2_score(yy[:,j],p[:,j]),mae=mean_absolute_error(yy[:,j],p[:,j]),bias=np.mean(p[:,j]-yy[:,j]),coverage=np.isfinite(zz).all(1).mean()))
                    predictions.extend(dict(method=name,model=typ,condition=label,target=target,recording=i,true=u,pred=q) for i,u,q in zip(EVAL,yy[:,j],p[:,j]))
    for (label,typ,target),r in archived.query('method=="BC8"').groupby(['condition','model','target']):
        rows.append(dict(method='bycycle_archived',model=typ,condition=label,target=target,r2=r2_score(r.true,r.pred),mae=mean_absolute_error(r.true,r.pred),bias=np.mean(r.pred-r.true),coverage=np.nan))
    for name,data in [('metrics',rows),('predictions',predictions),('coefficients',stats),('verification',verification),('features',features),('audit',audit)]:pd.DataFrame(data).to_csv(BASE/f'refinement_transfer_{name}.csv',index=False)
    m=pd.DataFrame(rows); print(m.query('model=="Ridge" and target=="damping_ratio"').pivot(index='condition',columns='method',values='r2').to_string());print(m.query('model=="Ridge" and target=="natural_frequency_hz"').pivot(index='condition',columns='method',values='r2').to_string());print(pd.DataFrame(audit).groupby('condition')[['cycles','refined_valid']].sum());print(pd.DataFrame(stats).query('feature.str.contains("symmetry")',engine='python').to_string(index=False));print('archive max',pd.DataFrame(verification).max_abs_diff.max())
if __name__=='__main__':main()
