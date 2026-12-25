"""Generate the independent edition's user-facing indexes from verified semantic fragments."""
from pathlib import Path
from lxml import html
import json, re, hashlib
root=Path(__file__).resolve().parents[1]; site=root/'site'; out=site/'edition/data'; out.mkdir(parents=True,exist_ok=True)
cat=json.loads((site/'catalog.json').read_text(encoding='utf8'))
def write(name,data): (out/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
def txt(x): return ' '.join(' '.join(x.itertext()).split())
def trim(s,n=200): return ' '.join(s.split())[:n]
rows=[];probs=[]; glossary=[];math_count=0;figs=set()
for c in cat['chapters']:
 n=c['n']; p=site/'semantic'/f'ch-{n}.fragment.html'; doc=html.fromstring('<article>'+p.read_text(encoding='utf8')+'</article>')
 srcfile=site/'edition/reader-source'/f'ch-{n}.json'
 src=json.loads(srcfile.read_text(encoding='utf8')).get('blocks',{}) if srcfile.exists() else {}
 rows.append(['Chapters',c['title'],n,'','Chapter '+str(n) if c['kind']=='chapter' else c['kind']])
 math_count+=len(doc.xpath('//math'));figs.update(i for i in doc.xpath('//img/@src') if i.startswith('figures/'))
 for el in doc.xpath('.//*[@id]'):
  tag=el.tag; ident=el.get('id'); cls=el.get('class','').split();title=el.get('data-title',''); val=''
  if tag in ['h2','h3']:kind='Chapters';title=txt(el)
  elif 'statement' in cls:
   k=next((k for k in cls if k!='statement'),'')
   if k in ['hint','proof','sol','subproof']:continue
   kind='Problems' if k in ('problem','sproblem','dproblem') else ('Examples' if k=='example' else 'Theorems & Defs')
   title=title or (txt(el[0]) if len(el) else k)
   val=trim(' '.join(txt(child) for child in el if child.tag not in ['summary','strong','details'])); 
   if kind=='Problems':
    raw=src.get(ident,'')
    if isinstance(raw,dict):raw=str(raw.get('tex',''))
    chili=next((v for pattern,v in [(r'\\threechili',3),(r'\\twochili',2),(r'\\onechili',1)] if re.search(pattern,raw)),0)
    probs.append(dict(n=n,a=ident,t=title,s=val,c=chili,k={'sproblem':'starred','dproblem':'daggered'}.get(k,'normal'),h=bool(el.xpath('.//*[contains(concat(" ",@class," ")," hint ")]')),z=bool(el.xpath('.//*[contains(concat(" ",@class," ")," sol ")]'))))
  else:continue
  rows.append([kind,title,n,ident,val])
 if 'notation' in c['title'].lower():
  for li in doc.xpath('//tr|//dl/dt|//li'):
   first=next(iter(li.xpath('./td|./th')),None);label=trim(txt(first) if first is not None else txt(li),85)
   if label:glossary.append(['Notation & Vocab',label,n,li.get('id',''),trim(txt(li))])
vocab=site/'edition/reader-source/vocabulary.json'
if vocab.exists():
 for v in json.loads(vocab.read_text(encoding='utf8')).values():glossary.append(['Notation & Vocab',v['term'],v['n'],v['id'],'Vocabulary · '+next((c['title'] for c in cat['chapters'] if c['n']==v['n']),'')])
rows+=glossary
write('search.json',rows);write('problems.json',probs);write('glossary.json',glossary)
write('build-audit.json',dict(bookEdition=cat['edition'],sourceCommit=cat['upstreamCommit'],modules=len(cat['chapters']),numberedChapters=cat['numberedChapters'],physicalPages=cat['physicalPages'],nativeMathML=math_count,missingFigures=[f for f in sorted(figs) if not (site/'semantic'/f).is_file()],searchEntries=len(rows),problems=len(probs),vocabularyAndNotation=len(glossary)))
print(f'{len(rows)} search records, {len(probs)} problems, {len(glossary)} notation/vocab records')
