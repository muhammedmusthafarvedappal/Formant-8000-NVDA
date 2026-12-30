"""Phoneme inventory for the MEA 8000, and the phoneme-to-frame compiler.

The chip itself knows nothing about phonemes: it plays four-byte frames that
set three formant frequencies, four bandwidths, an amplitude and a pitch
slope.  Everything linguistic lives here.

Targets are ordinary adult-male formant measurements (Peterson & Barney
style), quantised to the chip's own tables, so the output is limited by the
1981 hardware: F1 only reaches 1047 Hz, F2 starts at 440 Hz, F3 has just
eight values, and each bandwidth is one of four.

Consonants are described by the acoustic events a listener keys on: a
closure, a burst, aspiration or friction, at the formant loci that colour
the following vowel.
"""

from . import engine as E
from .levels import CONSONANT_LEVELS, DIPHTHONG_LEVELS, VOWEL_LEVELS

#: bandwidth codes: 0 = 726 Hz, 1 = 309 Hz, 2 = 125 Hz, 3 = 50 Hz
BW_VOWEL = (3, 2, 2, 1)
BW_NASAL = (0, 1, 1, 1)
BW_LIQUID = (2, 1, 2, 1)
BW_FRIC = (2, 2, 2, 1)
BW_SIB = (2, 2, 1, 0)

#: vowels: formants and durations for a stressed and an unstressed syllable
VOWELS = {
    "AA": (730, 1090, 2440, 150, 90),
    "AE": (660, 1720, 2410, 145, 85),
    "AH": (640, 1190, 2390, 110, 65),
    "AO": (570, 840, 2410, 140, 85),
    "EH": (530, 1840, 2480, 120, 70),
    "ER": (490, 1350, 1690, 130, 75),
    "IH": (390, 1990, 2550, 110, 65),
    "IY": (270, 2290, 3010, 135, 75),
    "UH": (440, 1020, 2240, 110, 65),
    "UW": (300, 870, 2240, 130, 75),
}
#: the reduced vowel, used for unstressed AH
SCHWA = (500, 1500, 2500)

#: diphthongs: start formants, end formants, duration
DIPHTHONGS = {
    "AW": ((730, 1090, 2440), (440, 1020, 2240), 180),
    "AY": ((730, 1090, 2440), (440, 1800, 2550), 185),
    "EY": ((530, 1840, 2480), (300, 2200, 2900), 170),
    "OW": ((570, 840, 2410), (340, 870, 2240), 170),
    "OY": ((570, 840, 2410), (440, 1800, 2550), 185),
}

#: consonants: a list of (kind, ms, formants, bandwidths, amplitude, noise)
#: formants of None means "borrow the following vowel's", as aspiration and
#: /h/ are shaped by the tract that follows them.
CONSONANTS = {
    "P": (("closure", 55, (350, 1100, 2200), BW_FRIC, 0, False),
          ("burst", 12, (400, 900, 2200), BW_FRIC, 10, True),
          ("aspiration", 25, None, BW_FRIC, 8, True)),
    "B": (("closure", 45, (250, 900, 2100), BW_FRIC, 5, False),
          ("burst", 8, (350, 900, 2200), BW_FRIC, 8, True)),
    "T": (("closure", 55, (350, 1700, 2600), BW_FRIC, 0, False),
          ("burst", 12, (400, 1800, 2700), BW_FRIC, 11, True),
          ("aspiration", 28, None, BW_FRIC, 8, True)),
    "D": (("closure", 45, (250, 1700, 2500), BW_FRIC, 5, False),
          ("burst", 8, (350, 1800, 2600), BW_FRIC, 8, True)),
    "K": (("closure", 60, (300, 1900, 2400), BW_FRIC, 0, False),
          ("burst", 14, (350, 2000, 2800), BW_FRIC, 10, True),
          ("aspiration", 30, None, BW_FRIC, 7, True)),
    "G": (("closure", 50, (280, 1900, 2400), BW_FRIC, 5, False),
          ("burst", 10, (350, 2000, 2700), BW_FRIC, 7, True)),
    "CH": (("closure", 55, (350, 1700, 2600), BW_FRIC, 0, False),
           ("burst", 10, (400, 1800, 2700), BW_FRIC, 10, True),
           ("frication", 85, (450, 2000, 2600), BW_SIB, 11, True)),
    "JH": (("closure", 45, (250, 1700, 2500), BW_FRIC, 5, False),
           ("burst", 8, (350, 1800, 2600), BW_FRIC, 7, True),
           ("frication", 60, (400, 1900, 2500), BW_SIB, 9, False)),
    "F": (("frication", 95, (400, 1200, 2400), BW_FRIC, 10, True),),
    "V": (("frication", 60, (350, 1100, 2300), BW_FRIC, 8, False),),
    "TH": (("frication", 85, (400, 1400, 2600), BW_FRIC, 8, True),),
    "DH": (("frication", 50, (350, 1400, 2500), BW_FRIC, 8, False),),
    "S": (("frication", 105, (400, 1900, 3400), BW_SIB, 12, True),),
    "Z": (("frication", 65, (350, 1800, 3300), BW_SIB, 8, False),),
    "SH": (("frication", 105, (450, 2000, 2600), BW_SIB, 12, True),),
    "ZH": (("frication", 65, (400, 1900, 2500), BW_SIB, 8, False),),
    "HH": (("frication", 55, None, BW_FRIC, 8, True),),
    "M": (("nasal", 70, (250, 1100, 2200), BW_NASAL, 11, False),),
    "N": (("nasal", 65, (250, 1700, 2500), BW_NASAL, 11, False),),
    "NG": (("nasal", 75, (250, 2000, 2600), BW_NASAL, 11, False),),
    "L": (("liquid", 65, (360, 1300, 2700), BW_LIQUID, 12, False),),
    "R": (("liquid", 70, (490, 1350, 1600), BW_LIQUID, 12, False),),
    "W": (("glide", 55, (300, 610, 2200), BW_VOWEL, 12, False),),
    "Y": (("glide", 50, (260, 2070, 3000), BW_VOWEL, 12, False),),
}

#: canonical phoneme order; the packed pronunciation data stores indices here
PHONES = ("AA AE AH AO AW AY B CH D DH EH ER EY F G HH IH IY JH K L M N NG "
          "OW OY P R S SH T TH UH UW V W Y Z ZH").split()

#: consonants that close the syllable before them as well as open the next
STOPS = frozenset("P B T D K G CH JH".split())


class Segment(object):
    """One stretch of speech, held as a frame target."""

    __slots__ = ("dur", "f", "bw", "amp", "noise", "pitch_end", "attack")

    def __init__(self, dur, f, bw, amp, noise=False, pitch_end=None):
        self.dur = dur
        self.f = f
        self.bw = bw
        self.amp = amp
        self.noise = noise
        self.pitch_end = pitch_end
        self.attack = 32

    def __repr__(self):
        return "<Segment %dms f=%s amp=%d%s>" % (
            self.dur, self.f, self.amp, " noise" if self.noise else "")


def silence(dur):
    """A stretch of silence, with the tract relaxed."""
    return Segment(dur, (500, 1500, 2500), BW_FRIC, 0)


def split_frames(dur_ms, first=32):
    """Break a duration into chip frame lengths: a transition, then holds.

    The first frame is where the chip interpolates away from the previous
    segment, so its length is the transition time.  A closure gets a short
    one: a stop shuts the sound off quickly.
    """
    d = int(round(dur_ms))
    if d < 8:
        d = 8
    if d <= 8:
        return [0]
    if d <= 16:
        return [1]
    if d <= 32:
        return [2]
    if first <= 8:
        out = [0]
        rest = d - 8
        while rest >= 32:
            out.append(2)
            rest -= 32
        if rest >= 24:
            out.extend((1, 0))
        elif rest >= 16:
            out.append(1)
        elif rest >= 8:
            out.append(0)
        return out
    out = [2]
    rest = d - 32
    while rest >= 32:
        out.append(2)
        rest -= 32
    if rest >= 24:
        out.extend((1, 0))
    elif rest >= 16:
        out.append(1)
    elif rest >= 8:
        out.append(0)
    return out


def _code_for_rate(rate):
    """Pitch increment code for a slope in Hz per 8 ms."""
    r = int(round(rate))
    if r > 15:
        r = 15
    elif r < -15:
        r = -15
    if r > 0:
        return r
    if r < 0:
        return 32 + r
    return 0


def compile_frames(segments, f0):
    """Turn segments into the chip's initial pitch and four-byte frames."""
    frames = []
    pitch = float(f0)
    for seg in segments:
        if seg.amp <= 0 and not seg.noise and seg.f is None:
            continue
        f1 = E.nearest(E.FM1_TABLE, seg.f[0])
        f2 = E.nearest(E.FM2_TABLE, seg.f[1])
        f3 = E.nearest(E.FM3_TABLE, seg.f[2])
        parts = split_frames(seg.dur, seg.attack)
        total = float(sum(E.FD_MS[p] for p in parts))
        done = 0.0
        start_pitch = pitch
        for p in parts:
            ms = E.FD_MS[p]
            done += ms
            if seg.pitch_end is not None:
                want = start_pitch + (seg.pitch_end - start_pitch) * (done / total)
            else:
                want = pitch
            code = _code_for_rate((want - pitch) / float(1 << p))
            if seg.noise:
                code = E.NOISE_CODE
            else:
                pitch += (0 if code == E.NOISE_CODE else
                          E.PI_TABLE[code] * (1 << p))
            frames.append(E.encode_frame(p, f1, f2, f3, seg.bw, seg.amp,
                                         code, seg.noise))
    return pitch_start_for(frames, f0), frames


def pitch_start_for(frames, f0):
    """The pitch byte the host writes before the first frame."""
    return 2 * int(round(f0 / 2.0))


def _quant_f(triple, scale=1.0):
    """Nearest chip code for a formant triple, optionally shifted."""
    return (E.FM1_TABLE[E.nearest(E.FM1_TABLE, triple[0] * scale)],
            E.FM2_TABLE[E.nearest(E.FM2_TABLE, triple[1] * scale)],
            E.FM3_TABLE[E.nearest(E.FM3_TABLE, triple[2] * scale)])


def vowel_segments(name, stressed, speed, next_pitch=None, scale=1.0):
    """Segments for one vowel or diphthong."""
    if name in DIPHTHONGS:
        start, end, dur = DIPHTHONGS[name]
        if not stressed:
            dur = int(dur * 0.78)
        dur = dur / speed
        first = dur * 0.6
        amps = DIPHTHONG_LEVELS.get(name, (15, 15))
        return [Segment(first, _quant_f(start, scale), BW_VOWEL, amps[0], False, None),
                Segment(dur - first, _quant_f(end, scale), BW_VOWEL, amps[1], False, next_pitch)]
    if name == "AH" and not stressed:
        f = SCHWA
        dur = 70
        amp = VOWEL_LEVELS.get(name, (15, 15))[1]
    else:
        f1, f2, f3, ds, du = VOWELS[name]
        f = (f1, f2, f3)
        dur = ds if stressed else du
        amp = VOWEL_LEVELS.get(name, (15, 15))[0 if stressed else 1]
    dur = dur / speed
    return [Segment(dur, _quant_f(f, scale), BW_VOWEL, amp, False, next_pitch)]


def consonant_segments(name, speed, next_vowel_f=None, scale=1.0):
    """Segments for one consonant, coloured by the vowel that follows."""
    out = []
    levels = CONSONANT_LEVELS.get(name)
    for i, (kind, ms, f, bw, amp, noise) in enumerate(CONSONANTS[name]):
        if f is None:
            f = next_vowel_f or (500, 1500, 2500)
        if levels:
            amp = levels[i]
        seg = Segment(ms / speed, _quant_f(f, scale), bw, amp, noise)
        seg.attack = 8 if kind == "closure" else 32
        out.append(seg)
    return out


def phoneme_segments(phone, stressed, speed, next_vowel_f=None, next_pitch=None,
                     scale=1.0):
    """Segments for one ARPAbet phoneme, without the stress digit."""
    if phone in VOWELS or phone in DIPHTHONGS:
        return vowel_segments(phone, stressed, speed, next_pitch, scale)
    if phone in CONSONANTS:
        return consonant_segments(phone, speed, next_vowel_f, scale)
    return []
