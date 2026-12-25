"""Round-trip a synthetic workspace, validate offline atlas and chapter, and preserve the original notebook."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import http.server,threading,functools,os,sys,json
r=Path(__file__).resolve().parents[1]
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(r/'site')));threading.Thread(target=srv.serve_forever,daemon=True).start();url='http://127.0.0.1:'+str(srv.server_port)
with sync_playwright() as pw:
 ex=next((a for a in [pw.chromium.executable_path,r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','/usr/bin/chromium'] if Path(a).is_file()),None);b=pw.chromium.launch(headless=True,**({'executable_path':ex} if ex else {}));ctx=b.new_context(viewport={'width':1280,'height':800});p=ctx.new_page();p.goto(url);p.wait_for_selector('.at-stage');p.evaluate('navigator.serviceWorker.ready');p.wait_for_function('!!navigator.serviceWorker.controller',timeout=15000)
 d=p.evaluate("""async()=>{const {db,stores,exportData,importData}=await import('/edition/storage.js');localStorage.setItem('napkin-atlas-notebook-v1','original fixture');for(const s of stores)await db.set(s,'fixture',{id:'fixture',markdown:'a real mathematical note',textQuote:'a test quote'});const a=await exportData();for(const s of stores)await db.del(s,'fixture');await importData(a,false);const b=await exportData();return [stores.every(s=>JSON.stringify(a.data[s])===JSON.stringify(b.data[s])),b.legacyNotebook]}""");assert d==[True,'original fixture'],d
 p.locator('#theme-cycle').click();assert p.evaluate('document.documentElement.dataset.theme')=='sepia';p.locator('#tools-open').click();p.get_by_role('button',name='Export workspace (.napkin.json)').wait_for(state='visible',timeout=12000);p.keyboard.press('Escape');p.goto(url+'/read/ch-01-groups#def:group');p.wait_for_selector('#edition-root math');p.wait_for_timeout(1000);ctx.set_offline(True);p.reload();p.wait_for_selector('#edition-root math');p.goto(url);p.wait_for_selector('.at-stage');assert p.evaluate("localStorage.getItem('napkin-atlas-notebook-v1')")=='original fixture';b.close()
srv.shutdown();print('7-store workspace roundtrip, separate legacy notebook, theme cycle, settings gear, cached mathematics and offline atlas verified.')
