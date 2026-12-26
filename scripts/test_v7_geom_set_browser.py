"""Exercise the 12 V7 geometry/set-theory modules on actual Chromium; no mock math."""
import argparse, functools, http.server, json, os, pathlib, threading
from playwright.sync_api import sync_playwright
ROOT=pathlib.Path(__file__).resolve().parents[1]
SLUGS='cup-product-ring-lab ideal-variety-dictionary zariski-distinguished-open projective-cone-charts bezout-hilbert-pascal hyperbola-pullback-lab sheaf-gluing-stalks localization-primes-lab spec-krull-closure spec-gallery-2d scheme-morphism-fibers cauchy-hamel-zorn-climber'.split()
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*_):pass
def run():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=pathlib.Path);out=ap.parse_args().output
    if out:out.mkdir(parents=True,exist_ok=True)
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'));page=browser.new_page(viewport={'width':375,'height':812})
        errors=[];ext=[];res=[];page.on('pageerror',lambda e:errors.append(str(e)))
        base='http://127.0.0.1:'+str(srv.server_port)
        page.on('request',lambda r:ext.append(r.url) if not r.url.startswith(base+'/') else None)
        page.route('**/__geom_fixture__',lambda r:r.fulfill(content_type='text/html',body='<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/edition/tokens.css"><link rel="stylesheet" href="/edition/edition.css"><main id="lab" style="width:100%;min-width:0"></main>'))
        page.goto(base+'/__geom_fixture__')
        for slug in SLUGS:
            page.evaluate("""async id=>{window.m=await import('/edition/labs/'+id+'.js');window.states=[];window.app=m.mount(lab,{mode:'page',onStateChange:s=>states.push(s)})}""",slug)
            count=[0]
            def chk():
                count[0]+=1
                s=page.locator('.rl-output').inner_text()
                assert s and 'NaN' not in s and 'undefined' not in s,(slug,s)
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"),(slug,'overflow',page.evaluate("document.documentElement.scrollWidth"))
                assert page.evaluate("Array.from(lab.querySelectorAll('button,select,input')).filter(e=>e.getClientRects().length).every(e=>e.getBoundingClientRect().height>=43.9)"),(slug,'tap target')
                assert not errors,errors
            def msg(s): assert s in page.locator('.rl-output').inner_text(),(slug,s,page.locator('.rl-output').inner_text())
            def choose(name,val):page.get_by_label(name,exact=True).select_option(val);chk()
            def click(name):page.get_by_role('button',name=name,exact=True).click();chk()
            def slide(name,d):page.get_by_label(name,exact=True).focus();page.keyboard.press(d);chk()
            chk()
            initial=page.locator('.rl-output').inner_text()
            if slug=='cup-product-ring-lab':
                msg('α ∪ α = β');choose('Twin pair','ℝP² / S¹ ∨ S²');msg('α ∪ α = β');choose('View','Triangulated torus');msg('Alexander–Whitney evaluation sums to 1')
            elif slug=='ideal-variety-dictionary':
                msg('length-two point');choose('Operation','√I');choose('Ideal I','4');msg('non-radical')
            elif slug=='zariski-distinguished-open':
                msg('D((x)(y))');choose('Inspect','D(x) ∪ D(y)');msg('not D(h)');choose('Space','A¹');msg('ℂ[x]')
            elif slug=='projective-cone-charts':
                choose('Chart','y=1');slide('Line parameter','Home');msg('[0:1:0]');slide('Nonzero scaling λ','ArrowRight');msg('after scaling')
            elif slug=='bezout-hilbert-pascal':
                click('Tangent / triple-root preset');msg('multiplicity 2');choose('Mode','Pascal');slide('Point 1 angle','ArrowRight');slide('Cubic pencil α','ArrowRight');msg('collinearity determinant: 0')
            elif slug=='hyperbola-pullback-lab':
                choose('Number of punctures','2');slide('a₂','ArrowRight');choose('Mode','Pullback');msg('Exclude -1, 1')
            elif slug=='sheaf-gluing-stalks':
                msg('gluing axiom fails');choose('Presheaf','Locally Constant');msg('Unique glued section');choose('Mode','Stalks');msg('Germs at p: equal')
            elif slug=='localization-primes-lab':
                msg('witness u=4');choose('Ring & localization','(ℤ/60)[1/5]');msg('ℤ/12');choose('Inspect prime','2');msg('removed')
            elif slug=='spec-krull-closure':
                msg('Krull dimension = 1');choose('Ring','ℂ[x,y]/(xy)');msg('V((x))');choose('Prime','1');msg('V((y))')
            elif slug=='spec-gallery-2d':
                msg('𝔽₉');slide('Prime index','ArrowLeft');msg('ℚ(i)');choose('Scheme','Spec k[x]/(x³−5x²) (char 0)');msg('Double point')
            elif slug=='scheme-morphism-fibers':
                msg('(2+i) and (2−i)');choose('Target prime','2');msg('multiplicity 2');choose('Ring map','ℂ[y] → ℂ[x], y↦x²');msg('ℂ[x]/(x²)')
            elif slug=='cauchy-hamel-zorn-climber':
                msg('> 9000');slide('Coefficient of 1','ArrowRight');choose('Mode','Zorn');choose('Poset','ℕ with usual order');click('Extend chain');msg('No maximal element')
            assert page.locator('.rl-output').inner_text()!=initial,slug
            assert page.evaluate('states.length>=2'),slug
            saved=page.evaluate('app.snapshot()');page.evaluate("""s=>{app.dispose();if(lab.children.length)throw Error('dispose');window.app=m.mount(lab,{mode:'board',initialState:s})}""",saved)
            assert page.evaluate('app.snapshot()')==saved,slug
            for theme in ('sepia','ink','paper'):
                page.evaluate('theme=>document.documentElement.dataset.theme=theme',theme);chk()
                if out and theme=='ink':page.locator('#lab').screenshot(path=str(out/(slug+'-mobile.png')))
            page.set_viewport_size({'width':1280,'height':812});chk()
            if out:page.locator('#lab').screenshot(path=str(out/(slug+'-desktop.png')))
            page.set_viewport_size({'width':375,'height':812});res.append({'slug':slug,'states_checked':count[0],'snapshot':saved,'readout':page.locator('.rl-output').inner_text()});page.evaluate('app.dispose()')
        assert not errors and not ext,(errors,ext);browser.close()
    srv.shutdown()
    if out:(out/'states.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS:',len(res),'labs,',sum(x['states_checked'] for x in res),'Chromium states, 375px / 1280px, 3 themes, state restore, no offsite requests/errors')
if __name__=='__main__':run()
