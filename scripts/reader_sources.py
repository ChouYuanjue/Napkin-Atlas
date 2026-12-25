"""Extract verbatim, edition-pinned block sources for the reader's Copy TeX action.
Usage: python scripts/reader_sources.py PATH_TO_NAPKIN. No network required.
Original LaTeX is GPL-3.0; rendering is CC BY-SA 4.0 (upstream LICENSE.md)."""
from pathlib import Path
import json,re,sys,html
from html.parser import HTMLParser
from collections import Counter
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]); dest=root/'site/edition/reader-source';dest.mkdir(parents=True,exist_ok=True)
report=json.loads((root/'site/semantic/report.json').read_text(encoding='utf8'))
kinds='example definition theorem lemma proposition corollary ques exercise remark remark* abuse fact claim problem dproblem sproblem step proof subproof hint sol moral'.split()
pat=re.compile(r'\\(begin|end)\{('+'|'.join(map(re.escape,kinds))+r')\}')
class Scan(HTMLParser):
 def __init__(self):super().__init__();self.ids={};self.img=[]
 def handle_starttag(self,t,a):
  a=dict(a); k=a.get('id','');m=re.search(r'ch-\d+-stmt-(\d+)$',k)
  if m:self.ids[int(m[1])]=(a.get('class','').split()+['',''])[1]
  if t=='img':self.img.append(a)
count=0; skipped=[]; vocabulary={}
for c in report['chapters']:
 if not c.get('source'):continue
 n=c['n'];raw=(src/c['source']).read_text(encoding='utf8')
 usable=re.sub(r'(?<!\\)%[^\n]*',lambda m:' '*len(m[0]),raw).split(r'\endinput')[0]
 # keep offsets stable, preserve the exact unmodified source on extraction
 scanner=Scan();scanner.feed((root/f'site/semantic/ch-{n}.fragment.html').read_text(encoding='utf8'))
 rec=[]; stack=[]
 for m in pat.finditer(usable):
  if m[1]=='begin': i=len(rec);rec.append([m[2],m.start(),None]);stack.append(i)
  else:
   for j in range(len(stack)-1,-1,-1):
    i=stack[j]
    if rec[i][0]==m[2]:rec[i][2]=m.end();stack.pop(j);break
 blocks={}
 for i,(kind,a,b) in enumerate(rec):
  if b and scanner.ids.get(i,'').rstrip('*')==kind.rstrip('*'):
   k=f'ch-{n}-stmt-{i}';blocks[k]=raw[a:b].strip()
   for term in re.findall(r'\\vocab\{([^{}\\]{2,80})\}',usable[a:b]):
    vocabulary.setdefault(term.lower(),{'term':term,'n':n,'id':k})
  elif i in scanner.ids:skipped.append((n,i,kind,scanner.ids[i]))
 figs={};asy=list(re.finditer(r'\\begin\{asy\}.*?\\end\{asy\}',usable,re.S))
 for im in scanner.img:
  q=re.search(r'Napkin-\d+([A-Z]+)\.svg$',im.get('src',''))
  if q:
   i=0
   for x in q[1]:i=i*26+ord(x)-64
   if i<=len(asy):a=asy[i-1];figs[im['src'].split('/')[-1]]=raw[a.start():a.end()]
  elif im.get('alt','').startswith('\\'):figs[im['src'].split('/')[-1]]=im['alt']
 (dest/f'ch-{n}.json').write_text(json.dumps({'source':c['source'],'blocks':blocks,'figures':figs},ensure_ascii=False,separators=(',',':')),encoding='utf8');count+=len(blocks)
# Supplementary generated modules have no statement source of their own.
for frag in (root/'site/semantic').glob('ch-*.fragment.html'):
 out=dest/(frag.name.replace('.fragment.html','.json'))
 if not out.is_file():out.write_text('{"source":null,"blocks":{},"figures":{}}',encoding='utf8')
(dest/'vocabulary.json').write_text(json.dumps(vocabulary,ensure_ascii=False,separators=(',',':')),encoding='utf8')
(dest/'LICENSE.md').write_text((src/'LICENSE.md').read_text(encoding='utf8')+'\n\nSource: https://github.com/vEnhance/napkin/tree/'+report['sourceCommit']+'\n',encoding='utf8')
print(f'{count} source-matched statements, {len(vocabulary)} vocabulary entries; unmatched source indices: {len(skipped)}')
