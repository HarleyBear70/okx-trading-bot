"""F51 research scout 2026-12-05. Rules fixed BEFORE testing. Crypto Binance.US daily; forex Fed H.10 daily closes only (via github datasets/exchange-rates).
T crypto 28-day time-series momentum (Liu & Tsyvinski 2021 style): close>SMA200 and 28d return>+10% -> long at close. Exit when 28d return<0. Stop 3 ATR(20).
W forex weekly reversal (short-term reversal papers): on Friday close (last obs of ISO week), weekly return z = ret_week/sd(prior 52 weekly rets). z>1.5 -> short, z<-1.5 -> long.
  Exit next week's last close (5 obs later) ; stop 3 ATR(20). Each pair, 0.01%/side, 0.5% risk, 10x cap. Halves 2012-18/2019-now.
Crypto fees 0.35% and 0.02%, halves 2022-01-01, never-seen ADA DOGE AVAX LTC DOT."""
import sys, os, io, datetime as dt, statistics as st, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_o=sys.stdout; sys.stdout=io.StringIO()
import f46_scout as c46, f47_fx_close as f47
sys.stdout=_o
def tsig(b):
    c=[x["c"] for x in b]; a=c46.atr(b); n=len(b); sig=[None]*n
    for k in range(210,n-1):
        if not a[k]: continue
        if c[k]>sum(c[k-199:k+1])/200 and c[k]/c[k-28]-1>0.10:
            sig[k]=(c[k]-3*a[k], lambda j: c[j]/c[j-28]-1<0)
    return sig
def wsig(ds,c):
    n=len(c); out=[None]*n
    tr=[0]+[abs(c[i]-c[i-1]) for i in range(1,n)]
    wk=lambda s: dt.date.fromisoformat(s).isocalendar()[:2]
    ends=[i for i in range(n-1) if wk(ds[i])!=wk(ds[i+1])]
    rets={}
    for a,b in zip(ends,ends[1:]): rets[b]=c[b]/c[a]-1
    ks=sorted(rets)
    for idx in range(53,len(ks)):
        k=ks[idx]; hist=[rets[x] for x in ks[idx-52:idx]]
        sd=st.pstdev(hist)
        if not sd: continue
        z=rets[k]/sd; a=sum(tr[k-19:k+1])/20
        if z>1.5: out[k]=(-1,c[k]+3*a,lambda j,k=k: j>=k+5)
        elif z<-1.5: out[k]=(1,c[k]-3*a,lambda j,k=k: j>=k+5)
    return out
def crypto():
    data={c:c46.load(c) for c in c46.SEEN+c46.UNSEEN}
    for fee in (0.0035,0.0002):
        for grp,coins in (("seen",c46.SEEN),("unseen",c46.UNSEEN)):
            for name,t0,t1 in (("1st",0,c46.CUT),("2nd",c46.CUT,None)):
                rs=[c46.sim(data[c],tsig(data[c]),fee,t0,t1) for c in coins]
                print("T fee %.2f%% %-6s %s half: avg %+6.1f%% worst dd %5.1f%% avg PF %.2f trades %4d coins+ %d/%d"%(fee*100,grp,name,
                    sum(r["ret"] for r in rs)/len(rs),max(r["dd"] for r in rs),sum(r["pf"] for r in rs)/len(rs),sum(r["n"] for r in rs),sum(r["ret"]>0 for r in rs),len(rs)))
def forex():
    H=[("2012-18","2012-03-01","2019-01-01"),("2019-now","2019-01-01","2099")]
    for p,cn in (("EURUSD","Euro"),("GBPUSD","United Kingdom")):
        d,c=f47.load(cn); sg=wsig(d,c)
        for hn,a,b in H: print("W weekly reversal",p,hn,"ret %+6.1f%% dd %4.1f%% PF %.2f trades %d"%f47.sim(d,c,sg,a,b))
if __name__=="__main__":
    crypto(); forex()
