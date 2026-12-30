import sys, numpy as np
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import engine as E

def frame(dur_ms, f1,f2,f3,bw,amp,pi=0,noise=False):
    fd = E.FD_MS.index(dur_ms)
    return E.encode_frame(fd, E.nearest(E.FM1_TABLE,f1), E.nearest(E.FM2_TABLE,f2),
                          E.nearest(E.FM3_TABLE,f3), bw, amp, pi, noise)

for bw in [(3,2,2,1),(2,2,1,1),(3,3,2,2),(2,1,1,0)]:
    frames=[frame(32,730,1090,2440,bw,15,noise=True) for _ in range(12)]
    m=E.MEA8000()
    s=np.array(m.render(110,frames))
    seg=s[1000:3000]
    n=512; P=np.zeros(n//2+1)
    for i in range(0,len(seg)-n,n//2):
        w=np.hanning(n); P+=np.abs(np.fft.rfft(seg[i:i+n]*w))**2
    fr=np.fft.rfftfreq(n,1/8000.)
    P=10*np.log10(P+1e-12)
    band=(fr>200)&(fr<3800)
    idx=np.where(band)[0]
    pk=[(fr[i],P[i]) for i in idx[1:-1] if P[i]>P[i-1] and P[i]>P[i+1]]
    pk.sort(key=lambda p:-p[1])
    print("bw",bw,"peaks:",[(round(a),round(b,1)) for a,b in pk[:6]])
