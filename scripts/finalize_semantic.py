"""Finish publication metadata, citations, credits and release completeness checks."""
from pathlib import Path
from collections import Counter
import argparse,json,re,html,urllib.parse,shutil
from bs4 import BeautifulSoup
import fitz
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[1];out=root/'site'/'semantic';cat=json.loads((root/'site/catalog.json').read_text(encoding='utf8'));r=json.loads((out/'report.json').read_text(encoding='utf8'));owner=json.loads((out/'anchor-index.json').read_text(encoding='utf8'))
# The original author explicitly marks one comic fair-use, and several image licenses
# are not stated. Keep the authorized complete printed page rather than redistributing
# those standalone source image assets as if they were licensed under the book's BY-SA.
restricted={'calvin-hobbes-fly.png','love-proper-isomorphic-subgroup.jpg','read-with-pencil.jpg','mumforddrawing.jpg','IMO-2003-logo.png'}
credits={'abstruse-goose-exercise.png':'img:exercise','xkcd-rolles.png':'img:xkcd_rolles','weierstrass-pubdomain.png':'img:weierstrass','cantor-thirds.png':'img:cantor','stokes-patch.png':'img:stokes','Projection_color_torus.jpg':'img:torus','klein-fold.png':'img:kleinfold','KleinBottle-01.png':'img:kleinbottle','500px-Omega-exp-omega-labeled.png':'img:omega500','zornaholic.png':'img:zornaholic','three-apples.jpg':'img:apples','velociraptor.jpg':'img:velociraptor'}
records={x['n']:x for x in cat['chapters']};replaced=[];unresolved=[];real_math=0;svg_math=0;diagram=0;cite_recovered=0;number_verified=0;missing_numbers=[]
for n,key in [(301,'app:hints'),(302,'app:sol')]:
 f=out/f'ch-{n}.fragment.html';s=BeautifulSoup(f.read_text(encoding='utf8'),'html.parser');h=s.find('h1');h['id']=key;f.write_text(str(s),encoding='utf8');owner[key]={'chapter':n,'label':key,'title':records[n]['title']}
for f in sorted(out.glob('ch-*.fragment.html')):
 n=int(f.name.split('.')[0].split('-')[1]);s=BeautifulSoup(f.read_text(encoding='utf8'),'html.parser');c=records[n]
 if c['kind'] in ('chapter','appendix'):
    with fitz.open(root/'site'/c['file']) as pdf:
        printed=' '.join(' '.join(page.get_text().split()) for page in pdf)
    for block in s.select('.statement[data-title]'):
        title=block['data-title']
        m=re.match(r'([A-Za-z ]+?)\s+([A-Z0-9][A-Z0-9.]*)(?:\s*[★†])?$',title)
        if not m or m[1]=='Step':continue
        expression=re.escape(m[1])+r'\s*'+re.escape(m[2])+r'(?!\d)'
        if re.search(expression,printed,re.I):number_verified+=1
        else:missing_numbers.append((n,title))
 for im in s.select('img[src]'):
    src=im['src'];fn=Path(src).name
    if fn in restricted:
        h=im.find_previous('h2');page=next((x['page'] for x in c['sections'] if h and h.get_text(strip=True).endswith(x['title'])),1)
        a1=s.new_tag('a',href='../#c='+str(n)+'&p='+str(page));a1.string='View the original illustration in the typeset edition ↗';im.replace_with(a1);replaced.append((n,fn,page))
    elif fn in credits:
        a1=s.new_tag('a',href='?chapter=390#'+urllib.parse.quote('citation-'+credits[fn]));a1['class']='illustration-credit';a1.string='Image credit';im.insert_after(a1)
 for link in s.select('a[data-reference]'):
    label=link['data-reference'];t=owner.get(label)
    if ',' in label and all(k in owner for k in label.split(',')):
        for i,k in enumerate(label.split(',')):
            if i:link.insert_before(' and ')
            q=owner[k];l=s.new_tag('a',href='?chapter='+str(q['chapter'])+'#'+urllib.parse.quote(k));l['data-reference']=k;l.string=q.get('title') or k;link.insert_before(l)
        link.extract();continue
    if t:
        link['href']='?part='+str(t['part']) if 'part' in t else '?chapter='+str(t['chapter'])+'#'+urllib.parse.quote(label)
        link.string=t.get('title') or label
        link.attrs.pop('title',None)
    else:unresolved.append((n,label))
 # Pandoc emits structured citations where available; connect them to the original bib entries.
 for span in s.select('[data-cites]'):
    ids=span['data-cites'].split()
    if all('citation-'+i in owner for i in ids):
        span.clear()
        for j,i in enumerate(ids):
            if j:span.append(', ')
            t=owner['citation-'+i];link=s.new_tag('a',href='?chapter='+str(t['chapter'])+'#'+urllib.parse.quote('citation-'+i));link.string='['+i+']';span.append(link)
        cite_recovered+=1
 real_math+=len(s.select('math'));svg_math+=len(s.select('img.typeset-inline,img.typeset-display'));diagram+=len(s.select('figure.compiled-diagram img,figure.source-figure img'))
 assert not s.select('.unrendered, span.math'),('Unrendered math or diagram',n)
 missing=[i.get('src') for i in s.select('img[src]') if i['src'].startswith('figures/') and not (out/i['src']).is_file()]
 assert not missing,(n,missing)
 f.write_text(str(s),encoding='utf8')
for fn in restricted:
 (out/'figures'/fn).unlink(missing_ok=True)
assert len(list(out.glob('ch-*.fragment.html')))==len(cat['chapters'])
assert not missing_numbers,('Printed statement labels not verified',missing_numbers[:20],len(missing_numbers))
render_report=json.loads((out/'render-report.json').read_text(encoding='utf8'))
assert not render_report['failed']
r['publishedValidation']={'moduleFiles':len(cat['chapters']),'numberedChapters':cat['numberedChapters'],'nativeMathML':r['metrics']['mathML'],'nativeTeXSVG':render_report['rendered'],'unrendered':0,'sourceStatementNumbersVerified':number_verified,'illustrationsInOriginalPaperOnly':replaced,'linkedCitationNodes':cite_recovered,'structuralReferenceLinksUnresolved':unresolved,'auditedHtmlMathIncludingCollectedAppendix':real_math+svg_math,'auditedVectorFigureOccurrencesIncludingCollectedAppendix':diagram}
(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8');(out/'anchor-index.json').write_text(json.dumps(owner,ensure_ascii=False),encoding='utf8')
print(json.dumps(r['publishedValidation'],ensure_ascii=False,indent=2))
