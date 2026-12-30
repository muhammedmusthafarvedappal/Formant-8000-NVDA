"""Utterance planning: text in, MEA 8000 audio out."""

from . import engine
from . import phonemes
from . import textproc
from .lexicon import Lexicon

#: id: (display name, base pitch in Hz, formant scale)
VOICES = {
    "male": ("Male", 104.0, 1.0),
    "female": ("Female", 188.0, 1.13),
    "deep": ("Deep", 86.0, 0.95),
}

#: how long a gap between words, in ms
WORD_GAP = 40.0

#: spoken names of the letters, in ARPAbet
LETTER_NAMES = {
    "A": ("EY",), "B": ("B", "IY"), "C": ("S", "IY"), "D": ("D", "IY"),
    "E": ("IY",), "F": ("EH", "F"), "G": ("JH", "IY"), "H": ("EY", "CH"),
    "I": ("AY",), "J": ("JH", "EY"), "K": ("K", "EY"), "L": ("EH", "L"),
    "M": ("EH", "M"), "N": ("EH", "N"), "O": ("OW",), "P": ("P", "IY"),
    "Q": ("K", "Y", "UW"), "R": ("AA", "R"), "S": ("EH", "S"), "T": ("T", "IY"),
    "U": ("Y", "UW"), "V": ("V", "IY"), "W": ("D", "AH", "B", "AH", "L", "Y", "UW"),
    "X": ("EH", "K", "S"), "Y": ("W", "AY"), "Z": ("Z", "IY"),
}

#: spoken names for punctuation, used when NVDA asks for characters
CHARACTER_NAMES = {
    ".": "dot", ",": "comma", ";": "semicolon", ":": "colon", "!": "exclamation mark",
    "?": "question mark", "'": "apostrophe", '"': "quote", "-": "dash",
    "_": "underscore", "/": "slash", "\\": "backslash", "@": "at sign",
    "#": "hash", "$": "dollar sign", "%": "percent", "&": "ampersand",
    "*": "asterisk", "+": "plus", "=": "equals", "(": "left paren",
    ")": "right paren", "[": "left bracket", "]": "right bracket",
    "{": "left brace", "}": "right brace", "<": "less than", ">": "greater than",
    "|": "vertical bar", "~": "tilde", "^": "caret", "`": "backtick",
    " ": "space", "\t": "tab", "\n": "new line",
}


class Synthesizer(object):
    """Turns text into PCM for one voice at one set of settings."""

    def __init__(self, voice="male", rate=50, pitch=50, volume=80,
                 inflection=50, sample_rate=22050, lexicon=None):
        self.lexicon = lexicon or Lexicon()
        self.sample_rate = sample_rate
        self.set_voice(voice)
        self.set_rate(rate)
        self.set_pitch(pitch)
        self.set_volume(volume)
        self.set_inflection(inflection)

    # --- settings -------------------------------------------------------
    def set_voice(self, voice):
        if voice not in VOICES:
            voice = "male"
        self.voice = voice
        self.f0, self.formant_scale = VOICES[voice][1], VOICES[voice][2]

    def set_rate(self, rate):
        self.rate = rate
        self.speed = 2.0 ** ((rate - 50) / 50.0 * 0.75)

    def set_pitch(self, pitch):
        self.pitch = pitch
        self.pitch_scale = 2.0 ** ((pitch - 50) / 50.0 * 0.85)

    def set_volume(self, volume):
        self.volume = volume

    def set_inflection(self, inflection):
        self.inflection = inflection

    # --- planning -------------------------------------------------------
    def tokens(self, text):
        return textproc.tokenize(textproc.normalize(text))

    def build_segments(self, tokens, question=False):
        """Segments for a token stream, with pitch targets assigned."""
        lex = self.lexicon
        items = []
        for kind, value in tokens:
            if kind == "w":
                phones = lex.phones(value)
                if phones:
                    items.append(("ph", phones))
            elif kind == "ph":
                items.append(("ph", list(value)))
            elif value > 0:
                items.append(("p", value))
        segs = []
        marks = []
        scale = self.formant_scale
        speed = self.speed
        for i, (kind, value) in enumerate(items):
            if kind == "p":
                segs.append(phonemes.silence(value / max(0.7, speed ** 0.5)))
                continue
            phones = value
            for j, (phone, stress) in enumerate(phones):
                next_vowel = None
                for k in range(j + 1, len(phones)):
                    if phones[k][0] in phonemes.VOWELS or phones[k][0] in phonemes.DIPHTHONGS:
                        next_vowel = phones[k][0]
                        break
                if next_vowel is None:
                    for k in range(i + 1, len(items)):
                        if items[k][0] == "ph":
                            for p2, _ in items[k][1]:
                                if p2 in phonemes.VOWELS or p2 in phonemes.DIPHTHONGS:
                                    next_vowel = p2
                                    break
                            break
                nvf = None
                if next_vowel is not None:
                    if next_vowel in phonemes.DIPHTHONGS:
                        nvf = phonemes.DIPHTHONGS[next_vowel][0]
                    else:
                        v = phonemes.VOWELS[next_vowel]
                        nvf = (v[0], v[1], v[2])
                parts = phonemes.phoneme_segments(
                    phone, stress == 1, speed, nvf, None, scale)
                if phone in phonemes.VOWELS or phone in phonemes.DIPHTHONGS:
                    if parts:
                        marks.append((len(segs) + len(parts) - 1, stress))
                segs.extend(parts)
            segs.append(phonemes.silence(WORD_GAP / max(0.7, speed ** 0.5)))
        # trim a trailing word gap
        while segs and segs[-1].amp == 0 and segs[-1].dur >= 20:
            segs.pop()
        self._assign_pitch(segs, marks, question)
        return segs

    def _assign_pitch(self, segs, marks, question):
        if not marks:
            return
        f0 = self.f0 * self.pitch_scale
        infl = self.inflection / 50.0
        n = len(marks)
        for k, (idx, stress) in enumerate(marks):
            t = float(k) / (n - 1) if n > 1 else 1.0
            decl = 1.0 - 0.22 * infl * t
            if stress == 1:
                bump = 0.12
            elif stress == 2:
                bump = 0.05
            else:
                bump = -0.07
            target = f0 * decl * (1.0 + bump * infl)
            if question and k == n - 1:
                target *= 1.22
            segs[idx].pitch_end = target

    # --- audio ----------------------------------------------------------
    def frames(self, tokens, question=False):
        segs = self.build_segments(tokens, question)
        if not segs:
            return None, []
        return phonemes.compile_frames(segs, self.f0 * self.pitch_scale)

    def blocks(self, tokens, question=False):
        """Yield 16-bit mono PCM in chunks of about 90 ms."""
        pitch0, frames = self.frames(tokens, question)
        if not frames:
            return
        eng = engine.MEA8000(seed=1)
        rs = engine.Resampler(engine.F0, self.sample_rate)
        gain = (self.volume / 100.0) * self.output_gain()
        pending = []
        count = 0
        for block in eng.iter_samples(pitch0, frames):
            out = rs.process(block)
            if out:
                pending.extend(out)
                count += len(out)
                if count >= 2000:
                    yield engine.to_pcm(pending, gain)
                    pending = []
                    count = 0
        if pending:
            yield engine.to_pcm(pending, gain)

    #: calibrated so ordinary speech peaks near 0.7 of full scale
    def output_gain(self):
        return 0.0103 * (104.0 / self.f0) ** 0.2

    def samples(self, text, question=False):
        """The whole utterance as a list of floats, for tests and WAV files."""
        pitch0, frames = self.frames(self.tokens(text), question)
        if not frames:
            return []
        eng = engine.MEA8000(seed=1)
        out = eng.render(pitch0, frames)
        rs = engine.Resampler(engine.F0, self.sample_rate)
        return rs.process(out)
