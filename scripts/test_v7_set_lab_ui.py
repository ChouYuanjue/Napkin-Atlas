
"""Real Chromium interaction and restored state checks, set-theory modules #85–92."""
import functools,http.server,os,pathlib,threading
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
IDS=('cantor-diagonal-zfc','ordinal-arithmetic-von-neumann','goodstein-ordinal-stepper','cardinal-bijection-cofinality','toy-model-levy-collapse','forcing-tree-names','delta-system-ccc-forcing','sets-functions-fibers')
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
HTML='''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><link rel=stylesheet href=/edition/tokens.css><link rel=stylesheet href=/edition/edition.css><main id=lab></main><script type=module>const p=new URLSearchParams(location.search),id=p.get('id');const {mount}=await import('/edition/labs/'+id+'.js');document.documentElement.dataset.theme=p.get('theme')||'paper';window.changes=0;window.ctx=mount(document.querySelector('main'),{mode:p.get('mode')||'page',initialState:JSON.parse(sessionStorage.getItem(id)),onStateChange:x=>{changes++;sessionStorage.setItem(id,JSON.stringify(x))}});</script>'''
def run():
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'));threading.Thread(target=server.serve_forever,daemon=True).start();base='http://127.0.0.1:'+str(server.server_port)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'));page=browser.new_page(viewport={'width':375,'height':812});errors=[];external=[];failed=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:external.append(r.url) if not r.url.startswith(base) else None);page.on('requestfailed',lambda r:failed.append((r.url,r.failure)));page.route('**/set-stage-test*',lambda r:r.fulfill(content_type='text/html',body=HTML))
            def select(k,t):page.get_by_role('combobox',name=k,exact=True).select_option(label=t)
            def btn(k):page.get_by_role('button',name=k,exact=True).click()
            def move(k,key='End'):page.get_by_role('slider',name=k,exact=True).press(key)
            def out():return page.locator('.rl-output').inner_text()
            def controls():
                page.wait_for_function('document.querySelector("link[data-reader-lab]").sheet !== null');page.evaluate('document.fonts.ready')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),page.url
                dims=page.locator('button,select,input[type=range]').evaluate_all('(xs)=>xs.filter(x=>x.getBoundingClientRect().height<44).map(x=>x.getAttribute("aria-label"))')
                assert not dims,dims
            def change(i):
                if i==0:
                    page.locator('[data-cell="2,2"]').click();assert 'Matching rows: 0' in out();select('Experiment','Pairs and well-ordering');select('Ordering','ℚ>0 (usual)');assert '1/2 > 1/3 > 1/4' in out()
                if i==1:
                    select('Expressions','ω + 1 versus ω');assert 'maximum' in out();select('Experiment','Cumulative hierarchy');move('Hierarchy stage k');move('Set index');assert '|V4| = 16' in out()
                if i==2:
                    select('Seed','3')
                    for _ in range(5):btn('Step')
                    assert 'a_7 = 0' in out()
                    select('Seed','4');btn('Step');assert 'a_3 = 26' in out() and 'ω^(ω)' in out()
                    select('Seed','11');btn('Step');assert 'a_3 = 84' in out();btn('Auto-step');page.wait_for_function('ctx.snapshot().steps>=2');btn('Pause');assert 'a_4 = 1027' in out() or page.evaluate('ctx.snapshot().steps')>=3
                if i==3:
                    page.locator('[data-grid="3,2"]').click();assert '(3, 2) ↦ 14' in out();select('Experiment','Cofinality');select('Cardinal','ω₁');btn('Extend ladder');assert 'cof(ω₁)=ω₁' in out()
                if i==4:
                    select('Inspect axiom','PowerSet');assert 'P^ω(2)=3' in out();select('Inspect axiom','Pairing');assert 'not satisfied' in out() and '{1}' in out()
                    select('Model','Vω');assert 'satisfied' in out();select('Experiment','Mostowski collapse');btn('Run Mostowski collapse');assert 'Transitive image set = 4' in out()
                    move('Container node','Home');move('Member node','Home');btn('Toggle membership');btn('Run Mostowski collapse');assert 'cycle' in out();btn_check=out();select('Graph preset','Ordinal chain');btn('Run Mostowski collapse');assert 'Transitive image set = 4' in out()
                if i==5:
                    btn('Extend G');assert '011 ∈ G”: true' in out() and 'Activated name members: 0' in out();btn('Extend G');btn('Extend G');assert 'pending' not in out()
                if i==6:
                    assert 'Conflicting shared' in out();select('Condition','q');select('Coordinate','(1,1)');btn('Cycle value · unset / 0 / 1');assert 'Compatible:' in out()
                    select('Experiment','Delta-system family');btn('Extract Delta-system');assert 'Pigeonhole guarantees' in out() and 'p1 & p5' in out()
                if i==7:
                    assert 'Injective ×' in out();select('Source','a₂');select('Destination','b₂');btn('Set arrow');assert 'Bijective ✓' in out()
                    select('Experiment','Equivalence relations');btn('Toggle relation cell');assert 'Symmetric ×' in out();btn('Two equivalence classes');assert 'X/~ = ' in out()
            shot=os.getenv('V7_LAB_SHOTS');sh=pathlib.Path(shot) if shot else None
            if sh:sh.mkdir(parents=True,exist_ok=True)
            for i,slug in enumerate(IDS):
                page.goto(base+'/set-stage-test?id='+slug);page.wait_for_function('window.ctx!=null');controls();change(i);assert page.evaluate('changes>=2'),slug;controls();snap=page.evaluate('ctx.snapshot()')
                for theme,mode in [('paper','page'),('sepia','inline'),('ink','board')]:
                    page.goto(base+'/set-stage-test?id='+slug+'&theme='+theme+'&mode='+mode);page.wait_for_function('window.ctx!=null');assert page.evaluate('ctx.snapshot()')==snap,slug;controls()
                    if sh and theme=='ink':page.screenshot(path=str(sh/(slug+'-375.png')),full_page=True)
                if sh:
                    page.set_viewport_size({'width':1280,'height':800});page.evaluate("document.documentElement.dataset.theme='paper'");page.screenshot(path=str(sh/(slug+'-1280.png')),full_page=True);page.set_viewport_size({'width':375,'height':812})
                page.evaluate('ctx.dispose()');assert not page.locator('main').inner_html(),slug
            assert not errors,errors;assert not external,external;assert not failed,failed;browser.close();print('PASS: 8 substantive lab workflows; 24 mobile theme/mode remounts, 2+ actual user mutations per lab, persisted state equality, >=44px controls, no overflow, requests or JS errors.')
    finally:server.shutdown();server.server_close()
if __name__=='__main__':run()
