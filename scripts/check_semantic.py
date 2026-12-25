"""Check the portable semantic edition using standard-library HTML parsing."""
import json,re,urllib.parse
from html.parser import HTMLParser
from pathlib import Path
site=Path(__file__).resolve().parents[1]/'site';out=site/'semantic'
d=json.loads((site/'catalog.json').read_text(encoding='utf8'))
r=json.loads((out/'report.json').read_text(encoding='utf8'))
modules={c['n']:c for c in d['chapters']}
class Scan(HTMLParser):
    def __init__(self):super().__init__();self.ids=set();self.links=[];self.images=[];self.raw=0;self.math=0;self.typed=0;self.wrappers=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.add(a['id'])
        if tag=='math':self.math+=1
        classes=a.get('class','').split()
        if 'statement' in classes:
            if len(classes)>1:self.typed+=1
            else:self.wrappers.append(a.get('id',''))
        if tag=='a' and 'href' in a:self.links.append(a['href'])
        if tag=='img' and 'src' in a:self.images.append(a['src'])
        if 'unrendered' in a.get('class','').split() or tag=='span' and 'math' in a.get('class','').split():self.raw+=1
parsed={}
for n,c in modules.items():
    scan=Scan();scan.feed((out/f'ch-{n}.fragment.html').read_text(encoding='utf8'));assert not scan.raw,(n,'unrendered')
    for f in scan.images:
        if f.startswith('figures/'):assert (out/f).is_file(),(n,f)
    parsed[n]=scan
refs=0;broken=[]
for n,scan in parsed.items():
    for href in scan.links:
        if not href.startswith('?chapter='):continue
        u=urllib.parse.urlsplit(href);a=urllib.parse.parse_qs(u.query)
        target=int(a['chapter'][0]);label=urllib.parse.unquote(u.fragment)
        if target not in parsed or label and label not in parsed[target].ids:
            broken.append((n,href))
        else:refs+=1
assert not broken,broken[:20]
assert len(modules)==r['publishedValidation']['moduleFiles']
assert sum(p.typed for p in parsed.values())==r['metrics']['statementsRetained']
assert all(n in (390,391) and all(k.startswith('citation-') for k in p.wrappers) for n,p in parsed.items() if p.wrappers)
print(f'{sum(p.typed for p in parsed.values())} typed source blocks; {sum(len(p.wrappers) for p in parsed.values())} separate bibliography/image credit wrappers.')
print(f'{len(modules)} complete HTML modules, {refs} resolvable internal hyperlinks, {sum(p.math for p in parsed.values())} native MathML occurrences (including collected appendix); all image assets exist.')
