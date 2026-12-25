"""Build every page from the official complete Napkin PDF, preserving chapter IDs.
Usage: python scripts/build_catalog.py --pdf PATH --upstream-commit SHA
With no --pdf, download the current official complete PDF.
All old chapter-local page addresses remain valid when their page content and label agree.
"""
from pathlib import Path
import argparse, html, urllib.request, re, json, hashlib, time, shutil, tempfile
from collections import Counter
import fitz
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
BASE='https://venhance.github.io/napkin/'
arg=argparse.ArgumentParser()
arg.add_argument('--pdf',type=Path);arg.add_argument('--upstream-commit',default=None)
arg.add_argument('--official-last-modified',default=None)
args=arg.parse_args()
def fetch(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'NapkinAtlas (complete edition)'}),timeout=65) as r:return r.read(),r.headers.get('Last-Modified')
        except Exception:
            if i==3:raise
            time.sleep(2**i)
def tidy(s):return html.unescape(s).replace(r"B\'ezout","Bézout").strip()
if args.pdf: original=args.pdf.read_bytes();last_modified=args.official_last_modified
else: original,last_modified=fetch(BASE+'Napkin.pdf')
toc=fetch(BASE+'toc.txt')[0].decode()
doc=fitz.open(stream=original,filetype='pdf')
version=re.search(r'v\d+\.\d+\.\d{8}',doc[0].get_text()).group()
source_hash=hashlib.sha256(original).hexdigest()
outline=doc.get_toc()
parts=[]; numbered=[]
for line in toc.splitlines():
    a=re.match(r'^\s*([IVXLCDM]+)\.\s+(.+?)\s*$',line)
    b=re.match(r'^\s*(\d+)\.\s+(.+?)\.{2,}(\d+)\s*$',line)
    if a:parts.append(dict(n=len(parts)+1,roman=a[1],title=tidy(a[2]),chapters=[]))
    if b:numbered.append(dict(n=int(b[1]),title=tidy(b[2]),start=int(b[3]),part=parts[-1]['n'],kind='chapter'))
assert [c['n'] for c in numbered]==list(range(len(numbered)))
anchors={title:page for level,title,page in outline if level==1}
pages_by_label={page.get_label():page.number+1 for page in doc}
for c in numbered:
    c['start']=pages_by_label[str(c['start'])]
    matches=[title for level,title,page in outline if level==2 and page==c['start']]
    assert c['title'] in matches, (c,matches)
parts.insert(0,dict(n=0,roman='',title='Front matter',chapters=[]))
modules=[]
def add(n,title,start,part,kind):
    modules.append(dict(n=n,title=title,start=start,part=part,kind=kind))
add(100,'Title pages',1,0,'front')
for n,t in enumerate(['Preface','Advice for the reader','Contents'],101):
    add(n,t,anchors[t],0,'front')
for part in parts[1:]:
    add(200+part['n'],part['title']+' — opening',anchors[part['title']],part['n'],'opening')
modules += numbered
append=parts[-1]
for n,(_,title,page) in enumerate([x for x in outline if x[0]==2 and x[2]>anchors[append['title']]],300):
    add(n,title,page,append['n'],'appendix')
# These back-matter headings have no original PDF bookmarks; detect their actual pages.
for n,title in [(390,'Image Attributions'),(391,'Bibliography')]:
    hits=[p.number+1 for p in doc if p.get_text().startswith(title+'\n')]
    assert len(hits)==1,(title,hits)
    add(n,title,hits[0],append['n'],'appendix')
modules.sort(key=lambda c:c['start'])
assert modules[0]['start']==1 and len({c['start'] for c in modules})==len(modules)
previous=json.loads((SITE/'catalog.json').read_text(encoding='utf8')) if (SITE/'catalog.json').exists() else {}
old={x['n']:x for x in previous.get('chapters',[]) if x['n']<100}
legacy_count=0
resolve=lambda c: SITE/c['file']
legacy_changes=[]
with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
    build=Path(tmp)
    for i,c in enumerate(modules):
        start=c['start'];stop=modules[i+1]['start']-1 if i+1<len(modules) else len(doc)
        c['end']=stop
        labels=[doc[j-1].get_label() for j in range(start,stop+1)]
        c['pageLabels']=labels;c['pages']=len(labels);c['printedStart']=labels[0]
        c['edition']=version;c['source']=BASE+'Napkin.pdf';c['sourceHash']=source_hash
        c['file']='books/ch-%02d.pdf'%c['n']
        section_min_level=3 if c['kind']=='chapter' else 2 if c['kind'] in ('front','opening') else 3
        c['sections']=[dict(title=tidy(t),page=p-start+1,level=l-section_min_level+1) for l,t,p in outline if l>=section_min_level and start<=p<=stop]
        if c['n'] in old:
            prev=old[c['n']]
            with fitz.open(resolve(prev)) as prevdoc:
                for j,pg in enumerate(prevdoc):
                    if j>=c['pages'] or pg.get_text()!=doc[start-1+j].get_text():
                        legacy_changes.append((c['n'],j+1))
                    else:legacy_count+=1
                c['legacyPages']=len(prevdoc)
        f=build/Path(c['file']).name
        with fitz.open() as sub:
            sub.insert_pdf(doc,from_page=start-1,to_page=stop-1,links=True)
            # Full source already assigned original printed labels. Preserve them after splitting.
            rules=[];oldstyle=None
            for j,label in enumerate(labels):
                style='D' if label.isdecimal() else 'r'
                if style!=oldstyle:rules.append(dict(startpage=j,prefix='',style=style,firstpagenum=start+j));oldstyle=style
            sub.set_page_labels(rules)
            sub.set_toc([[1,c['title'],1]]+[[s['level']+1,s['title'],s['page']] for s in c['sections']])
            sub.set_metadata(dict(title=c['title']+' | An Infinitely Large Napkin',author=doc.metadata['author'],subject='Complete-edition page partition, CC BY-SA 4.0; extracted by Napkin Atlas',creationDate=doc.metadata['creationDate'],modDate=doc.metadata['modDate']))
            sub.save(f,garbage=4,deflate=True)
        with fitz.open(f) as actual:
            assert len(actual)==c['pages']
            for j,pg in enumerate(actual):
                assert pg.get_label()==labels[j],(c['n'],j,pg.get_label(),labels[j])
                assert pg.get_text()==doc[start-1+j].get_text(),(c['n'],j,'text')
                # Raster equality verifies glyphs, diagrams, decorations and whitespace, not just extracted prose.
                a=pg.get_pixmap(matrix=fitz.Matrix(.5,.5),alpha=False)
                b=doc[start-1+j].get_pixmap(matrix=fitz.Matrix(.5,.5),alpha=False)
                assert (a.width,a.height,a.samples)==(b.width,b.height,b.samples),(c['n'],j,'rendering')
        c['size']=f.stat().st_size;c['sha256']=hashlib.sha256(f.read_bytes()).hexdigest()
        next(p for p in parts if p['n']==c['part'])['chapters'].append(c['n'])
    # Refuse an update that would attach existing notebook pages to different content.
    assert not legacy_changes, ('Existing page addresses changed; migration required',legacy_changes[:20])
    for c in modules:shutil.copyfile(build/Path(c['file']).name,resolve(c))
all_pages=[p for c in modules for p in range(c['start'],c['end']+1)]
assert all_pages==list(range(1,len(doc)+1))
# Preserve the source-byte identity separately from generated modules.
(SITE/'books'/'Napkin.pdf').write_bytes(original)
catalog=dict(edition=version,source=BASE,sourcePdf='books/Napkin.pdf',sourceHash=source_hash,
sourceBytes=len(original),officialLastModified=last_modified,sourceMetadata=doc.metadata,
upstreamCommit=args.upstream_commit,physicalPages=len(doc),numberedChapters=len(numbered),
legacyPagesVerified=legacy_count,parts=parts,chapters=modules)
(SITE/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(f"{version}: {len(doc)} physical pages, {len(numbered)} chapters, {len(modules)} modules, {sum(len(c['sections']) for c in modules)} outline destinations, {legacy_count} existing pages text-identical; every page render verified against full official PDF.")
