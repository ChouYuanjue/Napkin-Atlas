"""Test final static route integration, source graph transport and offline behavior."""
from pathlib import Path
import argparse,functools,http.server,threading,json,gzip,os
from playwright.sync_api import sync_playwright
a=argparse.ArgumentParser();a.add_argument('base',nargs='?');arg=a.parse_args();root=Path(__file__).resolve().parents[1]/'site'
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=None
if arg.base:base=arg.base.rstrip('/')
else:
 srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(root)));threading.Thread(target=srv.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(srv.server_port)
assert gzip.decompress((root/'edition/data/graph-deep.json.gz').read_bytes())==(root/'edition/data/graph-deep.json').read_bytes()
with sync_playwright() as pw:
 ex=next((p for p in [pw.chromium.executable_path,r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','/usr/bin/chromium'] if Path(p).is_file()),None)
 b=pw.chromium.launch(headless=True,**({'executable_path':ex} if ex else {}))
 for width in [1280,375]:
  c=b.new_context(viewport={'width':width,'height':820});p=c.new_page();errors=[];requests=[]
  p.on('pageerror',lambda e:errors.append(str(e)));p.on('response',lambda r:requests.append([r.url,r.status]) if 'graph-deep.json' in r.url else None)
  def assertPage(path,selector):
   p.goto(base+path);p.locator(selector).first.wait_for(timeout=100000);p.wait_for_function('window.napkinReady===true',timeout=30000);assert not p.locator('.error-panel').count(),path;assert p.evaluate('document.documentElement.scrollWidth')<=width,(path,width,p.evaluate('document.documentElement.scrollWidth'))
  assertPage('/?lens=web&seed=prob:akizuki','.dw-card[data-id="prob:akizuki"]:visible')
  assert '4H' in p.locator('.dw-card[data-id="prob:akizuki"]:visible').first.inner_text()
  assert any('.json.gz' in u and status==200 for u,status in requests),requests
  # Real source jump using the address generated from the original exact label.
  assertPage('/read/ch-04-rings-and-ideals#prob:akizuki','.nr-connections-strip[data-node="prob:akizuki"]')
  p.locator('.nr-connections-strip[data-node="prob:akizuki"]').get_by_role('button',name='Used by 2').click()
  p.get_by_role('button',name=__import__('re').compile('Jump to Problem 84C')).first.click();p.wait_for_url('**/read/ch-84*',timeout=90000);p.locator('.nr-jump-trail').wait_for();assert 'Problem 4H' in p.locator('.nr-jump-trail').inner_text()
  p.locator('.nr-jump-trail').get_by_role('button',name=__import__('re').compile('Pin Trail',__import__('re').I)).click();p.wait_for_function("""async()=>{let {db}=await import('/edition/storage.js?v=connected-1');return (await db.all('napkinBoards')).some(b=>b.items?.some(i=>i.statementId==='prob:akizuki')&&b.items?.some(i=>i.statementId==='prob:artinian')&&b.connectors?.length)}""",timeout=30000)
  assertPage('/sources','.src-card')
  assertPage('/labs','.lab-card')
  assertPage('/problems','.library-page h1')
  assertPage('/glossary','.library-page h1')
  assertPage('/canvas?lens=web&seed=def:group','.dw-card[data-id="def:group"]:visible')
  p.evaluate('navigator.serviceWorker.ready');p.wait_for_function('!!navigator.serviceWorker.controller',timeout=30000)
  # No network: newly cached graph, source hub and prior chapter remain available.
  c.set_offline(True);assertPage('/?lens=web&seed=def:group','.dw-card[data-id="def:group"]:visible');assertPage('/sources','.src-card')
  assertPage('/read/ch-04-rings-and-ideals#prob:akizuki','.nr-connections-strip[data-node="prob:akizuki"]')
  assert not errors,errors;print(width,'connected Web, Reader trail pin, sources, prior routes, compressed graph and offline pass',flush=True);c.close()
 b.close()
if srv:srv.shutdown()
