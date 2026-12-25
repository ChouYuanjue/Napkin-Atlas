"""Pinned, offline upstream PDF and Asymptote preparation. No fetch operations."""
import argparse, concurrent.futures, hashlib, json, os, re, shlex, shutil, subprocess, sys, time
from pathlib import Path

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return path.read_text(encoding='utf8')
def uncomment(s):return re.sub(r'(?<!\\)%[^\n]*','',s)
def executable(name,value=None):
 p=shutil.which(str(value or name))
 if not p:raise RuntimeError(f'Required preinstalled executable is unavailable: {value or name}')
 return str(Path(p).resolve())
def prepend_paths(paths,env):
 env=dict(env);env['PATH']=os.pathsep.join([*(str(Path(x).parent) for x in paths),env.get('PATH','')]);return env
def tool_version(path):
 for flag in ('--version','-version'):
  p=subprocess.run([path,flag],capture_output=True,text=True,encoding='utf8',errors='replace',timeout=20)
  s=(p.stdout+'\n'+p.stderr).strip().splitlines()
  if s and p.returncode==0:return s[0]
 return 'version unavailable'
def chapter_files(source):
 s=uncomment(load(source/'Napkin.tex'))
 b=s.index(r'\include{tex/frontmatter/salespitch}');e=s.index(r'\part{Appendix}',b)
 return [source/(x+'.tex') for x in re.findall(r'\\include\{([^}]+)\}',s[b:e])]
def asy_jobs(source):
 p=uncomment(load(source/'tex/preamble.tex'));pre=re.findall(r'\\begin\{asydef\}(.*?)\\end\{asydef\}',p,re.S)
 if not pre:raise RuntimeError('Upstream Asymptote preamble missing')
 head='''if(!settings.multipleView) settings.batchView=false;
settings.tex="pdflatex";
if(settings.render < 0) settings.render=4;
settings.outformat="";
settings.inlineimage=true;
settings.embed=true;
settings.toolbar=false;
viewportmargin=(2,2);
'''+ '\n'.join(pre)
 jobs=[]
 for n,src in enumerate(chapter_files(source)):
  body=uncomment(load(src)).split(r'\endinput',1)[0]
  for i,code in enumerate(re.findall(r'\\begin\{asy\}(.*?)\\end\{asy\}',body,re.S)):
   if i>=26:raise RuntimeError('Upstream Asymptote numbering exceeds A-Z')
   if re.match(r'\s*\[',code):raise RuntimeError(f'Unsupported Asymptote environment options: {src}')
   name=f'Napkin-{n}{chr(65+i)}'
   # Match the checked-in upstream patch-asy.sty generated program.
   program=head.replace('settings.outformat="";','defaultfilename="'+name+'";\nsettings.outformat="";',1)+'\n'+code+'\n'
   jobs.append((name,src.relative_to(source).as_posix(),program))
 return jobs
def run(args,cwd,log,env,timeout):
 with log.open('wb') as f:
  p=subprocess.run(args,cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
 if p.returncode:raise RuntimeError(f'Command failed ({p.returncode}): {args[0]}; see {log}')
def main():
 ap=argparse.ArgumentParser(__doc__)
 ap.add_argument('--source',type=Path,required=True);ap.add_argument('--work',type=Path,required=True)
 ap.add_argument('--mode',choices=['full-tex','hybrid-source'],default='full-tex');ap.add_argument('--pdf','--prebuilt-pdf',dest='prebuilt_pdf',type=Path);ap.add_argument('--jobs',type=int,default=1)
 ap.add_argument('--latexmk');ap.add_argument('--asy');ap.add_argument('--pdflatex');ap.add_argument('--biber');ap.add_argument('--gs');ap.add_argument('--asy-cache',type=Path)
 ap.add_argument('--asy-dir','--verified-figures',dest='verified_figures',type=Path,help='Explicit separately acquired author figure PDFs + exact fixture manifest (hybrid-source only).')
 ap.add_argument('--author-asy-lock',type=Path,default=Path(__file__).with_name('author_asy_manifest.json'))
 ap.add_argument('--from-source-pdf-only',action='store_true',help='All diagrams must still come from successful latexmk source build.')
 a=ap.parse_args();src=a.source.resolve();work=a.work.resolve()
 if a.mode=='hybrid-source' and not (a.prebuilt_pdf and a.verified_figures):ap.error('hybrid-source needs --pdf and --asy-dir; acquire/verify author figures separately')
 if a.mode=='full-tex' and (a.prebuilt_pdf or a.verified_figures):ap.error('full-tex never uses an author PDF or figure fixture; request --mode hybrid-source explicitly')
 # Probe all tools before touching the requested working directory.
 if a.mode=='full-tex':
  missing=[k for k in ['latexmk','asy','pdflatex','biber','gs'] if not shutil.which(str(getattr(a,k,None) or k))]
  if missing:ap.error('full-tex missing preinstalled tools: '+', '.join(missing))
 work.mkdir(parents=True,exist_ok=True)
 if src==work or src in work.parents:raise RuntimeError('Build work must be outside upstream source tree')
 dest=work/'figures';dest.mkdir(exist_ok=True);logs=work/'logs';logs.mkdir(exist_ok=True);compiled_src=work/'book'
 jobs=asy_jobs(src);metrics=dict(mode='hybrid_source_author_pdf_and_asy' if a.mode=='hybrid-source' else 'from_source_tex',figureCount=len(jobs),tools={},pdf=None,figures=[],commands=[],networkUsedByScript=False,status='building')
 started=time.monotonic()
 try:
  if not a.prebuilt_pdf:
   tools={k:executable(k,getattr(a,k)) for k in ['latexmk','asy','pdflatex','biber','gs']}
   metrics['tools']={k:{'path':p,'version':tool_version(p)} for k,p in tools.items()}
   if compiled_src.exists():raise RuntimeError(f'Full source work already exists: {compiled_src}; use a fresh staging directory')
   shutil.copytree(src,compiled_src,ignore=shutil.ignore_patterns('.git','__pycache__'))
   (compiled_src/'asy').mkdir(exist_ok=True)
   env=prepend_paths(tools.values(),os.environ)
   # latexmk uses the author's .latexmkrc (including the Asymptote custom dependency).
   cmd=[tools['latexmk'],'-pdf','-interaction=nonstopmode','-halt-on-error','-file-line-error','Napkin.tex']
   metrics['commands'].append(cmd);run(cmd,compiled_src,logs/'latexmk.log',env,3600)
   for f in ['Napkin.pdf','Napkin.toc','Napkin.bbl']:
    if not (compiled_src/f).is_file():raise RuntimeError('Full compilation did not produce '+f)
    shutil.copyfile(compiled_src/f,work/f)
   for name,path,program in jobs:
    candidates=[compiled_src/'asy'/(name+'.pdf'),compiled_src/'asy'/(name+'+0.pdf'),compiled_src/(name+'.pdf')]
    p=next((f for f in candidates if f.is_file()),None)
    if p is None:raise RuntimeError('Missing source-compiled Asymptote PDF '+name)
    target=dest/(name+'.pdf');shutil.copyfile(p,target);metrics['figures'].append(dict(name=name,sourcePath=path,sourceSha256=hashlib.sha256(program.encode()).hexdigest(),sha256=sha(target),provenance='local_latexmk_asy'))
  else:
   p=a.prebuilt_pdf.resolve();shutil.copyfile(p,work/'Napkin.pdf')
   if a.verified_figures:
    folder=a.verified_figures.resolve();manifest=json.loads(load(folder/'manifest.json'));records={x['name']:x for x in manifest['figures']}
    locked=json.loads(load(a.author_asy_lock.resolve()))
    canonical=dict(manifest);canonical['figures']=[{k:v for k,v in row.items() if k!='status'} for row in manifest['figures']]
    if canonical!=locked:raise RuntimeError('Author Asymptote fixture differs from the immutable manifest lock (ignoring only acquisition status)')
    metrics['authorFigureLockSha256']=sha(a.author_asy_lock.resolve())
    if manifest.get('failures') or manifest.get('bookPdfSha256')!=sha(work/'Napkin.pdf') or len(records)!=len(jobs):raise RuntimeError('Hybrid PDF and author figure manifest are not a complete matching pinned input')
    for name,path,program in jobs:
     p=folder/(name+'.pdf');record=records.get(name)
     digest=hashlib.sha256(program.encode()).hexdigest()
     if not record or record.get('sourceSha256')!=digest or record.get('sha256')!=sha(p):raise RuntimeError('Prebuilt figure input/provenance hash mismatch: '+name)
     target=dest/p.name;shutil.copyfile(p,target);metrics['figures'].append(dict(**record,sourcePath=record.get('sourcePath',path)) if 'sourcePath' not in record else dict(record))
    metrics['figureFixtureProvenance']=manifest.get('figureFixtureProvenance','explicit_verified_prebuilt')
   else:
    tools={k:executable(k,getattr(a,k)) for k in ['asy','pdflatex']}
    metrics['tools']={k:{'path':p,'version':tool_version(p)} for k,p in tools.items()}
    env=prepend_paths(tools.values(),os.environ);jobroot=work/'asy-jobs';jobroot.mkdir(exist_ok=True);cache=a.asy_cache.resolve() if a.asy_cache else work/'asy-cache';cache.mkdir(parents=True,exist_ok=True)
    identity=json.dumps(metrics['tools'],sort_keys=True,separators=(',',':'))
    def compile_one(row):
     name,path,program=row;digest=hashlib.sha256(program.encode()).hexdigest();cache_key=hashlib.sha256((program+'\n'+identity).encode()).hexdigest();target=dest/(name+'.pdf');cached=cache/(cache_key+'.pdf')
     if cached.is_file():shutil.copyfile(cached,target);hit=True;cmd=None
     else:
      folder=jobroot/cache_key;folder.mkdir(exist_ok=True);asyfile=folder/(name+'.asy');asyfile.write_text(program,encoding='utf8')
      cmd=[tools['asy'],'-tex','pdflatex','-f','pdf','-o',str(target),str(asyfile)]
      run(cmd,folder,logs/(name+'.log'),env,180)
      if not target.is_file():raise RuntimeError('Asymptote did not produce '+name)
      shutil.copyfile(target,cached);hit=False
     return dict(name=name,sourcePath=path,sourceSha256=digest,sha256=sha(target),provenance='local_extracted_asy_source',cacheHit=hit,command=cmd)
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,a.jobs)) as pool:metrics['figures']=list(pool.map(compile_one,jobs))
  metrics['pdf']={'path':'Napkin.pdf','sha256':sha(work/'Napkin.pdf'),'bytes':(work/'Napkin.pdf').stat().st_size};metrics['status']='complete'
 except Exception as e:
  metrics['status']='failed';metrics['error']=str(e);raise
 finally:
  metrics['seconds']=round(time.monotonic()-started,3);(work/'source-compile.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf8')
 print(f"{metrics['mode']}: {len(metrics['figures'])} diagram assets; acquisition is not performed by this script")
if __name__=='__main__':main()
