"""Paired morphology diagnostic; reconstruct FG8 and verify archived predictions."""
from pathlib import Path
import zipfile
import numpy as np
import pandas as pd
from scipy.signal import sawtooth
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score,mean_absolute_error
from retention_analysis import simulate,cycles,aggregate,T
BASE=Path(__file__).resolve().parent
NAMES=[f'{k}_{i}' for i in (1,2) for k in ('period','amplitude','rise','symmetry')]
def shifted(seed,asymmetric):
    rng=np.random.default_rng(seed); z=rng.uniform(.005,.04); f=rng.uniform(.20,.35); a=rng.uniform(1,2); p=rng.uniform(0,2*np.pi); b=rng.uniform(-.3,.3); n=rng.uniform(.025,.075)
    w=2*np.pi*f; theta=w*np.sqrt(1-z*z)*T+p
    carrier=-sawtooth(theta,.65) if asymmetric else np.cos(theta)
    return a*np.exp(-z*w*T)*carrier+b+rng.normal(0,n,len(T)),np.array([z,f])
def collect(seeds,gen):
    x=[]; y=[]
    for seed in seeds:
        sig,t=gen(seed); x.append(aggregate(cycles(sig))[4:]); y.append(t)
    return np.array(x),np.array(y)
def main():
    train=range(10000,10600); ids=np.arange(40000,40200)
    X,y=collect(train,simulate); A,t=collect(ids,lambda s:shifted(s,False)); B,u=collect(ids,lambda s:shifted(s,True)); np.testing.assert_array_equal(t,u)
    fill=np.nanmedian(X,axis=0)
    def imp(x):return np.where(np.isfinite(x),x,fill)
    sc=StandardScaler().fit(imp(X)); model=Ridge(alpha=1).fit(sc.transform(imp(X)),y); a=sc.transform(imp(A)); b=sc.transform(imp(B)); p=model.predict(a)[:,0]; q=model.predict(b)[:,0]
    with zipfile.ZipFile(BASE/'oscillation-generalization-results.zip') as z:
        pred=pd.read_csv(z.open('predictions.csv')); co=pd.read_csv(z.open('coefficients.csv'))
    v=pred[(pred.method=='FG8')&(pred.model=='Ridge')&(pred.target=='damping_ratio')]
    c=co[(co.method=='FG8')&(co.target=='damping_ratio')].sort_values('feature').weight.to_numpy()
    print('coef max error',abs(c-model.coef_[0]).max()); np.testing.assert_allclose(c,model.coef_[0],atol=1e-10,rtol=0)
    for label,pp in [('sinusoid_in_range',p),('asymmetric_in_range',q)]:
        r=v[v.condition==label].sort_values('recording'); np.testing.assert_array_equal(r.recording,ids); print(label,'max prediction error',abs(r.pred.to_numpy()-pp).max()); np.testing.assert_allclose(r.pred,pp,atol=1e-10,rtol=0)
    delta=(b-a)*model.coef_[0]; np.testing.assert_allclose(delta.sum(1),q-p,atol=1e-12)
    result=pd.DataFrame(dict(feature=NAMES,weight=model.coef_[0],train_mean=sc.mean_,train_sd=sc.scale_,sin_mean=imp(A).mean(0),asym_mean=imp(B).mean(0),sin_missing=np.isnan(A).sum(0),asym_missing=np.isnan(B).sum(0),mean_contribution_shift=delta.mean(0),mean_abs_shift=abs(delta).mean(0)))
    result.to_csv(BASE/'asymmetry_feature_contributions.csv',index=False); print(result.to_string(index=False)); print('bias',np.mean(p-t[:,0]),np.mean(q-t[:,0]),'shift',np.mean(q-p))
    rows=[]
    for group,ix in [('period',[0,4]),('amplitude',[1,5]),('rise',[2,6]),('symmetry',[3,7]),('all_temporal',[0,2,3,4,6,7]),('all',list(range(8)))]:
        shift=delta[:,ix].sum(1); cf=q-shift
        keep=[i for i in range(8) if i not in ix]
        rows.append(dict(group=group,mean_shift=shift.mean(),mean_abs_shift=abs(shift).mean(),hybrid_r2=r2_score(t[:,0],cf),hybrid_mae=mean_absolute_error(t[:,0],cf),hybrid_bias=np.mean(cf-t[:,0])))
    print(pd.DataFrame(rows).to_string(index=False));pd.DataFrame(rows).to_csv(BASE/'asymmetry_hybrid_diagnostic.csv',index=False)
    pairs=pd.DataFrame(dict(recording=ids,true=t[:,0],sin_pred=p,asym_pred=q));
    for i,k in enumerate(NAMES):
        pairs['sin_'+k]=A[:,i]; pairs['asym_'+k]=B[:,i]; pairs['delta_contribution_'+k]=delta[:,i]
    pairs.to_csv(BASE/'asymmetry_paired_contributions.csv',index=False)
    # independently fitted subset probes, original training only
    rows=[]
    for label,ix in [('full',list(range(8))),('amplitude_only',[1,5]),('no_rise',[0,1,3,4,5,7]),('no_symmetry',[0,1,2,4,5,6]),('amplitude_period',[0,1,4,5]),('amplitude_rise',[1,2,5,6]),('amplitude_symmetry',[1,3,5,7])]:
        s=StandardScaler().fit(imp(X)[:,ix]); m=Ridge(alpha=1).fit(s.transform(imp(X)[:,ix]),y[:,0]);
        for cond,vv in [('sinusoid',A),('asymmetric',B)]:
            pp=m.predict(s.transform(imp(vv)[:,ix]));rows.append(dict(method=label,condition=cond,r2=r2_score(t[:,0],pp),mae=mean_absolute_error(t[:,0],pp),bias=np.mean(pp-t[:,0])))
    pd.DataFrame(rows).to_csv(BASE/'asymmetry_subset_probes.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
if __name__=='__main__':main()
