"""Explicit ONLINE acquisition (never called by build). Fetch pinned author figure PDFs,
verify each local PyMuPDF SVG conversion against the audited published site, and freeze
per-input digests in an offline fixture manifest."""
import argparse, concurrent.futures, hashlib, json, os, time, urllib.request
from pathlib import Path
import fitz
from source_compile import asy_jobs

def sha(b):return hashlib.sha256(b).hexdigest()
def read(path):return path.read_bytes()
def atomic(path,data):
 tmp=path.with_name(path.name+'.tmp');tmp.write_bytes(data);os.replace(tmp,path)
def canon(svg):return svg.replace(b'\r\n',b'\n')
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--published-site',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--book-pdf',type=Path,required=True);p.add_argument('--jobs',type=int,default=4);p.add_argument('--candidate-commit');p.add_argument('--candidate-pdf-sha256');p.add_argument('--candidate-last-modified')
 a=p.parse_args()
 root=a.published_site.resolve();catalog=json.loads((root/'catalog.json').read_text(encoding='utf8'));bookhash=sha(read(a.book_pdf))
 candidate=any(x is not None for x in (a.candidate_commit,a.candidate_pdf_sha256,a.candidate_last_modified))
 if candidate:
  import re
  from napkin_pipeline import hashes,digest
  if not re.fullmatch('[0-9a-f]{40}',a.candidate_commit or '') or not a.candidate_last_modified or a.candidate_pdf_sha256!=bookhash:
   p.error('Candidate requires full commit, matching PDF SHA-256 and Last-Modified')
  tree=digest(hashes(a.upstream.resolve()).items())
  with fitz.open(a.book_pdf) as pdf:edition=re.search(r'v\d+\.\d+\.\d{8}',pdf[0].get_text()).group()
 elif bookhash!=catalog['sourceHash']:raise RuntimeError('Pinned author full PDF does not match the verified release')
 out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
 jobs=asy_jobs(a.upstream.resolve());base='https://napkin.evanchen.cc/figures/'
 def one(job):
  name,source_path,program=job;target=out/(name+'.pdf');published=root/'semantic'/'figures'/(name+'.svg');existing=read(published);url=base+name+'.pdf'
  def verify(b):
   with fitz.open(stream=b,filetype='pdf') as d:
    if len(d)!=1:raise ValueError('Expected a one-page figure PDF')
    actual=d[0].get_svg_image(text_as_path=True).encode('utf8')
   if canon(actual)!=canon(existing):raise ValueError('Actual figure SVG differs from the verified pinned release')
   return sha(b)
  try:
   if target.is_file():
    b=read(target);pdfhash=verify(b);state='validated existing input'
   else:
    for attempt in range(3):
     try:
      with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Napkin offline fixture acquisition'}),timeout=30) as r:b=r.read()
      pdfhash=verify(b);break
     except Exception:
      if attempt==2:raise
      time.sleep(attempt+1)
    atomic(target,b);state='acquired verified input'
   return dict(name=name,sourcePath=source_path,sourceSha256=sha(program.encode('utf8')),sha256=pdfhash,bytes=len(b),publishedSvgSha256=sha(existing),normalizedSvgSha256=sha(canon(existing)),originUrl=url,provenance='author_prebuilt_asy_pdf',status=state)
  except Exception as e:return dict(name=name,error=str(e))
 with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,a.jobs)) as pool:
  records=[]
  for row in pool.map(one,jobs):
   records.append(row)
   if 'error' in row or len(records)%20==0:print(f"{len(records)}/{len(jobs)} {row['name']} {row.get('error',row.get('status'))}",flush=True)
 failures=[x for x in records if 'error' in x]
 manifest={'upstreamCommit':catalog['upstreamCommit'],'bookVersion':catalog['edition'],'bookPdfSha256':bookhash,'figureFixtureProvenance':'explicit_author_prebuilt_asy_pdfs','figures':[r for r in records if 'error' not in r],'failures':failures,'pymupdfVersion':fitz.__version__}
 if candidate:
  manifest.update(upstreamCommit=a.candidate_commit,bookVersion=edition,sourceTreeSha256=tree,officialLastModified=a.candidate_last_modified)
 if not candidate:
  from napkin_pipeline import hashes,digest
  manifest.update(sourceTreeSha256=digest(hashes(a.upstream.resolve()).items()),officialLastModified=catalog['officialLastModified'])
 atomic(out/'manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf8'))
 if candidate and not failures:
  lock=dict(manifest,figures=[{k:v for k,v in r.items() if k!='status'} for r in records])
  atomic(out/'candidate-lock.json',json.dumps(lock,ensure_ascii=False,indent=2).encode('utf8'))
 print(f'{len(records)-len(failures)}/{len(records)} exact author PDF fixtures validated; {len(failures)} failure(s)')
 if failures:raise SystemExit(1)
if __name__=='__main__':main()
