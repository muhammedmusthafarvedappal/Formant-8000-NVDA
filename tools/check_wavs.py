import sys, wave, numpy as np, os
for f in sorted(os.listdir('/workspace/mea/demos')):
    p='/workspace/mea/demos/'+f
    w=wave.open(p); n=w.getnframes(); sr=w.getframerate()
    a=np.frombuffer(w.readframes(n),dtype='<i2').astype(float)/32768.0
    peak=np.max(np.abs(a)); rms=np.sqrt((a**2).mean())
    clipped=int(np.sum(np.abs(a)>=0.999))
    silence=float(np.mean(np.abs(a)<1e-4))
    print("%-16s %5.1fs peak %.2f rms %.3f (%5.1f dBFS) clip %d silence %.0f%%"%(
        f, n/sr, peak, rms, 20*np.log10(rms+1e-9), clipped, silence*100))
