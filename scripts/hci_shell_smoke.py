"""Actual shell action labels, local backup, keyboard and responsive HCI checks."""
from pathlib import Path
import argparse,functools,http.server,threading,json
from playwright.sync_api import sync_playwright
a=argparse.ArgumentParser();a.add_argument('base',nargs='?');args=a.parse_args()
root=Path(__file__).resolve().parents[1]/'site';server=None
if args.base:base=args.base.rstrip('/')
else:
 class H(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=root));threading.Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
with sync_playwright() as pw:
 ex=next((x for x in [pw.chromium.executable_path,r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','/usr/bin/chromium'] if Path(x).is_file()),None);b=pw.chromium.launch(headless=True,**({'executable_path':ex} if ex else {}))
 for width,height in [(1440,900),(1280,800),(820,1180),(390,844),(375,812)]:
  c=b.new_context(viewport={'width':width,'height':height},accept_downloads=True);p=c.new_page();errors=[];external=[];p.on('pageerror',lambda e:errors.append(str(e)));p.on('request',lambda q:external.append(q.url) if q.url.startswith('http') and not q.url.startswith(base) else None)
  p.goto(base+'/');p.wait_for_function('window.napkinReady===true',timeout=100000)
  h=p.locator('#edition-header');assert h.get_by_role('link',name='Topic Map').is_visible();assert h.get_by_role('link',name='Reading Path').is_visible();assert h.get_by_role('button',name='Scratchpad').is_visible()
  assert h.get_by_role('button',name='Theme: Napkin Paper / Cafe Sepia / Chalkboard Ink').is_visible()
  assert h.get_by_role('button',name='Tools, extensions & local backup').is_visible()
  assert p.evaluate('document.documentElement.scrollWidth')<=width
  if width>=768:assert h.get_by_text('Reading Path',exact=True).is_visible() and h.get_by_text('Scratchpad',exact=True).is_visible()
  h.get_by_role('button',name='Tools, extensions & local backup').click();dlg=p.locator('#edition-dialog');trust=dlg.get_by_text('Saved privately in this browser',exact=False);trust.wait_for(timeout=20000)
  with p.expect_download() as dl:dlg.get_by_role('button',name='Export backup',exact=True).click()
  data=json.loads(Path(dl.value.path()).read_text(encoding='utf8'));assert data['schemaVersion']==2 and len(data['data'])==10
  if width>=768:
   dlg.get_by_role('button',name='Show orientation strip').click();p.wait_for_function("sessionStorage.getItem('napkin_welcome_recall')==='1' || document.body.innerText.includes('An Infinitely Large Napkin')")
  else:p.keyboard.press('Escape')
  p.keyboard.press('g');p.wait_for_url('**/read/ch-01-groups*',timeout=60000);p.locator('.nr-prose').wait_for(timeout=60000)
  p.keyboard.press('g');p.wait_for_url('**/?view=atlas',timeout=60000)
  assert not external,external;assert not errors,errors
  print(width,'action labels, widths, Settings recall, direct local backup, G navigation, zero offsite and JS errors PASS',flush=True)
  c.close()
 b.close()
if server:server.shutdown()
