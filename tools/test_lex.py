import sys, time, random, resource
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import lexicon as L

lex = L.Lexicon()
t=time.time(); lex.load(); print("load s", round(time.time()-t,3), "entries", len(lex.words))
print("rss MB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1))

def strip(p): return [x for x,_ in (p if isinstance(p[0], tuple) else lex.decode(p))]

# LTS accuracy against the dictionary itself
words = [w for w in lex.words if w.isalpha() and 3 <= len(w) <= 10]
random.seed(7); sample = random.sample(words, 4000)
exact=0; tot=0; dist=0
def edit(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        cur=[i]+[0]*len(b)
        for j,y in enumerate(b,1):
            cur[j]=min(prev[j]+1,cur[j-1]+1,prev[j-1]+(x!=y))
        prev=cur
    return prev[-1]
for w in sample:
    gold = strip(lex.words[w])
    hyp = L.letter_to_sound(w)
    if hyp==gold: exact+=1
    dist += edit(hyp,gold)/max(1,len(gold))
    tot+=1
print("LTS exact %", round(100.0*exact/tot,1), "mean per-phoneme error rate", round(dist/tot,3))

for w in ["hello","world","speech","synthesizer","Philips","MEA8000","nvda","through","queue","xylophone"]:
    print(w, "->", " ".join(p for p,_ in lex.phones(w)))
