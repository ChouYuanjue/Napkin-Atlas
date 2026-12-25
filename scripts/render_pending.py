"""Prepare, locally compile, cache, and apply exact source LaTeX fallback SVGs.
All filenames are content-addressed; an identical job can be reused across chapters.
No network operations. Tectonic, if explicitly selected, must use an existing cache.
"""
import argparse, concurrent.futures, hashlib, json, os, re, shutil, subprocess, time
from pathlib import Path
from bs4 import BeautifulSoup
import fitz

P=argparse.ArgumentParser(__doc__)
P.add_argument('action',choices=['prepare','compile','finish'])
P.add_argument('--source',type=Path,required=True);P.add_argument('--work',type=Path,required=True);P.add_argument('--cache',type=Path)
P.add_argument('--jobs',type=int,default=1);P.add_argument('--pdflatex',default='pdflatex');P.add_argument('--wsl-distribution');P.add_argument('--tectonic')
a=P.parse_args();src=a.source.resolve();work=a.work.resolve();cache=a.cache.resolve() if a.cache else work/'compiled-cache'
site=Path(__file__).resolve().parents[1]/'site';out=site/'semantic';report=json.loads((out/'report.json').read_text(encoding='utf8'))
def digest(data):return hashlib.sha256(data).hexdigest()
def hashfile(path):return digest(path.read_bytes())
def atomic(path,data):
 tmp=path.with_name(path.name+'.'+str(os.getpid())+'.'+str(__import__('threading').get_ident())+'.tmp');tmp.write_bytes(data);os.replace(tmp,path)
def write_json(path,data):atomic(path,json.dumps(data,ensure_ascii=False,indent=2).encode('utf8'))
def read_json(path):return json.loads(path.read_text(encoding='utf8'))
def chapter_file(n):return next((src/c['source'] for c in report['chapters'] if c['n']==n and c.get('source')),None)
def repaired(source_text,n):
 preamble=(src/'tex/preamble.tex').read_text(encoding='utf8')
 tikz=preamble[preamble.index(r'\usetikzlibrary{arrows,arrows.meta}'):preamble.index('%%fakesection Page layout')]
 text=source_text.replace(r'\input{napkin-macros}',r'\usepackage{multirow,hyperref,cleveref}'+'\n'+tikz+'\n'+r'\input{napkin-macros}')
 text=re.sub(r'\\(left\\langle|right\\rangle)([A-Za-z])',r'\\\1 \2',text).replace(r'\dot \mathbb P',r'\dot{\mathbb P}')
 if r'\intertext' in text:text=text.replace(r'\(\displaystyle \begin{aligned}',r'\begin{minipage}{400pt}\begin{align*}').replace(r'\end{aligned}\)',r'\end{align*}\end{minipage}')
 if r'\Cref{' in text:
  owner=read_json(out/'anchor-index.json')
  def ref(m):
   if m[1] not in owner or not owner[m[1]].get('title'):raise RuntimeError('Unresolved equation macro reference '+m[1])
   return owner[m[1]]['title']
  text=re.sub(r'\\Cref\{([^{}]+)\}',ref,text)
 f=chapter_file(n)
 if f and f.is_file():
  lines=[x for x in f.read_text(encoding='utf8').splitlines() if re.match(r'^\s*\\(?:newcommand|renewcommand|DeclareMathOperator)\b',x) and x.count('{')==x.count('}') and x not in text]
  if lines:text=text.replace(r'\begin{document}','\n'.join(lines)+'\n'+r'\begin{document}',1)
 return text
def prep():
 work.mkdir(parents=True,exist_ok=True);cache.mkdir(parents=True,exist_ok=True)
 files={'tikz-cd.sty':src/'tikz-cd.sty','Qcircuit.tex':src/'tex/Qcircuit.tex','napkin-macros.tex':src/'tex/macros.tex'}
 deps={name:hashfile(f) for name,f in files.items()}
 for name,f in files.items():shutil.copyfile(f,work/name)
 dep_signature=json.dumps(deps,sort_keys=True).encode()
 pre=r'''\documentclass[border=3pt]{standalone}
\usepackage{amsmath,amssymb,amsthm,mathtools,mathrsfs,stmaryrd,wasysym}
\usepackage{graphicx,xcolor,braket,derivative,tikz,tikz-cd}
\input{napkin-macros}
\input{Qcircuit}
\begin{document}
'''
 post='\n'+r'\end{document}'
 def put(text):
  b=text.encode('utf8');key=digest(b+b'\0'+dep_signature);name='tex-'+key[:12];p=work/(name+'.tex')
  if p.exists() and p.read_bytes()!=b:raise RuntimeError('Content-hash collision '+name)
  if not p.exists():atomic(p,b)
  return name,key
 manifest=[]
 for c in report['chapters']:
  n=c['n'];p=out/f'ch-{n}.fragment.html'
  if not p.exists():continue
  soup=BeautifulSoup(p.read_text(encoding='utf8'),'html.parser')
  for k,el in enumerate(soup.select('.unrendered,span.math')):
   code=el.select_one('pre').get_text() if el.select_one('pre') else el.get_text()
   if el.name=='figure':
    code=code.removeprefix(r'\[').removesuffix(r'\]').strip();content=code
   else:
    code=code.strip().strip('$').strip();code=re.sub(r'\\label\{[^}]+\}','',code)
    code=code.replace(r'\begin{align*}',r'\begin{aligned}').replace(r'\end{align*}',r'\end{aligned}').replace(r'\begin{alignat*}',r'\begin{alignedat}').replace(r'\end{alignat*}',r'\end{alignedat}')
    content=r'\(\displaystyle '+code+r'\)'
   tex=pre+content+post;name,key=put(tex);fixname,fixkey=put(repaired(tex,n))
   manifest.append(dict(n=n,k=k,file=name,hash=key,repairFile=fixname,repairHash=fixkey,code=code,kind='diagram' if el.name=='figure' else 'display' if 'display' in el.get('class',[]) else 'inline'))
 write_json(work/'manifest.json',manifest);write_json(work/'dependencies.json',deps)
 print(len(manifest),'exact source TeX fragments prepared;',len(set(x['hash'] for x in manifest)),'unique snippets')
def win_to_wsl(path):
 path=path.resolve()
 if os.name!='nt':return path.as_posix()
 if not path.drive.endswith(':'):raise RuntimeError('WSL renderer needs a drive-letter path')
 return '/mnt/'+path.drive[0].lower()+'/'+path.as_posix().split(':/',1)[1]
def renderer():
 if a.wsl_distribution:
  wsl=shutil.which('wsl.exe')
  if not wsl:raise RuntimeError('WSL executable unavailable')
  version=subprocess.run([wsl,'-d',a.wsl_distribution,'--',a.pdflatex,'--version'],capture_output=True,encoding='utf8',errors='replace',check=True).stdout.splitlines()[0]
  def cmd(name):return [wsl,'-d',a.wsl_distribution,'--cd',win_to_wsl(work),'--',a.pdflatex,'-no-shell-escape','-halt-on-error','-interaction=nonstopmode',name+'.tex']
  return version,cmd
 if a.tectonic:
  exe=shutil.which(a.tectonic)
  if not exe:raise RuntimeError('Explicit Tectonic executable unavailable')
  version=subprocess.run([exe,'--version'],capture_output=True,encoding='utf8',errors='replace',check=True).stdout.splitlines()[0]
  return version,lambda name:[exe,'--only-cached','--keep-logs','--keep-intermediates',name+'.tex']
 exe=shutil.which(a.pdflatex)
 if not exe:raise RuntimeError('Preinstalled pdflatex unavailable; specify --wsl-distribution or --pdflatex')
 version=subprocess.run([exe,'--version'],capture_output=True,encoding='utf8',errors='replace',check=True).stdout.splitlines()[0]
 return version,lambda name:[exe,'-no-shell-escape','-halt-on-error','-interaction=nonstopmode',name+'.tex']
def compile_all():
 version,command=renderer();cache.mkdir(parents=True,exist_ok=True);records=read_json(work/'manifest.json');byhash={r['hash']:r for r in records};started=time.monotonic()
 engine=digest(version.encode())[:16];engine_cache=cache/engine;engine_cache.mkdir(exist_ok=True)
 def keypdf(key):return engine_cache/(key+'.pdf')
 def checked_pdf(pdf):
  try:
   with fitz.open(pdf) as d:return len(d)==1 and d[0].rect.width>1 and d[0].rect.height>1 and ('<path' in d[0].get_svg_image(text_as_path=True) or '<image' in d[0].get_svg_image(text_as_path=True))
  except Exception:return False
 def do_job(row):
  first=(row['file'],row['hash']);second=(row['repairFile'],row['repairHash']);marker=engine_cache/(first[1]+'.repair.json')
  prefer_second=marker.is_file() and read_json(marker).get('repairHash')==second[1]
  seq=[second] if prefer_second else ([first,second] if first!=second else [first]);diagnostic=''
  for name,key in seq:
   output=work/(name+'.pdf');cached=keypdf(key);meta=engine_cache/(key+'.json')
   if cached.is_file() and meta.is_file() and read_json(meta).get('pdfSha256')==hashfile(cached):
    shutil.copyfile(cached,output);return dict(hash=key,file=name,cacheHit=True,engine=version)
   output.unlink(missing_ok=True);cmd=command(name);log=work/(name+'.terminal')
   try:
    with log.open('wb') as f:p=subprocess.run(cmd,cwd=work,stdout=f,stderr=subprocess.STDOUT,timeout=200)
    if p.returncode==0 and output.is_file() and checked_pdf(output):
     atomic(cached,output.read_bytes());write_json(meta,dict(inputHash=key,pdfSha256=hashfile(output),renderer=version))
     if key==second[1] and key!=first[1]:write_json(marker,dict(repairHash=key))
     return dict(hash=key,file=name,cacheHit=False,engine=version)
    diagnostic=log.read_text(errors='replace')[-1300:]
   except Exception as e:diagnostic=str(e)
  return dict(error=diagnostic or 'No valid typeset output',hash=row['hash'],file=row['file'],engine=version)
 # One independent work filename per content hash. The default single worker is
 # intentional; do not race identical repair files on the shared work directory.
 bykey={}
 for row in byhash.values():bykey[row['hash']]=do_job(row)
 for row in records:row['compiled']=bykey[row['hash']]
 write_json(work/'manifest.json',records)
 failed=[dict(n=r['n'],k=r['k'],file=r['file'],error=r['compiled']['error']) for r in records if 'error' in r['compiled']]
 result=dict(renderer=version,total=len(records),uniqueJobs=len(bykey),cacheHits=sum(bool(x.get('cacheHit')) for x in bykey.values()),failed=failed,seconds=round(time.monotonic()-started,3))
 write_json(work/'compile-report.json',result);print(json.dumps({k:v for k,v in result.items() if k!='failed'}),len(failed),'failed')
 if failed:raise SystemExit('Standalone TeX compile failed; inspect compile-report.json')
def finish():
 manifest=read_json(work/'manifest.json');bychapter={};rendered=0;failed=[];outputs=out/'figures';outputs.mkdir(exist_ok=True)
 for row in manifest:bychapter.setdefault(row['n'],[]).append(row)
 for c in report['chapters']:
  n=c['n'];rows=bychapter.get(n,[])
  if not rows:continue
  path=out/f'ch-{n}.fragment.html';soup=BeautifulSoup(path.read_text(encoding='utf8'),'html.parser');elements=soup.select('.unrendered,span.math');assert len(elements)==len(rows),(n,len(elements),len(rows))
  for row,element in zip(rows,elements):
   compiled=row.get('compiled',{});name=compiled.get('file');pdf=work/((name or row['file'])+'.pdf')
   try:
    if not name or 'error' in compiled or not pdf.is_file():raise RuntimeError('No validated compiled result')
    with fitz.open(pdf) as d:
     assert len(d)==1 and d[0].rect.width>1 and d[0].rect.height>1
     height=d[0].rect.height;svg=d[0].get_svg_image(text_as_path=True).encode('utf8')
     assert b'<path' in svg or b'<image' in svg
    f=outputs/(name+'.svg')
    if f.exists() and f.read_bytes()!=svg:raise RuntimeError('Same source hash produced different SVG bytes in this staging')
    atomic(f,svg);image=soup.new_tag('img',src='figures/'+f.name,alt=row['code'],loading='lazy');image['class']=['typeset-'+row['kind']];image['style']='height:'+str(round(height*1.33,1))+'px;max-width:100%;object-fit:contain';image['data-source-hash']=compiled['hash']
    if row['kind']=='diagram':element['class']=['source-figure','compiled-diagram'];element.clear();element.append(image)
    else:
     image['style']+=';vertical-align:middle' if row['kind']=='inline' else ';display:block;margin:0 auto';element.replace_with(image)
    rendered+=1
   except Exception as exc:failed.append(dict(n=n,k=row['k'],file=name,error=str(exc)))
  path.write_text(str(soup),encoding='utf8')
 result={'total':len(manifest),'rendered':rendered,'failed':failed,'uniqueSvgAssets':len(set(r['compiled']['file'] for r in manifest if 'file' in r.get('compiled',{}))),**{k:v for k,v in read_json(work/'compile-report.json').items() if k in ['renderer','uniqueJobs','cacheHits','seconds']}}
 write_json(out/'render-report.json',result);print('Rendered',rendered,'of',len(manifest),'pending LaTeX expressions;',len(failed),'failed')
 if failed:raise SystemExit('LaTeX SVG conversion failed; see render-report.json')
if a.action=='prepare':prep()
elif a.action=='compile':compile_all()
else:finish()
