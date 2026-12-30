import sys, collections
sys.path.insert(0,'/workspace/mea/src')
from mea8000 import lexicon as L, textproc
lex=L.Lexicon(); lex.load()
text=open('/tmp/pp.txt',encoding='utf-8',errors='replace').read()
i=text.find('*** START'); j=text.find('*** END')
body=text[i:j] if i>0 and j>0 else text
toks=[t for k,t in textproc.tokenize(textproc.normalize(body)) if k=='w']
found=0; oov=collections.Counter()
for t in toks:
    if lex.lookup(t) is not None: found+=1
    else: oov[t.lower()]+=1
print("tokens",len(toks),"in dictionary",found,"%.2f%%"%(100.0*found/len(toks)))
print("distinct OOV",len(oov))
print("most common OOV:",oov.most_common(25))
tech=("A screen reader speaks text on the screen. It reads the filename, the "
      "GitHub repository, the API documentation and the NVDA settings dialog. "
      "Muhammed's laptop runs Windows 11 and the MEA8000 synthesizer.")
toks2=[t for k,t in textproc.tokenize(textproc.normalize(tech)) if k=='w']
f2=sum(1 for t in toks2 if lex.lookup(t) is not None)
print("tech tokens",len(toks2),"in dict",f2, "oov", [t for t in toks2 if lex.lookup(t) is None])
