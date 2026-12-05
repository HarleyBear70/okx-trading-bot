import sys,os,io
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
_o=sys.stdout; sys.stdout=io.StringIO()
import f51_scout as f, f46_scout as c46
sys.stdout=_o
# overlap: share of T entries where a Donchian(20-day high close, exit 10d low) position is already open
tot=ov=0
for c in c46.SEEN+c46.UNSEEN:
    b=c46.load(c); cl=[x["c"] for x in b]; sg=f.tsig(b); n=len(b)
    pos=[False]*n; inp=False
    for k in range(21,n):
        if not inp and cl[k]>max(cl[k-20:k]): inp=True
        elif inp and cl[k]<min(cl[k-10:k]): inp=False
        pos[k]=inp
    i=0
    while i<n:
        if sg[i]:
            tot+=1; ov+=pos[i]
            j=i+1
            while j<n and not sg[i][1](j) and b[j]["l"]>sg[i][0]: j+=1
            i=j+1
        else: i+=1
print("T entries",tot,"with Donchian already long: %d (%.0f%%)"%(ov,100*ov/tot))
