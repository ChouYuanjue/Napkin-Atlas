"""Exercise the actual V7 modules in real Chromium. No CDN, accounts, or network beyond loopback."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from urllib.parse import urlsplit
from threading import Thread
import argparse,json,os
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
SLUGS=['plane-curve-charts-infinity','complex-one-form-quiver','riemann-roch-divisor-lab','line-bundle-twist-studio','minimal-poly-conjugates','ring-of-integers-lattice','dedekind-kummer-factorer','minkowski-mousetrap-classgrp','pell-unit-hyperbola','galois-correspondence-lattice','finite-field-frobenius','ramification-efg-tower']
PAGE="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/edition/tokens.css"><link rel="stylesheet" href="/edition/edition.css"><link rel="stylesheet" href="/edition/labs.css"><style>body{margin:0;background:var(--bg-canvas)}main{max-width:1000px;margin:auto;padding:12px;box-sizing:border-box}h1{font:1.55rem Georgia,serif;color:var(--ink-primary)}</style></head><body><main><h1>Napkin Math Labs</h1><div class="napkin-lab"><div id="host" class="lab-interactive"></div></div></main><script type="module">const id=location.hash.slice(1);const mod=await import('/edition/labs/'+id+'.js');const host=document.querySelector('#host');window.events=[];window.boot=(mode,st)=>{window.instance?.dispose();host.dataset.mode=mode;window.instance=mod.mount(host,{mode:mode,initialState:st,onStateChange:s=>window.events.push(structuredClone(s))})};window.boot('page',null);window.done=true;</script></body></html>"""
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*_):pass
 def do_GET(self):
  if self.path=='/__lab_fixture':
   b=PAGE.encode();self.send_response(200);self.send_header('Content-Type','text/html;charset=utf-8');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
  return super().do_GET()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--screenshots',type=Path);ap.add_argument('--chromium',default=os.environ.get('CHROMIUM_PATH'));args=ap.parse_args()
 if args.screenshots:args.screenshots.mkdir(parents=True,exist_ok=True)
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT/'site')));thread=Thread(target=server.serve_forever,daemon=True);thread.start()
 evidence=[];errors=[];outside=[]
 try:
  with sync_playwright() as pw:
   br=pw.chromium.launch(executable_path=args.chromium)
   for width,theme in [(1280,'paper'),(375,'sepia'),(375,'ink')]:
    page=br.new_page(viewport={'width':width,'height':900},device_scale_factor=1)
    page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda req:outside.append(req.url) if urlsplit(req.url).hostname not in {'127.0.0.1',None} else None)
    for i,slug in enumerate(SLUGS):
     # Fragments alone are client-side navigation; full reload is necessary between modules.
     page.goto('about:blank');page.goto(f'http://127.0.0.1:{server.server_port}/__lab_fixture#{slug}');page.wait_for_function('window.done===true');page.evaluate('(theme)=>document.documentElement.dataset.theme=theme',theme)
     before=page.locator('.rl-output').inner_text();assert before and 'NaN' not in before,(slug,before)
     orig=page.evaluate('instance.snapshot()')
     # Primary selector sweeps every preset through actual labeled controls; default alternatives are restored below.
     first=page.locator('select').first;label=first.get_attribute('aria-label');values=first.locator('option').evaluate_all('(xs)=>xs.map(x=>x.value)');seen=[]
     for v in values:
      page.get_by_label(label,exact=True).select_option(v);out=page.locator('.rl-output').inner_text();assert out and 'NaN' not in out and '[object Object]' not in out,(slug,v,out);seen.append(out)
     assert len(set(seen))>=2 or label=='Choose by',(slug,seen)
     page.evaluate('(s)=>boot("inline",s)',orig)
     # Validate every secondary selector dynamically that is present in the initial prescribed state.
     labels=page.locator('select').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("aria-label"))')
     for lab in labels[1:]:
      selector=page.get_by_label(lab,exact=True)
      if selector.count()==0:continue
      opts=selector.locator('option').evaluate_all('(xs)=>xs.map(x=>x.value)')
      if len(opts)>1:selector.select_option(opts[-1])
     slide=page.locator('input[type=range]').first
     if slide.count():
      v=slide.input_value();slide.focus();slide.press('ArrowLeft' if float(v)==float(slide.get_attribute('max')) else 'ArrowRight')
     else:
      sel=page.locator('select').first;sel.focus();sel.press('ArrowDown')
     assert page.evaluate('events.length')>0,slug
     state=page.evaluate('instance.snapshot()');current=page.locator('.rl-output').inner_text();page.evaluate('(s)=>boot("board",s)',state)
     assert page.evaluate('instance.snapshot()')==state,(slug,'restore');assert page.locator('.rl-output').inner_text()==current,(slug,'restored output')
     assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(slug,width,'overflow',page.evaluate('document.documentElement.scrollWidth'))
     page.evaluate('(s)=>boot("page",s)',orig)
     # Exercise pointer-equivalent input in the stage, with arrows/selects as keyboard counterparts.
     if (hit:=page.locator('svg [data-drag]').first).count():
      bounds=hit.bounding_box();x=bounds['x']+bounds['width']/2;y=bounds['y']+bounds['height']/2;page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+14,y+9,steps=3);page.mouse.up()
     if slug=='galois-correspondence-lattice':
      p=page.locator('svg [data-pick]').nth(4);p.click(force=True)
     if slug=='finite-field-frobenius':page.get_by_role('button',name='Step Frobenius').click()
     if slug=='complex-one-form-quiver':page.get_by_role('button',name='Rotate tangent by 90°').click()
     if args.screenshots:page.locator('main').screenshot(path=str(args.screenshots/f'{slug}-{width}-{theme}.png'))
     assert not errors,(slug,errors)
     evidence.append({'slug':slug,'width':width,'theme':theme,'presetCount':len(values),'callbacks':page.evaluate('events.length'),'defaultOutput':before,'state':page.evaluate('instance.snapshot()')})
    page.close()
   br.close()
  assert not outside, outside
  if args.screenshots:(args.screenshots/'observations.json').write_text(json.dumps({'observations':evidence,'errors':errors,'offsiteRequests':outside},ensure_ascii=False,indent=2),encoding='utf8')
  print(f'{len(evidence)} actual Chromium sessions, {sum(x["presetCount"] for x in evidence)} primary preset loads; page/inline/board restore, keyboard/pointer, no overflow, errors or third-party requests.')
 finally:server.shutdown();server.server_close()
if __name__=='__main__':main()
