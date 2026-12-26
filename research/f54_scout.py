"""F54 research scout 2026-12-26. Rules fixed BEFORE testing. Crypto Binance.US daily (refreshed fetch), forex Fed H.10 daily closes only.
M crypto MACD(12,26,9) zero-line trend: MACD crosses above signal while MACD>0 and close>SMA200 -> long; exit MACD<signal. Stop 3 ATR(20).
P crypto bounce off SMA50 in uptrend: close>SMA200, SMA50 rising (SMA50 > SMA50 10 days ago), low<=SMA50, close>SMA50 and close>open -> long;
  exit close<SMA50 or 20 bars. Stop 3 ATR(20).
V forex compression breakout both ways: 10-day close range (max-min of closes k-10..k-1) < 0.5 x mean 10-day range over prior 60 days;
  close breaks above (below) the prior 10-day close high (low) -> go with it; exit after 5 days, stop 3 x mean abs daily change(20).
Same sims/coins/halves/fees as F53."""
import sys, os, io, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_o=sys.stdout; sys.stdout=io.StringIO()
import f46_scout as c46, f47_fx_close as f47
sys.stdout=_o
c46.CACHE=os.environ.get("F54_CACHE","/tmp/f54cache"); os.makedirs(c46.CACHE,exist_ok=True)
def ema(x,n):
    k=2/(n+1); o=[x[0]]
    for v in x[1:]: o.append(o[-1]+k*(v-o[-1]))
    return o
def msig(b):
    c=[x["c"] for x in b]; a=c46.atr(b); n=len(b); sig=[None]*n
    m=[p-q for p,q in zip(ema(c,12),ema(c,26))]; s=ema(m,9)
    sma=lambda i,w: sum(c[i-w+1:i+1])/w
    for k in range(210,n-1):
        if a[k] and m[k]>s[k] and m[k-1]<=s[k-1] and m[k]>0 and c[k]>sma(k,200):
            sig[k]=(c[k]-3*a[k], lambda j: m[j]<s[j])
    return sig
def psig(b):
    c=[x["c"] for x in b]; a=c46.atr(b); n=len(b); sig=[None]*n
    sma=lambda i,w: sum(c[i-w+1:i+1])/w
    for k in range(210,n-1):
        s50=sma(k,50)
        if a[k] and c[k]>sma(k,200) and s50>sma(k-10,50) and b[k]["l"]<=s50 and c[k]>s50 and c[k]>b[k]["o"]:
            sig[k]=(c[k]-3*a[k], lambda j,k=k: c[j]<sma(j,50) or j-k>=20)
    return sig
def crypto():
    data={cn:c46.load(cn) for cn in c46.SEEN+c46.UNSEEN}
    print("last bar", __import__("datetime").datetime.fromtimestamp(data["BTC"][-1]["ts"]/1000, __import__("datetime").timezone.utc))
    for nm,fn in (("M",msig),("P",psig)):
      for fee in (0.0035,0.0002):
        for grp,coins in (("seen",c46.SEEN),("unseen",c46.UNSEEN)):
            for name,t0,t1 in (("1st",0,c46.CUT),("2nd",c46.CUT,None)):
                rs=[c46.sim(data[c],fn(data[c]),fee,t0,t1) for c in coins]
                print("%s fee %.2f%% %-6s %s half: avg %+6.1f%% worst dd %5.1f%% avg PF %.2f trades %4d coins+ %d/%d"%(nm,fee*100,grp,name,
                    sum(r["ret"] for r in rs)/len(rs),max(r["dd"] for r in rs),sum(r["pf"] for r in rs)/len(rs),sum(r["n"] for r in rs),sum(r["ret"]>0 for r in rs),len(rs)))
    tot={"M":0,"P":0}; ov={"M":0,"P":0}
    for cn in c46.SEEN:
        b=data[cn]; c=[x["c"] for x in b]; pos=False; op=[False]*len(b)
        for i in range(21,len(b)):
            if not pos and c[i]>max(x["h"] for x in b[i-20:i]): pos=True
            elif pos and c[i]<min(x["l"] for x in b[i-10:i]): pos=False
            op[i]=pos
        for nm,fn in (("M",msig),("P",psig)):
            for i,x in enumerate(fn(b)):
                if x: tot[nm]+=1; ov[nm]+=op[i]
    print("overlap with running Donchian-20 (seen):",{k:(ov[k],tot[k]) for k in tot})
def vsig(ds,c):
    n=len(c); out=[None]*n
    for k in range(75,n-1):
        m=sum(abs(c[i]-c[i-1]) for i in range(k-19,k+1))/20
        rng=lambda e: max(c[e-10:e])-min(c[e-10:e])
        avg=sum(rng(e) for e in range(k-60,k))/60
        w=c[k-10:k]
        if m>0 and rng(k)<0.5*avg:
            if c[k]>max(w): out[k]=(1,c[k]-3*m,lambda j,k=k: j>=k+5)
            elif c[k]<min(w): out[k]=(-1,c[k]+3*m,lambda j,k=k: j>=k+5)
    return out
def forex():
    H=[("2012-18","2012-03-01","2019-01-01"),("2019-now","2019-01-01","2099")]
    for p,cn in (("EURUSD","Euro"),("GBPUSD","United Kingdom")):
        d,c=f47.load(cn); sg=vsig(d,c); print(p,"last",d[-1])
        for hn,a,b in H: print("V compression breakout",p,hn,"ret %+6.1f%% dd %4.1f%% PF %.2f trades %d"%f47.sim(d,c,sg,a,b))
if __name__=="__main__":
    crypto(); forex()
