import os,json,threading,functools,sys
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
def check(base):
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
  page=browser.new_page(service_workers='block')
  page.set_default_timeout(9000)
  key='napkin-atlas-notebook-v1'
  page.goto(base+'/reader.html#desk')
  for n,p in [(2,4),(2,5),(2,7),(2,8),(2,9),(2,10),(31,12),(92,12),(2,6),(1,2)]:
   sample=dict(v=1,marks=[n],progress={str(n):dict(p=p,at=1)},notes={f'{n}:{p}':'retained'})
   page.evaluate('([k,v])=>localStorage.setItem(k,JSON.stringify(v))',[key,sample])
   page.reload()
   page.locator('#deskItems .group button').first.click()
   dest=p-1 if (n,p) not in [(2,6),(1,2)] else p
   page.wait_for_function("p=>Number(document.getElementById('pageInput').value)===p",arg=dest)
   page.reload()
   rec=page.evaluate('k=>JSON.parse(localStorage.getItem(k))',key)
   assert rec['notes']==sample['notes'] and rec['progress'][str(n)]['p']==dest and rec['marks']==[n],rec
   if dest!=p:
    if not page.locator('#margin').is_visible():page.locator('#toggleNotes').click()
    page.locator('#writeState button').click()
    page.wait_for_function("()=>document.getElementById('note').value==='retained'")
   page.goto(base+'/reader.html#desk')
  page.locator('#import').set_input_files(dict(name='old.json',mimeType='application/json',buffer=json.dumps(dict(v=1,marks=[],progress={'92':dict(p=12,at=99)},notes={})).encode()))
  page.wait_for_function("k=>JSON.parse(localStorage.getItem(k)).progress[92]?.p===11",arg=key)
  print("PASS 8 moved, 2 unchanged, note links, reload and old import")
  browser.close()
if __name__=='__main__':
 if len(sys.argv)>1:check(sys.argv[1])
 else:
  with ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory='site')) as srv:
   threading.Thread(target=srv.serve_forever,daemon=True).start()
   check('http://127.0.0.1:'+str(srv.server_port))
   srv.shutdown()
