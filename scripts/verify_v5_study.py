"""Browser regression of Neon's study/library/settings/offline contracts.
Uses fresh synthetic profiles and the project's real origin handler.
"""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import os, json, re, argparse, functools, http.server, importlib.util, threading, zipfile, xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'.test-tmp/v5-study');p.add_argument('--all-themes',action='store_true');p.add_argument('--offline',action='store_true');p.add_argument('--offline-only',action='store_true');a=p.parse_args();a.offline=a.offline or a.offline_only
out=a.output;out.mkdir(parents=True,exist_ok=True)
spec=importlib.util.spec_from_file_location('serve',ROOT/'serve.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class H(mod.Handler):
 def log_message(self,*args):pass
 def copyfile(self,x,y):
  try:super().copyfile(x,y)
  except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(ROOT/'site')));threading.Thread(target=srv.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{srv.server_port}'
regex=re.compile(r'\\(mathbb|cong|forall|exists|implies|mathop|mathrm|star|text\{)')
report=[]
def snap(page,tag):
 page.screenshot(path=out/(tag+'.png'),animations='disabled')
 (out/(tag+'.html')).write_text(page.content(),encoding='utf8')
def clean(page,selector):
 text=page.locator(selector).evaluate("""n=>{const c=n.cloneNode(true);c.querySelectorAll('annotation,annotation-xml,script,style').forEach(e=>e.remove());return c.textContent}""")
 assert not regex.search(text),(selector,regex.search(text).group(0))
 assert not re.search(r'\[(?:img|ref):[^\]]+\]',text),(selector,'literal citation')
 return text
def ready(page):page.wait_for_function('window.napkinReady===true');page.wait_for_selector('#edition-view > *');page.evaluate('document.fonts.ready')
def goto(page,url):
 page.goto(base+url,wait_until='domcontentloaded');ready(page)
def tabs(page,name):
 if not page.locator('#edition-dialog').evaluate('(d)=>d.open'):page.locator('#tools-open').click()
 page.get_by_role('tab',name=name,exact=True).click()
 expect(page.get_by_role('tab',name=name,exact=True)).to_have_attribute('aria-selected','true')
def close(page):page.get_by_role('button',name='Close dialog').click()
def local_data(page,store):
 return page.evaluate("""async s=>{let req=indexedDB.open('napkin_workspace_v1',2),db=await new Promise((r,j)=>{req.onsuccess=()=>r(req.result);req.onerror=j});let q=db.transaction(s).objectStore(s).getAll(),v=await new Promise((r,j)=>{q.onsuccess=()=>r(q.result);q.onerror=j});db.close();return v}""",store)
def watch(page):
 d={'errors':[],'console':[],'http':[],'offsite':[]};page.on('pageerror',lambda e:d['errors'].append(str(e)));page.on('console',lambda e:d['console'].append(e.text) if e.type=='error' else None);page.on('response',lambda r:d['http'].append([r.status,r.url]) if r.status>=400 else None);page.on('request',lambda r:d['offsite'].append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base) else None);return d
def new(b,w,h,t,sw='block'):
 c=b.new_context(viewport={'width':w,'height':h},has_touch=w<768,is_mobile=w<768,service_workers=sw,accept_downloads=True);c.add_init_script('localStorage.setItem("napkin-edition-theme",'+json.dumps(t)+')');pg=c.new_page();pg.set_default_timeout(16000);return c,pg,watch(pg)
def no_overflow(page,w):assert page.evaluate('document.documentElement.scrollWidth')<=w
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
 if not a.offline_only:
  for w,h in [(1280,800),(820,1180),(375,812)]:
   for theme in (['paper','sepia','ink'] if a.all_themes else ['paper']):
    tag=f'{w}-{theme}';ctx,page,obs=new(b,w,h,theme)
    goto(page,'/glossary/');page.locator('.glossary-row').first.wait_for();assert page.locator('.glossary-row').count()==50;assert page.locator('.glossary-entry math').count()>0;clean(page,'.library-page');no_overflow(page,w);snap(page,'glossary-'+tag)
    page.get_by_role('button',name='Notation',exact=True).click();assert '228 entries' in page.locator('.library-page .muted').inner_text();page.get_by_role('searchbox',name='Find a word or notation').fill(r'\forall');assert page.locator('.glossary-row').count()>0
    href=page.locator('.glossary-row').first.get_attribute('href');assert '#notation-303-'in href;page.locator('.glossary-row').first.click();page.wait_for_selector('.nr-reader');page.wait_for_function("document.getElementById(decodeURIComponent(location.hash.slice(1)))!==null")
    goto(page,'/problems/');page.locator('.problem-row').first.wait_for();assert page.locator('.problem-row').count()==50;assert page.locator('.problem-excerpt math').count()>0;clean(page,'.library-page');no_overflow(page,w);snap(page,'problems-'+tag)
    page.get_by_role('button',name='Show more',exact=True).click();assert page.locator('.problem-row').count()==100;page.locator('.problem-row-status').first.select_option('attempted');page.wait_for_timeout(200);assert page.locator('.problem-row').count()==100;assert local_data(page,'problemStates')[0]['status']=='attempted'
    position=page.locator('.problem-row').first.evaluate("""e=>({row:e.getBoundingClientRect().toJSON(),select:e.querySelector('select').getBoundingClientRect().toJSON()})""")
    assert position['select']['bottom']<=position['row']['bottom'],position
    goto(page,'/review/');expect(page.get_by_role('button',name='Enable Spaced Review Cards')).to_be_visible();snap(page,'review-disabled-'+tag);page.get_by_role('button',name='Enable Spaced Review Cards').click();expect(page.get_by_role('button',name='Enable Spaced Review Cards')).to_have_count(0)
    goto(page,'/read/ch-01-groups#def%3Agroup');card=page.locator('#ch-1-stmt-2');card.get_by_role('button',name='Add to review deck').click();page.wait_for_timeout(150);assert len(local_data(page,'reviewDeck'))==1
    goto(page,'/review/');expect(page.get_by_text('Due 1 of 1 cards')).to_be_visible();page.get_by_role('button',name='Reveal answer').click();expect(page.locator('.review-answer')).to_be_visible();assert page.locator('.review-answer math').count()>0;assert page.get_by_role('button',name='Reveal answer').count()==0;clean(page,'.review-card');snap(page,'review-revealed-'+tag)
    page.get_by_role('link',name='Open in Reader ↗').click();page.wait_for_selector('.nr-reader');assert 'def' in page.url;goto(page,'/review/');page.get_by_role('button',name='Remove card').click();page.wait_for_timeout(150);assert not local_data(page,'reviewDeck')
    goto(page,'/');page.locator('#search-open').click();box=page.get_by_role('searchbox',name='Search the book')
    for query in ['group','Sylow','cyclic',r'\forall']:
     box.fill(query);page.wait_for_function("document.querySelectorAll('.palette-list a').length>0");clean(page,'.palette-list');assert 'Uses 0 · Used by 0' not in page.locator('.palette-list').inner_text()
    box.fill('group');snap(page,'search-'+tag);close(page)
    tabs(page,'Reading & Tools');assert page.get_by_role('tab').count()==3;expect(page.get_by_text('Reading Aids',exact=True)).to_be_visible();expect(page.get_by_text('Study Modes',exact=True)).to_be_visible();snap(page,'settings-reading-'+tag)
    tabs(page,'Book & Views');expect(page.get_by_text('Full Napkin Panorama',exact=True)).to_be_visible();snap(page,'settings-book-'+tag)
    tabs(page,'Backup & Offline');expect(page.get_by_role('button',name='Cache all 95 chapters for offline text reading')).to_be_visible();snap(page,'settings-backup-'+tag);close(page);no_overflow(page,w);assert not any(obs.values()),obs;report.append({'viewport':[w,h],'theme':theme,'glossaryLink':href,'problemPagination':100,'reviewMathML':True,'search':True,'settingsTabs':3,'observations':obs});ctx.close()
  # Stateful focus timer, font controls and true download with strokes.
  ctx,page,obs=new(b,1280,800,'paper');goto(page,'/read/ch-01-groups#def%3Agroup');before=page.locator('.nr-reading .nr-prose').first.evaluate('e=>getComputedStyle(e).fontSize');tabs(page,'Reading & Tools');page.get_by_role('button',name='A+',exact=True).click();page.locator('#edition-dialog label').filter(has_text='Focus timer').locator('input').check();expect(page.locator('#focus-timer')).to_be_visible();close(page);after=page.locator('.nr-reading .nr-prose').first.evaluate('e=>getComputedStyle(e).fontSize');assert float(after.rstrip('px'))>float(before.rstrip('px')),(before,after)
  page.reload(wait_until='domcontentloaded');ready(page);assert page.locator('.nr-reading .nr-prose').first.evaluate('e=>getComputedStyle(e).fontSize')==after
  page.locator('#focus-timer').click();page.wait_for_timeout(1200);page.locator('#focus-timer').click();paused=page.locator('#focus-timer').inner_text();page.wait_for_timeout(1200);assert page.locator('#focus-timer').inner_text()==paused;page.locator('#focus-timer-reset').click();assert '25:00' in page.locator('#focus-timer').inner_text()
  page.get_by_role('button',name='Open Pencil & Paper scratchpad (P)').click();page.get_by_role('textbox',name='Scratchpad notes').fill('Synthetic note for export');page.get_by_role('button',name='Paper',exact=True).last.click()
  ink=page.locator('.nr-ink-sheet').first;ink.scroll_into_view_if_needed();bb=ink.bounding_box();page.mouse.move(bb['x']+30,bb['y']+35);page.mouse.down();page.mouse.move(bb['x']+70,bb['y']+65);page.mouse.up();page.get_by_role('button',name='Highlighter',exact=True).click();page.mouse.move(bb['x']+120,bb['y']+80);page.mouse.down();page.mouse.move(bb['x']+160,bb['y']+105);page.mouse.up()
  page.get_by_role('button',name='Close reading panel',exact=True).first.click();tabs(page,'Backup & Offline')
  with page.expect_download() as d:page.get_by_role('button',name='Export notes as Markdown (.zip)').click()
  path=out/'synthetic-v5-notes.zip';d.value.save_as(path)
  with zipfile.ZipFile(path) as z:
   svg=z.read(next(x for x in z.namelist() if x.endswith('.svg'))).decode();assert 'viewBox=' in svg and 'stroke-width="11"'in svg and 'opacity=".42"'in svg and 'stroke-width="2.1"'in svg,svg
   root=ET.fromstring(svg);assert root.attrib['width']!='800' or root.attrib['height']!='600'
  snap(page,'settings-export-svg');close(page);assert not any(obs.values()),obs;report.append({'fontBefore':before,'fontAfter':after,'timerPause':paused,'svg':svg,'observations':obs});ctx.close()
 if a.offline:
  ctx,page,obs=new(b,1280,800,'paper','allow');goto(page,'/read/ch-01-groups');page.wait_for_function('navigator.serviceWorker.controller!==null',timeout=40000);page.reload(wait_until='domcontentloaded');ready(page)
  page.wait_for_function("""async()=>!!(await caches.match('/edition/data/search.json'))&&!!(await caches.match('/edition/data/problems.json'))&&!!(await caches.match('/edition/data/glossary.json'))&&!!(await caches.match('/edition/data/sources.json'))""",timeout=40000)
  tabs(page,'Backup & Offline');page.get_by_role('button',name='Cache all 95 chapters for offline text reading').click();page.wait_for_function("""async()=>{const c=await caches.open('napkin-offline-text-v1');return (await c.keys()).length===129}""",timeout=90000)
  snap(page,'offline-all-modules');page.get_by_role('button',name='Clear offline text cache').click();page.wait_for_function("""async()=>!(await caches.keys()).includes('napkin-offline-text-v1')||!(await (await caches.open('napkin-offline-text-v1')).keys()).length""");close(page)
  assert page.evaluate("async()=>!!(await caches.match('/semantic/ch-1.fragment.html'))")
  assert not page.evaluate("async()=>!!(await caches.match('/semantic/ch-85.fragment.html'))"), 'Unvisited full-text module must be absent after clear';before=dict(obs);srv.shutdown();srv.server_close();ctx.set_offline(True);page.goto(base+'/read/ch-85-affine-schemes-the-sheaf',wait_until='domcontentloaded',timeout=35000);expect(page.get_by_role('heading',name="This chapter isn't saved on this device yet")).to_be_visible(timeout=25000);expect(page.get_by_role('link',name='Groups',exact=True)).to_be_visible();snap(page,'offline-unvisited');page.get_by_role('link',name='Groups',exact=True).click();page.wait_for_selector('.nr-reading');expect(page.locator('h1.nr-title')).to_have_text('Groups');snap(page,'offline-cached-reader')
  assert not obs['errors'] and not obs['offsite'],obs;report.append({'offlineIndexes':True,'cacheModules':129,'cleared':True,'unvisitedCard':True,'cachedChapter':True,'observations':obs});ctx.close()
 b.close()
if not a.offline:srv.shutdown()
(out/'study-gate.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print('Study tools real browser',len(report),'cases PASS')
