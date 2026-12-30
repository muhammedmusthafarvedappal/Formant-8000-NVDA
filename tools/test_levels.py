import sys, numpy as np
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import speech, phonemes, engine
s = speech.Synthesizer()
def peak_of(phones):
    segs=[]
    for p in phones:
        segs.extend(phonemes.phoneme_segments(p, True, 1.0, (500,1500,2500)))
    pitch0, frames = phonemes.compile_frames(segs, 104.0)
    a = np.array(engine.MEA8000().render(pitch0, frames))
    return float(np.max(np.abs(a))), float(np.sqrt((a**2).mean()))
for ph in ["AA","IY","UW","AE","ER","IH","EH","AO","UH","AH","OW","AY"]:
    print(ph, ["%.1f"%x for x in peak_of([ph])])
for ph in ["M","N","S","SH","F","L","R","W","Y","HH","P","T","K","Z","V"]:
    print(ph, ["%.1f"%x for x in peak_of([ph])])
for txt in ["Hello, this is the MEA8000 voice synthesizer.","The quick brown fox jumps over the lazy dog.",
            "Reading a document at speed.","Stop.","a"]:
    segs=s.build_segments(s.tokens(txt))
    p0,f=phonemes.compile_frames(segs, s.f0*s.pitch_scale)
    a=np.array(engine.MEA8000().render(p0,f))
    print(repr(txt[:30]), "peak %.1f"%np.max(np.abs(a)), "rms %.1f"%np.sqrt((a**2).mean()), "p99 %.1f"%np.percentile(np.abs(a),99))
