"""Real Chromium V5 Stage 2 glossary labels, problem status values and SW vocabulary cache."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import argparse,functools,threading,http.server,importlib.util,os,json,re
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--site-root',type=Path,default=ROOT);p.add_argument('--output',type=Path,required=True);a=p.parse_args();site=a.site_root/'site';out=a.output;out.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('serve',a.site_root/'serve.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class H(mod.Handler):
 request_queue_size=128
 def log_message(self,*args):pass
 def copyfile(self,x,y):
  try:super().copyfile(x,y)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(site)));threading.Thread(target=srv.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{srv.server_port}'
report=[]
def ready(pg):pg.wait_for_function('window.napkinReady===true');pg.wait_for_selector('#edition-view > *')
def go(pg,url):pg.goto(base+url,wait_until='domcontentloaded');ready(pg)
def snap(pg,id):
 pg.screenshot(path=out/(id+'.png'),animations='disabled');(out/(id+'.html')).write_text(pg.content(),encoding='utf8')
def observe(pg):
 d={'pageErrors':[],'consoleErrors':[],'httpErrors':[],'external':[]}
 pg.on('pageerror',lambda e:d['pageErrors'].append(str(e)));pg.on('console',lambda e:d['consoleErrors'].append(e.text) if e.type=='error' else None);pg.on('response',lambda r:d['httpErrors'].append([r.status,r.url]) if r.status>=400 else None);pg.on('request',lambda r:d['external'].append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base) else None);return d
def create(browser,w,h,theme,sw='block'):
 ctx=browser.new_context(viewport={'width':w,'height':h},is_mobile=w<768,has_touch=w<768,service_workers=sw)
 ctx.add_init_script('localStorage.setItem("napkin-edition-theme",'+json.dumps(theme)+')');pg=ctx.new_page();pg.set_default_timeout(20000);return ctx,pg,observe(pg)
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
  for w,h,theme in [(1280,800,'paper'),(820,1180,'sepia'),(375,812,'ink')]:
   tag=f'{w}-{theme}';ctx,pg,obs=create(b,w,h,theme)
   go(pg,'/glossary/');query=pg.get_by_role('searchbox',name='Find a word or notation')
   for term in ['subset','proper subset','power set','union','intersection','injective','surjective','bijective','pre-image']:
    query.fill(term);links=pg.locator('.glossary-row[href*="/read/terminology-on-sets-and-functions"]')
    expect(links.first).to_be_visible()
    assert all(x=='Appendix E \u00b7 Vocabulary' for x in links.locator('small').all_text_contents()),links.locator('small').all_text_contents()
    if term=='subset':snap(pg,'glossary-appendix-e-'+tag)
   assert not re.search(r'Ch\. (?:10[0-9]|2[0-9]{2}|3[0-9]{2})',pg.locator('.library-page').inner_text())
   go(pg,'/problems/');status=pg.get_by_role('combobox',name='Status',exact=True);first=pg.locator('.problem-row-status').first
   expected=[['untried','Untried'],['attempted','Attempted'],['solved','Solved'],['review','Review']]
   opts=lambda loc:loc.locator('option').evaluate_all('(els)=>els.map(e=>[e.value,e.textContent])')
   assert opts(status)==[['','Any status']]+expected,opts(status)
   assert opts(first)==expected,opts(first)
   first.select_option('attempted');pg.wait_for_function("""async()=>{let r=indexedDB.open('napkin_workspace_v1',2),d=await new Promise(a=>r.onsuccess=()=>a(r.result)),q=d.transaction('problemStates').objectStore('problemStates').getAll(),rows=await new Promise(a=>q.onsuccess=()=>a(q.result));d.close();return rows.some(x=>x.status==='attempted')}""")
   snap(pg,'problem-status-'+tag);assert pg.evaluate('document.documentElement.scrollWidth')<=w;assert not any(obs.values()),obs
   report.append({'viewport':[w,h],'theme':theme,'appendixVocabularyTerms':9,'properShortLabel':True,'statusOptions':expected,'statusValuePersisted':True,'errors':obs});ctx.close()
  # Prove the vocabulary file is warmed by SW activation, BEFORE Reader is opened.
  ctx,pg,obs=create(b,1280,800,'paper','allow');go(pg,'/');pg.wait_for_function('navigator.serviceWorker.controller!==null',timeout=40000)
  pg.wait_for_function("""async()=>{let c=await caches.match('/edition/reader-source/vocabulary.json');return !!c && c.ok && Object.keys(await c.clone().json()).length>0}""",timeout=40000)
  vocab=pg.evaluate("""async()=>Object.keys(await (await caches.match('/edition/reader-source/vocabulary.json')).json()).length""")
  go(pg,'/read/ch-01-groups');pg.locator('.nr-reading').wait_for();links=pg.locator('.nr-vocab').count();assert links>0,links
  pg.wait_for_function("async()=>!!(await caches.match('/semantic/ch-1.fragment.html'))",timeout=30000)
  srv.shutdown();srv.server_close();ctx.set_offline(True);pg.reload(wait_until='domcontentloaded',timeout=40000);ready(pg);pg.locator('.nr-reading').wait_for();offlineLinks=pg.locator('.nr-vocab').count();assert offlineLinks==links,(links,offlineLinks)
  snap(pg,'offline-vocab-reader');assert not obs['pageErrors'] and not obs['external'],obs
  report.append({'cachedAtFreshHomeBeforeReader':True,'vocabTerms':vocab,'onlineVocabLinks':links,'offlineVocabLinks':offlineLinks,'actualOfflineReader':True,'errors':obs});ctx.close();b.close()
finally:
 try:srv.shutdown();srv.server_close()
 except Exception:pass
 (out/'study-stage2.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
assert len(report)==4
print('Stage2 study exact 3 viewports + fresh offline vocabulary cache PASS',flush=True)
