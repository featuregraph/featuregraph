import numpy as np
import pandas as pd
from scipy.signal import sawtooth
from pathlib import Path
FS=50
rows=[]
for period in (2,3,4,5,8):
 for rise_fraction in (.2,.35,.5,.65,.8):
  for w in (1,10,25,50,75,100):
   for phase in (.137,.381,.729):
    t=np.arange(60*FS)/FS
    # sawtooth rises over fraction of cycle specified by width
    x=pd.Series(sawtooth(2*np.pi*(t/period+phase),width=rise_fraction))
    sm=x.rolling(w,center=True).median().rolling(w,center=True).mean()
    r=sm.diff().gt(0); f=sm.diff().lt(0)
    enter=r.astype(int).diff().eq(1); exit=r.astype(int).diff().eq(-1)
    idx=np.arange(len(x))
    d=pd.DataFrame(dict(r=r,f=f,peak=pd.Series(np.where(exit,idx,np.nan)).ffill(),trough=pd.Series(np.where(enter,idx,np.nan)).ffill(),group=enter.cumsum()))
    o=d.groupby('group').agg(start=('trough','first'),rise=('r','sum'),fall=('f','sum'),peak=('peak','last'))
    o['end']=o.start.shift(-1)
    o=o[o.start.notna()&o.end.notna()&(o.start>=10*FS)&(o.end<=50*FS)]
    o['symmetry']=1-abs(o.rise-o.fall)/(o.rise+o.fall)
    expected=1-abs(2*rise_fraction-1)
    for row in o.itertuples():
     rows.append(dict(period_s=period,rise_fraction=rise_fraction,window_samples=w,phase=phase,expected=expected,measured=row.symmetry,rise_samples=row.rise,fall_samples=row.fall,cycle_samples=row.end-row.start))
d=pd.DataFrame(rows); d.to_csv(Path(__file__).with_name('symmetry_validation_cycles.csv'),index=False)
s=d.groupby(['period_s','rise_fraction','window_samples','expected']).measured.agg(['mean','std','count']).reset_index();s['bias']=s['mean']-s.expected;s.to_csv(Path(__file__).with_name('symmetry_validation_summary.csv'),index=False)
print(s.query('period_s==4 and rise_fraction in [.2,.35,.5]').pivot(index='window_samples',columns='rise_fraction',values='mean').round(4)); print(s.query('window_samples==50 and rise_fraction==.35')[['period_s','mean','count']]);print(s.query('window_samples==50 and rise_fraction==.65')[['period_s','mean','count']]);print(s.query('period_s==4 and rise_fraction==.35'))
