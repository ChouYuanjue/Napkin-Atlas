"""Fresh actual Chromium hard-load coverage of the complete public UI route inventory."""
import argparse,functools,http.server,importlib.util,json,os,threading,re,gzip
from pathlib import Path
from urllib.parse import urlsplit,urlunsplit
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];site=ROOT/'site'
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'.test-tmp/v5-route-gate');p.add_argument('--width',type=int,default=1280);a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True)
queries=['/?lens=panorama','/?lens=web','/?lens=web&new=1','/?lens=web&seed=prob:akizuki','/?lens=web&seed=ref:vakil','/?lens=web&seed=sec:example_spec_Zc60','/?pathTo=choose','/?view=atlas','/read/ch-01-groups/#def:group','/read/ch-04-rings-and-ideals/#prob:akizuki','/read/ch-84-affine-schemes-the-zariski-topology/#prob:artinian']
routes=sorted({'/' if f.parent==site else '/'+f.parent.relative_to(site).as_posix()+'/' for f in site.rglob('index.html')}|{'/'+f.name for f in site.glob('*.html') if f.name!='index.html'}|set(queries))
forms=[]
for u in routes:
 parts=urlsplit(u);forms.append(u)
 if parts.path!='/' and parts.path.endswith('/'):
  forms.append(urlunsplit(('', '',parts.path.rstrip('/'),parts.query,parts.fragment)))
assert len(routes)==166,(len(routes),routes)
spec=importlib.util.spec_from_file_location('serve',ROOT/'serve.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class H(m.Handler):
 def log_message(self,*a):pass
 def copyfile(self,s,d):
  try:super().copyfile(s,d)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
class TestHTTPServer(http.server.ThreadingHTTPServer):
 request_queue_size=128  # Permit Chromium's parallel asset sockets on the local test server.
srv=TestHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(site)));threading.Thread(target=srv.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{srv.server_port}'
records=[];failures=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
 for i,u in enumerate(forms):
  errs=[];off=[];console=[];http=[];failed=[];ctx=b.new_context(viewport={'width':a.width,'height':800 if a.width>=768 else 812},has_touch=a.width<768,is_mobile=a.width<768,service_workers='block')
  def guard(r):
   if r.request.url.startswith(('http:','https:')) and not r.request.url.startswith(base+'/'):off.append(r.request.url);r.abort()
   else:r.continue_()
  ctx.route('**/*',guard);pg=ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda e:console.append(e.text) if e.type=='error' else None);pg.on('response',lambda r:http.append([r.status,r.url]) if r.status>=400 else None);pg.on('requestfailed',lambda r:failed.append([r.url,r.failure]))
  error=None;status=None
  try:
   r=pg.goto(base+u,wait_until='domcontentloaded',timeout=30000);status=r.status if r else 0
   if pg.locator('#edition-root').count():
    pg.wait_for_function("window.napkinReady===true || !!document.querySelector('.error-panel')",timeout=20000)
    if pg.locator('.error-panel').count():raise RuntimeError(pg.locator('.error-panel').inner_text())
   pg.evaluate("Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,1000))])");pg.wait_for_timeout(180)
  except Exception as e:error=str(e)
  overflow=pg.evaluate("document.documentElement.scrollWidth>innerWidth") if error is None else None
  ui={}
  if error is None:
   ui=pg.evaluate(r"""()=>{const text=document.body.innerText||'';const internal=text.match(/\bCh\. (?:10[0-9]|2[0-9]{2}|3[0-9]{2})\b/g)||[];const citations=text.match(/\[(?:img|ref):[^\]\s]+\]/g)||[];const rawDoubleArrows=text.match(/\u2197\s*\u2197/g)||[];const duplicateArrowLinks=[...document.querySelectorAll('a.nr-external')].filter(a=>a.getClientRects().length>0 && /\u2197\s*$/.test(a.textContent.trim())).map(a=>a.getAttribute('href'));return {internalModuleNumberLabels:internal,literalBibTokens:citations,doubleArrows:rawDoubleArrows,duplicateExternalArrowLinks:duplicateArrowLinks}}""")
  rec={'route':u,'status':status,'url':pg.url,'error':error,'pageErrors':errs,'consoleErrors':console,'httpErrors':http,'offsite':off,'requestFailed':failed,'overflow':overflow,'visibleTextViolations':ui}
  bad=bool(error or status!=200 or errs or console or http or off or failed or overflow or any(ui.values()))
  # Legacy print desk has its own intentionally fixed desktop layout; the actual
  # legacy mobile PDF/return is in its dedicated real-browser regression.
  if bad:
   failures.append(rec);tag=f'fail-{i:03d}'
   try:
    pg.screenshot(path=out/(tag+'.png'))
    with gzip.open(out/(tag+'.html.gz'),'wt',encoding='utf8') as f:f.write(pg.content())
   except Exception:pass
  records.append(rec)
  with (out/'routes.jsonl').open('a',encoding='utf8') as f:f.write(json.dumps(rec,ensure_ascii=False)+'\n')
  ctx.close()
  if i%25==0:print(i+1,len(forms),'failures',len(failures),flush=True)
 b.close()
srv.shutdown();srv.server_close()
(out/'route-gate.json').write_text(json.dumps({'canonicalRoutes':len(routes),'actualHardLoads':len(forms),'viewportWidth':a.width,'zeroFailures':not failures,'failures':failures,'observed':records},ensure_ascii=False,indent=2),encoding='utf8')
print(len(routes),'canonical routes',len(forms),'hard loads',len(failures),'failures')
if failures:raise SystemExit(1)
