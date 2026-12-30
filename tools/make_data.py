"""Build the add-on's pronunciation data from cmudict.dict.

Each line is "word<TAB>packed", where packed holds one byte per phoneme:
the phoneme's index in PHONES, with the stress digit in the top two bits.
"""
import gzip, re, sys, os
sys.path.insert(0, "/workspace/mea/src")
from mea8000.phonemes import PHONES

src = "/workspace/mea/cmudict.dict"
out = "/workspace/mea/src/mea8000/data/cmudict.txt.gz"
index = {p: i for i, p in enumerate(PHONES)}
seen = {}
n_alt = 0
with open(src, encoding="utf-8", errors="replace") as f:
    for line in f:
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        word = parts[0].lower()
        m = re.match(r"^(.*)\(\d+\)$", word)
        if m:
            n_alt += 1
            word = m.group(1)
            if word in seen:
                continue
        if not word or word in seen:
            continue
        codes = []
        ok = True
        for tok in parts[1:]:
            stress = 0
            if tok[-1:].isdigit():
                stress = int(tok[-1])
                tok = tok[:-1]
            if tok not in index:
                ok = False
                break
            codes.append(index[tok] | (stress << 6))
        if not ok or not codes:
            continue
        seen[word] = bytes(codes)
print("entries", len(seen), "alternates skipped", n_alt)
# binary, length-prefixed: no separator can collide with a phoneme code
with gzip.GzipFile(out, "wb", compresslevel=9, mtime=0) as g:
    for w in sorted(seen):
        wb = w.encode("utf-8")
        g.write(bytes((len(wb),)))
        g.write(wb)
        g.write(bytes((len(seen[w]),)))
        g.write(seen[w])
print("bytes", os.path.getsize(out))
