"""Experimental source-to-semantics compiler for the pinned Napkin LaTeX.

Pandoc parses the document and preserves the actual TeX expressions as MathML
annotations. We reuse the author's released Asymptote PDF figures as SVG, not
new drawings. Every unsupported diagram, expression, source label, raw block
or statement is reported instead of silently claiming a successful conversion.
Run: python scripts/build_semantic.py --source ../upstream --pandoc /path/to/pandoc
Requires PyMuPDF and BeautifulSoup. This is a prototype, not the release builder.
"""
from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import argparse, hashlib, html, json, os, re, shutil, subprocess, urllib.parse
import fitz
from bs4 import BeautifulSoup

P=argparse.ArgumentParser()
P.add_argument('--source',type=Path,required=True)
P.add_argument('--pandoc',required=True)
P.add_argument('--figures',type=Path,required=True,help='Local prepared Asymptote PDF/SVG directory; no remote fetching.')
P.add_argument('--cache',type=Path,help='Reusable Pandoc AST/HTML and source figure conversion cache.')
P.add_argument('--workers',type=int,default=1)
P.add_argument('--limit',nargs='*',type=int)
P.add_argument('--no-images',action='store_true')
a=P.parse_args()
ROOT=Path(__file__).resolve().parents[1]
sroot=ROOT/'site'
out=sroot/'semantic'
(out/'figures').mkdir(parents=True,exist_ok=True)
cat=json.loads((sroot/'catalog.json').read_text(encoding='utf8'))
chapters={c['n']:c for c in cat['chapters'] if c['kind']=='chapter'}
additional={101:'tex/frontmatter/preface',102:'tex/frontmatter/advice',300:'tex/backmatter/references',303:'tex/backmatter/notation',304:'tex/backmatter/sets-functions'}
for c in cat['chapters']:
    if c['n'] in additional:chapters[c['n']]=c
source=a.source.resolve()
# The shipped thmtools edition is a frozen semantic baseline. Keep its
# historical display labels for exact rebuilds. Keytheorems uses the TeX
# step counter below, independent of the statement's stable DOM ordinal.
keytheorems=r'\usepackage{keytheorems}' in (source/'tex/preamble.tex').read_text(encoding='utf8')
text=lambda p:p.read_text(encoding='utf8')
def uncomment(s):
    # Only unescaped %, leaving escaped percent available to the LaTeX parser.
    return re.sub(r'(?<!\\)%[^\n]*','',s)
def group(s,p,open='{',close='}'):
    assert s[p]==open
    depth=1
    braces=0
    i=p+1
    while i<len(s):
        q=s[i]
        if q=='\\':i+=2;continue
        if open=='[':
            if q=='{':braces+=1
            if q=='}':braces-=1
        if not braces:
            if q==open:depth+=1
            elif q==close:
                depth-=1
                if depth==0:return s[p+1:i],i+1
        i+=1
    raise ValueError('Unclosed TeX group')
skip=lambda s,i:re.match(r'\s*',s[i:]).end()+i
def extract_macros(s):
    defs=[]
    for m in re.finditer(r'\\(?:newcommand|renewcommand|providecommand|DeclareMathOperator)\*?',s):
        i=skip(s,m.end())
        try:
            st=i
            if s[i]=='{':name,i=group(s,i)
            else:
                n=re.match(r'\\[A-Za-z@]+',s[i:]);name=n[0];i+=len(name)
            i=skip(s,i)
            while s[i]=='[':_,i=group(s,i,'[',']');i=skip(s,i)
            if s[i]!='{':continue
            _,end=group(s,i)
            # Exclude layout/graphics macros, but include every algebraic macro.
            if name not in (r'\onechili',r'\twochili',r'\threechili',r'\prechili',r'\chili',r'\nattfm'):
                defs.append(s[m.start():end])
        except (AssertionError,IndexError,AttributeError,ValueError):continue
    return '\n'.join(defs)
prelude=extract_macros(uncomment(text(source/'tex/macros.tex')))+r'''
\newcommand{\prototype}[1]{\textbf{Prototypical example: } #1}
\newcommand{\listhack}{}
\newcommand{\problemhead}{A few harder problems to think about}
\newcommand{\onechili}{}
\newcommand{\twochili}{}
\newcommand{\threechili}{}
\newcommand{\opname}[1]{\operatorname{#1}}
\newcommand{\ket}[1]{\left|#1\right\rangle}
\newcommand{\bra}[1]{\left\langle#1\right|}
\newcommand{\braket}[1]{\left\langle #1\right\rangle}
\newcommand{\odif}[1]{\mathrm{d}#1}
\newcommand{\pdv}[2]{\frac{\partial #1}{\partial #2}}
\newcommand{\xmapsto}[1]{\overset{#1}{\mapsto}}
\newcommand{\xhookrightarrow}[1]{\overset{#1}{\hookrightarrow}}
\newcommand{\varprojlim}{\underset{\longleftarrow}{\lim}}
\newcommand{\varinjlim}{\underset{\longrightarrow}{\lim}}
'''
texmain=uncomment(text(source/'Napkin.tex'))
main=texmain[texmain.index(r'\include{tex/frontmatter/salespitch}'):texmain.index(r'\part{Appendix}')]
includes=re.findall(r'\\include\{([^}]+)\}',main)
assert len(includes)==cat['numberedChapters'],(len(includes),cat['numberedChapters'])
include_map=dict(enumerate(includes));include_map.update(additional)
types={'example':'Example','definition':'Definition','theorem':'Theorem','lemma':'Lemma','proposition':'Proposition','corollary':'Corollary','ques':'Question','exercise':'Exercise','remark':'Remark','remark*':'Remark','abuse':'Abuse of notation','fact':'Fact','claim':'Claim','problem':'Problem','dproblem':'Problem','sproblem':'Problem','step':'Step','proof':'Proof','subproof':'Proof','hint':'Hint','sol':'Solution','moral':'Takeaway'}
numbered=set(types)-{'problem','dproblem','sproblem','proof','subproof','hint','sol','moral','step'}
cache_root=a.cache.resolve() if a.cache else None
if cache_root:cache_root.mkdir(parents=True,exist_ok=True)
pandoc_version=subprocess.run([a.pandoc,'--version'],capture_output=True,encoding='utf8',check=True).stdout.splitlines()[0]
compiler_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
def atomic_write(path,data):
    tmp=path.with_name(path.name+'.'+str(os.getpid())+'.'+str(__import__('threading').get_ident())+'.tmp');tmp.write_bytes(data);os.replace(tmp,path)
def letters(i):
    # LaTeX \Alph uses A..Z; no chapter in the selected release exceeds 26 such figures.
    assert 0<=i<26
    return chr(65+i)
def asy_asset(n,i):
    name=f'Napkin-{n}{letters(i)}'
    f=out/'figures'/(name+'.svg')
    if a.no_images:return None
    source_pdf=a.figures/(name+'.pdf');source_svg=a.figures/(name+'.svg')
    if source_pdf.is_file():
        b=source_pdf.read_bytes();key=hashlib.sha256(b+fitz.__version__.encode()).hexdigest();cached=cache_root/('asy-'+key+'.svg') if cache_root else None
        if cached and cached.is_file():svg=cached.read_bytes()
        else:
            with fitz.open(stream=b,filetype='pdf') as d:
                if len(d)!=1:raise RuntimeError(name+' not one page')
                svg=d[0].get_svg_image(text_as_path=True).encode('utf8')
                if b'<path' not in svg and b'<image' not in svg:raise RuntimeError(name+' empty')
            if cached:atomic_write(cached,svg)
        atomic_write(f,svg)
    elif source_svg.is_file():
        svg=source_svg.read_bytes()
        if b'<svg' not in svg or (b'<path' not in svg and b'<image' not in svg):raise RuntimeError(name+' invalid staged SVG')
        atomic_write(f,svg)
    else:raise RuntimeError('Missing local prepared Asymptote asset '+name)
    return 'figures/'+f.name
def tex_pdf_url(n):return '../#c='+str(n)+'&p=1'
def preprocess(n,s):
    s=uncomment(s).split(r'\endinput',1)[0]
    # The prototype command is a standalone editorial block even when its
    # next prose paragraph begins on the very next source line.
    for m in reversed(list(re.finditer(r'\\prototype\s*(?=\{)',s))):
        _,end=group(s,m.end())
        s=s[:m.start()]+'\n\n'+s[m.start():end]+'\n\n'+s[end:]
    s=s.replace(r'\section\problemhead',r'\section{A few harder problems to think about}')
    s=s.replace(r'\section{\problemhead}',r'\section{A few harder problems to think about}')
    s=s.replace(r'\listhack','').replace(r'\onechili','').replace(r'\twochili','').replace(r'\threechili','')
    statements=[];figures=[];other=[]
    # Convert published Asymptote drawings by their actual per-chapter sequence number.
    def figure(m):
        i=len(figures);figures.append(m[0]);return '\n\n\\texttt{AtlasAsy%04d}\n\n'%i
    s=re.sub(r'\\begin\{asy\}.*?\\end\{asy\}',figure,s,flags=re.S)
    # A diagram needs its real typeset image. Keep a visible, auditable placeholder in the prototype,
    # including the original source, instead of passing commands to the math parser as nonsense.
    for env in ['tikzcd','tikzpicture','diagram']:
        def diag(m,env=env):
            i=len(other);other.append((env,m[0]));return '\n\n\\texttt{AtlasDiag%04d}\n\n'%i
        s=re.sub(r'(?:\\\[\s*)?\\begin\{'+env+r'\}.*?\\end\{'+env+r'\}(?:\s*\\\])?',diag,s,flags=re.S)
    # Retain optional statement headings that the default Pandoc reader discards.
    pat=re.compile(r'\\begin\{('+'|'.join(re.escape(k) for k in types)+r')\}')
    pieces=[];j=0;step=0
    for m in pat.finditer(s):
        if m.start()<j:continue
        kind=m[1];i=skip(s,m.end());title=''
        if i<len(s) and s[i]=='[':
            try:title,i=group(s,i,'[',']')
            except ValueError:i=m.end()
        else:i=m.end()
        # Step has its own counter. Chapter 37 explicitly restarts it.
        for reset in re.finditer(r'\\setcounter\s*\{step\}\s*\{(\d+)\}',s[j:m.start()]):
            step=int(reset[1])
        if kind=='step':step+=1
        k=len(statements);statements.append((kind,title,step))
        pieces.append(s[j:m.end()]+'\n\\texttt{AtlasStmt%04d}'%k+(' \\textbf{'+title+'}' if title else '')+'\n\n')
        j=i
    pieces.append(s[j:]);return ''.join(pieces),statements,figures,other

def walk(node):
    if isinstance(node,dict):
        if 't' in node:yield node
        for v in node.values():yield from walk(v)
    elif isinstance(node,list):
        for v in node:yield from walk(v)
def run_pandoc(opts,data):
    p=subprocess.run([a.pandoc]+opts,input=data,encoding='utf8',text=True,capture_output=True,timeout=120)
    if p.returncode:raise RuntimeError(p.stderr[-2300:])
    return p.stdout,p.stderr
def build(n):
    rel=include_map[n]+'.tex'
    raw=text(source/rel);s,stm,asy,diag=preprocess(n,raw)
    info=dict(n=n,source=rel,sourceSha=hashlib.sha256(raw.encode()).hexdigest(),statements=len(stm),asyExpected=len(asy),diagramExpected=len(diag))
    try:
        cache_key=hashlib.sha256((raw+'\n'+prelude+'\n'+compiler_hash+'\n'+pandoc_version).encode('utf8')).hexdigest()
        saved=cache_root/(cache_key+'.json') if cache_root else None
        hit=bool(saved and saved.is_file());record=json.loads(saved.read_text(encoding='utf8')) if hit else None
        info['pandocCacheKey']=cache_key;info['pandocCacheHit']=hit
        if hit:ast=record['ast']
        else:
            ast,_=run_pandoc(['-f','latex-raw_tex','-t','json'],prelude+'\n'+s)
            ast=json.loads(ast)
        vals=list(walk(ast));info['mathExpressions']=sum(v['t']=='Math' for v in vals)
        for v in vals:
            if v['t']!='Math':continue
            x=v['c'][1]
            # Normalize exact aliases/layout operators unsupported by Pandoc's TeXMath backend.
            x=x.replace(r'\qedhere','').replace(r'\bgroup','{').replace(r'\egroup','}').replace(r'\left<',r'\left\langle ').replace(r'\right>',r'\right\rangle ')
            x=re.sub(r'\\overline\s*\\mathbb\s*([A-Z])',r'\\overline{\\mathbb{\1}}',x)
            x=re.sub(r'\\vdotswithin\s*(?:\{([^{}]+)\}|=)',r'\\vdots',x)
            x=re.sub(r'\\coloneq(?![a-zA-Z])',r'\\coloneqq',x)
            v['c'][1]=x
        
        info['rawNodes']=sum(v['t'] in ('RawInline','RawBlock') for v in vals)
        if hit:h,w=record['html'],record['warnings']
        else:
            h,w=run_pandoc(['-f','json','-t','html5','--mathml','--wrap=none'],json.dumps(ast,ensure_ascii=False))
            if saved:atomic_write(saved,json.dumps({'ast':ast,'html':h,'warnings':w},ensure_ascii=False,separators=(',',':')).encode('utf8'))
        soup=BeautifulSoup(h,'html.parser')
        info['mathML']=len(soup.select('math'))
        info['mathFallback']=len(soup.select('span.math'))
        info['mathWarningSamples']=re.findall(r'Could not convert TeX math (.*?), rendering as TeX:',w)[:12]
        # Every source label and text reference should retain a real destination.
        labels=sorted(set(re.findall(r'\\label\{([^}]+)\}',uncomment(raw).split(r'\endinput',1)[0])))
        ids={x['id'] for x in soup.select('[id]')}
        for math in soup.select('math,span.math'):
            src=math.select_one('annotation[encoding="application/x-tex"]')
            formula=src.get_text() if src else math.get_text()
            for label in re.findall(r'\\label\{([^}]+)\}',formula):
                if label not in ids:
                    new=soup.new_tag('span',id=label);math.insert_before(new);ids.add(label)
        info['labels']=len(labels); info['labelsMissing']=sorted(set(labels)-ids)
        sec=0;tcount=0;pc=0;found=set();prefix={300:'A',303:'D',304:'E'}.get(n,str(n) if n<100 else '')
        for el in soup.find_all(['h2','div']):
            if el.name=='h2':
                sec+=1;tcount=0
                el['data-section']=str(sec);el.insert(0, f'§{prefix+chr(46) if prefix else ""}{sec} ')
                continue
            cl=el.get('class',[])
            kind=next((x for x in cl if x in types),None)
            if not kind:continue
            token=next((k for k in el.find_all('code') if re.fullmatch('AtlasStmt[0-9]+',k.get_text()) and k.find_parent('div',class_=kind)==el),None)
            if token is None:continue
            j=int(token.get_text()[9:]);token.extract()
            if j>=len(stm) or stm[j][0]!=kind:continue
            found.add(j);name=types[kind]
            if kind in numbered:
                tcount+=1;name+=f' {prefix+chr(46) if prefix else ""}{sec}.{tcount}'
            elif kind in ('problem','dproblem','sproblem'):
                pc+=1;name+=f' {prefix}{letters(pc-1)}'+(' ★' if kind=='sproblem' else ' †' if kind=='dproblem' else '')
            elif kind=='step':name+=f' {stm[j][2] if keytheorems else j+1}'
            id=f'ch-{n}-stmt-{j}';el['id']=id;el['data-title']=name
            el['class']=['statement',kind]
            head=soup.new_tag('strong',attrs={'class':'statement-heading'});head.string=name
            if kind in ('proof','subproof','hint','sol'):
                el.name='details';summ=soup.new_tag('summary');summ.append(head);el.insert(0,summ)
            else:el.insert(0,head)
        info['statementsRetained']=len(found)
        assets=0
        for code in list(soup.find_all('code')):
            m=re.fullmatch(r'Atlas(Asy|Diag)(\d+)',code.get_text())
            if not m:continue
            i=int(m[2]);f=soup.new_tag('figure',attrs={'class':'source-figure'})
            if m[1]=='Asy':
                try:
                    url=asy_asset(n,i)
                    if url:
                        img=soup.new_tag('img',attrs={'src':url,'alt':f'Original Asymptote diagram {n}{letters(i)}','loading':'lazy'})
                        f.append(img);assets+=1
                    else:raise RuntimeError('Asset build skipped')
                except Exception as e:
                    if not a.no_images:raise RuntimeError('Local Asymptote preparation failed: '+str(e)) from e
                    f['class'].append('unrendered');f.string='Original Asymptote image unavailable: '+str(e)[:100]
            else:
                f['class'].append('unrendered')
                details=soup.new_tag('details');summary=soup.new_tag('summary');summary.string='Original diagram (typesetting pending)';details.append(summary)
                pre=soup.new_tag('pre');pre.string=diag[i][1];details.append(pre);f.append(details)
            if 'unrendered' in f['class']:
                link=soup.new_tag('a',href=tex_pdf_url(n));link.string='Open authoritative typeset chapter';f.append(link)
            if code.parent and code.parent.name=='p' and code.parent.get_text(strip=True)==code.get_text(strip=True):code.parent.replace_with(f)
            else:code.replace_with(f)
        # Include source illustrations from the pinned source only in this local prototype.
        for img in soup.select('img[src]'):
            src=img['src'];p=source/src
            if p.is_file() and p.suffix.lower() in {'.png','.jpg','.jpeg','.svg','.gif'}:
                dst=out/'figures'/p.name
                if not dst.exists() or hashlib.sha256(dst.read_bytes()).digest()!=hashlib.sha256(p.read_bytes()).digest():atomic_write(dst,p.read_bytes())
                img['src']='figures/'+dst.name
                if 'style' in img.attrs:del img['style']
        info['asyRendered']=assets;info['diagramsPending']=len(diag)
        info['missingImageFiles']=[im['src'] for im in soup.select('img[src]') if not (out/im['src']).exists()]
        info['unresolvedRawMarkers']=len(soup.find_all(string=re.compile(r'Atlas(?:Stmt|Asy|Diag)\d+')))
        info['htmlWords']=len(soup.get_text(' ',strip=True).split())
        (out/f'ch-{n}.fragment.html').write_text(str(soup),encoding='utf8')
        info['status']='parsed'
    except Exception as e:info['status']='failed';info['error']=str(e)[-2300:]
    print('Chapter',n,info['status'],'MathML',info.get('mathML'), 'statement', info.get('statementsRetained'), '/',len(stm),'Asy',info.get('asyRendered'),'/',len(asy),flush=True)
    return info
ns=sorted(a.limit if a.limit else chapters)
with ThreadPoolExecutor(max_workers=a.workers) as ex:results=list(ex.map(build,ns))
if a.limit and (out/'report.json').exists():
    prior=json.loads((out/'report.json').read_text(encoding='utf8'))
    if prior['sourceCommit']==cat['upstreamCommit']:
        selected=set(ns);results=sorted([r for r in prior['chapters'] if r['n'] not in selected]+results,key=lambda r:r['n'])
# Resolve cross-chapter labels by the source-preserved anchor index, not guesses.
owners={}
part_list=cat['parts'][1:]
for i,m in enumerate(re.finditer(r'\\part\{[^}]+\}\s*\\label\{([^}]+)\}',texmain)):
    pid=i+1
    if pid<=22:owners[m[1]]=dict(part=pid,label=m[1],title=part_list[pid-1]['title'])
for r in results:
 if r['status']!='parsed':continue
 soup=BeautifulSoup(text(out/f'ch-{r["n"]}.fragment.html'),'html.parser')
 for el in soup.select('[id]'):
    st=el.find_parent(class_='statement')
    owners[el['id']]=dict(chapter=r['n'],label=el['id'],title=st.get('data-title') if st else el.get_text(' ',strip=True) if el.name in ('h1','h2','h3') else el['id'])
for r in results:
 if r['status']!='parsed':continue
 f=out/f'ch-{r["n"]}.fragment.html';soup=BeautifulSoup(text(f),'html.parser');unresolved=[]
 for el in soup.select('a[data-reference]'):
    label=el['data-reference']
    labels=label.split(',')
    if all(k in owners for k in labels):
        links=[]
        for k in labels:
            target=owners[k];link=soup.new_tag('a',href=('?part='+str(target['part']) if 'part' in target else '?chapter='+str(target['chapter'])+'#'+urllib.parse.quote(k)))
            link['data-reference']=k;link.string=target.get('title') or k;links.append(link)
        for i,link in enumerate(links):
            if i:el.insert_before(', ')
            el.insert_before(link)
        el.extract()
    else:unresolved.extend(k for k in labels if k not in owners);el['href']=tex_pdf_url(r['n']);el['title']='Reference not yet resolved in the HTML prototype'
 r['unresolvedReferences']=sorted(set(unresolved));f.write_text(str(soup),encoding='utf8')
summary={'pandocVersion':pandoc_version,'pandocCache':{'hits':sum(bool(r.get('pandocCacheHit')) for r in results if r['n'] in ns),'misses':sum(not bool(r.get('pandocCacheHit')) for r in results if r['n'] in ns)},'sourceCommit':cat['upstreamCommit'],'edition':cat['edition'],'chaptersRequested':sum(r['n']<100 for r in results),'chaptersParsed':sum(r['status']=='parsed' and r['n']<100 for r in results),'sourceModulesRequested':len(results),'sourceModulesParsed':sum(r['status']=='parsed' for r in results),'metrics':{key:sum(r.get(key,0) for r in results) for key in ['statements','statementsRetained','mathExpressions','mathML','mathFallback','asyExpected','asyRendered','diagramExpected','rawNodes','unresolvedRawMarkers']},'anchors':len(owners),'chapters':results}
(out/'report.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf8')
(out/'anchor-index.json').write_text(json.dumps(owners,ensure_ascii=False),encoding='utf8')
print(json.dumps({k:v for k,v in summary.items() if k!='chapters'},indent=2))
failed=[(r['n'],r.get('error')) for r in results if r['status']!='parsed']
if failed:raise SystemExit('Semantic compilation failed: '+repr(failed[:20]))
