"""Actual production-shell E2E and unmodified Antigravity v2 reader review captures."""
import json,sys,pathlib,functools,http.server,threading
from playwright.sync_api import sync_playwright,expect
root=pathlib.Path(__file__).resolve().parents[1]
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path.split('?')[0].startswith('/read/') or self.path in ('/sources','/problems','/labs','/glossary'):self.path='/index.html'
  try:return super().do_GET()
  except (ConnectionAbortedError,ConnectionResetError,BrokenPipeError):pass
def run():
 out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(root/'site')));threading.Thread(target=server.serve_forever,daemon=True).start()
 base='http://127.0.0.1:'+str(server.server_port)
 with sync_playwright() as pw:
  paths=[pathlib.Path(pw.chromium.executable_path),pathlib.Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),pathlib.Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),pathlib.Path('/usr/bin/chromium')]
  browser=pw.chromium.launch(executable_path=next((str(x) for x in paths if x.is_file()),None))
  q=browser.new_page(viewport={'width':375,'height':812},device_scale_factor=1);errs=[];q.on('pageerror',lambda e:errs.append(str(e)));q.on('console',lambda m:errs.append(m.text) if m.type=='error' and ('Connections could not load' in m.text) else None);q.set_default_timeout(12000)
  def goto(path,theme='paper',connected=True):
   q.goto(base+path);q.wait_for_selector('.nr-prose');q.evaluate("t=>{document.documentElement.dataset.theme=t;return document.fonts.ready}",theme);q.wait_for_selector('.nr-connections-strip' if connected else '.nr-title')
  def shot(k):
   q.wait_for_timeout(180);q.screenshot(path=str(out/k),animations='disabled');print('capture',k,flush=True)
  def center(loc):
   loc.evaluate("e=>e.scrollIntoView({block:'center'})");q.mouse.move(6,90);q.wait_for_timeout(220)
  def target(id):return q.locator('.nr-connections-strip[data-node="'+id+'"]')
  goto('/read/ch-04-rings-and-ideals#prob:akizuki')
  row=target('prob:akizuki');row.get_by_role('button',name='Used by 2').click();q.locator('.nr-inline-connections [data-kind=by]').get_by_role('button',name='Jump to Problem 84C ★').click();q.wait_for_url('**/read/ch-84*')
  q.wait_for_selector('.nr-jump-trail:not([hidden])');q.locator('.nr-jump-trail').get_by_role('button',name='Back to previous trail step').click();q.wait_for_url('**/read/ch-04*');q.wait_for_selector('.nr-connections-strip[data-node="prob:akizuki"]')
  # Revisit and follow the real inverse cross-reference, leaving a persisted three-step trail.
  target('prob:akizuki').get_by_role('button',name='Used by 2').click();q.locator('.nr-inline-connections [data-kind=by]').get_by_role('button',name='Jump to Problem 84C ★').click();q.wait_for_url('**/read/ch-84*');q.wait_for_selector('.nr-connections-strip[data-node="prob:artinian"]');target('prob:artinian').get_by_role('button',name='Used by 1').click();q.locator('.nr-inline-connections [data-kind=by]').get_by_role('button',name='Jump to Problem 4H').click();q.wait_for_url('**/read/ch-04*');q.wait_for_selector('.nr-connections-strip[data-node="prob:akizuki"]')
  for width,height in [(375,812),(820,1180)]:
   q.set_viewport_size({'width':width,'height':height})
   for theme in ['paper','sepia','ink']:
    goto('/read/ch-04-rings-and-ideals#prob:akizuki',theme)
    row=target('prob:akizuki');row.get_by_role('button',name='Used by 2').click();accord=q.locator('.nr-inline-connections')
    q.wait_for_selector('.nr-jump-trail:not([hidden])');q.wait_for_timeout(150)
    work=q.locator('#ch-4-stmt-65 > .nr-work');work.evaluate("e=>{let bottom=document.querySelector('.nr-reader-chrome').getBoundingClientRect().bottom;scrollTo(0,e.getBoundingClientRect().top+scrollY-bottom-15)}");q.wait_for_timeout(250)
    result=q.evaluate("""()=>{let chrome=document.querySelector('.nr-reader-chrome'),contents=chrome.querySelector('.nr-sticky-nav'),trail=chrome.querySelector('.nr-jump-trail'),rail=trail.querySelector('.nr-trail-crumbs'),step=rail.querySelector('.nr-trail-step'),w=document.querySelector('#ch-4-stmt-65 > .nr-work'),cr=contents.getBoundingClientRect(),tr=trail.getBoundingClientRect(),rr=rail.getBoundingClientRect(),sr=step.getBoundingClientRect(),wr=w.getBoundingClientRect();return {contentsTop:cr.top,contentsBottom:cr.bottom,trailTop:tr.top,trailBottom:tr.bottom,workTop:wr.top,workBottom:wr.bottom,firstTrailLeft:sr.left,railLeft:rr.left,trailScrollLeft:rail.scrollLeft,firstTrailLabel:step.textContent,scrollWidth:document.documentElement.scrollWidth,splits:[...document.querySelectorAll('button[aria-label^="Split "],button[aria-label="Open companion reader"],button[aria-label="Reference tab"]')].filter(e=>getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().height).length}}""")
    print(width,theme,result,flush=True)
    assert abs(result['contentsBottom']-result['trailTop']) < 2,result
    assert result['contentsTop']>=55 and result['trailBottom']<=result['workTop'] and result['workBottom']<=height,result
    assert result['railLeft']<=result['firstTrailLeft'] and result['trailScrollLeft']==0 and result['firstTrailLabel']=='Problem 4H',result
    assert result['splits']==0 and result['scrollWidth']==width,result
    if width==375 and theme=='paper':shot('v2-fix-reader-375-paper.png')
    maximum=q.evaluate("""async()=>{let mx=0;for(let y=0;y<document.documentElement.scrollHeight;y+=innerHeight-70){scrollTo(0,y);await new Promise(requestAnimationFrame);mx=Math.max(mx,document.documentElement.scrollWidth);let a=document.querySelector('.nr-sticky-nav').getBoundingClientRect(),b=document.querySelector('.nr-jump-trail').getBoundingClientRect();if(scrollY>500&&!(a.bottom<=b.top+1&&a.top>=55))throw Error('Toolbar overlap') }return mx}""")
    assert maximum==width,(width,theme,maximum)
    assert q.get_by_role('button',name='Toggle outline').is_visible()
    q.get_by_role('button',name='Toggle outline').click();q.get_by_role('button',name='Chapter sections, theorem graph & references',exact=True).click();expect(q.locator('.nr-toc').first).to_be_visible();q.get_by_role('button',name='Close outline').click()
  assert not errs,errs;browser.close();print('Neon mobile toolbar checks PASS at 375 and 820px in all three themes, no clipped trail or Split controls.')
 server.shutdown()
if __name__=='__main__':run()
