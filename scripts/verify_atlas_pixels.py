"""Real pixel-difference gate for source arrows, names, active workspace, and responsive rendering."""
import argparse,os,pathlib,io,tempfile,threading,http.server,functools,json
from PIL import Image,ImageChops
from playwright.sync_api import sync_playwright
R=pathlib.Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
def changed(a,b):
    x=Image.open(io.BytesIO(a)).convert('RGB');y=Image.open(io.BytesIO(b)).convert('RGB')
    d=ImageChops.difference(x,y);return sum(max(v)>8 for v in d.getdata())
def run(out):
    out.mkdir(parents=True,exist_ok=True)
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=R/'site'));threading.Thread(target=srv.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(srv.server_port)+'/';counts={};errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        for theme in ['paper','sepia','ink']:
            p=browser.new_page(viewport={'width':1280,'height':800},device_scale_factor=1);p.on('pageerror',lambda e:errors.append(str(e)))
            p.add_init_script("localStorage.setItem('napkin-edition-theme',"+json.dumps(theme)+")");p.goto(url);p.wait_for_selector('.at-overview');p.evaluate('document.fonts.ready');p.mouse.move(1260,24);p.wait_for_timeout(120)
            assert p.locator('html').get_attribute('data-theme')==theme
            assert p.locator('.at-board-menu [data-action=path]').count()==0 and p.locator('#theme-cycle').is_visible() and p.locator('#tools-open').is_visible()
            full=p.screenshot();(out/f'verify-canvas-1280-{theme}.png').write_bytes(full)
            for edge in ['required','optional']:
                node=p.add_style_tag(content='.at-edges path.'+edge+'{visibility:hidden!important}');p.wait_for_timeout(60);off=p.screenshot();node.evaluate('n=>n.remove()');d=changed(full,off);counts[theme+'-'+edge]=d;assert d>450,(theme,edge,d)
            for w,h in [(1440,900),(820,1180),(1280,800)]:
                p.set_viewport_size({'width':w,'height':h});p.get_by_role('button',name='Fit to view').click();p.wait_for_timeout(70)
                trunc=p.locator('.at-overview strong').evaluate_all("els=>els.filter(e=>e.scrollWidth>e.clientWidth).map(e=>e.textContent)");assert not trunc,(theme,w,trunc)
            if theme!='paper':p.close();continue
            # Pin the actual theorem from the actual book, then draw in the canonical overlay.
            p.locator('button[data-node="abs-alg"]').click();p.locator('.at-chlinks a').first.click()
            theorem=p.locator('.statement.theorem').first;theorem.wait_for(state='attached');theorem.get_by_role('button',name='Pin to Napkin',exact=True).click()
            p.locator('header a[data-page=atlas]').click();p.wait_for_selector('.at-book_pin');p.get_by_role('button',name='Sketch & Pin').click();p.get_by_role('button',name='Pen (D)').click()
            p.mouse.move(230,428);p.mouse.down()
            for x,y in [(244,414),(259,419),(273,410),(289,423),(310,413),(324,422)]:p.mouse.move(x,y,steps=5)
            p.mouse.up();p.get_by_role('button',name='Select (V)').click();p.locator('button[data-node="cat-th"]').click()
            p.get_by_role('button',name='Trace Shortest Path Here').click(timeout=3500);p.mouse.move(1260,24);p.wait_for_timeout(360)
            assert p.locator('.at-summary').is_visible() and p.locator('.at-inspector').is_visible() and p.locator('.at-book_pin').is_visible()
            assert p.locator('[data-stroke]').count()==1 and p.locator('.at-edges .route').count()>0
            p.screenshot(path=out/'verify-canvas-inspector-path.png')
            normal=p.screenshot();noink=p.add_style_tag(content='.at-ink{visibility:hidden!important}');p.wait_for_timeout(80);di=changed(normal,p.screenshot());assert di>80,di;noink.evaluate('n=>n.remove()');counts['personal-ink-pixels']=di
            p.close()
        assert not errors,errors
        browser.close()
    srv.shutdown();print('PASS actual paint; title scrollWidth <= clientWidth at 1440/1280/820; no duplicate Path; real source theorem pin, pencil ink and selected path. Changed pixels:',counts)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=pathlib.Path,default=R/'.test-tmp'/'screens'/'atlas-verify');run(p.parse_args().output)
