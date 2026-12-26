"""Exercise the 12 foundations modules standalone on the real browser; app routes tested in integration."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import argparse, json, os, threading
from playwright.sync_api import sync_playwright
SLUGS=["primitive-root-iso","homeomorphism-studio","cayley-word-reducer","ideal-quotient-grid","gaussian-euclidean-ufd","banach-contraction-cauchy","finite-topology-axioms","punctured-path-homotopy","open-cover-compactness","lagrange-interpolation-basis","jordan-staircase-powers","dual-covectors-tensors"]
ROOT=Path(__file__).resolve().parents[1]
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args()
    if args.output: args.output.mkdir(parents=True,exist_ok=True)
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(ROOT/'site')))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    errors=[];results=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM_PATH') or None)
        page=browser.new_page(viewport={'width':375,'height':812},device_scale_factor=1)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.route('**/__foundation_fixture__',lambda r:r.fulfill(content_type='text/html',body='<!DOCTYPE html><meta name="viewport" content="width=device-width, initial-scale=1"><style>:root{--paper:#fff;--ink:#202020;--accent-prototype:#a01e3e}body{margin:8px}</style><main id="lab"></main>'))
        origin='http://127.0.0.1:'+str(server.server_port)
        page.goto(origin+'/__foundation_fixture__')
        for slug in SLUGS:
            page.evaluate("""async slug=>{let m=await import('/edition/labs/'+slug+'.js');window.mod=m;window.changes=[];window.app=m.mount(lab,{mode:'page',onStateChange:s=>changes.push(s)});}""",slug)
            assert page.locator('svg.rl-plot').count()==1
            checks=0
            def check():
                nonlocal checks
                checks+=1
                text=page.locator('.rl-output').inner_text()
                assert text.strip() and 'NaN' not in text and 'undefined' not in text,(slug,text)
                assert page.evaluate('document.documentElement.scrollWidth')<=375,(slug,'overflow')
                assert page.evaluate("Array.from(lab.querySelectorAll('button,select,input')).every(x=>x.getBoundingClientRect().height>=44)"),(slug,'target height')
            check()
            opts=page.locator('select').first.locator('option').evaluate_all('(xs)=>xs.map(x=>x.value)') if page.locator('select').count() else []
            for opt in opts:
                page.locator('select').first.select_option(opt)
                check()
                sliders=page.locator('input[type=range]')
                if sliders.count():
                    sl=sliders.first;sl.focus();sl.press('ArrowRight');check()
            if opts:page.locator('select').first.select_option(opts[0])
            buttons=page.locator('button')
            if buttons.count():buttons.first.click();check()
            handles=page.locator('svg [data-drag]')
            if handles.count():
                bb=handles.first.bounding_box()
                if bb:
                    x=bb['x']+bb['width']/2;y=bb['y']+bb['height']/2
                    page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+8,y-5,steps=3);page.mouse.up();check()
            assert page.evaluate('changes.length')>0,slug
            state=page.evaluate('app.snapshot()')
            page.evaluate("""s=>{app.dispose();if(lab.children.length)throw Error('not disposed');window.app=mod.mount(lab,{mode:'board',initialState:s});}""",state)
            assert page.evaluate('app.snapshot()')==state,(slug,'state')
            check()
            if args.output:page.locator('#lab').screenshot(path=str(args.output/(slug+'.png')))
            results.append(dict(slug=slug,checks=checks,saved=state))
            page.evaluate('app.dispose()')
        browser.close()
    server.shutdown()
    assert not errors,errors
    if args.output:(args.output/'inventory.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'PASS: {len(results)} real modules; {sum(r["checks"] for r in results)} exercised states; 375px controls, SVG output, restoration and disposal.')
if __name__=='__main__':main()
