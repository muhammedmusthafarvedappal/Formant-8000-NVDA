import sys, wave, numpy as np
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import speech
s = speech.Synthesizer()
txt = "Hello, this is the MEA8000 voice synthesizer."
a = np.array(s.samples(txt))
g = s.output_gain()
print("dur s", round(len(a)/22050,2), "raw peak", round(float(np.max(np.abs(a))),1),
      "scaled peak", round(float(np.max(np.abs(a)))*g,3), "rms dB", round(20*np.log10(np.sqrt((a**2).mean())*g),1))
toks = s.tokens(txt)
segs = s.build_segments(toks)
print("segments", len(segs), "ms", sum(x.dur for x in segs))
for sg in segs[:14]:
    print("  %5.1fms f=%-16s amp=%2d %s pitch=%s" % (sg.dur, sg.f, sg.amp, "NOISE" if sg.noise else "voiced", sg.pitch_end))
pcm = b"".join(s.blocks(toks))
print("pcm bytes", len(pcm))
w = wave.open('/workspace/mea/hello.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050)
w.writeframes(pcm); w.close()
print("tokens", toks)
