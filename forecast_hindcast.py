#!/usr/bin/env python3
"""Calibration of the experimental GPS onset estimate in index.html (FC_OFFS).

Makes forecasts 1-10 days before each past episode from the UWEV-CRIM GPS
baseline and records how far off each one was. Needs numpy and pandas.
Run from this folder:  python3 forecast_hindcast.py
"""
# UWEV-CRIM baseline from NGL daily positions
import numpy as np, pandas as pd, urllib.request, json, os
B='https://geodesy.unr.edu/gps_timeseries/IGS20'
def tenv3(url):
    t=urllib.request.urlopen(url,timeout=120).read().decode().strip().split('\n')[1:]
    rows=[]
    for l in t:
        r=l.split()
        if len(r)<13: continue
        mjd=float(r[3]); tt=pd.Timestamp('1858-11-17')+pd.Timedelta(days=mjd)+pd.Timedelta(hours=12)
        rows.append((tt,(float(r[7])+float(r[8]))*1000,(float(r[9])+float(r[10]))*1000,(float(r[11])+float(r[12]))*1000))
    return pd.DataFrame(rows,columns=['t','e','n','u']).set_index('t')
D={}
for st in ['UWEV','CRIM']:
    f=tenv3(f'{B}/tenv3/IGS20/{st}.tenv3'); r=tenv3(f'{B}/rapids/IGS20/{st}.tenv3')
    ov=f.index.intersection(r.index)
    off=(f.loc[ov]-r.loc[ov]).median()
    print(st,'final to',f.index.max().date(),'rapid',r.index.min().date(),'-',r.index.max().date(),'overlap',len(ov),'offset mm',off.round(2).to_dict())
    m=pd.concat([f,(r+off).loc[r.index.difference(f.index)]]).sort_index()
    D[st]=m
la=(19.4209,-155.2911); lb=(19.3953,-155.2738)
k=np.cos(np.radians(la[0])); dx=(lb[1]-la[1])*111.32*k; dy=(lb[0]-la[0])*110.574; L=np.hypot(dx,dy)
J=D['UWEV'].join(D['CRIM'],lsuffix='_a',rsuffix='_b',how='inner'); sN=((J.e_b-J.e_a)*dx+(J.n_b-J.n_a)*dy)/L
print(len(sN), sN.index.max())

# Hindcast over episodes 40-58 (excluding 55)
s=sN
EP=open('index.html',encoding='utf-8').read().split('const EPISODE_TABLE = `')[1].split('`')[0]
ep=pd.DataFrame([l.split('|') for l in EP.split('\n')],columns=['n','s','e']); ep=ep[ep.n.str.isdigit()].reset_index(drop=True)
ep['s']=pd.to_datetime(ep.s)+pd.Timedelta(hours=10); ep['e']=pd.to_datetime(ep.e)+pd.Timedelta(hours=10)
before=lambda t: s[s.index<t].iloc[-1]
ep39=ep[ep.n.astype(int)>=39].reset_index(drop=True)
lev=pd.Series([before(r.s) for r in ep39.itertuples()],index=ep39.n)
over=lev.diff().drop(['39','55'])
print('overshoot mm by episode:',over.round(1).to_dict())
print('overshoot 10/50/90:',over.quantile([.1,.5,.9]).round(1).to_dict())
E=[]
for i in range(1,len(ep39)):
    prev=ep39.iloc[i-1]; cur=ep39.iloc[i]
    if cur.n=='55': continue
    target=before(prev.s)
    for lead in range(1,11):
        tf=cur.s-pd.Timedelta(days=lead)
        w=s[(s.index>prev.e+pd.Timedelta(hours=12))&(s.index<=tf)].iloc[-6:]
        if len(w)<4: continue
        x=(w.index-w.index[0]).total_seconds()/86400; b,a=np.polyfit(x,w.values,1); now=a+b*x[-1]
        if b<=0: continue
        est=w.index[-1]+pd.Timedelta(days=max(0,(target-now)/b))
        E.append((cur.n,lead,(cur.s-est).total_seconds()/86400))
E=pd.DataFrame(E,columns=['ep','lead','off'])
print(len(E),E.ep.nunique(),E.off.quantile([.1,.5,.9]).round(2).to_dict())
json.dump(sorted(round(v,1) for v in E.off),open('forecast-offsets.json','w'))
# current state
last=ep39.iloc[-1]; tgt=before(last.s); post=s[s.index>last.e+pd.Timedelta(hours=12)]
print('target',round(tgt,1),'post-episode first',round(post.iloc[0],1),'latest',post.index[-1].date(),round(post.iloc[-1],1),'n after',len(post))

