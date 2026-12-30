"""Text preparation: numbers, symbols, abbreviations and tokenising."""

import re

_ONES = ("zero one two three four five six seven eight nine ten eleven twelve "
         "thirteen fourteen fifteen sixteen seventeen eighteen nineteen").split()
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
         "eighty", "ninety"]
_SCALE = ("", "thousand", "million", "billion", "trillion")

_DIGITS = "zero one two three four five six seven eight nine".split()

_ORDINALS = {
    "1st": "first", "2nd": "second", "3rd": "third", "4th": "fourth",
    "5th": "fifth", "6th": "sixth", "7th": "seventh", "8th": "eighth",
    "9th": "ninth", "10th": "tenth", "11th": "eleventh", "12th": "twelfth",
    "13th": "thirteenth", "14th": "fourteenth", "15th": "fifteenth",
    "16th": "sixteenth", "17th": "seventeenth", "18th": "eighteenth",
    "19th": "nineteenth", "20th": "twentieth", "30th": "thirtieth",
    "40th": "fortieth", "50th": "fiftieth", "60th": "sixtieth",
    "70th": "seventieth", "80th": "eightieth", "90th": "ninetieth",
}

_ABBREVIATIONS = {
    "mr": "mister", "mrs": "missus", "ms": "miz", "dr": "doctor",
    "prof": "professor", "st": "saint", "mt": "mount", "jr": "junior",
    "sr": "senior", "vs": "versus", "etc": "et cetera", "eg": "for example",
    "ie": "that is", "approx": "approximately", "dept": "department",
    "univ": "university", "gov": "government", "no": "number",
    "fig": "figure", "vol": "volume", "ave": "avenue", "blvd": "boulevard",
    "rd": "road", "sq": "square", "ft": "feet", "hr": "hour", "min": "minute",
    "sec": "second", "yr": "year", "est": "established", "inc": "incorporated",
    "ltd": "limited", "corp": "corporation", "co": "company",
}

#: units that are read as words rather than spelled out
_UNITS = {
    "Hz": "hertz", "kHz": "kilohertz", "MHz": "megahertz", "GHz": "gigahertz",
    "km": "kilometres", "cm": "centimetres", "mm": "millimetres",
    "kg": "kilograms", "mg": "milligrams", "ml": "millilitres",
    "ms": "milliseconds", "ns": "nanoseconds", "kB": "kilobytes",
    "KB": "kilobytes", "MB": "megabytes", "GB": "gigabytes", "TB": "terabytes",
    "kW": "kilowatts", "kWh": "kilowatt hours", "dB": "decibels",
    "mph": "miles per hour", "fps": "frames per second",
}

_SYMBOLS = {
    "%": " percent ", "&": " and ", "+": " plus ", "=": " equals ",
    "/": " slash ", "\\": " backslash ", "@": " at ", "#": " number ",
    "*": " star ", "_": " underscore ", "~": " tilde ", "^": " caret ",
    "<": " less than ", ">": " greater than ", "|": " bar ",
    "\u00a3": " pounds ", "\u20ac": " euros ", "\u00a5": " yen ",
    "\u00b0": " degrees ", "\u00b1": " plus or minus ", "\u00d7": " times ",
}

_PAUSE = {",": 150, ";": 190, ":": 190, ".": 300, "!": 300, "?": 320,
          "-": 120, "\u2013": 150, "\u2014": 200, ")": 90, "(": 90,
          '"': 80, "'": 0, "]": 90, "[": 90, "}": 90, "{": 90, "\n": 260}

_WORD_RE = re.compile(r"[a-z0-9']+")


def _below_thousand(n):
    out = []
    if n >= 100:
        out.append(_ONES[n // 100])
        out.append("hundred")
        n %= 100
        if n:
            out.append("and")
    if n >= 20:
        out.append(_TENS[n // 10])
        n %= 10
        if n:
            out.append(_ONES[n])
    elif n:
        out.append(_ONES[n])
    return out


def number_to_words(n):
    """Cardinal English for a non-negative integer."""
    if n == 0:
        return ["zero"]
    groups = []
    while n:
        groups.append(n % 1000)
        n //= 1000
    words = []
    for i in range(len(groups) - 1, -1, -1):
        g = groups[i]
        if not g:
            continue
        words.extend(_below_thousand(g))
        if i and _SCALE[i]:
            words.append(_SCALE[i])
    return words


def _year_words(n):
    """1981 -> nineteen eighty one, 2005 -> two thousand and five."""
    if 2000 <= n < 2010:
        return number_to_words(n)
    if n % 100 == 0:
        return number_to_words(n // 100) + ["hundred"]
    hi, lo = divmod(n, 100)
    if lo < 10:
        return number_to_words(hi) + ["oh"] + number_to_words(lo)
    return number_to_words(hi) + number_to_words(lo)


def _digits_words(text):
    words = []
    for ch in text:
        if ch.isdigit():
            words.append(_DIGITS[int(ch)])
        elif ch == ".":
            words.append("point")
    return words


def _number_token(tok):
    """Spoken form of one numeric token, or None to read it digit by digit."""
    if tok.isdigit():
        n = int(tok)
        if len(tok) > 10:
            return _digits_words(tok)
        if len(tok) == 4 and 1100 <= n <= 2099:
            return _year_words(n)
        return number_to_words(n)
    if tok.count(".") == 1:
        whole, frac = tok.split(".")
        if whole.isdigit() and frac.isdigit():
            if len(frac) > 6:
                return _digits_words(tok)
            words = number_to_words(int(whole)) if whole else ["zero"]
            words.append("point")
            for ch in frac:
                words.append(_DIGITS[int(ch)])
            return words
    return None


def normalize(text):
    """Rewrite text so that every token is pronounceable English."""
    text = text.replace("\u00a0", " ").replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2013", " - ").replace("\u2014", " - ")
    # ordinals
    def ordinal(m):
        key = m.group(0).lower()
        return " " + _ORDINALS.get(key, key) + " "
    text = re.sub(r"\b\d{1,2}(st|nd|rd|th)\b", ordinal, text, flags=re.IGNORECASE)
    # currency before the number
    text = re.sub(r"\$\s?(\d[\d,]*(?:\.\d+)?)", r" \1 dollars ", text)
    text = re.sub(r"\u00a3\s?(\d[\d,]*(?:\.\d+)?)", r" \1 pounds ", text)
    text = re.sub(r"\u20ac\s?(\d[\d,]*(?:\.\d+)?)", r" \1 euros ", text)
    # numbers
    def num(m):
        words = _number_token(m.group(0))
        if words is None:
            return m.group(0)
        return " " + " ".join(words) + " "
    text = re.sub(r"\b\d[\d,]*(?:\.\d+)?\b", num, text)
    # abbreviations (with or without the full stop)
    def abbr(m):
        key = m.group(1).lower()
        return _ABBREVIATIONS.get(key, m.group(0))
    text = re.sub(r"\b([A-Za-z]{1,6})\.(?=\s|$)", abbr, text)
    for sym, word in _SYMBOLS.items():
        text = text.replace(sym, word)
    # units, token by token
    words = []
    for tok in text.split():
        bare = tok.strip(".,;:!?()")
        if bare in _UNITS:
            words.append(tok.replace(bare, _UNITS[bare]))
        else:
            words.append(tok)
    text = " ".join(words)
    # camel case and letter-digit runs are separate words to a listener
    text = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", text)
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    text = re.sub(r"(?<=[A-Za-z])(?=\d)", " ", text)
    text = re.sub(r"(?<=\d)(?=[A-Za-z])", " ", text)
    text = text.replace("'s", " 's")
    # a very long run of letters is not a word; break it so it cannot run on
    words = []
    for tok in text.split():
        while len(tok) > 24:
            words.append(tok[:12])
            tok = tok[12:]
        words.append(tok)
    text = " ".join(words)
    return text


def tokenize(text):
    """Split text into ('w', word) and ('p', pause_ms) tokens."""
    tokens = []
    buf = []

    def flush():
        if buf:
            tokens.append(("w", "".join(buf)))
            del buf[:]

    for ch in text:
        if ch.isalnum() or ch == "'":
            buf.append(ch)
        elif ch == "-":
            flush()
            tokens.append(("p", _PAUSE["-"]))
        elif ch in _PAUSE:
            flush()
            ms = _PAUSE[ch]
            if ms:
                tokens.append(("p", ms))
        elif ch.isspace():
            flush()
        else:
            flush()
    flush()
    return tokens
