"""Generate reader-visible searchable indexes from verified semantic fragments.
Native MathML is preserved in rich entries; its TeX annotations are searchable
metadata, never concatenated into the displayed title, subtitle or excerpt.
"""
from pathlib import Path
from lxml import html
from copy import deepcopy
from functools import lru_cache
import json,re,html as escape_html
root=Path(__file__).resolve().parents[1];site=root/'site';out=site/'edition/data';out.mkdir(parents=True,exist_ok=True)
cat=json.loads((site/'catalog.json').read_text(encoding='utf8'));chapters={c['n']:c for c in cat['chapters']}
sources=json.loads((out/'sources.json').read_text(encoding='utf8')) if (out/'sources.json').is_file() else {}
bib={e['id']:e for k in ('authorReferences','imageAttributions','communityCompanions','inlineExternalUrls') for e in sources.get(k,[])}
TOKEN=re.compile(r'\[((?:ref|img):[^\]\s]+)\]')
def bib_label(e):
 if not e:return '[Source reference]'
 b=str(e.get('bibKey',''))
 if b and not re.match(r'^\[(?:ref|img):',b,re.I):return b
 authors=re.split(r'\s+and\s+',str(e.get('authors','')).strip(),flags=re.I)
 if authors and authors[0]:
  year=' '+str(e['year']) if re.fullmatch(r'[12]\d{3}',str(e.get('year',''))) else ''
  return '['+authors[0]+(' et al.' if len(authors)>1 else '')+year+']'
 return '['+str(e.get('title') or 'Source')+']'
def replace_bib(text):return TOKEN.sub(lambda m:bib_label(bib.get(m.group(1))),str(text or ''))
def write(name,data):(out/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8',newline='\n')
def trim(s,n=200):return ' '.join(str(s or '').split())[:n]
SPACED=set('= < > + - − | ≅ ≇ ≠ ≤ ≥ ∈ ∉ ⊂ ⊆ → ↦ ⇒ ⇔ × ⊕ ⊗ ⋆ ∘'.split())
BOUNDARY=set('p div li dt dd td th tr h1 h2 h3 mspace'.split())
def visible_text(e):
 if not isinstance(e.tag,str) or e.tag in ('annotation','annotation-xml','script','style'):return ''
 if e.tag=='mo':
  t=''.join(e.itertext()).strip();form=e.get('form')
  space=t in SPACED and e.get('fence')!='true' and form not in ('prefix','postfix')
  if t in ('-','−') and form!='infix':
   prev,next_=e.getprevious(),e.getnext()
   if prev is None or next_ is None or (prev.tag=='mo' and ''.join(prev.itertext()).strip() in (SPACED|{'(','[','{'})) or (next_.tag=='mo' and ''.join(next_.itertext()).strip() in {')',']','}'}):space=False
  return (' '+t+' ') if space else t
 out=(e.text or '')+''.join(visible_text(ch)+(ch.tail or '') for ch in e)
 return out+(' ' if e.tag in BOUNDARY else '')
def txt(x):return replace_bib(' '.join(visible_text(x).split()))
def tex(x):return ' '.join(x.xpath('.//annotation[@encoding="application/x-tex"]/text()'))
def source_rep(e):
 if e.tag=='math':
  a=e.xpath('.//annotation[@encoding="application/x-tex"]')
  return '$'+''.join(a[0].itertext())+'$' if a else txt(e)
 if e.tag=='img' and 'typeset-inline' in e.get('class','').split():return '$'+(e.get('alt')or'')+'$'
 if e.tag in ('annotation','annotation-xml'):return ''
 return (e.text or '')+''.join(source_rep(x)+(x.tail or '') for x in e if isinstance(x.tag,str))
def canon(s):return re.sub(r'\s+','',s.replace('~',' ').replace('’',"'").replace('–','-')).casefold()
@lru_cache(None)
def document(n):
 p=site/'semantic'/f'ch-{n}.fragment.html';return html.fromstring('<article>'+p.read_text(encoding='utf8')+'</article>')
ALLOWED=set('div p span b strong em i u small br sub sup ul ol li dl dt dd table tr td th thead tbody mrow math semantics annotation mi mo mn mtext mspace mfrac msqrt mroot mfenced msub msup msubsup munder mover munderover mtable mtr mtd menclose mstyle mpadded mphantom mmultiscripts mprescripts none'.split())
ATTRS=set('display mathvariant mathsize mathcolor mathbackground stretchy fence separator accent accentunder movablelimits lspace rspace form width height depth linethickness columnalign rowalign columnspacing rowspacing notation encoding xmlns colspan rowspan'.split())
DROP=set('script style iframe object embed svg foreignobject form input video audio link'.split())
def sanitize(element):
 x=deepcopy(element)
 for node in list(x.iter()):
  if not isinstance(node.tag,str) or (node is not x and node.getparent() is None):continue
  tag=node.tag.lower()
  if node is not x and tag in DROP:
   node.drop_tree();continue
  if node is not x and tag=='img':
   # A vector/raster fallback cannot be reconstructed as native math.
   # The full source remains linked in the Reader; preserve omission explicitly.
   node.tag='span';node.clear(keep_tail=True);node.text='…';continue
  for a in list(node.attrib):
   if a.lower() not in ATTRS:del node.attrib[a]
  if tag not in ALLOWED:
   if node is x:node.tag='div'
   else:node.drop_tag()
 for node in x.iter():
  if not isinstance(node.tag,str):continue
  if node.tag not in ('annotation','annotation-xml') and not node.xpath('ancestor::annotation'):
   if node.text:node.text=replace_bib(node.text)
  if node.tail and not node.xpath('ancestor::annotation'):node.tail=replace_bib(node.tail)
 return x
def rich(element,inner=False):
 x=sanitize(element)
 if not inner:return html.tostring(x,encoding='unicode',with_tail=False)
 return escape_html.escape(x.text or '')+''.join(html.tostring(c,encoding='unicode',with_tail=True) for c in x)
def excerpt(element,budget=220):
 # Clip only ordinary prose. A MathML subtree is atomic, never sliced mid formula.
 root=html.Element('div');remaining=budget;clipped=False
 def add_text(node,key,text):
  nonlocal remaining,clipped
  if not text:return
  if remaining<=0:clipped=True;return
  if len(text)>remaining:setattr(node,key,text[:remaining].rstrip()+'…');remaining=0;clipped=True
  else:setattr(node,key,text);remaining-=len(text)
 def visit(parent,old):
  nonlocal remaining,clipped
  if remaining<=0:clipped=True;return
  if old.tag=='math':
   parent.append(deepcopy(old));parent[-1].tail=None;remaining-=max(1,len(txt(old)));return
  if old.tag=='img':
   e=html.Element('span');e.text='…';parent.append(e);remaining-=1;return
  new=html.Element(old.tag if isinstance(old.tag,str) else 'span',attrib=dict(old.attrib));parent.append(new)
  add_text(new,'text',old.text)
  for child in old:
   if remaining<=0:clipped=True;break
   visit(new,child)
   if len(new):add_text(new[-1],'tail',child.tail)
 for child in element:
  if child.tag in ('summary','strong','details') or 'statement-heading'in child.get('class','').split():continue
  if remaining<=0:clipped=True;break
  visit(root,child)
 if clipped and not ''.join(root.itertext()).rstrip().endswith('…'):
  e=html.Element('span');e.text='…';root.append(e)
 return rich(root,inner=True)
rows=[];probs=[];glossary=[];math_count=0;figs=set();embeds=set()
for c in cat['chapters']:
 n=c['n'];doc=document(n)
 srcfile=site/'edition/reader-source'/f'ch-{n}.json';src=json.loads(srcfile.read_text(encoding='utf8')).get('blocks',{}) if srcfile.exists() else {}
 rows.append(['Chapters',c['title'],n,'','Chapter '+str(n) if c['kind']=='chapter' else c['kind'],{'tex':''}])
 math_count+=len(doc.xpath('//math'));figs.update(i for i in doc.xpath('//img/@src') if i.startswith('figures/'));embeds.update(doc.xpath('//embed/@src'))
 for el in doc.xpath('.//*[@id]'):
  tag=el.tag;ident=el.get('id');cls=el.get('class','').split();title=el.get('data-title','');val=''
  if tag in ['h2','h3']:kind='Chapters';title=txt(el)
  elif 'statement' in cls:
   k=next((k for k in cls if k!='statement'),'')
   if k in ['hint','proof','sol','subproof']:continue
   kind='Problems' if k in ('problem','sproblem','dproblem') else ('Examples' if k=='example' else 'Theorems & Defs')
   title=title or (txt(el[0]) if len(el) else k)
   if ident.startswith('citation-') and ident[9:] in bib:title=bib_label(bib[ident[9:]])
   val=trim(' '.join(txt(child) for child in el if child.tag not in ['summary','strong','details'] and 'statement-heading' not in child.get('class','').split()))
   if kind=='Problems':
    raw=src.get(ident,'')
    if isinstance(raw,dict):raw=str(raw.get('tex',''))
    chili=next((v for pattern,v in [(r'\\threechili',3),(r'\\twochili',2),(r'\\onechili',1)] if re.search(pattern,raw)),0)
    probs.append(dict(n=n,a=ident,t=title,s=val,excerpt=val,excerptHtml=excerpt(el),tex=tex(el),c=chili,k={'sproblem':'starred','dproblem':'daggered'}.get(k,'normal'),h=bool(el.xpath('.//*[contains(concat(" ",@class," ")," hint ")]')),z=bool(el.xpath('.//*[contains(concat(" ",@class," ")," sol ")]'))))
  else:continue
  rows.append([kind,title,n,ident,val,{'tex':tex(el)}])
 if 'notation' in c['title'].lower():
  for i,li in enumerate(doc.xpath('//tr|//dl/dt|//li'),1):
   first=next(iter(li.xpath('./td|./th')),None);label=trim(txt(first) if first is not None else txt(li),85)
   if label:
    anchor=li.get('id') or f'notation-{n}-{i}'
    glossary.append(dict(kind='Notation',term=label,meaning=trim(txt(li)),n=n,a=anchor,entryHtml=rich(li,inner=True),tex=tex(li)))
vocab=site/'edition/reader-source/vocabulary.json'
if vocab.exists():
 for v in json.loads(vocab.read_text(encoding='utf8')).values():
  n=v['n'];ident=v['id'];original=v['term'];target=document(n).xpath('.//*[@id=$i]',i=ident);matched=None
  if target:
   matched=next((e for e in target[0].xpath('.//strong|.//em|.//b') if canon(source_rep(e))==canon(original)),None)
  if matched is not None:term=txt(matched);entry=rich(matched,inner=True);raw_tex=tex(matched)
  else:
   # All formula-bearing vocabulary in the pinned source must trace to exact native markup.
   # Plain typography mismatches retain their literal source word, not a guessed formula.
   if '$' in original:raise RuntimeError(f'Math vocabulary missing exact source markup: {n} {ident} {original}')
   term=replace_bib(original);entry=escape_html.escape(term);raw_tex=''
  glossary.append(dict(kind='Vocabulary',term=term,meaning='',n=n,a=ident,entryHtml=entry,tex=raw_tex or original))
for e in glossary:rows.append(['Notation & Vocab',e['term'],e['n'],e['a'],e['meaning'] or ('Vocabulary · '+chapters[e['n']]['title'] if e['kind']=='Vocabulary' else 'Notation'),{'tex':e['tex']}])
write('search.json',rows);write('problems.json',probs);write('glossary.json',glossary)
embedmap=json.loads((out/'embedded-pdf-figures.json').read_text(encoding='utf8')).get('figures',{}) if (out/'embedded-pdf-figures.json').is_file() else {}
write('build-audit.json',dict(embeddedPdfFigures=len(embeds),missingEmbeddedPdfFigures=sorted(embeds-set(embedmap)),bookEdition=cat['edition'],sourceCommit=cat['upstreamCommit'],modules=len(cat['chapters']),numberedChapters=cat['numberedChapters'],physicalPages=cat['physicalPages'],nativeMathML=math_count,missingFigures=[f for f in sorted(figs) if not (site/'semantic'/f).is_file()],searchEntries=len(rows),problems=len(probs),vocabularyAndNotation=len(glossary)))
print(f'{len(rows)} search records, {len(probs)} problems, {len(glossary)} notation/vocab records')
