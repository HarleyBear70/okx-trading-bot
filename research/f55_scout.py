"""F55 research scout 2027-01-02. Rules fixed BEFORE testing. Crypto Binance.US daily, forex Fed H.10 daily closes only.
S crypto Supertrend(10,3) long: ATR(10) Wilder-free simple mean, bands hl2+-3*ATR10 with standard ratcheting; enter on close when trend flips up, exit when flips down. Stop 3 ATR(20).
R crypto Connors RSI(2) pullback: close>SMA200, RSI(2, Wilder)<10 -> long; exit close>SMA5. Stop 3 ATR(20). Cap 10 bars.
X forex 200-day deviation fade both ways: dev=c/SMA200-1; dev<-3% long, dev>+3% short (EUR/USD, GBP/USD); exit when |dev|<1% or after 30 days; stop 3 x mean abs daily change(20).
Same sims/coins/halves/fees as F54."""
import sys, os, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_o=sys.stdout; sys.stdout=io.StringIO()
import f46_scout as c46, f47_fx_close as f47
sys.stdout=_o
c46.CACHE=os.environ.get("F55_CACHE","/tmp/f55cache"); os.makedirs(c46.CACHE,exist_ok=True)
def ssig(b):
    n=len(b); tr=[0]+[max(b[i]["h"]-b[i]["l"],abs(b[i]["h"]-b[i-1]["c"]),abs(b[i]["l"]-b[i-1]["c"])) for i in range(1,n)]
    a10=[None]*n
    for i in range(10,n): a10[i]=sum(tr[i-9:i+1])/10
    a=c46.atr(b); dirn=[1]*n; fu=[0]*n; fl=[0]*n; sig=[None]*n
    for i in range(10,n):
        hl=(b[i]["h"]+b[i]["l"])/2; u=hl+3*a10[i]; l=hl-3*a10[i]
        if i==10: fu[i],fl[i]=u,l; dirn[i]=1; continue
        fu[i]=u if (u<fu[i-1] or b[i-1]["c"]>fu[i-1]) else fu[i-1]
        fl[i]=l if (l>fl[i-1] or b[i-1]["c"]<fl[i-1]) else fl[i-1]
        if dirn[i-1]==1: dirn[i]=-1 if b[i]["c"]<fl[i] else 1
        else: dirn[i]=1 if b[i]["c"]>fu[i] else -1
    for k in range(210,n-1):
        if a[k] and dirn[k]==1 and dirn[k-1]==-1:
            sig[k]=(b[k]["c"]-3*a[k], lambda j: dirn[j]==-1)
    return sig
def rsi2(c):
    n=len(c); r=[None]*n; ag=al=0.0
    for i in range(1,n):
        d=c[i]-c[i-1]; g=max(d,0); l=max(-d,0)
        if i<=2: ag+=g/2; al+=l/2
        else: ag=(ag+g)/2; al=(al+l)/2  # Wilder n=2
        if i>=2: r[i]=100 if al==0 else 100-100/(1+ag/al)
    return r
def rsig(b):
    c=[x["c"] for x in b]; a=c46.atr(b); r=rsi2(c); n=len(b); sig=[None]*n
    sma=lambda i,w: sum(c[i-w+1:i+1])/w
    for k in range(210,n-1):
        if a[k] and r[k] is not None and r[k]<10 and c[k]>sma(k,200):
            sig[k]=(c[k]-3*a[k], lambda j,k=k: c[j]>sma(j,5) or j-k>=10)
    return sig
def crypto():
    data={cn:c46.load(cn) for cn in c46.SEEN+c46.UNSEEN}
    print("last bar", __import__("datetime").datetime.fromtimestamp(data["BTC"][-1]["ts"]/1000, __import__("datetime").timezone.utc))
    for nm,fn in (("S",ssig),("R",rsig)):
      for fee in (0.0035,0.0002):
        for grp,coins in (("seen",c46.SEEN),("unseen",c46.UNSEEN)):
            for name,t0,t1 in (("1st",0,c46.CUT),("2nd",c46.CUT,None)):
                rs=[c46.sim(data[c],fn(data[c]),fee,t0,t1) for c in coins]
                print("%s fee %.2f%% %-6s %s half: avg %+6.1f%% worst dd %5.1f%% avg PF %.2f trades %4d coins+ %d/%d"%(nm,fee*100,grp,name,
                    sum(r["ret"] for r in rs)/len(rs),max(r["dd"] for r in rs),sum(r["pf"] for r in rs)/len(rs),sum(r["n"] for r in rs),sum(r["ret"]>0 for r in rs),len(rs)))
    tot={"S":0,"R":0}; ov={"S":0,"R":0}
    for cn in c46.SEEN:
        b=data[cn]; c=[x["c"] for x in b]; pos=False; op=[False]*len(b)
        for i in range(21,len(b)):
            if not pos and c[i]>max(x["h"] for x in b[i-20:i]): pos=True
            elif pos and c[i]<min(x["l"] for x in b[i-10:i]): pos=False
            op[i]=pos
        for nm,fn in (("S",ssig),("R",rsig)):
            for i,x in enumerate(fn(b)):
                if x: tot[nm]+=1; ov[nm]+=op[i]
    print("overlap with running Donchian-20 (seen):",{k:(ov[k],tot[k]) for k in tot})
def xsig(ds,c):
    n=len(c); out=[None]*n
    for k in range(205,n-1):
        m=sum(abs(c[i]-c[i-1]) for i in range(k-19,k+1))/20
        s=sum(c[k-199:k+1])/200; dev=c[k]/s-1
        if m<=0: continue
        ex=lambda j,k=k: abs(c[j]/(sum(c[j-199:j+1])/200)-1)<0.01 or j-k>=30
        if dev<-0.03: out[k]=(1,c[k]-3*m,ex)
        elif dev>0.03: out[k]=(-1,c[k]+3*m,ex)
    return out
def forex():
    H=[("2012-18","2012-03-01","2019-01-01"),("2019-now","2019-01-01","2099")]
    for p,cn in (("EURUSD","Euro"),("GBPUSD","United Kingdom")):
        d,c=f47.load(cn); sg=xsig(d,c); print(p,"last",d[-1])
        for hn,a,b in H: print("X 200d deviation fade",p,hn,"ret %+6.1f%% dd %4.1f%% PF %.2f trades %d"%f47.sim(d,c,sg,a,b))
if __name__=="__main__":
    crypto(); forex()
