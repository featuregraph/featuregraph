"""Exploratory Experiment B retention sensitivity; reconstruct original FeatureGraph operations.
Run with the archived bycycle-comparison-results.zip in the same directory.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import r2_score,mean_absolute_error,mean_squared_error
import zipfile,json,sklearn
BASE=Path(__file__).resolve().parent
T=np.arange(1000)/50
COLS=['period','amplitude','rise','symmetry']
TARGETS=['damping_ratio','natural_frequency_hz']
def simulate(seed):
    r=np.random.default_rng(seed); z=r.uniform(.005,.04); fn=r.uniform(.20,.35); a=r.uniform(1,2); p=r.uniform(0,2*np.pi); b=r.uniform(-.3,.3); n=r.uniform(.025,.075)
    w=2*np.pi*fn
    return a*np.exp(-z*w*T)*np.cos(w*np.sqrt(1-z*z)*T+p)+b+r.normal(0,n,len(T)),[z,fn]
def cycles(x):
    s=pd.Series(x); sm=s.rolling(50,center=True).median().rolling(50,center=True).mean(); r=sm.diff().gt(0); f=sm.diff().lt(0)
    enter=r.astype(int).diff().eq(1); exit=r.astype(int).diff().eq(-1); idx=np.arange(len(x))
    df=pd.DataFrame(dict(raw=s,r=r,f=f,peak=pd.Series(np.where(exit,idx,np.nan)).ffill(),trough=pd.Series(np.where(enter,idx,np.nan)).ffill(),group=enter.cumsum()))
    o=df.groupby('group').agg(start=('trough','first'),rise=('r','sum'),fall=('f','sum'),peak=('peak','last'),hi=('raw','max'),lo=('raw','min'))
    o['end']=o.start.shift(-1); o['period']=o.peak.diff()/50; o['amplitude']=(o.hi-o.lo)/2; o['symmetry']=1-abs(o.rise-o.fall)/(o.rise+o.fall)
    return o[o.start.notna()&o.end.notna()&(o.peak>=250)&(o.peak<750)]
def aggregate(o):
    return np.r_[o[COLS].mean().values,o.loc[o.peak<500,COLS].mean().values,o.loc[o.peak>=500,COLS].mean().values]
def collect(seeds):
    y=[]; old=[]; new=[]; counts=[]
    for seed in seeds:
        x,t=simulate(seed); o=cycles(x); p=o[o.period.notna()]; y.append(t); old.append(aggregate(p)); new.append(aggregate(o)); counts.append((len(p),len(o)))
    return np.array(y),np.array(old),np.array(new),np.array(counts)
def main():
    train=np.arange(10000,10600); test=np.arange(20000,20200)
    y,a,b,ct=collect(train); t,c,d,cv=collect(test)
    with zipfile.ZipFile(BASE/'bycycle-comparison-results.zip') as z:
        archived=pd.read_csv(z.open('predictions.csv')); archived_metrics=pd.read_csv(z.open('metrics.csv'))
    metrics=[]; preds=[]; cov=[]; coefs=[]; diff=[]
    for dim,sl in [(4,slice(0,4)),(8,slice(4,12))]:
        X,Z=a[:,sl],c[:,sl]; U,V=b[:,sl],d[:,sl]; old_missing=~np.isfinite(Z).all(1)
        names=COLS if dim==4 else [f'{k}_{i}' for i in (1,2) for k in COLS]
        for policy,h,j in [('original',X,Z),('retain',U,V)]:
            cov.append(dict(dim=dim,policy=policy,train_complete=np.isfinite(h).all(1).sum(),validation_complete=np.isfinite(j).all(1).sum(),train_amplitude_complete=np.isfinite(h[:,[1] if dim==4 else [1,5]]).all(1).sum(),validation_amplitude_complete=np.isfinite(j[:,[1] if dim==4 else [1,5]]).all(1).sum(),validation_missing_period_cells=int(np.isnan(j[:,[0] if dim==4 else [0,4]]).sum())))
            fill=np.nanmedian(h,axis=0); H=np.where(np.isfinite(h),h,fill); J=np.where(np.isfinite(j),j,fill); sc=StandardScaler().fit(H)
            for model in [Ridge(alpha=1),RandomForestRegressor(n_estimators=200,random_state=0,n_jobs=2)]:
                model.fit(sc.transform(H),y); label=type(model).__name__; p=model.predict(sc.transform(J))
                if policy=='original':
                    key='FG_mean_4' if dim==4 else 'FG_two_bins_8'
                    for i,target in enumerate(TARGETS):
                        old=archived[(archived.method==key)&(archived.model==label)&(archived.target==target)].sort_values('recording')
                        diff.append(dict(dim=dim,model=label,target=target,max_abs_diff=float(np.max(np.abs(old.pred.to_numpy()-p[:,i])))))
                for mode,pp in [(policy,p)]+([('retain_frozen_original_model',model.predict(sc.transform(np.where(np.isfinite(V),V,fill))))] if policy=='original' else []):
                    for i,target in enumerate(TARGETS):
                        for subset,mask in [('all',np.ones(len(test),bool)),('original_complete',~old_missing),('original_incomplete',old_missing)]:
                            if not mask.any():continue
                            q=t[mask,i]; v=pp[mask,i]; metrics.append(dict(dim=dim,policy=mode,model=label,target=target,subset=subset,n=len(q),r2=r2_score(q,v) if len(q)>1 else np.nan,mae=mean_absolute_error(q,v),rmse=np.sqrt(mean_squared_error(q,v))))
                        preds.extend(dict(dim=dim,policy=mode,model=label,target=target,recording=int(k),true=u,pred=v,original_complete=bool(not m)) for k,u,v,m in zip(test,t[:,i],pp[:,i],old_missing))
                if label=='Ridge':
                    for i,target in enumerate(TARGETS):
                        coefs.extend(dict(dim=dim,policy=policy,target=target,feature=k,coefficient=w) for k,w in zip(names,model.coef_[i]))
        # amplitude-only ablation, fit separately on same split
        ix=[1] if dim==4 else [1,5]
        for policy,h,j in [('original_amplitudes',X[:,ix],Z[:,ix]),('retain_amplitudes',U[:,ix],V[:,ix])]:
            fill=np.nanmedian(h,axis=0); H=np.where(np.isfinite(h),h,fill); J=np.where(np.isfinite(j),j,fill); sc=StandardScaler().fit(H); model=Ridge(alpha=1).fit(sc.transform(H),y[:,0]); p=model.predict(sc.transform(J)); metrics.append(dict(dim=dim,policy=policy,model='Ridge',target=TARGETS[0],subset='all',n=len(t),r2=r2_score(t[:,0],p),mae=mean_absolute_error(t[:,0],p),rmse=np.sqrt(mean_squared_error(t[:,0],p))))
    for name,data in [('metrics',metrics),('coverage',cov),('coefficients',coefs),('predictions',preds),('archive_verification',diff)]:
        pd.DataFrame(data).to_csv(BASE/f'retention_{name}.csv',index=False)
    pd.DataFrame({'recording':test,'old_cycles':cv[:,0],'retained_cycles':cv[:,1],'old_complete_8':np.isfinite(c[:,4:]).all(1),'new_complete_8':np.isfinite(d[:,4:]).all(1),'new_amp1':d[:,5],'new_amp2':d[:,9]}).to_csv(BASE/'retention_recording_audit.csv',index=False)
    print(pd.DataFrame(diff).to_string(index=False));print(pd.DataFrame(cov).to_string(index=False));print(pd.DataFrame(metrics).query('subset=="all"').to_string(index=False));print(pd.DataFrame(metrics).query('dim==8 and target=="damping_ratio" and model=="Ridge"').to_string(index=False));print('versions',np.__version__,pd.__version__,sklearn.__version__)
if __name__=='__main__':main()
