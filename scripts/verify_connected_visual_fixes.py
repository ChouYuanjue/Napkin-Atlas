"""Final Neon visual recheck: independent unedited PNGs, never overwrites v2 approval frames."""
from pathlib import Path
import argparse,functools,http.server,threading,os,json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
    def copyfile(self,src,dest):
        try: super().copyfile(src,dest)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
def run(output):
    output.mkdir(exist_ok=True,parents=True)
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=ROOT/'site'));threading.Thread(target=srv.serve_forever,daemon=True).start();home=f'http://127.0.0.1:{srv.server_port}/'
    errors=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        def page(theme,w=1280,h=800):
            p=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1)
            p.add_init_script("localStorage.setItem('napkin-edition-theme',"+json.dumps(theme)+")");p.on('pageerror',lambda e:errors.append(str(e)));return p
        p=page('paper');p.goto(home+'?lens=web&seed=sec:example_spec_Zc60');p.wait_for_selector('.dw-card[data-id="sec:example_spec_Zc60"]');p.evaluate('document.fonts.ready');p.wait_for_timeout(200)
        section=p.locator('.dw-card[data-id="sec:example_spec_Zc60"]')
        assert section.locator('h3 math').count()>0 and section.locator('.dw-excerpt').count()==0,'Duplicate or math-flattened section header'
        clipped=p.locator('.dw-card .dw-excerpt.dw-clamped').first;clipped.wait_for();assert clipped.evaluate("e=>getComputedStyle(e).maskImage.includes('linear-gradient')"),'No fade on clamped snippet'
        assert p.locator('.dw-lens-menu select option:checked').text_content()=='Overlay'
        p.screenshot(path=output/'v2-fix-web-unfolded-1280-paper.png')
        cid=clipped.locator('..').get_attribute('data-id');card=p.locator('.dw-card[data-id='+json.dumps(cid)+']');card.get_by_role('button',name='More…',exact=True).click();p.wait_for_timeout(100)
        assert card.locator('.dw-excerpt.dw-more').evaluate("e=>getComputedStyle(e).maskImage")=='none','Expanded preview still masked'
        p=page('ink',375,844);p.goto(home+'?lens=web&seed=prob:akizuki');p.wait_for_selector('.dw-tree .dw-card');p.evaluate('document.fonts.ready')
        assert p.locator('.dw-lens-menu select option:checked').text_content()=='Overlay'
        select=p.locator('.dw-lens-menu select');assert select.evaluate("e=>{const c=document.createElement('canvas').getContext('2d');c.font=getComputedStyle(e).font;return e.clientWidth>c.measureText(e.selectedOptions[0].text).width+23}")
        assert p.evaluate('document.documentElement.scrollWidth===window.innerWidth')
        p.screenshot(path=output/'v2-fix-web-mobile-375-ink.png')
        p=page('paper');p.goto(home);p.wait_for_selector('.at-overview')
        p.locator('button[data-node="lin-alg"]').click();p.wait_for_selector('.at-web-inspector summary');p.wait_for_timeout(100)
        assert p.locator('.at-web-inspector').evaluate("e=>!e.innerText.match(/\\[(?:ref|img):[^\\]]+\\]/)")
        assert p.locator('.at-web-inspector .dw-source-mark').count()>0
        p.locator('.at-inspector').evaluate("e=>{const a=e.querySelector('.at-web-inspector summary').getBoundingClientRect(),b=e.getBoundingClientRect();e.scrollTop+=a.top-b.top-10}")
        p.wait_for_timeout(120);p.screenshot(path=output/'v2-fix-atlas-inspector-1280-paper.png')
        assert not errors,errors
        b.close()
    srv.shutdown();print('PASS one native chevron / Overlay fully visible at 375px; 0px overflow; exact rich section heading once; clamped math faded with expansion unmasked; actual canonical citation labels in Inspector.')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,default=ROOT/'.test-tmp'/'screens'/'connected-fix');run(a.parse_args().output)
