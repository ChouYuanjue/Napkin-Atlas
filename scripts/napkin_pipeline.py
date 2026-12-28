"""Reproducible upstream source -> Napkin site. No build-time Internet acquisition.

The default full-tex mode requires a complete local TeX toolchain. hybrid-source
is explicitly distinct: supply the pinned author's PDF and matching author figure
PDFs; all semantic parsing, pending typesetting, graph/layout and audits run locally.
"""
from __future__ import annotations
import argparse, contextlib, gzip, hashlib, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
LOCK=ROOT/'upstream.lock.json'
CACHE=ROOT/'.build-cache'
EXCLUDE={'__pycache__','.git','.test-tmp','.build-cache'}
GENERATED_ROUTES={'read','labs','about','canvas','glossary','problems','review','sources','panorama'}
# site/labs is the generated route directory; site/edition/labs is application code.
ARTIFACTS=['catalog.json','semantic/report.json','semantic/anchor-index.json','edition/data/build-audit.json','edition/data/graph-deep-audit.json','edition/data/graph-deep.json','edition/data/graph-deep.json.gz','edition/data/sources.json','edition/data/panorama-layout.json','edition/data/panorama-layout.json.gz','edition/data/panorama-audit.json','edition/atlas/graph.json','edition/reader-source/prototype-boundaries.json']
def sha(p:Path)->str:
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def digest(rows):
 return hashlib.sha256(''.join(a+'\0'+b+'\n' for a,b in sorted(rows)).encode()).hexdigest()
def hashes(root:Path,*,skip=None):
 if not root.exists():return {}
 return {f.relative_to(root).as_posix():sha(f) for f in root.rglob('*') if f.is_file() and not EXCLUDE.intersection(f.relative_to(root).parts) and (not skip or not skip(f.relative_to(root).as_posix()))}
def dump(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True)
 tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n',encoding='utf8');os.replace(tmp,path)
def load(path):return json.loads(path.read_text(encoding='utf8'))
def app_asset(rel):
 top=rel.split('/')[0]
 return top not in {'books','semantic','downloads','edition-release',*GENERATED_ROUTES} and rel not in {'catalog.json','sw.js'} and not re.fullmatch(r'sw-[0-9a-f]{24}[.]js',rel) and not rel.startswith('edition/data/') and not rel.startswith('edition/reader-source/') and rel!='edition/atlas/graph.json'
def app_fingerprint(root):
 items=hashes(root/'site',skip=lambda p:not app_asset(p))
 # The input shell may already point to the last generated release. Its
 # generated prefix/registration are outputs, not a new application input.
 from edition_release import canonical_html
 idx=root/'site/index.html'
 if idx.is_file():items['index.html']=hashlib.sha256(canonical_html(idx.read_text(encoding='utf8')).encode()).hexdigest()
 for d in ('scripts','docs'):
  for k,v in hashes(root/d).items():items[d+'/'+k]=v
 for n in ('serve.py','README.md','LICENSE','Dockerfile','Dockerfile.builder','compose.yml','upstream.lock.json','.dockerignore','Dockerfile.builder.dockerignore'):
  if (root/n).is_file():items[n]=sha(root/n)
 return digest(items.items())
def copy_scaffold(stage):
 if stage.exists():raise RuntimeError(f'Staging directory already exists: {stage}')
 stage.mkdir(parents=True)
 for name in ('scripts','docs'):
  shutil.copytree(ROOT/name,stage/name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 for n in ('README.md','LICENSE','serve.py','Dockerfile','Dockerfile.builder','compose.yml','upstream.lock.json','.gitattributes','.dockerignore','Dockerfile.builder.dockerignore'):
  if (ROOT/n).is_file():shutil.copy2(ROOT/n,stage/n)
 site=stage/'site';site.mkdir()
 for src in (ROOT/'site').rglob('*'):
  if src.is_file() and app_asset(src.relative_to(ROOT/'site').as_posix()):
   target=site/src.relative_to(ROOT/'site');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target)
def resolve_tool(command,default=None):
 if command:
  p=Path(command)
  if p.is_file():return str(p.resolve())
  if shutil.which(command):return shutil.which(command)
  # explicitly named WSL wrappers or configured pseudo-tools are handled in source_compile.py/render_pending.py
  if str(command).startswith('wsl:'):return command
  raise RuntimeError('Required local tool not found: '+command)
 return shutil.which(default) if default else None
def version(tool,distro=None):
 if not tool:return None
 try:
  cmd=['wsl.exe',*(['-d',distro] if distro else []),'--',tool[4:],'--version'] if tool.startswith('wsl:') else [tool,'--version']
  p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=15,text=True,encoding='utf8',errors='replace')
  return (p.stdout or '').splitlines()[0].strip() if p.stdout else 'version output unavailable'
 except Exception as e:return 'version unavailable: '+str(e)
def guard_env(stage):
 guard=(CACHE/'verification-guard' if stage==ROOT else stage/'.offline-guard');guard.mkdir(parents=True,exist_ok=True)
 # Build Python processes cannot open network sockets. External TeX/Pandoc engines
 # are local-only; the documented builder additionally runs in network_mode:none.
 (guard/'sitecustomize.py').write_text("""import socket
# Permit local pipes and loopback used by independent browser regression; refuse outside addresses.
def local(a):
 return isinstance(a,str) and not a.startswith(('http:','https:')) or isinstance(a,tuple) and a[0] in ('localhost','127.0.0.1','::1')
def guard(fn):
 def wrapped(self,address,*a,**k):
  if self.family in (socket.AF_INET,socket.AF_INET6) and not local(address): raise RuntimeError('Offline Napkin build: outside network access denied')
  return fn(self,address,*a,**k)
 return wrapped
socket.socket.connect=guard(socket.socket.connect)
socket.socket.connect_ex=guard(socket.socket.connect_ex)
_ga=socket.getaddrinfo
def gai(host,*a,**k):
 if host not in ('localhost','127.0.0.1','::1',None): raise RuntimeError('Offline Napkin build: outside network lookup denied')
 return _ga(host,*a,**k)
socket.getaddrinfo=gai
""",encoding='utf8')
 env=dict(os.environ);env['PYTHONPATH']=str(guard)+(os.pathsep+env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
 env['PYTHONUTF8']='1';env['SOURCE_DATE_EPOCH']='1798156800';env['TZ']='UTC';return env
def source_snapshot(args,stage,lock):
 source=Path(args.upstream).resolve();work=stage/'source'
 if not source.is_dir():raise RuntimeError('Upstream directory does not exist: '+str(source))
 commit=args.commit or lock['commit']
 if (source/'.git').exists():
  # Use the selected tracked source tree, not working tree edits or generated output.
  raw=subprocess.check_output(['git','-C',str(source),'archive','--format=zip',commit])
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   for n in z.namelist():
    x=Path(n)
    if x.is_absolute() or '..' in x.parts:raise RuntimeError('Unsafe upstream archive member')
   z.extractall(work)
 else:
  shutil.copytree(source,work,ignore=shutil.ignore_patterns(*EXCLUDE))
 rows=hashes(work);h=digest(rows.items())
 if not args.dry_run and (h!=lock['sourceTree']['sha256'] or len(rows)!=lock['sourceTree']['files']):
  raise RuntimeError(f'Pinned source tree mismatch: {h} ({len(rows)} files), expected {lock["sourceTree"]["sha256"]}; use update --dry-run to assess a candidate')
 if args.dry_run and not (work/'Napkin.tex').is_file():raise RuntimeError('Candidate source has no Napkin.tex')
 return work,rows,h
def run_stage(stage,name,commands,env,records,*,allow_failure=False):
 started=time.perf_counter();log=(CACHE/'verification-logs' if stage==ROOT else stage/'logs')/(name+'.log');log.parent.mkdir(parents=True,exist_ok=True)
 cmds=[list(map(str,c)) for c in commands];print(name,flush=True)
 with log.open('wb') as f:
  for cmd in cmds:
   f.write(('Command: '+repr(cmd)+'\n').encode());f.flush()
   p=subprocess.run(cmd,cwd=stage,env=env,stdout=f,stderr=subprocess.STDOUT)
   if p.returncode!=0:
    records.append({'name':name,'seconds':round(time.perf_counter()-started,3),'status':'failed','exitCode':p.returncode,'log':'logs/'+log.name})
    if allow_failure:return False
    excerpt=log.read_text(encoding='utf8',errors='replace')[-4500:]
    raise RuntimeError(f'{name} failed (exit {p.returncode}). Log: {log}\n{excerpt}')
 records.append({'name':name,'seconds':round(time.perf_counter()-started,3),'status':'passed','log':'logs/'+log.name});return True
def show_errors(names):
 return 'Missing required full-tex dependencies: '+', '.join(names)+'. No source or site has been modified. Provision the isolated builder or explicitly select --mode hybrid-source --pdf ... --asy-dir ...'
def preflight(args,lock):
 pandoc=resolve_tool(args.pandoc,'pandoc')
 tools={k:resolve_tool(getattr(args,k),k) for k in ['pdflatex','latexmk','biber','asy','gs','tectonic']}
 tools['pandoc']=pandoc
 minimum=tuple(map(int,lock['toolchain']['pythonMin'].split('.')))
 if sys.version_info[:len(minimum)]<minimum:raise RuntimeError('Python '+lock['toolchain']['pythonMin']+' or newer is required')
 if pandoc:
  v=version(pandoc);m=re.search(r'\b(\d+(?:\.\d+)+)\b',v)
  minimum=tuple(map(int,lock['toolchain']['pandocMin'].split('.')))
  if not m or tuple(map(int,m.group(1).split('.')))<minimum:raise RuntimeError('Pandoc '+lock['toolchain']['pandocMin']+' or newer is required: '+v)
 if args.mode=='full-tex':
  missing=[k if k!='asy' else 'asymptote (asy)' for k in ['latexmk','biber','asy','pdflatex','gs','pandoc'] if not tools[k]]
  if missing:raise RuntimeError(show_errors(missing))
  if args.pdf or args.asy_dir:raise RuntimeError('full-tex mode explicitly forbids prebuilt PDF and figure inputs')
 else:
  if not pandoc:raise RuntimeError('hybrid-source requires a local Pandoc binary; pass --pandoc PATH')
  if not tools['pdflatex'] and os.name=='nt' and shutil.which('wsl.exe'):
   try:
    if subprocess.run(['wsl.exe','-d',args.wsl_distribution,'--','which','pdflatex'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10).returncode==0:tools['pdflatex']='wsl:pdflatex'
   except (OSError,subprocess.TimeoutExpired):pass
  if not tools['pdflatex'] and not tools['tectonic']:raise RuntimeError('hybrid-source requires an actual local TeX fragment compiler; pass --pdflatex or --tectonic')
  if not args.pdf or not args.asy_dir:raise RuntimeError('hybrid-source requires explicit --pdf and --asy-dir verified pinned author inputs')
  pdf=Path(args.pdf).resolve()
  if not pdf.is_file():raise RuntimeError('Author PDF missing: '+str(pdf))
  if sha(pdf)!=lock['authorPdf']['sha256'] and not args.dry_run:raise RuntimeError('Author PDF differs from pinned official PDF SHA-256')
  if not Path(args.asy_dir).is_dir():raise RuntimeError('Verified author Asymptote PDF directory missing')
 return tools
def generated_hashes(site):
 return hashes(site,skip=lambda p:p in {'edition/data/pipeline-manifest.json'} or p.startswith('downloads/'))
def diff_sites(old,new):
 def catalog(s):
  f=s/'catalog.json';return load(f) if f.is_file() else {}
 a,b=catalog(old),catalog(new);aa={x['n']:x for x in a.get('chapters',[])};bb={x['n']:x for x in b.get('chapters',[])}
 changed=[{'chapter':k,'before':[aa[k].get('start'),aa[k].get('end')],'after':[bb[k].get('start'),bb[k].get('end')]} for k in sorted(aa.keys()&bb.keys()) if any(aa[k].get(x)!=bb[k].get(x) for x in ('start','end','title'))]
 sections=[]
 for k in sorted(aa.keys()&bb.keys()):
  old_sections=aa[k].get('sections',[]);new_sections=bb[k].get('sections',[])
  for i in range(max(len(old_sections),len(new_sections))):
   left=old_sections[i] if i<len(old_sections) else None
   right=new_sections[i] if i<len(new_sections) else None
   if left!=right:sections.append(dict(module=k,index=i,before=left,after=right))
 def graph(s):
  f=s/'edition/data/graph-deep.json';return load(f) if f.is_file() else {}
 ag,bg=graph(old),graph(new);an=set(ag.get('statements',{}));bn=set(bg.get('statements',{}));ae={(e.get('from'),e.get('to'),e.get('provenance')) for e in ag.get('edges',[])};be={(e.get('from'),e.get('to'),e.get('provenance')) for e in bg.get('edges',[])}
 def changes(fields):
  result=[]
  for key in sorted(an&bn):
   left={f:ag['statements'][key].get(f) for f in fields}
   right={f:bg['statements'][key].get(f) for f in fields}
   if left!=right:result.append(dict(id=key,before=left,after=right))
  return result
 def bib(s):
  f=s/'edition/data/sources.json';return {x.get('id') for k in ['authorReferences','imageAttributions','communityCompanions','inlineExternalUrls'] for x in load(f).get(k,[])} if f.is_file() else set()
 a_bib,b_bib=bib(old),bib(new)
 oldh,newh=generated_hashes(old),generated_hashes(new);changed_files=sorted(k for k in oldh.keys()&newh.keys() if oldh[k]!=newh[k])
 review={'changedSections':sections,
         'changedStatementNumbers':changes(('kind','label','number')),
         'changedStatementAnchors':changes(('chapterSlug','anchorId','domId')),
         'changedLabBindings':changes(('labIds',)),
         'aliasesChanged':ag.get('aliases')!=bg.get('aliases'),
         'starterTrailsChanged':ag.get('starterTrails')!=bg.get('starterTrails'),
         'changedLabAssets':sorted(k for k in oldh.keys()|newh.keys() if (k.startswith('edition/labs/') or k=='edition/labs.js') and oldh.get(k)!=newh.get(k))}
 return {**review,'addedChapters':sorted(bb.keys()-aa.keys()),'removedChapters':sorted(aa.keys()-bb.keys()),'changedChapterPagesOrTitles':changed,'statementIdsAdded':sorted(bn-an),'statementIdsRemoved':sorted(an-bn),'edgesAdded':len(be-ae),'edgesRemoved':len(ae-be),'sourceIdsAdded':sorted(b_bib-a_bib),'sourceIdsRemoved':sorted(a_bib-b_bib),'changedArtifacts':changed_files,'addedArtifacts':sorted(newh.keys()-oldh.keys()),'removedArtifacts':sorted(oldh.keys()-newh.keys())}
def stage_manifest(stage,manifest):
 dump(stage/'pipeline-manifest.json',manifest);dump(stage/'site/edition/data/pipeline-manifest.json',manifest)
def publish(stage):
 source=stage/'site';target=ROOT/'site';publish_copy=CACHE/'publish-copy'/str(time.time_ns());publish_copy.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(source,publish_copy);backup=CACHE/'previous-sites'/('site-'+str(time.time_ns()));backup.parent.mkdir(parents=True,exist_ok=True)
 # No site mutation before every gate passes. Preserve previous exact tree and restore if second rename fails.
 os.replace(target,backup)
 try:os.replace(publish_copy,target)
 except BaseException:
  os.replace(backup,target);raise
 print('Published local site. Previous local release retained at',backup)
def candidate_inputs(args, source_hash, stage):
 """Freeze an independently reviewed candidate manifest for offline S1."""
 path=getattr(args,'candidate_asy_lock',None)
 if not path:return None
 if not args.dry_run or args.mode!='hybrid-source' or not args.commit:
  raise RuntimeError('--candidate-asy-lock requires update --dry-run --mode hybrid-source --commit SHA')
 data=load(path)
 for key,value in [('upstreamCommit',args.commit),('sourceTreeSha256',source_hash),('bookPdfSha256',sha(Path(args.pdf)))]:
  if data.get(key)!=value:raise RuntimeError('Candidate lock mismatch: '+key)
 if not data.get('officialLastModified') or not data.get('bookVersion'):
  raise RuntimeError('Candidate lock missing author PDF metadata')
 dump(stage/'candidate-asy-lock.json',data)
 return data

def build(args):
 lock=load(LOCK);started=time.perf_counter()
 tools=preflight(args,lock)
 stamp=time.time_ns()
 stage=Path(args.stage).resolve() if args.stage else CACHE/'staging'/'current'
 if not args.stage:CACHE.mkdir(exist_ok=True)
 if stage.is_dir():
  mf=stage/'pipeline-manifest.json'
  if args.incremental and not args.dry_run and mf.is_file():
   old=load(mf);input_path=Path(args.upstream).resolve()
   # Recompute exact input fingerprint; never trust declared identity alone.
   with tempfile.TemporaryDirectory(dir=CACHE if CACHE.exists() else None) as td:
    tmp=Path(td);_,_,h=source_snapshot(args,tmp,lock)
   toolset={k:version(v,args.wsl_distribution) for k,v in tools.items()}
   unchanged=old.get('sourceTreeSha256')==h and old.get('buildMode')==args.mode and old.get('appFingerprint')==app_fingerprint(ROOT) and old.get('inputPdfSha256')==(sha(Path(args.pdf)) if args.pdf else None) and old.get('authorFiguresSha256')==(digest(hashes(Path(args.asy_dir)).items()) if args.asy_dir else None) and old.get('toolchain')==toolset
   if unchanged and not old.get('dryRun') and old.get('verified') and old.get('outputSha256')==generated_hashes(stage/'site'):
    # The package and public manifest are excluded from the output hash to avoid self-reference,
    # but independently validate them before returning a complete cached build.
    archive=stage/'site/downloads/napkin-atlas.zip';receipt=stage/'package-receipt.json'
    pmanifest=stage/'site/edition/data/pipeline-manifest.json'
    package_rebuilt=False
    if not pmanifest.is_file() or pmanifest.read_bytes()!=mf.read_bytes() or not receipt.is_file() or not archive.is_file() or load(receipt).get('sha256')!=sha(archive):
     pmanifest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(mf,pmanifest)
     subprocess.run([sys.executable,stage/'scripts/package.py'],cwd=stage,check=True)
     dump(receipt,{'sha256':sha(archive),'repaired':True});package_rebuilt=True
    report={'exactInputAndOutputCacheHit':True,'cacheHitPercent':100,'seconds':round(time.perf_counter()-started,3),'pandocHits':old.get('pandocSourceModules',100),'pandocMisses':0,'packageRebuilt':package_rebuilt}
    dump(stage/'incremental-proof.json',report);print(json.dumps(report));
    if not args.stage and old['outputSha256']!=generated_hashes(ROOT/'site'):publish(stage)
    return stage
  # Change builds into another sibling. Old staged output remains safe until new result passes.
  old_stage=stage;stage=stage.with_name(stage.name+'-next-'+str(stamp))
 else:old_stage=None
 copy_scaffold(stage);env=guard_env(stage);source,rows,source_hash=source_snapshot(args,stage,lock)
 cache=Path(args.cache).resolve() if args.cache else CACHE/'memo';cache.mkdir(parents=True,exist_ok=True)
 compiled=stage/'compiled';pending=stage/'pending';records=[];py=sys.executable
 sc=lambda n,*a:[py,str(stage/'scripts'/n),*map(str,a)]
 def stage_run(n,*cmd):return run_stage(stage,n,cmd,env,records)
 computed_commit=args.commit or lock['commit']
 common=['--source',source];src_args=['--mode',args.mode,*common,'--work',compiled,'--jobs',args.jobs,'--asy-cache',cache/'asy']
 if args.mode=='hybrid-source':src_args.extend(['--pdf',Path(args.pdf).resolve(),'--asy-dir',Path(args.asy_dir).resolve()])
 for k in ('latexmk','biber','asy','pdflatex','gs'):
  if tools[k] and not str(tools[k]).startswith('wsl:'):src_args.extend(['--'+k,tools[k]])
 metadata={'dryRun':args.dry_run,'upstreamCommit':computed_commit,'bookVersion':lock['bookVersion'],'buildMode':args.mode,'networkUsed':False,'networkEnforcement':'Python child sockets denied; standalone local TeX/Pandoc commands only; builder compose uses network_mode:none','sourceTreeSha256':source_hash,'sourceFiles':len(rows),'sourceFileHashes':rows,'appFingerprint':app_fingerprint(ROOT),'inputPdfSha256':sha(Path(args.pdf)) if args.pdf else None,'authorFiguresSha256':digest(hashes(Path(args.asy_dir)).items()) if args.asy_dir else None,'toolchain':{k:version(v,args.wsl_distribution) for k,v in tools.items()},'stages':records,'verified':False}
 try:
  candidate=candidate_inputs(args,source_hash,stage)
  if args.dry_run and args.mode=='hybrid-source':
   metadata['hybridReview']='candidate-lock' if candidate else ('pinned-control' if source_hash!=lock['sourceTree']['sha256'] else 'pinned')
  if candidate:
   src_args.extend(['--author-asy-lock',stage/'candidate-asy-lock.json'])
   metadata['bookVersion']=candidate['bookVersion']
  stage_run('S1-compile-pdf-and-asy',sc('source_compile.py',*src_args))
  catalog_args=['--pdf',compiled/'Napkin.pdf',*common,'--upstream-commit',computed_commit]
  if (ROOT/'site/catalog.json').is_file():catalog_args.extend(['--baseline-site',ROOT/'site'])
  if (compiled/'Napkin.toc').is_file():catalog_args.extend(['--toc',compiled/'Napkin.toc'])
  if args.mode=='hybrid-source':catalog_args.extend(['--official-last-modified',candidate['officialLastModified'] if candidate else lock['authorPdf']['lastModified']])
  if args.dry_run:catalog_args.append('--allow-page-migration')
  stage_run('S2-catalog',sc('build_catalog.py',*catalog_args))
  cp=stage/'site/catalog.json';ca=load(cp)
  if candidate and ca['edition']!=candidate['bookVersion']:raise RuntimeError('Candidate PDF edition mismatch')
  metadata['pageAddressAudit']={k:ca[k] for k in ('baselineValidation','legacyAddressChanges','legacyPageMismatchDetails','legacyPagesVerified') if k in ca}
  stage_run('S3-pandoc',sc('build_semantic.py',*common,'--pandoc',tools['pandoc'],'--figures',compiled/'figures','--cache',cache/'chapters','--workers',str(args.jobs)))
  report=load(stage/'site/semantic/report.json')
  metadata['pandocCache']=report.get('pandocCache',{});metadata['pandocSourceModules']=len(report.get('chapters',[]))
  rp=['--source',source,'--work',pending,'--cache',cache/'tex','--jobs',str(args.jobs)]
  compile_args=[]
  if tools['pdflatex'] and str(tools['pdflatex']).startswith('wsl:'):compile_args.extend(['--wsl-distribution',args.wsl_distribution or 'Ubuntu','--pdflatex','pdflatex'])
  elif tools['pdflatex']:compile_args.extend(['--pdflatex',tools['pdflatex']])
  elif tools['tectonic']:compile_args.extend(['--tectonic',tools['tectonic']])
  stage_run('S4-source-fragment-vectors',sc('render_pending.py','prepare',*rp),sc('render_pending.py','compile',*rp,*compile_args),sc('render_pending.py','finish',*rp))
  stage_run('S5-supplements-and-reader',sc('build_supplements.py',*common,'--pandoc',tools['pandoc']),sc('finalize_semantic.py',*common),sc('reader_sources.py',source),sc('reader_prototypes.py',source,tools['pandoc']))
  stage_run('S5b-source-section-titles',sc('catalog_section_titles.py','--site',stage/'site','--audit',stage/'catalog-section-title-audit.json'))
  titles=load(stage/'catalog-section-title-audit.json');metadata['sourceSectionTitles']={k:v for k,v in titles.items() if k!='modules'}
  stage_run('S5c-embedded-source-figures',sc('build_embedded_pdf_figures.py','--source',source,'--site',stage/'site','--audit',stage/'embedded-pdf-figure-audit.json'))
  embedded=load(stage/'embedded-pdf-figure-audit.json');metadata['embeddedPdfFigures']={k:v for k,v in embedded.items() if k!='figures'}
  deep_args=['--upstream',source]
  if (compiled/'Napkin.bbl').is_file():deep_args.extend(['--bbl',compiled/'Napkin.bbl'])
  else:deep_args.extend(['--bibliography-pdf',stage/'site/books/ch-391.pdf'])
  stage_run('S6-graphs-and-panorama',sc('build_atlas_graph.py',source),sc('build_deep_graph.py',*deep_args),sc('build_panorama_layout.py','--site',stage/'site'))
  stage_run('S7-indexes-and-routes',sc('edition_index.py'),sc('edition_routes.py'))
  report=load(compiled/'source-compile.json')
  # Keep local executable paths and commands in local logs, never publish workstation paths.
  metadata['sourceCompilation']={k:v for k,v in report.items() if k not in ('commands','tools','error')}
  metadata['sourceCompilation']['toolVersions']={k:v.get('version') for k,v in report.get('tools',{}).items()}
  metadata['artifactOrigins']={'pdfOrigin':'review_candidate_author_pdf' if candidate else 'pinned_author_official_pdf' if args.mode=='hybrid-source' else 'compiled_locally_latexmk','asymptoteOrigin':'verified_author_matching_pdfs' if args.mode=='hybrid-source' else 'compiled_locally_asy','semanticOrigin':'compiled_locally_pandoc','pendingTexOrigin':'compiled_locally_pdflatex' if tools['pdflatex'] else 'compiled_locally_tectonic','graphsOrigin':'compiled_locally_from_verified_source_fragments'}
  # Every gate runs against the staged content, not the currently checked-in site.
  if args.dry_run:
   ok=run_stage(stage,'S8-audit', [sc('check.py'),sc('check_semantic.py'),sc('check_deep_graph.py','--upstream',source)],env,records,allow_failure=True)
  else:
   stage_run('S8-audit',sc('check.py'),sc('check_semantic.py'),sc('check_deep_graph.py','--upstream',source))
   ok=True
  audit=load(stage/'site/edition/data/graph-deep-audit.json');pan=load(stage/'site/edition/data/panorama-audit.json')
  if not args.dry_run:
   expected=lock['expected'];catalog=load(stage/'site/catalog.json')
   for k,v in [('physicalPages',expected['physicalPages']),('numberedChapters',expected['numberedChapters'])]:
    if catalog[k]!=v:raise RuntimeError(f'Pinned page/address parity failed: {k}')
   if len(catalog['chapters'])!=expected['modules']:raise RuntimeError('Pinned module count mismatch')
   for k,v in [('primaryStatementNodes',expected['primaryStatements']),('attachedProofAndAnswerBlocks',expected['attachedBlocks']),('totalResolvedLinkOccurrences',expected['resolvedLinkOccurrences']),('authorReferences',expected['authorReferences'])]:
    if audit[k]!=v:raise RuntimeError(f'Pinned source audit mismatch {k}: {audit[k]} vs {v}')
   if pan['statementNodes']!=expected['primaryStatements']:raise RuntimeError('Panorama primary statement count mismatch')
   for key in ('chapterPlateOverlaps','statementNodeOverlaps','domainCorridorConflicts','territoryOverlaps','territoryLabelOverlaps'):
    if pan.get(key)!=0:raise RuntimeError('Panorama geometry audit failed: '+key)
  if not args.dry_run and (ROOT/'site/catalog.json').is_file() and load(ROOT/'site/catalog.json').get('upstreamCommit')==computed_commit and (ROOT/'site/edition/data/graph-deep.json').is_file() and (ROOT/'site/edition/reader-source').is_dir():
   stage_run('S8b-source-identity-parity',sc('source_parity.py',ROOT/'site',stage/'site','--output',stage/'source-parity.json','--strict'),sc('verify_semantic_equivalence.py','--baseline-site',ROOT/'site','--candidate-site',stage/'site','--out',stage/'semantic-source-equivalence.json'))
   ident=load(stage/'source-parity.json');sem=load(stage/'semantic-source-equivalence.json')
   metadata['sourceIdentityParity']={k:v for k,v in ident.items() if k not in ('nativeMathMLByChapter','normalizedTextByChapter')}
   metadata['semanticSourceEquivalence']={k:v for k,v in sem.items() if k!='modules'}
  metadata['verified']=bool(ok);metadata['graphAudit']=audit;metadata['panoramaAudit']=pan
 except Exception as err:
  metadata['failure']=str(err);metadata['seconds']=round(time.perf_counter()-started,3);stage_manifest(stage,metadata)
  if not args.dry_run:raise
 metadata['seconds']=round(time.perf_counter()-started,3)
 metadata['outputSha256']=generated_hashes(stage/'site')
 stage_manifest(stage,metadata)
 if args.dry_run:
  return stage
 if not metadata['verified']:raise RuntimeError('Source build failed; original site preserved')
 stage_run('S9-package',sc('package.py'))
 # Packaging receipt is outside site so the ZIP contains the exact published manifest.
 dump(stage/'package-receipt.json',{'seconds':records[-1]['seconds'],'sha256':sha(stage/'site/downloads/napkin-atlas.zip')})
 if old_stage:
  backup=old_stage.with_name(old_stage.name+'-previous-'+str(stamp));os.replace(old_stage,backup)
  try:os.replace(stage,old_stage);stage=old_stage
  except BaseException:os.replace(backup,old_stage);raise
 if args.stage is None:
  publish(stage)
 print('Verified staged build:',stage)
 return stage
def update(args):
 args.dry_run=True
 if not args.stage:args.stage=str(CACHE/'updates'/str(time.time_ns()))
 before=generated_hashes(ROOT/'site');stage=build(args)
 manifest=load(stage/'pipeline-manifest.json');base_lock=load(LOCK);old=manifest.get('sourceFileHashes',{})
 # Compare candidate source against the known pinned source snapshot if available.
 base_files={}
 baseline=args.baseline_upstream
 if baseline:base_files=hashes(Path(baseline))
 elif (CACHE/'pinned-file-hashes.json').is_file():base_files=load(CACHE/'pinned-file-hashes.json')
 changes={'added':sorted(old.keys()-base_files.keys()),'removed':sorted(base_files.keys()-old.keys()),'changed':sorted(k for k in old.keys()&base_files.keys() if old[k]!=base_files[k])} if base_files else {'baselineTreeSha256':base_lock['sourceTree']['sha256'],'candidateTreeSha256':manifest['sourceTreeSha256'],'perFileBaselineAvailable':False}
 out={'hybridReview':manifest.get('hybridReview'),'pageAddressAudit':manifest.get('pageAddressAudit'),'sourceChanges':changes,'candidateBuildVerified':manifest.get('verified',False),'failure':manifest.get('failure'),'pandocCache':manifest.get('pandocCache',{}),'outputDiff':diff_sites(ROOT/'site',stage/'site'),'publishedSiteUnchanged':before==generated_hashes(ROOT/'site'),'stages':manifest['stages']};
 if args.baseline_stage:out['baselineBuildDiff']=diff_sites(Path(args.baseline_stage).resolve()/'site',stage/'site')
 if not out['publishedSiteUnchanged']:raise RuntimeError('Live working site changed during dry-run')
 dump(stage/'update-diff.json',out)
 lines=['# Napkin upstream update — dry run','',f'Candidate source: {manifest["sourceTreeSha256"]}',f'Build verification passed: {out["candidateBuildVerified"]}',f'Existing site unchanged: {out["publishedSiteUnchanged"]}','', '## Changed source files']
 if out['hybridReview']:
  lines[3:3]=['Hybrid inputs: '+out['hybridReview']]
  if out['hybridReview']=='pinned-control':
   lines[4:4]=['Parser control only. The baseline PDF cannot verify candidate pagination or PDF links.']
 if out['pageAddressAudit']:
  audit=out['pageAddressAudit']
  lines[3:3]=[f"Physical page mismatches against baseline: {len(audit.get('legacyPageMismatchDetails',[]))}"]
 for k,v in changes.items():lines.append(f'- {k}: {", ".join(v) if isinstance(v,list) else v}')
 lines += ['','## Output differences against existing working site']
 for k,v in out['outputDiff'].items():lines.append(f'- {k}: {len(v)} entries' if isinstance(v,list) and len(v)>25 else f'- {k}: {v}')
 if 'baselineBuildDiff' in out:
  lines+=['','## Output differences against explicitly selected baseline build']
  for k,v in out['baselineBuildDiff'].items():lines.append(f'- {k}: {len(v)} entries' if isinstance(v,list) and len(v)>25 else f'- {k}: {v}')
 if out['failure']:lines+=['','## Blocker',str(out['failure'])]
 (stage/'update-diff-report.md').write_text('\n'.join(lines)+'\n',encoding='utf8');print(stage/'update-diff-report.md');return stage
def verify(args):
 stage=Path(args.stage).resolve() if args.stage else ROOT;records=[];env=guard_env(stage);py=sys.executable
 cmds=[[py,stage/'scripts/check.py'],[py,stage/'scripts/check_semantic.py'],[py,stage/'scripts/catalog_section_titles.py','--site',stage/'site','--check'],[py,stage/'scripts/check_deep_graph.py']]
 if args.upstream:
  source=Path(args.upstream).resolve();cmds[-1]+=['--upstream',source]
  cmds.append([py,stage/'scripts/build_embedded_pdf_figures.py','--source',source,'--site',stage/'site','--check'])
 run_stage(stage,'verify-core',cmds,env,records)
 pan=load(stage/'site/edition/data/panorama-audit.json')
 for k in ('chapterPlateOverlaps','statementNodeOverlaps','domainCorridorConflicts','territoryOverlaps','territoryLabelOverlaps'):
  if pan.get(k)!=0:raise RuntimeError(k+' not zero')
 if pan.get('statementNodes')!=load(LOCK)['expected']['primaryStatements']:raise RuntimeError('Panorama statement count mismatch')
 if args.with_browser:
  run_stage(stage,'verify-browser',[[py,stage/'scripts/connected_migration.py'],[py,stage/'scripts/connected_integration.py'],[py,stage/'scripts/hci_shell_smoke.py'],[py,stage/'scripts/verify_panorama.py']],env,records)
 print('Site verification passed')
def package(args):
 stage=Path(args.stage).resolve() if args.stage else ROOT
 subprocess.run([sys.executable,stage/'scripts/package.py'],cwd=stage,check=True)
 with zipfile.ZipFile(stage/'site/downloads/napkin-atlas.zip') as z:
  if z.testzip() is not None:raise RuntimeError('Corrupt portable ZIP')
  print('Portable ZIP verified:',len(z.namelist()),'members')
def common(p):
 p.add_argument('--upstream',required=True,type=Path);p.add_argument('--commit');p.add_argument('--mode',choices=['full-tex','hybrid-source'],default='full-tex')
 p.add_argument('--pdf','--prebuilt-pdf',dest='pdf',type=Path);p.add_argument('--asy-dir',type=Path);p.add_argument('--stage',type=Path)
 p.add_argument('--wsl-distribution',default='Ubuntu',help='WSL distribution used by the hybrid standalone TeX compiler');p.add_argument('--cache',type=Path);p.add_argument('--incremental',action='store_true');p.add_argument('--jobs',type=int,default=1)
 for k in ['pandoc','latexmk','biber','asy','pdflatex','gs','tectonic']:p.add_argument('--'+k)
def main():
 ap=argparse.ArgumentParser(description=__doc__);sub=ap.add_subparsers(dest='command',required=True)
 b=sub.add_parser('build');common(b);b.set_defaults(dry_run=False)
 u=sub.add_parser('update');common(u);u.add_argument('--dry-run',action='store_true',required=True);u.add_argument('--candidate-asy-lock',type=Path,help='Reviewed candidate figure lock bound to source tree, commit and author PDF (hybrid dry-run only)');u.add_argument('--baseline-upstream',type=Path);u.add_argument('--baseline-stage',type=Path,help='Optional previously built stage for a second output diff independent of the deployed edition')
 v=sub.add_parser('verify');v.add_argument('--stage',type=Path);v.add_argument('--upstream',type=Path);v.add_argument('--with-browser',action='store_true')
 p=sub.add_parser('package');p.add_argument('--stage',type=Path)
 a=ap.parse_args()
 if hasattr(a,'jobs') and a.jobs<1:ap.error('--jobs must be positive')
 try:
  if a.command=='build':
   result=build(a);m=load(result/'pipeline-manifest.json')
   if m.get('sourceTreeSha256')==load(LOCK)['sourceTree']['sha256']:dump(CACHE/'pinned-file-hashes.json',m['sourceFileHashes'])
  elif a.command=='update':update(a)
  elif a.command=='verify':verify(a)
  else:package(a)
 except (Exception,KeyboardInterrupt) as e:
  print('Napkin pipeline:',e,file=sys.stderr);return 1
 return 0
if __name__=='__main__':raise SystemExit(main())
