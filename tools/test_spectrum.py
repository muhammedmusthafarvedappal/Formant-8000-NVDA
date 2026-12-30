import sys, numpy as np
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import phonemes as P, engine as E
def spec(phone, f0=104.0):
    segs=[P.Segment(300, P._quant_f(P.VOWELS[phone][:3]), P.BW_VOWEL, 15)]
    p0,fr=P.compile_frames(segs,f0)
    a=np.array(E.MEA8000().render(p0,fr)); a=a[400:2000]
    n=1024; w=np.hanning(n); S=np.abs(np.fft.rfft(a[:n]*w)); frq=np.fft.rfftfreq(n,1/8000.)
    S=20*np.log10(S+1e-9)
    # peak levels near each formant +-80Hz
    def lvl(f):
        m=(frq>f-100)&(frq<f+100); return S[m].max()
    f1,f2,f3=P._quant_f(P.VOWELS[phone][:3])
    return f1,f2,f3,lvl(f1),lvl(f2),lvl(f3),lvl(150)
for v in ["AA","IY","UW","AE","ER","IH","EH","AO","UH"]:
    f1,f2,f3,a1,a2,a3,a0=spec(v)
    print("%-3s F1 %4d (%5.1f dB)  F2 %4d (%5.1f)  F3 %4d (%5.1f)  150Hz %5.1f"%(v,f1,a1,f2,a2,f3,a3,a0))
