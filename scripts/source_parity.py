"""Compare two built sites without assuming identical renderer filenames or PDF metadata."""
from pathlib import Path
from collections import Counter
import argparse,hashlib,json,re
from lxml import html
p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--output',type=Path);p.add_argument('--strict',action='store_true');a=p.parse_args()
def load(p):return json.loads(p.read_text(encoding='utf8'))
def canon(s):return ' '.join(s.split())
def manifest(site):
 cat=load(site/'catalog.json')
 pages={c['n']:(c['title'],c['start'],c['end'],tuple(c['pageLabels'])) for c in cat['chapters']}
 blocks={}
 math={};anchors={};links={};text={}
 for c in cat['chapters']:
  n=c['n'];srcfile=site/'edition/reader-source'/f'ch-{n}.json'
  blocks[n]=load(srcfile).get('blocks',{}) if srcfile.is_file() else {}
  doc=html.fromstring('<article>'+(site/'semantic'/f'ch-{n}.fragment.html').read_text(encoding='utf8')+'</article>')
  math[n]=Counter((e.get('display','inline'),canon(''.join(e.itertext()))) for e in doc.xpath('//math'))
  anchors[n]=set(doc.xpath('.//@id'))
  links[n]=Counter(u for u in doc.xpath('//a/@href') if u.startswith(('?chapter=','?part=')))
  for el in doc.xpath('//annotation'):el.getparent().remove(el)
  text[n]=canon(' '.join(doc.itertext()))
 g=load(site/'edition/data/graph-deep.json')
 edges=Counter((e['from'],e['to'],e['relation'],e['provenance'],e.get('occurrences',1)) for e in g['edges'])
 graph=(set(g['statements']),set(g.get('contexts',{})),edges)
 return pages,blocks,math,anchors,links,text,graph
base,new=manifest(a.baseline),manifest(a.candidate)
names=['chapterPageAddresses','sourceTeXBlocks','nativeMathMLByChapter','htmlAnchors','sourceLinkOccurrences','normalizedTextByChapter','graph']
report={}
for i,name in enumerate(names):
 x,y=base[i],new[i];same=x==y
 if isinstance(x,dict):different=sorted(k for k in set(x)|set(y) if x.get(k)!=y.get(k))
 else:different=[]
 report[name]={'equal':same,'differentModules':different}
report['sourceTeXBlockCount']=sum(len(x) for x in new[1].values())
report['nativeMathMLCount']=sum(sum(r.values()) for r in new[2].values())
report['sourceHrefOccurrences']=sum(sum(r.values()) for r in new[4].values())
report['graphPrimaryNodes']=len(new[6][0]);report['graphEdges']=sum(new[6][2].values())
if a.output:a.output.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps(report,ensure_ascii=False))

if a.strict and not all(report[k]['equal'] for k in ('chapterPageAddresses','sourceTeXBlocks','htmlAnchors','sourceLinkOccurrences','graph')):raise SystemExit('Permanent source identity/link/anchor parity failed')
