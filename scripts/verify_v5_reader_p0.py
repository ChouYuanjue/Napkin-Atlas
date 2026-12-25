"""Actual modern Reader P0 regression: visible header, clean math/citations, no relative image requests."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os, json, re, argparse, functools, http.server, importlib.util, threading
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'.test-tmp/v5-reader-p0');p.add_argument('--all-themes',action='store_true');a=p.parse_args()
out=a.output;out.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('serve',ROOT/'serve.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class H(m.Handler):
 def log_message(self,*args):pass
 def copyfile(self,x,y):
  try:super().copyfile(x,y)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(ROOT/'site')));threading.Thread(target=srv.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{srv.server_port}'
catalog=json.loads((ROOT/'site/catalog.json').read_text(encoding='utf8'));routes={int(c['n']):c for c in catalog['chapters']}
def route(n):
 c=routes[n];title=c['title'];import unicodedata
 s=unicodedata.normalize('NFKD',title).encode('ascii','ignore').decode().lower();s=re.sub('[^a-z0-9]+','-',s).strip('-')
 # Exact routes are generated from the book identity, use actual directory.
 files=list((ROOT/'site/read').glob('ch-'+str(n).zfill(2)+'-*')) if n<100 else list((ROOT/'site/read').glob(s))
 if n==102:return '/read/advice-for-the-reader'
 if n==391:return '/read/bibliography'
 assert len(files)==1,(n,files)
 return '/read/'+files[0].name
report=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
 def visit(u,width,height,theme,tag):
  ctx=b.new_context(viewport={'width':width,'height':height},has_touch=width<768,is_mobile=width<768,service_workers='block')
  ctx.add_init_script('localStorage.setItem("napkin-edition-theme",'+json.dumps(theme)+')');page=ctx.new_page();errors=[];off=[];con=[];http=[]
  page.on('pageerror',lambda e:errors.append(str(e)));page.on('console',lambda e:con.append(e.text) if e.type=='error' else None);page.on('response',lambda r:http.append([r.status,r.url]) if r.status>=400 else None);page.on('request',lambda r:off.append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base) else None)
  page.goto(base+u,wait_until='domcontentloaded');page.wait_for_function('window.napkinReady===true');page.locator('h1.nr-title').wait_for();page.evaluate('document.fonts.ready');page.wait_for_timeout(120)
  shape=page.evaluate("""()=>{const h=document.querySelector('h1.nr-title'),r=h.getBoundingClientRect(),head=document.querySelector('#edition-header').getBoundingClientRect(),chrome=document.querySelector('.nr-reader-chrome').getBoundingClientRect();const visible=n=>{let c=n.cloneNode(true);c.querySelectorAll('annotation,annotation-xml,script,style').forEach(e=>e.remove());return c.textContent};return {top:r.top,headBottom:head.bottom,chromeBottom:chrome.bottom,scrollWidth:document.documentElement.scrollWidth,headingTexts:[...document.querySelectorAll('.statement-heading')].map(visible),citationTexts:[...document.querySelectorAll('[id^=citation-] > strong')].map(e=>e.innerText),bodyText:visible(document.querySelector('.nr-reading')),doubleBakedArrows:[...document.querySelectorAll('a.nr-external')].filter(a=>a.textContent.trim().endsWith('↗')).length}}""")
  shape.pop('bodyText',None)
  page.screenshot(path=out/f'{tag}.png')
  rec={'route':u,'viewport':[width,height],'theme':theme,'titleTop':shape['top'],'headerBottom':shape['headBottom'],'chromeBottom':shape['chromeBottom'],'width':shape['scrollWidth'],'httpErrors':http,'consoleErrors':con,'pageErrors':errors,'offsite':off,'headingTexts':shape['headingTexts'],'citationTexts':shape['citationTexts'],'doubleArrowLinks':shape['doubleBakedArrows']};report.append(rec)
  ctx.close();return rec
 for width,height in [(1280,800),(820,1180),(375,812)]:
  for theme in (['paper','sepia','ink'] if a.all_themes else ['paper']):
   for n in [1,102,391]:
    rec=visit(route(n)+'/',width,height,theme,f'entry-{n}-{width}-{theme}')
    assert rec['titleTop']>=max(rec['headerBottom'],rec['chromeBottom'])-1,rec
    assert rec['width']<=width,rec
    assert not any(rec[k] for k in ('httpErrors','consoleErrors','pageErrors','offsite')),rec
    assert rec['doubleArrowLinks']==0,rec
    assert not any(re.search(r'\\(mathbb|cong|forall|exists|implies|mathop|mathrm|star|text\{)',h) for h in rec['headingTexts']),rec
    if n==391:
     assert '[Ga14]' in rec['citationTexts'] and all(not x.startswith(('ref:','img:')) for x in rec['citationTexts']),rec
 if a.all_themes:
  for n in [102,28,31,36,44,64,65,88,90]:
   for suffix in ['','/']:
    rec=visit(route(n)+suffix,1280,800,'paper',f'images-{n}-'+('slash' if suffix else 'noslash'))
    assert not any(rec[k] for k in ('httpErrors','consoleErrors','pageErrors','offsite')),rec
 b.close()
srv.shutdown()
(out/'reader-p0.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('P0 Reader actual',len(report),'views passed')
