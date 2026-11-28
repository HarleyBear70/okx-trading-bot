"""F50 research scout 2026-11-28. Rules fixed BEFORE testing. Data: crypto Binance.US daily; forex Fed H.10 daily closes only (FXCM etc blocked).
R crypto RSI restart: close>SMA200; RSI14 crosses up through 50 today (yesterday<=50) and RSI14 was <40 at some point in last 20 days -> long.
  Exit close < lowest close of prior 10 days. Stop 3 ATR(20).
P forex ratio momentum (opposite of F49 X): r=ln(GBPUSD/EURUSD); m=r[k]-r[k-60]; z=m/(sd(daily r change, prior 250d)*sqrt(60)).
  z>1.5 long GBP/short EUR; z<-1.5 short. Exit when m changes sign or 40 bars. Stop 3 ATR (20d mean abs change of ratio). Cost 0.02%/side (two legs).
Q forex calm-regime RSI(2): RSI2<5 long, >95 short, only if ATR20 < median ATR20 of prior 250 days. Exit RSI2>50 (long)/<50 (short) or 10 bars. Stop 3 ATR. Each pair, 0.01%/side.
Risk 0.5%, lev cap 10x, halves 2012-18/2019-now (forex), 2022-01-01 (crypto). Crypto fees 0.35% and 0.02%."""
import sys, os, math, io, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_o = sys.stdout; sys.stdout = io.StringIO()
import f46_scout as c46, f47_fx_close as f47
sys.stdout = _o

def rsi(c, n=14):
    out = [None]*len(c); g = l = 0
    for i in range(1, len(c)):
        d = c[i]-c[i-1]; u = max(d,0); dn = max(-d,0)
        if i <= n:
            g += u/n; l += dn/n
            if i == n: out[i] = 100 if l == 0 else 100-100/(1+g/l)
        else:
            g = (g*(n-1)+u)/n; l = (l*(n-1)+dn)/n
            out[i] = 100 if l == 0 else 100-100/(1+g/l)
    return out

def rsig(b):
    c=[x["c"] for x in b]; a=c46.atr(b); r=rsi(c); n=len(b); sig=[None]*n
    for k in range(210,n-1):
        if not a[k] or r[k] is None or r[k-1] is None: continue
        if c[k] > sum(c[k-199:k+1])/200 and r[k] > 50 >= r[k-1] and min(x for x in r[k-20:k] if x is not None) < 40:
            sig[k] = (c[k]-3*a[k], lambda j: c[j] < min(c[j-10:j]))
    return sig

def psig(c):
    n=len(c); out=[None]*n; r=[math.log(x) for x in c]
    d=[0]+[r[i]-r[i-1] for i in range(1,n)]
    tr=[0]+[abs(c[i]-c[i-1]) for i in range(1,n)]
    for k in range(320,n-1):
        sd=st.pstdev(d[k-249:k+1])*math.sqrt(60); m=r[k]-r[k-60]; z=m/sd if sd else 0
        a=sum(tr[k-19:k+1])/20
        if z>1.5: out[k]=(1,c[k]-3*a,lambda j,r=r: r[j]-r[j-60]<=0 or j-k>=40) if False else (1,c[k]-3*a,lambda j,k=k: r[j]-r[j-60]<=0 or j-k>=40)
        elif z<-1.5: out[k]=(-1,c[k]+3*a,lambda j,k=k: r[j]-r[j-60]>=0 or j-k>=40)
    return out

def qsig(c):
    n=len(c); out=[None]*n; r=rsi(c,2)
    tr=[0]+[abs(c[i]-c[i-1]) for i in range(1,n)]
    atr=[None]*n
    for k in range(19,n): atr[k]=sum(tr[k-19:k+1])/20
    for k in range(280,n-1):
        med=st.median(atr[k-250:k])
        if atr[k]>=med or r[k] is None: continue
        if r[k]<5: out[k]=(1,c[k]-3*atr[k],lambda j,k=k: r[j]>50 or j-k>=10)
        elif r[k]>95: out[k]=(-1,c[k]+3*atr[k],lambda j,k=k: r[j]<50 or j-k>=10)
    return out

def crypto():
    data={c:c46.load(c) for c in c46.SEEN+c46.UNSEEN}
    for fee in (0.0035,0.0002):
        for grp,coins in (("seen",c46.SEEN),("unseen",c46.UNSEEN)):
            for name,t0,t1 in (("1st",0,c46.CUT),("2nd",c46.CUT,None)):
                rs=[c46.sim(data[c],rsig(data[c]),fee,t0,t1) for c in coins]
                print("R fee %.2f%% %-6s %s half: avg %+6.1f%% worst dd %5.1f%% avg PF %.2f trades %4d coins+ %d/%d"%(fee*100,grp,name,
                    sum(r["ret"] for r in rs)/len(rs),max(r["dd"] for r in rs),sum(r["pf"] for r in rs)/len(rs),sum(r["n"] for r in rs),sum(r["ret"]>0 for r in rs),len(rs)))
def forex():
    E=dict(zip(*f47.load("Euro"))); G=dict(zip(*f47.load("United Kingdom")))
    ds=sorted(set(E)&set(G)); e=[E[d] for d in ds]; g=[G[d] for d in ds]
    ratio=[g[i]/e[i] for i in range(len(ds))]
    H=[("2012-18","2012-03-01","2019-01-01"),("2019-now","2019-01-01","2099")]
    sg=psig(ratio)
    for hn,a,b in H: print("P ratio momentum", hn, "ret %+6.1f%% dd %4.1f%% PF %.2f trades %d"%f47.sim(ds,ratio,sg,a,b,cost=0.0002))
    for p,(d,c) in {"EURUSD":f47.load("Euro"),"GBPUSD":f47.load("United Kingdom")}.items():
        sg=qsig(c)
        for hn,a,b in H: print("Q calm RSI2",p,hn,"ret %+6.1f%% dd %4.1f%% PF %.2f trades %d"%f47.sim(d,c,sg,a,b))
if __name__=="__main__":
    crypto(); forex()
