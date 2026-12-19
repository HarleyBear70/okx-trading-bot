"""F53 research scout 2026-12-19. Rules fixed BEFORE testing. Crypto Binance.US daily (cache); forex Fed H.10 daily closes only.
W crypto Faber 10-week timing (SMA70 daily): close crosses above SMA70 (prev close <= SMA70) -> long; exit close < SMA70. Stop 3 ATR(20).
H crypto Heikin-Ashi flat-bottom run: HA candle with HA low == HA open (no lower wick) on 2 consecutive days, close>SMA200, first time (prior day not both) -> long; exit first bearish HA candle (HA close<HA open). Stop 3 ATR(20).
X forex big-day fade: |close-prev close| > 2 x mean abs daily change of last 20 days -> trade opposite direction at close, exit next day's close. Stop 3 x that mean abs change. Both ways, EUR/USD and GBP/USD, 0.01%/side.
Same sims/coins/halves/fees as F52."""
import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_o=sys.stdout; sys.stdout=io.StringIO()
import f46_scout as c46, f47_fx_close as f47
sys.stdout=_o
def wsig(b):
    c=[x["c"] for x in b]; a=c46.atr(b); n=len(b); sig=[None]*n
    sma=[None if i<69 else sum(c[i-69:i+1])/70 for i in range(n)]
    for k in range(210,n-1):
        if a[k] and c[k]>sma[k] and c[k-1]<=sma[k-1]:
            sig[k]=(c[k]-3*a[k], lambda j: c[j]<sma[j])
    return sig
def hsig(b):
    n=len(b); a=c46.atr(b); c=[x["c"] for x in b]
    hc=[(x["o"]+x["h"]+x["l"]+x["c"])/4 for x in b]; ho=[0]*n; ho[0]=(b[0]["o"]+b[0]["c"])/2
    for i in range(1,n): ho[i]=(ho[i-1]+hc[i-1])/2
    hl=[min(b[i]["l"],ho[i],hc[i]) for i in range(n)]
    flat=[abs(hl[i]-ho[i])<=1e-9*ho[i] and hc[i]>ho[i] for i in range(n)]
    sig=[None]*n
    for k in range(210,n-1):
        if a[k] and flat[k] and flat[k-1] and not (flat[k-2]) and c[k]>sum(c[k-199:k+1])/200:
            sig[k]=(c[k]-3*a[k], lambda j: hc[j]<ho[j])
    return sig
def crypto():
    data={cn:c46.load(cn) for cn in c46.SEEN+c46.UNSEEN}
    print("last bar", __import__("datetime").datetime.utcfromtimestamp(data["BTC"][-1]["ts"]/1000))
    for nm,fn in (("W",wsig),("H",hsig)):
      for fee in (0.0035,0.0002):
        for grp,coins in (("seen",c46.SEEN),("unseen",c46.UNSEEN)):
            for name,t0,t1 in (("1st",0,c46.CUT),("2nd",c46.CUT,None)):
                rs=[c46.sim(data[c],fn(data[c]),fee,t0,t1) for c in coins]
                print("%s fee %.2f%% %-6s %s half: avg %+6.1f%% worst dd %5.1f%% avg PF %.2f trades %4d coins+ %d/%d"%(nm,fee*100,grp,name,
                    sum(r["ret"] for r in rs)/len(rs),max(r["dd"] for r in rs),sum(r["pf"] for r in rs)/len(rs),sum(r["n"] for r in rs),sum(r["ret"]>0 for r in rs),len(rs)))
    tot=ov=0
    for cn in c46.SEEN:
        b=c46.load(cn); c=[x["c"] for x in b]; pos=False; op=[False]*len(b)
        for i in range(21,len(b)):
            if not pos and c[i]>max(x["h"] for x in b[i-20:i]): pos=True
            elif pos and c[i]<min(x["l"] for x in b[i-10:i]): pos=False
            op[i]=pos
        for nm,fn in (("W",wsig),("H",hsig)):
            for i,x in enumerate(fn(b)):
                if x: tot+=1; ov+=op[i]
        print(cn,"overlap running W+H total",ov,"of",tot)
def xsig(ds,c):
    n=len(c); out=[None]*n
    for k in range(25,n-1):
        m=sum(abs(c[i]-c[i-1]) for i in range(k-19,k+1))/20
        d=c[k]-c[k-1]
        if m>0 and abs(d)>2*m:
            side=-1 if d>0 else 1
            out[k]=(side,c[k]+(3*m if side==-1 else -3*m),lambda j,k=k: j>=k+1)
    return out
def forex():
    H=[("2012-18","2012-03-01","2019-01-01"),("2019-now","2019-01-01","2099")]
    for p,cn in (("EURUSD","Euro"),("GBPUSD","United Kingdom")):
        d,c=f47.load(cn); sg=xsig(d,c)
        for hn,a,b in H: print("X bigday fade",p,hn,"ret %+6.1f%% dd %4.1f%% PF %.2f trades %d"%f47.sim(d,c,sg,a,b))
if __name__=="__main__":
    crypto(); forex()
