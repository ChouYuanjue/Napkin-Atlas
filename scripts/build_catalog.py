"""Build local PDF page partitions, preserving verified chapter and page addresses.
Only a matching compiled or explicitly supplied prebuilt PDF is accepted. Never fetch TOC or PDF.
"""
from pathlib import Path
import argparse, html, urllib.request, re, json, hashlib, time, shutil, tempfile
from collections import Counter
import fitz
ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
BASE='https://venhance.github.io/napkin/'
arg=argparse.ArgumentParser()
arg.add_argument('--pdf',type=Path,required=True);arg.add_argument('--source',type=Path,required=True);arg.add_argument('--toc',type=Path);arg.add_argument('--upstream-commit',required=True)
arg.add_argument('--official-last-modified',default=None);arg.add_argument('--allow-page-migration',action='store_true')
args=arg.parse_args();(SITE/'books').mkdir(parents=True,exist_ok=True)
def tidy(s):return html.unescape(s).replace(r"B\'ezout","Bézout").strip()
def roman(n):
    out=''
    for v,r in [(1000,'M'),(900,'CM'),(500,'D'),(400,'CD'),(100,'C'),(90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]:
        k,n=divmod(n,v);out+=r*k
    return out
original=args.pdf.read_bytes();last_modified=args.official_last_modified
main=re.sub(r'(?<!\\)%[^\n]*','',(args.source/'Napkin.tex').read_text(encoding='utf8'))
body=main[main.index(r'\include{tex/frontmatter/salespitch}'):main.index(r'\part{Appendix}')]
includes=re.findall(r'\\include\{([^}]+)\}',body)
assert all((args.source/(x+'.tex')).is_file() for x in includes)
# Source structure declares chapter order; PDF outline supplies exact typeset titles and physical pages.
# A compiled .toc, if supplied, must independently contain the same numbered chapters.
if args.toc:
    toc=args.toc.read_text(encoding='utf8',errors='strict')
    toc_numbers=[int(x) for x in re.findall(r'\\contentsline\s*\{chapter\}\s*\{\\numberline\s*\{(\d+)\}',toc)]
    assert toc_numbers==list(range(len(includes))),('Compiled TOC / source chapter mismatch',toc_numbers,len(includes))
doc=fitz.open(stream=original,filetype='pdf')
version=re.search(r'v\d+\.\d+\.\d{8}',doc[0].get_text()).group()
source_hash=hashlib.sha256(original).hexdigest()
outline=doc.get_toc()
parts=[];numbered=[];current=None
anchors={title:page for level,title,page in outline if level==1}
for level,title,page in outline:
    if level==1:
        if title=='Starting Out' or current is not None:
            current=dict(n=len(parts)+1,roman=roman(len(parts)+1),title=tidy(title),chapters=[])
            parts.append(current)
        if title=='Appendix':break
    elif level==2 and current is not None:
        numbered.append(dict(n=len(numbered),title=tidy(title),start=page,part=current['n'],kind='chapter'))
assert len(numbered)==len(includes),('PDF outline / upstream source chapter mismatch',len(numbered),len(includes))
assert len(parts)==len(re.findall(r'\\part\{',main[main.index(r'\part{Starting Out}'):main.index(r'\part{Appendix}')]))+1,('Source/PDF part count mismatch',len(parts))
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
    if legacy_changes and not args.allow_page_migration:raise RuntimeError(f'Existing page addresses changed; --allow-page-migration required: {legacy_changes[:20]} ({len(legacy_changes)} changed)')
    for c in modules:shutil.copyfile(build/Path(c['file']).name,resolve(c))
all_pages=[p for c in modules for p in range(c['start'],c['end']+1)]
assert all_pages==list(range(1,len(doc)+1))
# Preserve the source-byte identity separately from generated modules.
(SITE/'books'/'Napkin.pdf').write_bytes(original)
catalog=dict(edition=version,source=BASE,sourcePdf='books/Napkin.pdf',sourceHash=source_hash,
sourceBytes=len(original),officialLastModified=last_modified,sourceMetadata=doc.metadata,
upstreamCommit=args.upstream_commit,physicalPages=len(doc),numberedChapters=len(numbered),
legacyPagesVerified=legacy_count,legacyPageChanges=legacy_changes, tocProvenance='compiled_local_toc_and_pdf_outline' if args.toc else 'local_source_include_order_and_pdf_outline',parts=parts,chapters=modules)
(SITE/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(f"{version}: {len(doc)} physical pages, {len(numbered)} chapters, {len(modules)} modules, {sum(len(c['sections']) for c in modules)} outline destinations, {legacy_count} existing pages text-identical; every page render verified against full official PDF.")
