"""Word to phoneme: the CMU pronouncing dictionary, with letter-to-sound rules
for words it does not contain."""

import gzip
import os
import re
import threading

from . import textproc
from .phonemes import PHONES

#: letter-to-sound rules, tried in order at each position.
#: (pattern anchored at the current position, phones, where it may apply)
#: "start" = only at the beginning of the word, "end" = only at the end.
RULES = [
    # r-coloured vowels and other three-letter groups
    ("eigh", "EY", ""),
    ("igh", "AY", ""),
    ("ough", "AO", ""),
    ("augh", "AO", ""),
    ("eau", "OW", ""),
    ("air", "EH R", ""),
    ("ear", "IH R", ""),
    ("eer", "IH R", ""),
    ("our", "AW ER", ""),
    ("tion", "SH AH N", ""),
    ("sion", "ZH AH N", ""),
    ("cious", "SH AH S", ""),
    ("tious", "SH AH S", ""),
    ("ture", "CH ER", ""),
    ("sure", "ZH ER", ""),
    # common unstressed endings
    ("ical", "IH K AH L", "end"),
    ("ation", "EY SH AH N", "end"),
    ("ition", "IH SH AH N", "end"),
    ("ous", "AH S", "end"),
    ("al", "AH L", "end"),
    ("ent", "AH N T", "end"),
    ("ance", "AH N S", "end"),
    ("ence", "AH N S", "end"),
    ("ity", "IH T IY", "end"),
    ("ive", "IH V", "end"),
    ("ic", "IH K", "end"),
    ("ize", "AY Z", "end"),
    ("ise", "AY Z", "end"),
    ("ate", "EY T", "end"),
    ("able", "EY B AH L", "end"),
    ("ible", "IH B AH L", "end"),
    ("ment", "M AH N T", "end"),
    ("ness", "N AH S", "end"),
    ("ful", "F AH L", "end"),
    ("ly", "L IY", "end"),
    ("ing", "IH NG", "end"),
    ("ed", "D", "end"),
    ("es", "IH Z", "end"),
    ("cial", "SH AH L", ""),
    ("tial", "SH AH L", ""),
    # consonant digraphs
    ("sch", "S K", ""),
    ("tch", "CH", ""),
    ("ck", "K", ""),
    ("ch", "CH", ""),
    ("sh", "SH", ""),
    ("ph", "F", ""),
    ("th", "TH", ""),
    ("wh", "W", ""),
    ("gh", "", ""),
    ("kn", "N", "start"),
    ("wr", "R", "start"),
    ("gn", "N", "start"),
    ("pn", "N", "start"),
    ("ps", "S", "start"),
    ("qu", "K W", ""),
    ("ould", "UH D", ""),
    ("ought", "AO T", ""),
    ("wor", "W ER", ""),
    ("war", "W AO R", ""),
    ("alk", "AO K", ""),
    ("alf", "AE F", ""),
    ("mn", "M", "end"),
    ("ng", "NG", ""),
    ("nk", "NG K", ""),
    ("mb", "M", "end"),
    # vowels before a silent final e
    ("a(?=[bcdfgklmnprstvz]e$)", "EY", ""),
    ("e(?=[bcdfgklmnprstvz]e$)", "IY", ""),
    ("i(?=[bcdfgklmnprstvz]e$)", "AY", ""),
    ("o(?=[bcdfgklmnprstvz]e$)", "OW", ""),
    ("u(?=[bcdfgklmnprstvz]e$)", "UW", ""),
    # vowel digraphs
    ("ay", "EY", ""),
    ("ai", "EY", ""),
    ("au", "AO", ""),
    ("aw", "AO", ""),
    ("ea", "IY", ""),
    ("ee", "IY", ""),
    ("ei", "EY", ""),
    ("eu", "UW", ""),
    ("ew", "UW", ""),
    ("ey", "IY", "end"),
    ("ie", "IY", ""),
    ("oa", "OW", ""),
    ("oe", "OW", ""),
    ("oi", "OY", ""),
    ("oo", "UW", ""),
    ("ou", "AW", ""),
    ("ow", "OW", ""),
    ("oy", "OY", ""),
    ("ue", "UW", ""),
    ("ui", "UW", ""),
    # r-coloured single vowels
    ("ar", "AA R", ""),
    ("er", "ER", ""),
    ("ir", "ER", ""),
    ("or", "AO R", ""),
    ("ur", "ER", ""),
    ("yr", "ER", ""),
    # consonants with context
    ("c(?=[eiy])", "S", ""),
    ("c", "K", ""),
    ("g(?=[eiy])", "JH", ""),
    ("g", "G", ""),
    ("x", "Z", "start"),
    ("x", "K S", ""),
    ("j", "JH", ""),
    ("s(?=ion)", "ZH", ""),
    ("s", "S", ""),
    ("z", "Z", ""),
    ("h", "HH", ""),
    ("w", "W", ""),
    ("y", "Y", "start"),
    ("y(?=$)", "IY", ""),
    ("y", "IH", ""),
    ("b", "B", ""),
    ("d", "D", ""),
    ("f", "F", ""),
    ("k", "K", ""),
    ("l", "L", ""),
    ("m", "M", ""),
    ("n", "N", ""),
    ("p", "P", ""),
    ("r", "R", ""),
    ("t", "T", ""),
    ("v", "V", ""),
    # single vowels
    ("a", "AE", ""),
    ("e", "", "end"),
    ("e", "EH", ""),
    ("i", "IH", ""),
    ("o", "AA", ""),
    ("u", "AH", ""),
]

_COMPILED = [(re.compile(p), ph.split(), ctx) for p, ph, ctx in RULES]

_VOWELS = frozenset("AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW".split())
_VOICELESS = frozenset(["P", "T", "K", "F", "TH", "S", "SH", "CH", "HH"])

_SUFFIXES = (
    ("ing", ["IH", "NG"]),
    ("edly", ["IH", "D", "L", "IY"]),
    ("ness", ["N", "AH", "S"]),
    ("ment", ["M", "AH", "N", "T"]),
    ("less", ["L", "AH", "S"]),
    ("ful", ["F", "AH", "L"]),
    ("able", ["EY", "B", "AH", "L"]),
    ("est", ["EH", "S", "T"]),
    ("ly", ["L", "IY"]),
)


def letter_to_sound(word):
    """Rule-based pronunciation of a single lowercase word."""
    out = []
    i = 0
    n = len(word)
    while i < n:
        for pattern, phones, ctx in _COMPILED:
            if ctx == "start" and i != 0:
                continue
            m = pattern.match(word, i)
            if m and m.end() > i:
                if ctx == "end" and m.end() != n:
                    continue
                out.extend(phones)
                i = m.end()
                break
        else:
            i += 1
    return out


def _tidy(phones):
    """Collapse doubled consonants and voice final inflections."""
    out = []
    for p in phones:
        if out and p == out[-1] and p not in _VOWELS and p not in ("HH", "W", "Y"):
            continue
        out.append(p)
    if len(out) >= 2 and out[-1] == "S" and out[-2] not in _VOICELESS:
        out[-1] = "Z"
    if len(out) >= 2 and out[-1] == "D" and out[-2] in _VOICELESS:
        out[-1] = "T"
    return out


def _stress(phones):
    """Give the first vowel primary stress and the rest none."""
    out = []
    stressed = False
    for p in phones:
        if p in _VOWELS and not stressed:
            out.append((p, 1))
            stressed = True
        else:
            out.append((p, 0))
    return out


def _suffix_phones(stem, suffix):
    last = stem[-1:] if stem else ""
    if suffix == "s":
        return ["S"] if _last_is_voiceless(stem) else ["Z"]
    if suffix == "es":
        if stem.endswith(("s", "z", "sh", "ch", "x", "ge", "ce")):
            return ["IH", "Z"]
        return ["Z"]
    if suffix == "ed":
        if stem.endswith(("t", "d")):
            return ["IH", "D"]
        if _last_is_voiceless(stem):
            return ["T"]
        return ["D"]
    return None


def _last_is_voiceless(stem):
    if not stem:
        return False
    return stem[-1] in "ptkfsx" or stem.endswith(("sh", "ch", "th"))


class Lexicon(object):
    """CMUdict lookups, with rules for anything missing."""

    def __init__(self, path=None):
        if path is None:
            path = os.path.join(os.path.dirname(__file__), "data", "cmudict.txt.gz")
        self.path = path
        self.words = None
        self.hits = 0
        self.misses = 0
        self._lock = threading.Lock()

    def load(self):
        if self.words is not None:
            return
        with self._lock:
            if self.words is not None:
                return
            self.words = self._read()

    def _read(self):
        words = {}
        with gzip.open(self.path, "rb") as f:
            data = f.read()
        pos = 0
        end = len(data)
        while pos < end:
            wlen = data[pos]
            pos += 1
            word = data[pos:pos + wlen].decode("utf-8", "replace")
            pos += wlen
            plen = data[pos]
            pos += 1
            words[word] = data[pos:pos + plen]
            pos += plen
        return words

    @staticmethod
    def decode(packed):
        return [(PHONES[b & 0x3F], b >> 6) for b in packed]

    def __len__(self):
        self.load()
        return len(self.words)

    def lookup(self, word):
        """Phones for a word, or None."""
        self.load()
        w = word.lower().strip("'")
        if not w:
            return None
        pron = self.words.get(w)
        if pron is not None:
            self.hits += 1
            return self.decode(pron)
        # possessive forms of dictionary words
        if w.endswith("'s") and w[:-2] in self.words:
            self.hits += 1
            return self.decode(self.words[w[:-2]]) + [
                (s, 0) for s in _suffix_phones(w[:-2], "s")]
        self.misses += 1
        return None

    def phones(self, word):
        """Phones for a word: dictionary, then suffixes, then rules."""
        if len(word) == 1 and word.isupper():
            from .speech import LETTER_NAMES
            names = LETTER_NAMES.get(word)
            if names:
                return [(p, 0) for p in names]
        pron = self.lookup(word)
        if pron is not None:
            return pron
        w = word.lower().strip("'")
        if not w:
            return []
        # an all-caps token that is not a word is read letter by letter
        if word.isupper() and 2 <= len(word) <= 6 and w not in self.words:
            spelled = []
            for ch in w:
                if ch.isalpha():
                    packed = self.words.get(ch)
                    if packed is not None:
                        spelled.extend(self.decode(packed))
                    else:
                        spelled.append((ch.upper(), 0))
            if spelled:
                return spelled
        for suffix, phones in _SUFFIXES:
            if w.endswith(suffix) and len(w) - len(suffix) >= 3:
                stem = w[: -len(suffix)]
                return _stress(_tidy(letter_to_sound(stem))) + [(p, 0) for p in phones]
        if w.endswith("s") and len(w) >= 4:
            extra = _suffix_phones(w[:-1], "s")
            if extra:
                return _stress(_tidy(letter_to_sound(w[:-1]))) + [(p, 0) for p in extra]
        if w.endswith("ed") and len(w) >= 4:
            extra = _suffix_phones(w[:-2], "ed")
            if extra:
                return _stress(_tidy(letter_to_sound(w[:-2]))) + [(p, 0) for p in extra]
        return _stress(_tidy(letter_to_sound(w)))


def coverage(lexicon, text):
    """Share of word tokens the dictionary itself covers."""
    tokens = [t for kind, t in textproc.tokenize(textproc.normalize(text))
              if kind == "w"]
    lexicon.load()
    found = 0
    for tok in tokens:
        if lexicon.lookup(tok) is not None:
            found += 1
    return found, len(tokens)
