import numpy as np,pandas as pd,zipfile
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.metrics import r2_score,mean_absolute_error
from scipy.optimize import brentq
T=np.arange(1000)/50
cols=['period','amplitude','rise','symmetry']
def features(x):
    s=pd.Series(x); sm=s.rolling(50,center=True).median().rolling(50,center=True).mean(); r=sm.diff().gt(0); f=sm.diff().lt(0)
    enter=r.astype(int).diff().eq(1); exit=r.astype(int).diff().eq(-1); idx=np.arange(len(x))
    df=pd.DataFrame(dict(raw=s,r=r,f=f,peak=pd.Series(np.where(exit,idx,np.nan)).ffill(),trough=pd.Series(np.where(enter,idx,np.nan)).ffill(),group=enter.cumsum()))
    o=df.groupby('group').agg(start=('trough','first'),rise=('r','sum'),fall=('f','sum'),peak=('peak','last'),hi=('raw','max'),lo=('raw','min'))
    o['end']=o.start.shift(-1); o['period']=o.peak.diff()/50; o['amplitude']=(o.hi-o.lo)/2; o['symmetry']=1-abs(o.rise-o.fall)/(o.rise+o.fall)
    o=o[o.start.notna()&o.end.notna()&o.period.notna()&(o.peak>=250)&(o.peak<750)]
    return np.r_[o.loc[o.peak<500,cols].mean().values,o.loc[o.peak>=500,cols].mean().values]
def wave(z,fn,a,p,b,noise):
    w=2*np.pi*fn; return a*np.exp(-z*w*T)*np.cos(w*np.sqrt(1-z*z)*T+p)+b+noise
def simulate(seed):
    r=np.random.default_rng(seed); z=r.uniform(.005,.04); fn=r.uniform(.20,.35); a=r.uniform(1,2); p=r.uniform(0,2*np.pi); b=r.uniform(-.3,.3); n=r.uniform(.025,.075); return wave(z,fn,a,p,b,r.normal(0,n,len(T))),z
X,y=zip(*[(features(x),z) for x,z in map(simulate,range(10000,10600))]); X=np.array(X); y=np.array(y); fill=np.nanmedian(X,axis=0); X=np.where(np.isfinite(X),X,fill)
models={}
for name,ix in [('full',list(range(8))),('both',[1,5]),('later',[5]),('earlier',[1])]:
    sc=StandardScaler().fit(X[:,ix]); m=Ridge(alpha=1).fit(sc.transform(X[:,ix]),y); models[name]=(ix,sc,m)
def predict(name,x):
    ix,sc,m=models[name]; return m.predict(sc.transform(np.atleast_2d(x)[:,ix]))
V,t=zip(*[(features(x),z) for x,z in map(simulate,range(20000,20200))]); V=np.array(V); V=np.where(np.isfinite(V),V,fill)
with zipfile.ZipFile('/mnt/data/experiment-b-development-results.zip') as z: old=pd.read_csv(z.open('predictions.csv'))
old=old.query('method=="FG_two_bins_8" and model=="Ridge" and target=="damping_ratio"').sort_values('recording')
print('archive max difference',np.max(abs(predict('full',V)-old.pred.to_numpy())),flush=True)
for name in models: print(name,r2_score(t,predict(name,V)),mean_absolute_error(t,predict(name,V)),models[name][2].coef_,flush=True)
rows=[]; attempts=0
for seed in range(30000,30200):
    attempts+=1; r=np.random.default_rng(seed); fn=r.uniform(.20,.35); phase=r.uniform(0,2*np.pi); baseline=r.uniform(-.3,.3); noise=r.normal(0,r.uniform(.025,.075),len(T)); zl=.01; zh=.025; al=r.uniform(1,1.3)
    fl=features(wave(zl,fn,al,phase,baseline,noise))
    if not np.isfinite(fl).all():continue
    def fh(a):return features(wave(zh,fn,a,phase,baseline,noise))
    def obj(a):return fh(a)[5]-fl[5]
    lo,hi=obj(1),obj(2)
    if not np.isfinite([lo,hi]).all() or lo*hi>0:continue
    try: ah=brentq(obj,1,2,xtol=1e-6)
    except ValueError:continue
    h=fh(ah)
    if not np.isfinite(h).all() or abs(h[5]-fl[5])>.001:continue
    for label,z,a,f in [('low',zl,al,fl),('high',zh,ah,h)]:
        rows.append(dict(pair=seed,condition=label,zeta=z,fn=fn,initial_amplitude=a,first_amplitude=f[1],second_amplitude=f[5],**{name:predict(name,f)[0] for name in models}))
D=pd.DataFrame(rows); D.to_csv('/mnt/data/matched_damping_results.csv',index=False)
print('pairs',len(D)//2,'attempts',attempts,flush=True)
L=D[D.condition=='low'].set_index('pair'); H=D[D.condition=='high'].set_index('pair'); delta=H.select_dtypes('number')-L.select_dtypes('number')
print(delta.describe().to_string(),flush=True)
for name in models: print(name,'correct order',sum(delta[name]>1e-6),'mean gap',delta[name].mean(),'MAE',mean_absolute_error(D.zeta,D[name]),'R2',r2_score(D.zeta,D[name]),flush=True)
print(D.head(6).to_string(index=False))
