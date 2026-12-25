"""Functional Fluid Reader tests from real source fragments, no modification to site or browser profiles."""
import functools,http.server,threading,pathlib,json,tempfile,sys
from playwright.sync_api import sync_playwright,expect
P=pathlib.Path(__file__).resolve().parents[1]
HARNESS="""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><link rel=stylesheet href=/edition/tokens.css><link rel=stylesheet href=/edition/edition.css><link rel=stylesheet href=/edition/reader.css><style>*{box-sizing:border-box}body{margin:0}header.top{height:56px;position:sticky;top:0;background:#f7f4ec;z-index:8;padding:17px}main{min-width:0}</style></head><body><header class=top>Napkin · Fluid Reader</header><div id=r></div><script type=module>import{mountReader}from'/edition/reader.js';
const catalog=await(await fetch('/catalog.json')).json();let state=JSON.parse(localStorage.getItem('testData')||'{}'),l={},dt={get:async(t,k)=>state[t]?.[k],all:async t=>Object.values(state[t]||{}),set:async(t,k,v)=>{(state[t]||={})[k]=v;localStorage.setItem('testData',JSON.stringify(state))}};window.mount=await mountReader(document.querySelector('#r'),{catalog,chapterFromSlug:s=>catalog.chapters.find(c=>c.n===+(s.match(/ch-(\\d+)/)||[0,1])[1]),chapterURL:(n,a='')=>'/read/ch-'+String(n).padStart(2,'0')+(n===1?'-groups':'')+(a?'#'+encodeURIComponent(a):''),db:dt,plugin:()=>true,navigate:u=>location.assign(u),toast:s=>window.lastToast=s,onCleanup:()=>{},pin:x=>window.lastPin=x,labs:[],math:s=>s});document.body.dataset.ready='1';</script></body></html>"""
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  if self.path.startswith('/read/'):
   b=HARNESS.encode();self.send_response(200);self.send_header('Content-Type','text/html;charset=utf-8');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  return super().do_GET()
if __name__=='__main__':
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(P/'site')))
 threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port)
 with sync_playwright() as pw:
  paths=[pathlib.Path(pw.chromium.executable_path),pathlib.Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),pathlib.Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),pathlib.Path('/usr/bin/chromium')];browser=pw.chromium.launch(executable_path=next((str(x) for x in paths if x.is_file()),None));ctx=browser.new_context(viewport={'width':1440,'height':900});p=ctx.new_page();errors=[];p.on('pageerror',lambda ex:errors.append(str(ex)))
  p.goto(base+'/read/ch-01-groups#def%3Agroup');p.wait_for_selector('body[data-ready]',timeout=25000);p.wait_for_timeout(200)
  expect(p.locator('h1.nr-title')).to_have_text('Groups');expect(p.locator('#ch-1-stmt-2')).to_have_class(__import__('re').compile('nr-target'))
  p.get_by_role('button',name="Hide/show proofs for a bird's-eye skim (B)").click();assert p.locator('.nr-prose details.proof[open]').count()==0
  p.keyboard.press('b');assert p.locator('.nr-prose details.proof[open]').count()>0
  p.locator('#ch-1-stmt-2').get_by_role('button',name='Pin to Napkin').click();assert p.evaluate('window.lastPin.anchor')=='def:group'
  p.locator('#ch-1-stmt-2').get_by_role('button',name='Add to review deck').click();p.wait_for_function("Object.keys(JSON.parse(localStorage.testData).reviewDeck||{}).length===1")
  p.locator('#ch-1-stmt-2').get_by_role('button',name='Add note').click();p.get_by_role('textbox',name='Margin note').fill('Remember the identity element');p.get_by_role('button',name='Save margin note').click();p.wait_for_function("Object.keys(JSON.parse(localStorage.testData).annotations||{}).length===1")
  p.get_by_role('button',name='Open Pencil & Paper scratchpad (P)').click();p.get_by_role('textbox',name='Scratchpad notes').fill('Independent working note $x^2$');p.get_by_role('button',name='Paper',exact=True).last.click();g=p.locator('.nr-ink-sheet').first;g.scroll_into_view_if_needed();box=g.bounding_box();p.mouse.move(box['x']+24,box['y']+30);p.mouse.down();p.mouse.move(box['x']+65,box['y']+55);p.mouse.up();assert p.evaluate("JSON.parse(localStorage.testData).chapterScratchpads['1'].inkStrokes.length")==1
  p.reload();p.wait_for_selector('body[data-ready]');p.get_by_role('button',name='Open Pencil & Paper scratchpad (P)').click();expect(p.get_by_role('textbox',name='Scratchpad notes')).to_have_value('Independent working note $x^2$')
  p.get_by_role('button',name='Close reading panel',exact=True).first.click()
  a=p.locator('.nr-reading [data-reference="thm:lagrange_grp"]').first;a.scroll_into_view_if_needed();a.hover();p.wait_for_selector('.nr-preview');expect(p.locator('.nr-preview')).to_contain_text('Theorem 3.4.1');p.get_by_role('button',name='Open in split pane').click();p.wait_for_selector('.nr-companion');assert p.locator('.nr-companion .nr-target').count()
  assert not errors,errors
  for w,h in [(1280,800),(820,1180),(375,812),(390,844)]:
   c=browser.new_context(viewport={'width':w,'height':h});pg=c.new_page();pg.goto(base+'/read/ch-01-groups');pg.wait_for_selector('body[data-ready]');assert pg.evaluate('document.documentElement.scrollWidth')<=w,(w,pg.evaluate('document.documentElement.scrollWidth'));pg.get_by_role('button',name='Open Pencil & Paper scratchpad (P)').click();expect(pg.get_by_role('textbox',name='Scratchpad notes')).to_be_visible();pg.get_by_role('textbox',name='Scratchpad notes').fill('mobile');c.close()
  browser.close()
 print('Fluid Reader verified: canonical deep link, pin, proof folding, review cards, saved margin notes, chapter paper & ink round-trip, cross-chapter previews and split view, 5 viewport sizes; no uncaught browser errors.')
 server.shutdown()
