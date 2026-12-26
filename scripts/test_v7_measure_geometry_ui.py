"""Real-browser interaction, replay, responsive, and evidence checks for Neon Labs #37–48.
Serves the actual local ES modules, Reader kit, and theme CSS. No external assets or database.
"""
import argparse,functools,json,os,threading
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
IDS=['outer-measure-cover','lebesgue-horizontal-slicing','fatou-dct-witch-hat','pontryagin-dual-compass','lln-skeleton-st-petersburg','martingale-optional-stopping','total-derivative-tangent','angle-form-closed-exact','stokes-cell-pullback','manifold-charts-regular-val','riemann-sphere-torus-atlas','holomorphic-degree-fibers']
HTML="""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/edition/tokens.css"><link rel="stylesheet" href="/edition/labs.css"><style>body{margin:0;background:var(--bg-canvas);color:var(--ink-primary)}main{max-width:960px;margin:0 auto;padding:10px;box-sizing:border-box}h1{font:600 1.35rem Georgia}</style></head><body><main class="napkin-lab"><h1></h1><div id="host" class="lab-interactive"></div></main><script type="module">
const p=new URLSearchParams(location.search),id=p.get('id');const {mount}=await import('/edition/labs/'+id+'.js');document.querySelector('h1').textContent=id.replaceAll('-',' ');let live,opts={mode:'page',initialState:null,onStateChange:s=>window.last=s};window.launch=(mode,state)=>{live?.dispose();opts.mode=mode;opts.initialState=state;live=mount(document.querySelector('#host'),opts);window.snap=()=>live.snapshot();window.kill=()=>live.dispose()};launch('page',null);window.ready=true;</script></body></html>"""
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path.startswith('/harness?'):
   raw=HTML.encode();self.send_response(200);self.send_header('content-type','text/html');self.send_header('content-length',str(len(raw)));self.end_headers();self.wfile.write(raw)
  else:super().do_GET()
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--evidence-dir',type=Path);a=parser.parse_args();dest=a.evidence_dir
 if dest:dest.mkdir(parents=True,exist_ok=True)
 srv=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT/'site')));threading.Thread(target=srv.serve_forever,daemon=True).start()
 traces=[];base='http://127.0.0.1:'+str(srv.server_port);exe=os.environ.get('CHROMIUM_PATH')
 if not exe:
  win=Path(os.environ.get('LOCALAPPDATA',''))/'ms-playwright/chromium_headless_shell-1187/chrome-win/headless_shell.exe'
  if win.is_file():exe=str(win)
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=exe,headless=True)
   pg=browser.new_page(viewport={'width':1120,'height':800},device_scale_factor=1);errors=[];offsite=[]
   pg.on('pageerror',lambda e:errors.append(str(e)));pg.on('request',lambda req:offsite.append(req.url) if not req.url.startswith(base+'/') else None)
   for id in IDS:
    pg.set_viewport_size({'width':1120,'height':800});pg.goto(base+'/harness?id='+id);pg.wait_for_function('window.ready===true');pg.wait_for_selector('svg.rl-plot')
    base_state=pg.evaluate('snap()');opts=pg.locator('select').first.locator('option').evaluate_all('(xs)=>xs.map(x=>x.value)');trace={'id':id,'presets':[],'base':base_state}
    for i,opt in enumerate(opts):
     pg.locator('select').first.select_option(opt)
     output=pg.locator('.rl-output').inner_text();assert len(output)>30,(id,opt,output)
     assert pg.locator('svg.rl-plot > *').count()>=3,(id,opt)
     r=pg.locator('input[type=range]').first
     if r.count():
      before=pg.evaluate('snap()');r.focus();r.press('ArrowRight');r.press('ArrowRight')
      if before==pg.evaluate('snap()'):r.press('ArrowLeft')
      assert before!=pg.evaluate('snap()'),(id,opt,'keyboard control');assert pg.evaluate('window.last!==undefined')
     if dest:pg.locator('main').screenshot(path=str(dest/(id+'-view-'+str(i)+'.png')))
     trace['presets'].append({'view':opt,'output':pg.locator('.rl-output').inner_text(),'state':pg.evaluate('snap()')})
    for theme in ['paper','sepia','ink']:
     pg.set_viewport_size({'width':375,'height':800});pg.evaluate('(theme)=>document.documentElement.dataset.theme=theme',theme)
     pg.evaluate('s=>window.launch("board",s)',base_state);assert pg.evaluate('document.documentElement.scrollWidth<=375'),(id,theme,'overflow')
     assert pg.locator('svg').bounding_box()['width']>150
     assert pg.locator('select,input[type=range],button').evaluate_all('(xs)=>xs.every(x=>x.getBoundingClientRect().height>=43.9)'),(id,theme,'targets')
    saved=pg.evaluate('snap()');pg.evaluate('s=>window.launch("inline",s)',saved);assert saved==pg.evaluate('snap()'),(id,'snapshot')
    if dest:pg.locator('main').screenshot(path=str(dest/(id+'-mobile-ink.png')))
    pg.evaluate('kill()');assert pg.locator('#host *').count()==0;traces.append(trace)
   # True pointer events on the loop center and radius plus equivalent keyboard sliders.
   pg.set_viewport_size({'width':980,'height':800});pg.goto(base+'/harness?id=angle-form-closed-exact');pg.wait_for_function('window.ready===true')
   target=pg.locator('[aria-label="Drag circle center"]');box=target.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2;pg.mouse.move(x,y);pg.mouse.down();pg.mouse.move(x+24,y+10,steps=4);pg.mouse.up();assert abs(pg.evaluate('snap().x'))>.01
   assert not errors,errors;assert not offsite,offsite
   if dest:(dest/'interaction-traces.json').write_text(json.dumps({'coverage':'isolated production modules and styles','errors':errors,'externalRequests':offsite,'traces':traces},ensure_ascii=False,indent=2),encoding='utf8')
   print(f'{len(IDS)} actual modules; {sum(len(t["presets"]) for t in traces)} selectable views, 36 mobile theme checks, 12 inline restores and disposal checks; real pointer and keyboard; no JS errors or external requests.')
   browser.close()
 finally:srv.shutdown();srv.server_close()
if __name__=='__main__':main()
