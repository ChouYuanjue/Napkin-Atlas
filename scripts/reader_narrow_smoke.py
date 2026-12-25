"""Overflow regression on the complete production shell (all local CSS, fonts and route modules)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
p=sync_playwright().start()
paths=[Path(p.chromium.executable_path),Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),Path('/usr/bin/chromium')]
b=p.chromium.launch(executable_path=next((str(x) for x in paths if x.is_file()),None))
import threading,functools,http.server
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path.startswith('/read/'):self.path='/index.html'
  return super().do_GET()
s=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(Path(__file__).resolve().parents[1]/'site')));threading.Thread(target=s.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(s.server_port)
errs=[];q=b.new_page(viewport={'width':375,'height':812});q.on('pageerror',lambda ex:errs.append(str(ex)));q.goto(base+'/read/ch-01-groups#def:group');q.wait_for_selector('.nr-prose');q.wait_for_timeout(500)
for t in ('paper','sepia','dark'):
 q.evaluate("(t)=>document.documentElement.dataset.theme=t",t);print(t,q.evaluate('document.documentElement.scrollWidth'),q.evaluate("document.querySelectorAll('.nr-eq-run').length"));assert q.evaluate('document.documentElement.scrollWidth')==375
q.get_by_role('button',name='Open Pencil & Paper scratchpad (P)').click();q.get_by_role('button',name='Close reading panel',exact=True).first.click();print('after close',q.evaluate('document.documentElement.scrollWidth'),errs);assert not errs
b.close();p.stop();s.shutdown()