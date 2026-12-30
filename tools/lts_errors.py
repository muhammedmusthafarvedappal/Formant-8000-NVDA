import sys, random
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import lexicon as L
lex=L.Lexicon(); lex.load()
words=[w for w in lex.words if w.isalpha() and 3<=len(w)<=9]
random.seed(3); s=random.sample(words,400)
bad=0
for w in s:
    gold=[p for p,_ in lex.decode(lex.words[w])]
    hyp=L.letter_to_sound(w)
    if hyp!=gold:
        bad+=1
        if bad<=40: print("%-12s gold=%-22s hyp=%s"%(w," ".join(gold)," ".join(hyp)))
print("bad",bad,"of",len(s))
