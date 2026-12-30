"""Render the demo WAV files."""
import os
import sys
import wave

sys.path.insert(0, "/workspace/mea/src")
from mea8000 import speech

OUT = "/workspace/mea/demos"

DEMOS = [
    ("01-hello", dict(),
     "Hello. This is the M E A 8000, a formant voice synthesizer from "
     "Mullard and Philips."),
    ("02-history", dict(),
     "The M E A 8000 was announced by Mullard in December 1981. Philips "
     "published the principles of the chip in 1983, and Signetics sold it "
     "from 1985. Philips put it in its own talking machines. Thomson used "
     "it in the T O 8 home computer. In Budapest, engineers built the "
     "Scriptovox, the Multivox and the Pcrobot around it, starting in 1983."),
    ("03-reading", dict(),
     "A screen reader speaks whatever is on the screen. The voice you are "
     "hearing is built frame by frame: four bytes every eight milliseconds, "
     "each one naming three formants, four bandwidths, an amplitude and a "
     "pitch."),
    ("04-numbers", dict(),
     "In 1981 the chip cost about twenty dollars. By 1985 it was 4.50. "
     "That is 30 percent less, or 1,200 units a month, and 3.5 times the "
     "old volume."),
    ("05-vocabulary", dict(),
     "Speech, synthesis, formant, resonator, bandwidth, amplitude, "
     "interpolation, phoneme, vocabulary, Mullard, Philips, Signetics."),
    ("06-spelling", dict(),
     "The letters: A B C D E F G. And a name: N V D A."),
    ("07-fast", dict(rate=85),
     "Hello. This is the M E A 8000, a formant voice synthesizer from "
     "Mullard and Philips."),
    ("08-slow-low", dict(rate=28, pitch=22, voice="deep"),
     "Hello. This is the M E A 8000, a formant voice synthesizer from "
     "Mullard and Philips."),
    ("09-limits", dict(),
     "Three formants are programmable, below 3,400 hertz, and the fourth is "
     "fixed at 3,500. Sibilants like s and sh have nowhere to go, so they "
     "hiss too low. A frame is either a buzz or a noise, never both, so "
     "voiced fricatives lose half of themselves. And the first formant "
     "stops at 1,047 hertz."),
]


def main():
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    for name, settings, text in DEMOS:
        synth = speech.Synthesizer(**settings)
        pcm = b"".join(synth.blocks(synth.tokens(text)))
        path = os.path.join(OUT, name + ".wav")
        w = wave.open(path, "wb")
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(synth.sample_rate)
        w.writeframes(pcm)
        w.close()
        frames = len(pcm) // 2
        print("%-14s %6.2f s  %7d bytes" % (name, frames / synth.sample_rate, len(pcm)))


if __name__ == "__main__":
    main()
