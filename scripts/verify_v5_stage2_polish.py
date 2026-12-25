"""Real Chromium V5-FIX-9 and three missing final visual states."""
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
def go(pg,url,legacy=False):
 pg.goto(base+url,wait_until='domcontentloaded')
 if not legacy:pg.wait_for_function('window.napkinReady===true');pg.wait_for_selector('#edition-view > *')
 pg.evaluate('document.fonts.ready')
def shot(pg,id):
 pg.screenshot(path=out/(id+'.png'),animations='disabled');(out/(id+'.html')).write_text(pg.content(),encoding='utf8')
def observe(pg):
 d={'pageErrors':[],'consoleErrors':[],'httpErrors':[],'external':[]}
 pg.on('pageerror',lambda e:d['pageErrors'].append(str(e)));pg.on('console',lambda e:d['consoleErrors'].append(e.text) if e.type=='error' else None);pg.on('response',lambda r:d['httpErrors'].append([r.status,r.url]) if r.status>=400 else None);pg.on('request',lambda r:d['external'].append(r.url) if r.url.startswith(('http:','https:')) and not r.url.startswith(base) else None);return d
def new(b,w,h,theme,sw='block'):
 ctx=b.new_context(viewport={'width':w,'height':h},is_mobile=w<768,has_touch=w<768,service_workers=sw);ctx.add_init_script('localStorage.setItem("napkin-edition-theme",'+json.dumps(theme)+')');pg=ctx.new_page();pg.set_default_timeout(22000);return ctx,pg,observe(pg)
def tabs(pg,name):
 if not pg.locator('#edition-dialog').evaluate('d=>d.open'):pg.locator('#tools-open').click()
 pg.get_by_role('tab',name=name,exact=True).click();expect(pg.get_by_role('tab',name=name,exact=True)).to_have_attribute('aria-selected','true')
def close(pg):pg.get_by_role('button',name='Close dialog').click()
def geom_inside(rect,w,h):return rect['left']>=-1 and rect['right']<=w+1 and rect['top']>=-1 and rect['bottom']<=h+1
try:
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
  ctx,pg,obs=new(b,1280,800,'paper','allow');go(pg,'/');pg.wait_for_function('navigator.serviceWorker.controller!==null',timeout=40000)
  tabs(pg,'Book & Views')
  styles=pg.locator('#tools-panel-1 .tool-display a').evaluate_all("""els=>els.map(e=>{const s=getComputedStyle(e);return {text:e.textContent,display:s.display,align:s.alignItems,background:s.backgroundColor,border:s.borderTopWidth,radius:s.borderRadius,decoration:s.textDecorationLine}})""")
  assert len(styles)>=6 and all(x['display'] in ('inline-flex','flex') and x['align']=='center' and x['border']=='1px' and x['radius']=='6px' and x['decoration']=='none' for x in styles),styles
  shot(pg,'book-views-controls-1280-paper')
  tabs(pg,'Backup & Offline');save=pg.get_by_role('button',name='Cache all 95 chapters for offline text reading');clear=pg.get_by_role('button',name='Clear offline text cache')
  save.click();expect(pg.get_by_text('Cached 129 / 129 modules. Full text is available on this device.',exact=True)).to_be_visible(timeout=120000)
  expect(save).to_be_enabled();expect(clear).to_be_enabled()
  count=pg.evaluate("""async()=> (await (await caches.open('napkin-offline-text-v1')).keys()).length""");assert count==129
  shot(pg,'offline-completed-129-of-129-1280-paper')
  tabs(pg,'Reading & Tools');pg.locator('#edition-dialog label').filter(has_text='Focus timer').locator('input').check();close(pg)
  clock=pg.locator('#focus-timer');reset=pg.locator('#focus-timer-reset');expect(clock).to_be_visible();clock.click();pg.wait_for_timeout(1250);clock.click();expect(reset).to_be_visible();expect(clock).to_have_text(re.compile('24:59|24:58'))
  pg.wait_for_timeout(200);header=pg.locator('#edition-header').evaluate("""e=>{const r=e.getBoundingClientRect();return {width:e.scrollWidth,clientWidth:e.clientWidth,timer:document.querySelector('#focus-timer-wrap').getBoundingClientRect().toJSON(),header:r.toJSON()}}""")
  assert header['width']<=header['clientWidth'] and geom_inside(header['timer'],1280,800),header
  shot(pg,'focus-timer-header-paused-1280-paper');assert not any(obs.values()),obs
  report.append({'desktopBookViews':styles,'completeOfflineTextModules':count,'completeStateButtonsEnabled':True,'desktopTimerHeader':header,'errors':obs});ctx.close()
  ctx,pg,obs=new(b,375,812,'ink');go(pg,'/labs/epsilon-delta/');pin=pg.get_by_role('button',name='Pin lab to my Napkin');pin.scroll_into_view_if_needed();pin.click();action=pg.locator('.ed-toast-action');expect(action).to_be_visible();toast=action.evaluate("""e=>{const r=document.createRange();r.selectNodeContents(e);return {space:getComputedStyle(e).whiteSpace,lines:r.getClientRects().length,align:getComputedStyle(document.querySelector('#edition-toast')).textAlign,rect:e.getBoundingClientRect().toJSON(),text:e.textContent}}""")
  assert toast['space']=='nowrap' and toast['lines']==1 and toast['align']=='center' and geom_inside(toast['rect'],375,812),toast
  shot(pg,'lab-pin-mobile-toast-375-ink');assert not any(obs.values()),obs
  report.append({'actualLabPinToast':toast,'errors':obs});ctx.close()
  ctx,pg,obs=new(b,375,812,'ink');go(pg,'/reader.html#c=15&p=2',legacy=True);fluid=pg.locator('#fluidReader');interactive=pg.get_by_role('link',name='Interactive edition',exact=False);expect(fluid).to_be_visible();expect(interactive).to_be_visible();pg.wait_for_function("document.querySelector('#fluidReader').getAttribute('href').includes('ch-15-')");pg.evaluate('window.scrollTo(0,0)');pg.wait_for_timeout(500)
  legacy=pg.evaluate("""()=>{let a=[...document.querySelectorAll('a.edition-return')];return {scrollY:window.scrollY,width:document.documentElement.scrollWidth,links:a.map(e=>({text:e.textContent,rect:e.getBoundingClientRect().toJSON(),href:e.href}))}}""")
  assert legacy['scrollY']==0 and legacy['width']<=375 and all(geom_inside(x['rect'],375,812) for x in legacy['links']),legacy
  shot(pg,'legacy-print-top-375-ink');assert not any(obs.values()),obs
  report.append({'legacyPrintTop':legacy,'errors':obs});ctx.close();b.close()
finally:
 srv.shutdown();srv.server_close();(out/'polish-proof.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
assert len(report)==3
print('V5-FIX-9 actual coherent links, completed offline129, desktop timer, mobile no-wrap and top legacy PASS',flush=True)
