"""F52 research scout 2026-12-12. Rules fixed BEFORE testing. Crypto Binance.US daily (cache); forex Fed H.10 daily closes only.
K crypto Keltner breakout (volatility breakout): close>SMA200 and close>EMA20+2*ATR20 and previous close was NOT above its own band (fresh) -> long at close.
  Exit close<EMA20. Stop 3 ATR(20).
F crypto weekend hold (documented weekend/day-of-week crypto anomaly): Friday (UTC) close, if close>SMA200 -> long; exit Monday close. Stop 3 ATR(20).
T forex Thursday-Friday drift (EUR strong Fridays, vendor/AEA intraday notes): long EUR/USD and GBP/USD at Thursday close, exit Friday close, stop 3 ATR(20).
Same sims/coins/halves/fees as F51."""
import sys, os, io, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_o=sys.stdout; sys.stdout=io.StringIO()
import f46_scout as c46, f47_fx_close as f47
sys.stdout=_o
def ema(c,n):
    k=2/(n+1); e=[c[0]]
    for x in c[1:]: e.append(e[-1]+k*(x-e[-1]))
    return e
def ksig(b):
    c=[x["c"] for x in b]; a=c46.atr(b); e=ema(c,20); n=len(b); sig=[None]*n
    up=lambda i: a[i] and c[i]>e[i]+2*a[i]
    for k in range(210,n-1):
        if not a[k] or not a[k-1]: continue
        if c[k]>sum(c[k-199:k+1])/200 and up(k) and not up(k-1):
            sig[k]=(c[k]-3*a[k], lambda j: c[j]<e[j])
    return sig
def fsig(b):
    c=[x["c"] for x in b]; a=c46.atr(b); n=len(b); sig=[None]*n
    for k in range(210,n-4):
        if not a[k]: continue
        d=dt.datetime.fromtimestamp(b[k]["ts"]/1000,dt.timezone.utc)
        if d.weekday()==4 and c[k]>sum(c[k-199:k+1])/200:
            sig[k]=(c[k]-3*a[k], lambda j,k=k: j>=k+3)
    return sig
def tsig(ds,c):
    n=len(c); out=[None]*n
    tr=[0]+[abs(c[i]-c[i-1]) for i in range(1,n)]
    for k in range(25,n-1):
        if dt.date.fromisoformat(ds[k]).weekday()==3 and dt.date.fromisoformat(ds[k+1]).weekday()==4 and (dt.date.fromisoformat(ds[k+1])-dt.date.fromisoformat(ds[k])).days==1:
            a=sum(tr[k-19:k+1])/20
            out[k]=(1,c[k]-3*a,lambda j,k=k: j>=k+1)
    return out
def crypto():
    data={c:c46.load(c) for c in c46.SEEN+c46.UNSEEN}
    for nm,fn in (("K",ksig),("F",fsig)):
      for fee in (0.0035,0.0002):
        for grp,coins in (("seen",c46.SEEN),("unseen",c46.UNSEEN)):
            for name,t0,t1 in (("1st",0,c46.CUT),("2nd",c46.CUT,None)):
                rs=[c46.sim(data[c],fn(data[c]),fee,t0,t1) for c in coins]
                print("%s fee %.2f%% %-6s %s half: avg %+6.1f%% worst dd %5.1f%% avg PF %.2f trades %4d coins+ %d/%d"%(nm,fee*100,grp,name,
                    sum(r["ret"] for r in rs)/len(rs),max(r["dd"] for r in rs),sum(r["pf"] for r in rs)/len(rs),sum(r["n"] for r in rs),sum(r["ret"]>0 for r in rs),len(rs)))
def forex():
    H=[("2012-18","2012-03-01","2019-01-01"),("2019-now","2019-01-01","2099")]
    for p,cn in (("EURUSD","Euro"),("GBPUSD","United Kingdom")):
        d,c=f47.load(cn); sg=tsig(d,c)
        for hn,a,b in H: print("T Thu-Fri long",p,hn,"ret %+6.1f%% dd %4.1f%% PF %.2f trades %d"%f47.sim(d,c,sg,a,b))
def overlap():
    # K entries while Donchian-20 (close>prior 20d high, exit close<prior 10d low) position open
    tot=ov=0
    for cn in c46.SEEN:
        b=c46.load(cn); c=[x["c"] for x in b]; s=ksig(b); pos=False; op=[False]*len(b)
        for i in range(21,len(b)):
            if not pos and c[i]>max(x["h"] for x in b[i-20:i]): pos=True
            elif pos and c[i]<min(x["l"] for x in b[i-10:i]): pos=False
            op[i]=pos
        for i,x in enumerate(s):
            if x: tot+=1; ov+=op[i]
    print("K overlap with Donchian-20: %d of %d entries"%(ov,tot))
if __name__=="__main__":
    crypto(); forex(); overlap()
