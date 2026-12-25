"""The first real header click must survive a slow, cold catalog response."""
from pathlib import Path
import http.server,threading,functools,time,os
from playwright.sync_api import sync_playwright
r=Path(__file__).resolve().parents[1];gate=threading.Event()
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path.split('?')[0]=='/catalog.json':gate.wait(10)
  return super().do_GET()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(r/'site')));threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 ex=next((x for x in [pw.chromium.executable_path,r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','/usr/bin/chromium'] if Path(x).is_file()),None)
 b=pw.chromium.launch(headless=True,**({'executable_path':ex} if ex else {}));p=b.new_page();start=time.monotonic();p.goto('http://127.0.0.1:'+str(srv.server_port),wait_until='commit');p.locator('#search-open').click();assert not p.evaluate('window.napkinReady===true');gate.set();p.locator('input[aria-label="Search the book"]').wait_for(timeout=18000);p.get_by_role('searchbox').fill('Cayley');p.locator('.palette-list a').first.wait_for();print('One pre-ready search activation replayed; Cayley results:',p.locator('.palette-list a').count());b.close()
srv.shutdown()
