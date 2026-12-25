"""Regenerate distributable, attributed chapter editions from Evan Chen's official parts.
Build only. To run a release, simply run python serve.py (no build dependencies).
"""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import html, urllib.request, re, json, hashlib, time, sys
import fitz

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
(SITE/'books').mkdir(exist_ok=True)
BASE='https://venhance.github.io/napkin/'
def fetch(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'NapkinAtlas/1.0 (chapter edition)'}),timeout=65) as r: return r.read()
        except Exception:
            if i==3:raise
            time.sleep(2**i)
def tidy(s):
    return html.unescape(s).replace(r"B\'ezout","Bézout").replace(" (TO DO)"," (in progress)").strip()
toc=fetch(BASE+'toc.txt').decode()
parts=[];chapters=[]
for line in toc.splitlines():
    a=re.match(r'^\s*([IVXLCDM]+)\.\s+(.+?)\s*$',line)
    b=re.match(r'^\s*(\d+)\.\s+(.+?)\.{2,}(\d+)\s*$',line)
    if a: parts.append(dict(n=len(parts)+1,roman=a[1],title=tidy(a[2]),chapters=[]))
    if b: 
        c=dict(n=int(b[1]),title=tidy(b[2]),start=int(b[3]),part=parts[-1]['n'])
        chapters.append(c);parts[-1]['chapters'].append(c['n'])
listing=fetch(BASE).decode()
urls={int(n):urllib.parse.urljoin(BASE,url) for url,n in re.findall(r'href="([^"]*part-(\d+)-[^"]*?\.pdf)"',listing)}
# Curated chapter edition; retain book numbering. Front matter and appendix are not chapters.
build_parts=[p for p in parts if p['n']!=7 and p['chapters']]
def build(p):
    url=urls[p['n']]; original=fetch(url); doc=fitz.open(stream=original,filetype='pdf')
    anchors=doc.get_toc()
    lab={int(pg.get_label()):pg.number for pg in doc if pg.get_label().isdigit()}
    for j,num in enumerate(p['chapters']):
        c=next(c for c in chapters if c['n']==num); first=lab[c['start']]
        stop=lab[next(x['start'] for x in chapters if x['n']==p['chapters'][j+1])] if j+1<len(p['chapters']) else len(doc)
        while stop>first+1 and len(doc[stop-1].get_text().strip())<9: stop-=1
        sub=fitz.open()
        sub.insert_pdf(doc,from_page=first,to_page=stop-1,links=False)
        sections=[]
        for lev,title,page in anchors:
            if lev==3 and first<=page-1<stop and page>1 and page<len(doc):
                sections.append({'title':tidy(title),'page':page-first})
        c['sections']=sections
        c['pages']=len(sub);c['file']='books/ch-%02d.pdf'%num
        c['source']=url;c['sourceHash']=hashlib.sha256(original).hexdigest();c['edition']=next(iter(re.findall(r'v1\.\d+\.\d{8}',doc[min(3,len(doc)-1)].get_text())),None)
        sub.set_toc([[1,c['title'],1]]+[[2,s['title'],s['page']] for s in sections])
        sub.set_metadata({'title':c['title']+' | An Infinitely Large Napkin','author':'Evan Chen','subject':'Chapter excerpt, CC BY-SA 4.0; extracted by Napkin Atlas'})
        f=SITE/c['file'];sub.save(f,garbage=4,deflate=True);sub.close()
        c['size']=f.stat().st_size;c['sha256']=hashlib.sha256(f.read_bytes()).hexdigest()
    doc.close()
    print(p['n'],p['title'],flush=True)
with ThreadPoolExecutor(max_workers=4) as ex: list(ex.map(build,build_parts))
catalog={'edition':next((c['edition'] for c in chapters if c.get('edition')),None),'source':BASE,'parts':build_parts,'chapters':[c for c in chapters if c.get('file')]}
(SITE/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(len(catalog['chapters']),'chapters;',sum(c['size'] for c in catalog['chapters']),'bytes')
