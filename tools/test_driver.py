import sys, time
sys.path.insert(0,'/workspace/mea/tools')
import nvda_stub
nvda_stub.install()
sys.path.insert(0,'/workspace/mea/src')
import mea8000
print("driver class", mea8000.SynthDriver)
from mea8000 import driver
d = driver.SynthDriver()
print("voices", list(d.availableVoices))
d.rate = 55; d.pitch = 45; d.volume = 80; d.inflection = 50
print("settings", d.rate, d.pitch, d.volume, d.inflection, d.voice)
seq = [nvda_stub.IndexCommand(7), "Hello world.",
       nvda_stub.BreakCommand(200),
       "Testing 1981.", nvda_stub.IndexCommand(8),
       nvda_stub.CharacterModeCommand(True), "N", nvda_stub.CharacterModeCommand(False)]
chunks = d._build_chunks(seq)
for c in chunks: print("chunk", c)
d.speak(seq)
t=time.time()
while time.time()-t < 6:
    time.sleep(0.1)
    if nvda_stub.synthDoneSpeaking.calls: break
print("index notifications", nvda_stub.synthIndexReached.calls)
print("done notifications", nvda_stub.synthDoneSpeaking.calls)
print("player fed bytes", sum(len(x) for x in nvda_stub._WavePlayer.instances[0].data))
d.terminate()
