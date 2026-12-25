"""Generate the structural sections and appendices from the released source/catalog.
These are not extra numbered chapters. Original printed pages remain separately available.
"""
import argparse, collections, html, json, re, shutil, subprocess
from pathlib import Path
from bs4 import BeautifulSoup
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--pandoc',required=True);a=p.parse_args()
site=Path(__file__).resolve().parents[1]/'site';out=site/'semantic';d=json.loads((site/'catalog.json').read_text(encoding='utf8'));r=json.loads((out/'report.json').read_text(encoding='utf8'));chapters={c['n']:c for c in d['chapters']}
owners=json.loads((out/'anchor-index.json').read_text(encoding='utf8'))
esc=html.escape
def write(n,content,description):
    c=chapters[n];s=f'<h1>{esc(c["title"])}</h1>'+content
    (out/f'ch-{n}.fragment.html').write_text(s,encoding='utf8')
    return dict(n=n,status='generated',source=description,mathML=s.count('<math '),statementsRetained=s.count('statement-heading'))
def links(ns):
    return '<ul>'+''.join(f'<li><a href="?chapter={n}">{esc(chapters[n]["title"])}</a></li>' for n in ns)+'</ul>'
generated=[]
generated.append(write(100,'<h2>An Infinitely Large Napkin</h2><p>Evan Chen · '+esc(d['edition'])+'</p><p><a href="../books/Napkin.pdf">Authoritative complete edition</a></p><h2>The original title pages</h2><p><a href="../#c=100&p=1">Read the original title and dedication, including the cover and typeset epigraph.</a></p>','Official title pages and edition metadata'))
generated.append(write(103,''.join(f'<h2>{esc(p["title"])}</h2>'+links(p['chapters']) for p in d['parts'] if p['n']),'Official complete PDF outline and contents'))
for c in d['chapters']:
    if c['kind']=='opening':
        part=next(p for p in d['parts'] if p['n']==c['part'])
        generated.append(write(c['n'],f'<h2>Part {esc(part["roman"])} · {esc(part["title"])}</h2>'+links(n for n in part['chapters'] if n!=c['n']),'Official part contents and chapter titles'))
# Construct the collected hints and solutions from the author's actual inline sources.
for n,kind in [(301,'hint'),(302,'sol')]:
    entries=[];counts=collections.Counter()
    for ch in range(d['numberedChapters']):
        soup=BeautifulSoup((out/f'ch-{ch}.fragment.html').read_text(encoding='utf8'),'html.parser')
        for k,el in enumerate(soup.select('details.'+kind)):
            parent=el.find_parent(['div','section','article'],class_='statement');title=parent.get('data-title') if parent else f'Chapter {ch}'
            if parent and parent.get('id'):href=f'?chapter={ch}#{parent["id"]}'
            else:href=f'?chapter={ch}'
            el=BeautifulSoup(str(el),'html.parser').find('details');el.name='div';el['class']=['collected',kind];el.attrs.pop('id',None)
            for tag in el.select('[id]'):tag['id']=f'app-{n}-{ch}-{k}-{tag["id"]}'
            if el.select_one('summary'):el.select_one('summary').extract()
            entries.append(f'<h3>{esc(title or f"Chapter {ch}")}</h3><p><a href="{href}">Original problem ↗</a></p>'+str(el));counts[ch]+=1
    generated.append(write(n,'<h2>'+('Hints' if n==301 else 'Selected solutions')+'</h2>'+''.join(entries),f'Collected original LaTeX {kind} blocks ({len(entries)})'))
    print('Appendix',n,len(entries),'original source blocks')
# Read bibliographic records from the actual BibLaTeX files using Pandoc.
def bib(file,n):
    cmd=[a.pandoc,'--from=biblatex','--to=csljson',str(a.source/file)]
    res=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8',check=True)
    rows=json.loads(res.stdout);items=[]
    for b in rows:
        ident=b.get('id','');title=b.get('title','')
        author=', '.join(' '.join(v for v in [x.get('given'),x.get('family'),x.get('literal')] if v) for x in b.get('author',[]))
        yr=b.get('issued',{}).get('date-parts',[[]])[0];year=str(yr[0]) if yr else ''
        note=b.get('note','');url=b.get('URL') or b.get('url') or ''
        label=f'citation-{ident}'
        items.append(f'<div class="statement" id="{esc(label)}"><strong>{esc(ident)}</strong><p>{esc(author)}{(". " if author else "")}{esc(title)}{(". "+year if year else "")}.</p>{("<p>"+esc(str(note))+"</p>" if note else "")}{(f"<a href={json.dumps(url)}>Source ↗</a>" if url.startswith("https://") or url.startswith("http://") else "")}</div>')
        owners[label]={'chapter':n,'label':label,'title':ident}
    return write(n,f'<h2>{esc(chapters[n]["title"])}</h2>'+''.join(items),'Original '+file+' ('+str(len(rows))+' entries)')
generated.append(bib('images.bib',390));generated.append(bib('references.bib',391))
# Keep generated metadata in addition to, not in place of, the source conversion audit.
r['generatedModules']=generated
r['completeBookModules']=len(d['chapters'])
r['htmlModules']=len({c['n'] for c in r['chapters'] if c['status']=='parsed'}|{x['n'] for x in generated})
(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
(out/'anchor-index.json').write_text(json.dumps(owners,ensure_ascii=False),encoding='utf8')
print('Generated',len(generated),'structural modules; total interactive modules',r['htmlModules'],'/',r['completeBookModules'])
