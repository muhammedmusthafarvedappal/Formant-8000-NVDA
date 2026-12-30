"""Check that the rendered vowels really carry the formants they were given."""
import sys, numpy as np
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import speech, phonemes as P, engine

def lpc(x, order=12):
    x = x - x.mean()
    r = np.correlate(x, x, 'full')[len(x)-1:]
    r = r / (r[0] + 1e-12)
    a = np.zeros(order+1); a[0]=1.0; e=r[0]
    for i in range(1, order+1):
        k = -(r[i] + np.dot(a[1:i], r[i-1:0:-1])) / e
        a[1:i+1] = a[1:i+1] + k*np.concatenate((a[i-1:0:-1], [1.0]))[:i]
        e *= (1-k*k)
        if e <= 0: break
    return a

def formants(x, sr=8000, order=12):
    w = np.hamming(len(x)); a = lpc(x*w, order)
    roots = np.roots(a)
    roots = [r for r in roots if np.imag(r) > 0]
    fr = sorted([np.arctan2(np.imag(r), np.real(r))*sr/(2*np.pi) for r in roots])
    return [f for f in fr if 150 < f < 3800]

for name in ["IY","IH","EH","AE","AA","AO","UH","UW","ER"]:
    segs = P.vowel_segments(name, True, 1.0, None, 1.0)
    p0, frames = P.compile_frames(segs, 104.0)
    a = np.array(engine.MEA8000().render(p0, frames))
    mid = a[int(0.10*8000):int(0.18*8000)]
    fs = formants(mid)
    target = P._quant_f(P.VOWELS[name][:3])
    print("%-3s target F1/F2/F3 %5d %5d %5d   measured %s" % (
        name, target[0], target[1], target[2], ["%d"%f for f in fs[:4]]))
