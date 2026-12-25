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
import json,sys
V=Path(sys.argv[1]);V.mkdir(exist_ok=True,parents=True);rows=[];pge=b.new_page(viewport={'width':1440,'height':900},device_scale_factor=1)
errors=[];pge.on('pageerror',lambda x:errors.append(str(x)));pge.set_default_timeout(12000)
def goto(n,theme='paper'):
 pge.goto(base+'/read/ch-'+str(n));pge.wait_for_selector('.nr-prose');pge.evaluate("t=>{document.documentElement.dataset.theme=t;return document.fonts.ready}",theme);pge.wait_for_timeout(160)
def center(loc):
 loc.evaluate("e=>e.scrollIntoView({block:'center'})");pge.mouse.move(5,92);pge.wait_for_timeout(350)
def shot(k):
 pge.screenshot(path=str(V/k),animations='disabled');print('capture',k,flush=True)
goto(1);pge.locator('.nr-prototype button').first.click();pge.evaluate('scrollTo(0,0)');shot('verify-reader-chapter-top.png')
center(pge.locator('#ch-1-stmt-41'));shot('verify-reader-theorem.png')
pge.set_viewport_size({'width':1280,'height':800});goto(1,'ink');problem=pge.locator('#ch-1-stmt-68');problem.locator(':scope > details.hint summary').click();problem.locator(':scope > details.sol summary').click();problem.evaluate("e=>scrollTo(0,e.getBoundingClientRect().top+scrollY-115)");pge.wait_for_timeout(220);shot('verify-reader-problems-diagrams-ink.png')
goto(67,'ink');fig=pge.locator('figure img[src$=".svg"]').first;center(fig);assert 'invert' in fig.evaluate('e=>getComputedStyle(e).filter');shot('verify-reader-vector-ink.png')
goto(64,'ink');photo=pge.locator('img[src$=".jpg"]').first;center(photo);assert photo.evaluate('e=>getComputedStyle(e).filter')=='none';shot('verify-reader-raster-ink.png')
pge.set_viewport_size({'width':1440,'height':900});goto(4);pge.get_by_role('button',name='Open Pencil & Paper scratchpad (P)').click();pge.get_by_role('textbox',name='Scratchpad notes').fill('Compare the linked statements here.');a=pge.locator('.nr-reading a[data-reference="prob:artinian"]').first;center(a);a.hover();pge.wait_for_selector('.nr-preview');sub=pge.locator('.nr-preview a[data-reference="prob:akizuki"]').first;sub.scroll_into_view_if_needed();sub.hover();pge.wait_for_selector('.nr-preview[data-depth="2"]');shot('verify-reader-overlays.png')
pge.set_viewport_size({'width':375,'height':812});goto(1);center(pge.locator('#ch-1-stmt-5'));button=pge.get_by_role('button',name='Toggle outline');assert button.evaluate('e=>{const r=e.getBoundingClientRect();return r.top>=0&&r.bottom<innerHeight}')
assert pge.locator('.nr-statement-title').evaluate_all("els=>els.every(e=>{let a=e.querySelector('.nr-actions'),t=e.querySelector('.statement-heading');return !a||!a.getBoundingClientRect().height||a.getBoundingClientRect().top<t.getBoundingClientRect().bottom})")
shot('verify-reader-375-fixed.png')
for w in (375,820,1440):
 pge.set_viewport_size({'width':w,'height':812 if w==375 else 900});goto(1)
 if w==1440:pge.get_by_role('button',name='Close outline').click()
 pge.locator('#ch-1-stmt-41').evaluate("e=>e.scrollIntoView({block:'center'})");assert button.evaluate("e=>{const b=e.getBoundingClientRect();return b.top>=0&&b.bottom<innerHeight&&b.width>0}")
 button.click();pge.get_by_role('button',name='Chapter sections, theorem graph & references',exact=True).click();assert pge.locator('.nr-toc').count();pge.get_by_role('button',name='Close outline').click()
pge.set_viewport_size({'width':375,'height':812})
for n in [1,24,67,85]:
 goto(n)
 for theme in ['paper','sepia','ink']:
  res=pge.evaluate("""async theme=>{document.documentElement.dataset.theme=theme;let peak=0,count=0;const height=document.documentElement.scrollHeight;for(let y=0;y<height;y+=Math.max(300,innerHeight-40)){scrollTo(0,y);await new Promise(requestAnimationFrame);peak=Math.max(peak,document.documentElement.scrollWidth);count++}return {maxWidth:peak,sampledViewports:count,height:document.documentElement.scrollHeight}}""",theme)
  rows.append({'chapter':n,'theme':theme,**res});print(rows[-1],flush=True);assert res['maxWidth']<=375,rows[-1]
assert not errors,errors;(V/'reader-proof-checks.json').write_text(json.dumps({'samples':rows,'pageErrors':errors,'separateFigures':'Unmodified original screenshots from separate actual reader locations.'},indent=2),encoding='utf8');b.close();s.shutdown();p.stop()
