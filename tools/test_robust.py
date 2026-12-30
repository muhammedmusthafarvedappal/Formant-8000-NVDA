import sys, time
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import speech, textproc
s = speech.Synthesizer()
cases = ["", " ", ".", "?!", "...", "a", "1234567890123456", "3.14159", "\u00a35",
         "email@example.com", "https://example.com/path?q=1", "naïve café", "日本語",
         "😀 emoji", "x"*300, "Mr. O'Neill's 2nd try, 1981-1985.", "IEEE 802.11",
         "A"*3, "don't", "'quoted'", "(parenthetical)", "100%", "5/8", "a-b-c",
         "I", "WWW", "HTMLElement", "e.g. i.e. etc.", "-5 degrees"]
for c in cases:
    try:
        toks = s.tokens(c)
        pcm = b"".join(s.blocks(toks))
        print("%-34r tokens=%-3d pcm=%6d" % (c[:30], len(toks), len(pcm)))
    except Exception as e:
        print("FAIL %r: %s: %s" % (c, type(e).__name__, e))
long = ("This is a longer paragraph that a screen reader might send in one "
        "utterance. " * 40)
t=time.time(); pcm=b"".join(s.blocks(s.tokens(long))); dt=time.time()-t
print("long: %.1f s audio rendered in %.2f s (%.1fx realtime)" % (len(pcm)/2/22050, dt, (len(pcm)/2/22050)/dt))
