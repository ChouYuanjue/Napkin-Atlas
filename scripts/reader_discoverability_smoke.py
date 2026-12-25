"""Production-shell regression and original v3 Reader verification captures."""
import json,sys,pathlib,functools,http.server,threading,re
from playwright.sync_api import sync_playwright,expect
root=pathlib.Path(__file__).resolve().parents[1]
class H(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  u=self.path.split('?')[0]
  if u.startswith('/read/') or u.startswith('/labs/') or u in ('/sources','/problems','/labs','/glossary'):self.path='/index.html'
  try:return super().do_GET()
  except (ConnectionAbortedError,ConnectionResetError,BrokenPipeError):pass
def run():
 out=pathlib.Path(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
 server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(root/'site')));threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port)
 with sync_playwright() as pw:
  paths=[pathlib.Path(pw.chromium.executable_path),pathlib.Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),pathlib.Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),pathlib.Path('/usr/bin/chromium')]
  b=pw.chromium.launch(executable_path=next((str(x) for x in paths if x.is_file()),None));errors=[];remote=[]
  def monitor(q):
   q.on('pageerror',lambda x:errors.append(str(x)));q.on('request',lambda r:remote.append(r.url) if not r.url.startswith(base) and r.url.startswith(('http:','https:')) else None)
   q.set_default_timeout(14000);return q
  def goto(q,url='/read/ch-01-groups',theme='paper'):
   q.goto(base+url);q.wait_for_selector('.nr-glance');q.wait_for_selector('.nr-connections-strip');q.evaluate("theme=>{document.documentElement.dataset.theme=theme;return document.fonts.ready}",theme)
  def shot(q,name):
   q.wait_for_timeout(250);q.screenshot(path=str(out/name),animations='disabled');print('capture',name,flush=True)
  def lab(q):
   card=q.locator('#lab-dihedral-cayley');play=card.get_by_role('button',name='Play Lab Here');play.click();card.locator('[data-op=r]').wait_for();return card
  def state(card):return card.locator('.gl-readout').first.inner_text()
  def nooverflow(q,w):
   width=q.evaluate('document.documentElement.scrollWidth');assert width<=w,(w,width)
  q=monitor(b.new_page(viewport={'width':1440,'height':900},device_scale_factor=1));goto(q)
  expect(q.locator('.nr-glance')).to_contain_text('1 interactive lab');q.get_by_role('button',name='Go to the inline laboratories').click();q.wait_for_timeout(300);assert q.locator('#lab-dihedral-cayley').evaluate('e=>e.getBoundingClientRect().top<innerHeight');q.get_by_role('button',name='Show chapter external sources').click();q.wait_for_selector('.nr-reader[data-panel=connections] .nr-connections-section[data-kind=sources]');q.get_by_role('button',name='Close reading panel',exact=True).first.click();q.evaluate('scrollTo(0,0)')
  q.get_by_role('button',name='Show chapter sections, theorem graph and references').click();expect(q.locator('.nr-outline')).to_contain_text('Outline & Map')
  fold=q.get_by_role('button',name="Hide/show proofs for a bird's-eye skim (B)");fold.click();expect(fold).to_have_text('Proofs folded');fold.click();expect(fold).to_have_text('Fold proofs')
  c=lab(q);s0=state(c);c.locator('[data-op=r]').click();s1=state(c);c.locator('[data-op=s]').click();s2=state(c);assert len({s0,s1,s2})==3
  c.get_by_role('button',name='Collapse Lab').click();expect(c.locator('.nr-live-lab')).not_to_be_visible();c=lab(q);assert state(c)==s2
  q.reload();q.wait_for_selector('.nr-glance');q.get_by_role('button',name='Show chapter sections, theorem graph and references').click();c=lab(q);assert state(c)==s2;q.evaluate('scrollTo(0,0)');shot(q,'v3-reader-inline-lab-1440-paper.png')
  c.get_by_role('button',name='Collapse Lab').click();q.set_viewport_size({'width':1280,'height':800});goto(q,theme='sepia')
  q.get_by_role('button',name='Open Pencil & Paper scratchpad (P)').click();notes=q.get_by_role('textbox',name='Scratchpad notes');notes.fill('Check the definition and compare it to the prototypical example.')
  expect(q.locator('.nr-local-trust')).to_contain_text('Saved privately in this browser');expect(q.locator('.nr-local-trust')).to_contain_text('Works offline')
  # Find truly adjacent vocabulary and cross-reference links in the source, not a composite.
  links=q.evaluate("""()=>{const v=[...document.querySelectorAll('.nr-reading .nr-vocab')],r=[...document.querySelectorAll('.nr-reading .nr-crossref')];const info=e=>({top:e.getBoundingClientRect().top+scrollY,left:e.getBoundingClientRect().left,style:getComputedStyle(e).textDecorationStyle,block:e.closest('.statement')?.id||''});let best=null;for(let i=0;i<v.length;i++)for(let j=0;j<r.length;j++){let a=info(v[i]),b=info(r[j]),d=Math.abs(a.top-b.top);if(a.block&&d<420&&(!best||d<best.d))best={i,j,a,b,d}}return best}""");print('signifier pair',links,flush=True);assert links and links['a']['style']=='dotted' and links['b']['style']=='dashed'
  q.evaluate('y=>scrollTo(0,Math.max(0,y-215))',min(links['a']['top'],links['b']['top']));tooltip=q.locator('[id="'+links['a']['block']+'"] .nr-actions [data-tooltip]').first;tooltip.hover();q.wait_for_timeout(260);assert tooltip.evaluate("e=>getComputedStyle(e,'::after').visibility")=='visible'
  shot(q,'v3-reader-signifiers-scratchpad-1280-sepia.png');
  with q.expect_download() as pending:q.locator('.nr-local-trust').get_by_role('button',name='Export backup').click()
  download=pending.value;assert download.suggested_filename.endswith('.napkin.json');assert pathlib.Path(download.path()).stat().st_size>0
  q.get_by_role('button',name='Close reading panel',exact=True).first.click()
  link=q.locator('.nr-reading [data-reference="thm:lagrange_grp"]').first;link.scroll_into_view_if_needed();link.hover();q.wait_for_selector('.nr-preview:not(.nr-peek-sheet)');link.click();q.wait_for_url('**/read/ch-03*')
  mctx=b.new_context(viewport={'width':375,'height':812},has_touch=True,is_mobile=True,device_scale_factor=1);m=monitor(mctx.new_page());goto(m)
  for theme in ('paper','sepia','ink'):
   m.evaluate("t=>document.documentElement.dataset.theme=t",theme);c=lab(m);ss=state(c);c.locator('[data-op=r]').tap();assert state(c)!=ss;nooverflow(m,375)
   wide=m.evaluate("""async()=>{let w=0;for(let y=0;y<document.documentElement.scrollHeight;y+=innerHeight-80){scrollTo(0,y);await new Promise(requestAnimationFrame);w=Math.max(w,document.documentElement.scrollWidth)}return w}""");print('mobile live lab',theme,'maxWidth',wide,flush=True);assert wide==375
   c.get_by_role('button',name='Collapse Lab').tap();assert c.get_by_role('button',name='Play Lab Here').is_visible()
  goto(m);v=m.locator('.nr-reading #ch-1-stmt-2 a.nr-vocab').first;assert v.count();v.scroll_into_view_if_needed();start=m.url;v.tap();m.wait_for_selector('.nr-peek-sheet');assert m.url==start;peek=m.locator('.nr-peek-sheet');assert peek.locator('math').count()>0;expect(peek.get_by_role('button',name='Jump to Source')).to_be_visible();expect(peek.get_by_role('button',name='Unfold in Web')).to_be_visible();expect(peek.get_by_role('button',name='Pin',exact=True)).to_be_visible();assert peek.evaluate('e=>e.getBoundingClientRect().height')<=812*.46+1;nooverflow(m,375)
  shot(m,'v3-mobile-peek-sheet-375-paper.png')
  peek.get_by_role('button',name='Close peek').tap();assert not peek.is_visible()
  r=m.locator('.nr-reading [data-reference="thm:lagrange_grp"]').first;r.scroll_into_view_if_needed();before=m.url;r.tap();m.wait_for_selector('.nr-peek-sheet');assert m.url==before;peek.get_by_role('button',name='Jump to Source').tap();m.wait_for_url('**/read/ch-03*')
  goto(m,theme='ink');m.get_by_role('button',name='Toggle outline').tap();apps=m.locator('.nr-app-views');expect(apps).to_be_visible();assert apps.get_by_role('link').count()==6
  for label in ['Topic Map','Theorem Web','Labs','Sources','Problems','Glossary']:assert apps.get_by_role('link',name=label,exact=True).is_visible()
  expect(m.locator('.nr-tabbar').first).to_contain_text('Outline & Map');nooverflow(m,375);shot(m,'v3-mobile-contents-drawer-375-ink.png')
  for label,url in [('Topic Map','/'),('Labs','/labs'),('Sources','/sources'),('Problems','/problems'),('Glossary','/glossary'),('Theorem Web','/?lens=web')]:
   apps.get_by_role('link',name=label,exact=True).tap();m.wait_for_url(base+url);m.wait_for_timeout(250);nooverflow(m,375);goto(m);m.get_by_role('button',name='Toggle outline').tap()
  assert not remote,remote;assert not errors,errors
  b.close();server.shutdown();print('Reader signifiers, 200ms hover, real touch Peek, live lab state and dimensions, 6-way mobile drawer and local-first scratchpad PASS; zero offsite requests/browser errors.')
if __name__=='__main__':run()
