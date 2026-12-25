"""Real Chromium interaction tests for the Atlas module and its integration contract."""
import os, argparse, tempfile, pathlib, threading, functools, http.server, json, time
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
HARNESS='''<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>*{box-sizing:border-box}body{margin:0}header{height:56px}</style></head><body><header>Napkin</header><main id="atlasRoot"></main><script type=module>import {mountAtlas,pinToBoard} from '/edition/atlas.js';
const catalog=await fetch('/catalog.json').then(r=>r.json()),db={async get(s,k){return JSON.parse(localStorage.getItem(s+':'+k))},async set(s,k,v){localStorage.setItem(s+':'+k,JSON.stringify(v))},async all(s){return Object.keys(localStorage).filter(k=>k.startsWith(s+':')).map(k=>JSON.parse(localStorage.getItem(k)))}};const ctx={catalog,db,navigate:u=>location.href=u,chapterURL:(n,a='')=>'/read/'+n+(a?'#'+a:''),onCleanup:f=>{},labs:[{id:'dihedral-cayley',chapter:1,title:'Dihedral Cayley'}],mountLab(r,id){r.innerHTML='<button>Live test lab</button>'},toast:console.log};window.pinTest=()=>pinToBoard(ctx,{chapter:1,anchor:'def:group',title:'Pinned definition',html:'Original excerpt'});await mountAtlas(document.querySelector('main'),ctx);</script></body></html>'''
def run():
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'))
    thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
    url=f'http://127.0.0.1:{srv.server_port}/atlas-test'; errors=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"));page=b.new_page(viewport={'width':1440,'height':900});page.route('**/atlas-test*',lambda r:r.fulfill(content_type='text/html',body=HARNESS));page.on('pageerror',lambda e: errors.append(str(e)));page.goto(url)
        island=page.locator('button[data-node="abs-alg"]');island.wait_for();assert page.locator('.at-overview').count()==19
        for label,sz in [('desktop',(1440,900)),('laptop',(1280,800)),('tablet',(820,1180))]:
            page.set_viewport_size(dict(zip(('width','height'),sz)));page.get_by_role('button',name='Fit to view').click();page.wait_for_timeout(60)
            rects=page.locator('.at-overview').evaluate_all('(els)=>els.map(e=>{let{x,y,width:w,height:h}=e.getBoundingClientRect();return [x,y,w,h]})')
            for i,(x,y,w,h) in enumerate(rects):
                assert x>=-1 and y>=55 and x+w<=sz[0]+1 and y+h<=sz[1]+1,(sz,x,y,w,h)
                for X,Y,W,H in rects[:i]:assert not (x<X+W and X<x+w and y<Y+H and Y<y+h),('overlap',label,rects)
        page.set_viewport_size({'width':1440,'height':900});page.get_by_role('button',name='Fit to view').click();island.click();assert page.locator('.at-chlinks a[href="/read/1"]').is_visible()
        page.get_by_role('button',name='Trace Shortest Path Here').click();page.locator('.at-path-control select').select_option('ch-85');assert page.locator('.at-summary ol a').count()>3;assert page.locator('.at-summary a.at-primary').is_visible();page.get_by_role('button',name='Close path finder').click();page.get_by_role('button',name='Close inspector').click()
        page.locator('.at-board-dropdown summary').click();page.locator('.at-board-menu select').select_option('+');page.get_by_role('textbox',name='New blank napkin board').fill('Test board');page.get_by_role('button',name='Create board').click();page.wait_for_function("document.querySelector('.at-board-menu select').selectedOptions[0].text==='Test board'")
        field=page.locator('.at-field');page.get_by_role('button',name='Sticky Note (N)').click();field.click(position={'x':450,'y':290});page.get_by_role('textbox',name='Edit sticky note').fill('A test of **persistent ink**');page.get_by_role('button',name='Render sticky note').click();assert page.locator('.at-note-body strong').inner_text()=='persistent ink'
        page.get_by_role('button',name='Pen (D)').click();page.mouse.move(350,550);page.mouse.down();page.mouse.move(410,580,steps=8);page.mouse.up();assert page.locator('[data-stroke]').count()==1
        page.keyboard.press('Control+z');page.wait_for_function("!document.querySelector('[data-stroke]')");page.keyboard.press('Control+Shift+z');page.wait_for_selector('[data-stroke]')
        page.get_by_role('button',name='Done').click();page.get_by_role('button',name='Drop Math Lab',exact=True).click();page.get_by_role('button',name='Dihedral Cayley').click();page.wait_for_selector('.at-live-lab button');page.wait_for_timeout(350)
        page.evaluate('window.pinTest()');page.get_by_role('heading',name='Pinned definition').wait_for();page.wait_for_timeout(250);page.reload();page.wait_for_selector('.at-note-body');assert page.locator('.at-note-body strong').inner_text()=='persistent ink';page.get_by_role('heading',name='Pinned definition').wait_for()
        page.goto(url+'?view=atlas&focus=ch-1');page.wait_for_selector('[data-ch="1"]');page.locator('[data-blue="1"]').first.click();page.locator('[data-section-anchor]').first.click();page.wait_for_function("document.querySelector('.at-peek p')!==null")
        mobile=b.new_page(viewport={'width':390,'height':844});mobile.route('**/atlas-test*',lambda r:r.fulfill(content_type='text/html',body=HARNESS));mobile.goto(url);mobile.get_by_role('link',name='Open Topic Map').wait_for();assert mobile.evaluate('document.documentElement.scrollWidth<=window.innerWidth');assert mobile.locator('.at-mobile-path select option').count()==20
        assert not errors,errors
        print('PASS: source graph, no-overlap first paint at 3 sizes, source chapter links, prerequisite tracing, blank board, text, ink, undo/redo, live lab, pin, reload, inline peek, mobile home; no JS errors.')
        b.close()
    srv.shutdown()
if __name__=='__main__':run()
