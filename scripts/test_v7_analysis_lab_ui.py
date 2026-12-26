
"""Exercise 11 analysis/quantum/measure modules independently of the V7 shell."""
import functools, http.server, os, pathlib, threading
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
IDS=('deutsch-jozsa-interference','riemann-rearrangement-limsup','padic-ultrametric-tree','secant-mvt-smoothness','taylor-radius-nonanalytic','riemann-tagged-mesh','cauchy-integral-boundary','argument-principle-winding','branch-cut-monodromy','braid-commutator-quintic','sigma-algebra-cantor-devil')
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
HTML='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel=stylesheet href=/edition/tokens.css><link rel=stylesheet href=/edition/edition.css><main id="lab"></main><script type=module>
const p=new URLSearchParams(location.search),id=p.get('id');const {mount}=await import('/edition/labs/'+id+'.js');document.documentElement.dataset.theme=p.get('theme')||'paper';window.changes=0;window.ctx=mount(document.querySelector('main'),{mode:p.get('mode')||'page',initialState:JSON.parse(sessionStorage.getItem(id)),onStateChange:x=>{changes++;sessionStorage.setItem(id,JSON.stringify(x))}});</script>'''
def run():
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'));threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'));page=browser.new_page(viewport={'width':375,'height':812});errors=[];external=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:external.append(r.url) if not r.url.startswith(base) else None);page.route('**/analysis-stage-test*',lambda r:r.fulfill(content_type='text/html',body=HTML))
            def select(k,t):page.get_by_role('combobox',name=k,exact=True).select_option(label=t)
            def btn(k):page.get_by_role('button',name=k,exact=True).click()
            def move(k,key='End'):page.get_by_role('slider',name=k,exact=True).press(key)
            def out():return page.locator('.rl-output').inner_text()
            def change(i):
                if i==0:select('Oracle','Constant 1');move('Circuit step');assert 'P(0…0) = 1' in out();select('Oracle','Custom balanced');btn('Swap with 2');assert 'P(0…0) = 0' in out()
                if i==1:select('Experiment','Limsup / liminf');select('Sequence','sin(n)');move('Knife level y');assert 'strictly below: yes' in out()
                if i==2:select('Prime p','5');select('x','7/5');assert 'x ∉ ℤₚ' in out()
                if i==3:select('Experiment','Mean value / Rolle');select('Function','|x|');assert 'does not apply' in out()
                if i==4:select('Function','Flat function');move('Degree');assert 'smooth does not imply analytic' in out()
                if i==5:btn('Bisect active interval');select('Function','Dirichlet 𝟙ℚ');select('Tag rule','Irrational interior');assert 'tagged sum 0' in out()
                if i==6:select('Holomorphic function','exp(z)');select('Boundary samples','8');move('Re(a) / R');assert 'Discrete contour integral' in out() and 'Near contour boundary' in out() and '|a|/R' in out() and page.evaluate('ctx.snapshot().u')>.8
                if i==7:select('Editing','Pole');move('Real coordinate');assert 'Z − P = 1' in out()
                if i==8:select('Function','√(z(z−1))');select('Loop','Around both');assert 'sheet shift = 2 modulo 2' in out()
                if i==9:btn('Run commutator');page.wait_for_function("ctx.snapshot().t>=4",timeout=10000);assert 'phase returns to 1' in out()
                if i==10:select('Construction','Cantor set / staircase');move('Construction depth');assert '64 intervals' in out()
            shot=os.getenv('V7_LAB_SHOTS');sh=pathlib.Path(shot) if shot else None
            if sh:sh.mkdir(parents=True,exist_ok=True)
            for i,slug in enumerate(IDS):
                page.goto(base+'/analysis-stage-test?id='+slug);page.wait_for_function('window.ctx!=null');change(i);assert page.evaluate('changes>0'),slug
                snap=page.evaluate('ctx.snapshot()')
                drag={3:'a',5:'c1',6:'a',7:'z0',8:'ctr'}.get(i)
                if drag:
                    handle=page.locator('[data-drag="'+drag+'"]');handle.scroll_into_view_if_needed();bb=handle.bounding_box();px=bb['x']+bb['width']/2;py=bb['y']+bb['height']/2
                    page.mouse.move(px,py);page.mouse.down();page.mouse.move(px-9,py+5,steps=4);page.mouse.up();assert page.evaluate('ctx.snapshot()')!=snap,('drag',slug);snap=page.evaluate('ctx.snapshot()')
                for theme,mode in [('paper','page'),('sepia','inline'),('ink','board')]:
                    page.goto(base+'/analysis-stage-test?id='+slug+'&theme='+theme+'&mode='+mode);page.wait_for_function('window.ctx!=null');assert page.evaluate('ctx.snapshot()')==snap,slug
                    assert page.evaluate('document.documentElement.scrollWidth<=375'),slug
                    assert page.locator('button,select,input[type=range]').evaluate_all('(xs)=>xs.every(x=>x.getBoundingClientRect().height>=44)'),slug
                    if sh and theme=='ink':page.screenshot(path=str(sh/(slug+'-375.png')),full_page=True)
                if sh:
                    page.set_viewport_size({'width':1040,'height':780});page.evaluate("document.documentElement.dataset.theme='paper'");page.screenshot(path=str(sh/(slug+'-1040.png')),full_page=True);page.set_viewport_size({'width':375,'height':812})
                page.evaluate('ctx.dispose()');assert not page.locator('main').inner_html(),slug
            assert not errors,errors;assert not external,external;browser.close();print('PASS: 11 distinct Chromium workflows, 33 mobile theme/mode re-mounts, saved-state round trips, >=44px controls, no overflow, no external requests or JS errors.')
    finally:server.shutdown();server.server_close()
if __name__=='__main__':run()
