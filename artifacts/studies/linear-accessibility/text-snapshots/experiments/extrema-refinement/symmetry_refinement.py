"""Exploratory raw-extremum refinement of smoothed cycle anchors.
Reuses the reconstructed state logic from symmetry_validation.py.
No fitting, no change to detected cycle membership. Search each anchor in a
fixed +/- half-window neighborhood, clipped at midpoints to adjacent anchors.
Evaluate clean and additive-noise triangular carriers, excluding edges.
"""
import numpy as np
import pandas as pd
from scipy.signal import sawtooth
from pathlib import Path
FS=50
BASE=Path(__file__).resolve().parent

def detect(x,w):
    sm=pd.Series(x).rolling(w,center=True).median().rolling(w,center=True).mean()
    r=sm.diff().gt(0); f=sm.diff().lt(0)
    enter=r.astype(int).diff().eq(1); exit=r.astype(int).diff().eq(-1)
    idx=np.arange(len(x))
    d=pd.DataFrame(dict(r=r,f=f,peak=pd.Series(np.where(exit,idx,np.nan)).ffill(),trough=pd.Series(np.where(enter,idx,np.nan)).ffill(),group=enter.cumsum()))
    o=d.groupby('group').agg(start=('trough','first'),rise=('r','sum'),fall=('f','sum'),peak=('peak','last'))
    o['end']=o.start.shift(-1)
    return o[o.start.notna()&o.end.notna()&(o.start>=10*FS)&(o.end<=50*FS)]

def refine(x,a,prev,nxt,w,peak):
    # The event index is one sample after the turning point for strict slopes.
    a=int(a)-1; prev=int(prev)-1 if prev is not None else None; nxt=int(nxt)-1 if nxt is not None else None
    radius=max(1,w//2)
    lo=max(0,a-radius, (prev+a)//2+1 if prev is not None else 0)
    hi=min(len(x)-1,a+radius, (a+nxt)//2 if nxt is not None else len(x)-1)
    if hi<lo:return None
    return lo+int(np.argmax(x[lo:hi+1]) if peak else np.argmin(x[lo:hi+1]))

def run():
    rows=[]; coverage=[]
    for period in (2,3,4,5,8):
     for frac in (.2,.35,.5,.65,.8):
      for w in (10,25,50,75,100):
       for phase_id,phase in enumerate((.137,.381,.729)):
        t=np.arange(60*FS)/FS; clean=sawtooth(2*np.pi*(t/period+phase),width=frac)
        for noise in (0,.05,.15):
         x=clean+noise*np.random.default_rng(7000+phase_id).standard_normal(len(t))
         o=detect(x,w); anchors=sorted(set([(int(v),False) for v in o.start]+[(int(v),False) for v in o.end]+[(int(v),True) for v in o.peak if np.isfinite(v)]))
         rr={}
         for j,(a,p) in enumerate(anchors):
          prev=anchors[j-1][0] if j else None; nxt=anchors[j+1][0] if j+1<len(anchors) else None
          rr[a,p]=refine(x,a,prev,nxt,w,p)
         nvalid=0; expected=1-abs(2*frac-1)
         for z in o.itertuples():
          a,p,b=int(z.start),int(z.peak) if np.isfinite(z.peak) else -1,int(z.end)
          if not a<p<b:continue
          ra,rp,rb=rr[a,False],rr[p,True],rr[b,False]
          if None in (ra,rp,rb) or not ra<rp<rb:continue
          nvalid+=1
          old=1-abs(z.rise-z.fall)/(z.rise+z.fall)
          new=1-abs(2*rp-ra-rb)/(rb-ra)
          # Match each anchor to the nearest ideal continuous extrema; also check cycle identity.
          true_a=(round(a/(period*FS)+phase)-phase)*period*FS
          true_p=true_a+frac*period*FS; true_b=true_a+period*FS
          rows.append(dict(period_s=period,rise_fraction=frac,window_samples=w,phase=phase,noise_sd=noise,expected=expected,original=old,refined=new,start=a,peak=p,end=b,refined_start=ra,refined_peak=rp,refined_end=rb,cycle_length_ratio=(rb-ra)/(period*FS),original_peak_abs_error_s=abs(p-1-true_p)/FS,refined_peak_abs_error_s=abs(rp-true_p)/FS))
         coverage.append(dict(period_s=period,rise_fraction=frac,window_samples=w,phase=phase,noise_sd=noise,detected=len(o),refined_valid=nvalid,nominal_cycles=40/period))
    d=pd.DataFrame(rows); d.to_csv(BASE/'symmetry_refinement_cycles.csv',index=False)
    cov=pd.DataFrame(coverage);cov.to_csv(BASE/'symmetry_refinement_coverage.csv',index=False)
    for k in ['original','refined']:d[k+'_abs_error']=abs(d[k]-d.expected)
    keys=['period_s','rise_fraction','window_samples','noise_sd','expected']
    s=d.groupby(keys).agg(original_mean=('original','mean'),refined_mean=('refined','mean'),original_mae=('original_abs_error','mean'),refined_mae=('refined_abs_error','mean'),n=('original','size'),length_ratio=('cycle_length_ratio','mean')).reset_index();s.to_csv(BASE/'symmetry_refinement_summary.csv',index=False)
    print(s.query('period_s==4 and rise_fraction==.35 and noise_sd==0').to_string(index=False))
    print(s.query('window_samples==50 and rise_fraction==.35').to_string(index=False))
    print(d.query('window_samples==50').groupby('noise_sd')[['original_abs_error','refined_abs_error']].mean())
    print(cov.query('window_samples==50').groupby('noise_sd')[['detected','refined_valid','nominal_cycles']].sum())
if __name__=='__main__':run()
