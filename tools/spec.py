import sys, wave, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import speech
s = speech.Synthesizer()
txt = sys.argv[1] if len(sys.argv)>1 else "Hello, this is the MEA8000 voice synthesizer."
out = sys.argv[2] if len(sys.argv)>2 else "/workspace/mea/spec.png"
a = np.array(s.samples(txt)) * s.output_gain()
sr=22050
n=512; hop=128
frames=[]
for i in range(0,len(a)-n,hop):
    w=np.hanning(n)
    frames.append(np.abs(np.fft.rfft(a[i:i+n]*w)))
S=np.array(frames).T
S=20*np.log10(S+1e-6)
fr=np.fft.rfftfreq(n,1/sr)
plt.figure(figsize=(14,5))
plt.imshow(S,origin='lower',aspect='auto',extent=[0,len(a)/sr,0,fr[-1]],cmap='magma',vmin=S.max()-70,vmax=S.max())
plt.ylim(0,4000); plt.colorbar(label='dB'); plt.title(txt); plt.xlabel('s'); plt.ylabel('Hz')
plt.tight_layout(); plt.savefig(out,dpi=110)
print("wrote",out)
