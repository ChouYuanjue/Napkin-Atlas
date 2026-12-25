"""Real Chromium gate for P1.3/P2.2; all 12 labs stateful pins, three viewports, legacy local data."""
from pathlib import Path
from urllib.parse import urlsplit
import argparse,functools,http.server,threading,os,json,time,importlib.util
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parents[1]
CREDIT="Book text and adapted diagrams: Evan Chen and contributors, CC BY-SA 4.0. Original LaTeX source: GPLv3. Independent application code: MIT. Cover illustrations: Jenny Chu and Lanie Deng; original image credits remain in the book."
spec=importlib.util.spec_from_file_location("napkin_serve",P/"serve.py")
serve=importlib.util.module_from_spec(spec);spec.loader.exec_module(serve)
class Quiet(serve.Handler):
    def log_message(self,*a):pass
    def copyfile(self,src,dst):
        try:super().copyfile(src,dst)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
def run(output,skip_about=False,suite="all"):
    output.mkdir(parents=True,exist_ok=True)
    srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(Quiet,directory=str(P/"site")))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{srv.server_port}"
    results=[];errors=[];outside=[];http_errors=[]
    with sync_playwright() as pw:
        exe=next((x for x in [os.getenv("CHROMIUM_PATH") or "",pw.chromium.executable_path,r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe","/usr/bin/chromium"] if Path(x).is_file()),None)
        b=pw.chromium.launch(executable_path=exe)
        def new(w,h,theme):
            ctx=b.new_context(viewport={"width":w,"height":h},device_scale_factor=1,has_touch=w<600,is_mobile=w<600)
            ctx.add_init_script("localStorage.setItem('napkin-edition-theme',"+json.dumps(theme)+")")
            p=ctx.new_page();p.set_default_timeout(25000)
            p.on("pageerror",lambda e:errors.append(str(e)))
            p.on("console",lambda e:errors.append(e.text) if e.type=="error" else None)
            p.on("request",lambda r:outside.append(r.url) if r.url.startswith(("http:","https:")) and not r.url.startswith(base+"/") else None)
            p.on("response",lambda r:http_errors.append((r.status,r.url)) if r.status>=400 else None)
            return ctx,p
        def go(p,route):
            r=p.goto(base+route,wait_until="domcontentloaded");assert r.status==200
            if not route.endswith(".html") and ".html#" not in route:p.wait_for_function("window.napkinReady===true")
        def poll(p,fn,description,timeout=15):
            deadline=time.monotonic()+timeout
            while time.monotonic()<deadline:
                value=fn()
                if value:return value
                p.wait_for_timeout(80)
            raise AssertionError(description)
        def width(p,w):assert p.evaluate("document.documentElement.scrollWidth")<=w+2,(p.url,w,p.evaluate("document.documentElement.scrollWidth"))
        def gallery(p,w,h,theme):
            go(p,"/labs");p.wait_for_selector(".lab-card")
            assert p.locator(".lab-card").count()==12
            cards=p.locator(".lab-card").evaluate_all("els=>els.map(e=>({href:e.getAttribute('href'),svg:e.querySelector('svg')?.getAttribute('data-lab-sketch'),n:e.querySelector('svg')?.childNodes.length,label:e.querySelector('small').textContent}))")
            assert all(c["svg"]==c["href"].split("/")[-1] and c["n"]>0 for c in cards),cards
            assert len({c["svg"] for c in cards})==12
            labels={c["svg"]:c["label"] for c in cards}
            assert "CH. 9-12" in labels["linear-map-2d"] and "CH. 31-32" in labels["complex-contour"] and "CH. 67-69" in labels["commutative-chaser"]
            # Shared exact schematic serialization, Reader and gallery have same viewBox and SVG markup.
            gallery_svg=p.locator('.lab-card-thumb[data-lab-sketch="dihedral-cayley"]').inner_html()
            p.evaluate("document.fonts.ready");width(p,w)
            p.screenshot(path=output/f"labs-gallery-{w}-{h}-{theme}.png")
            return cards,gallery_svg
        for w,h,theme in [(1280,800,"paper"),(820,1180,"sepia"),(375,812,"ink")]:
            ctx,p=new(w,h,theme)
            if suite in ("all","labs"):cards,svg=gallery(p,w,h,theme)
            if suite in ("all","labs") and w!=820:
                for card in cards:
                    id=card["svg"];go(p,card["href"])
                    host=p.locator(".lab-interactive")
                    host.locator("button,select,input").first.wait_for()
                    width(p,w)
                    before=p.evaluate("async id=>{const {db}=await import('/edition/storage.js?v=connected-1');return await db.get('settings','lab:'+id)}",id)
                    state_key=json.dumps(before,ensure_ascii=False,sort_keys=True)
                    # Actual form controls, no fabricated state.
                    sliders=host.locator('input[type=range]:not([disabled])')
                    selections=host.locator('select:not([disabled])')
                    if id=="discrete-fourier":
                        host.get_by_role("button",name="Toggle harmonic 1",exact=True).click()
                    elif sliders.count():
                        slider=sliders.first;slider.scroll_into_view_if_needed();slider.focus()
                        slider.press("ArrowLeft" if slider.evaluate("el=>+el.value>=+el.max") else "ArrowRight")
                    elif selections.count() and selections.first.locator("option").count()>1:
                        select=selections.first;select.select_option(index=(select.evaluate("el=>el.selectedIndex")+1)%select.locator("option").count())
                    else:
                        host.locator("button:not([disabled])").first.click()
                    def changed():
                        current=p.evaluate("async id=>{const {db}=await import('/edition/storage.js?v=connected-1');return await db.get('settings','lab:'+id)}",id)
                        return current if current and json.dumps(current,ensure_ascii=False,sort_keys=True)!=state_key else None
                    state=poll(p,changed,"Actual control did not update state: "+id)
                    assert state and json.dumps(state,ensure_ascii=False,sort_keys=True)!=state_key,(id,state,before)
                    pin=p.get_by_role("button",name="Pin lab to my Napkin")
                    pin.click()
                    def saved_pin():
                        boards=p.evaluate("async()=>{const {db}=await import('/edition/storage.js?v=connected-1');return await db.all('napkinBoards')}")
                        return any(x.get("kind")=="lab_widget" and x.get("labId")==id and x.get("state")==state for board in boards for x in board["items"])
                    poll(p,saved_pin,"Actual pinned live state differs: "+id)
                    if id=="discrete-fourier":
                        def lab_cards():
                            boards=p.evaluate("async()=>{const {db}=await import('/edition/storage.js?v=connected-1');return await db.all('napkinBoards')}")
                            return [x for board in boards for x in board["items"] if x.get("labId")==id]
                        prior_ids={x["id"] for x in lab_cards()}
                        host.get_by_role("button",name="Play phasors").click()
                        phase=host.get_by_label("Phase",exact=True)
                        visible_phase=poll(p,lambda:float(phase.input_value()) if float(phase.input_value())>.025 else None,"Fourier animation never advanced")
                        pin.click()
                        animated=poll(p,lambda:next((x for x in lab_cards() if x["id"] not in prior_ids),None),"Animated Fourier pin missing")
                        captured=animated["state"]["phase"]
                        assert captured>0.02 and abs(captured-visible_phase)<.15 and captured!=state["phase"],(visible_phase,captured,state)
                        host.get_by_role("button",name="Pause phasors").click()
                        results.append({"viewport":w,"lab":id,"animatedPhaseAtPin":captured,"observedLivePhase":visible_phase,"actualAnimatedSnapshot":True})
                    width(p,w)
                    if w<600:
                        bounds=host.locator('label:has(input[type=range]) input[type=range]').evaluate_all("els=>els.map(e=>({w:e.getBoundingClientRect().width,parent:e.closest('label').getBoundingClientRect().width,max:getComputedStyle(e).maxWidth}))")
                        assert all(x["w"]>=x["parent"]*.90 and x["max"]=="none" for x in bounds),(id,bounds)
                        if id=="epsilon-delta":p.screenshot(path=output/f"lab-mobile-sliders-{w}-{h}-{theme}.png")
                    results.append({"viewport":w,"lab":id,"state":state,"pinnedStateExact":True})
                    print("LAB STATE PIN",w,id,flush=True)
                go(p,"/read/ch-01-groups")
                thumb=p.locator('#lab-dihedral-cayley svg[data-lab-sketch="dihedral-cayley"]');thumb.wait_for()
                assert thumb.inner_html()==svg
            if suite in ("all","about") and not skip_about:
                go(p,"/about")
                p.get_by_role("heading",name="Edition summary").wait_for()
                assert p.get_by_text(CREDIT,exact=True).count()==1
                text=p.locator(".library-page").inner_text()
                for term in ("v1.6.20261225","95 chapters","129 modules","1,056 physical pages","python serve.py","py serve.py","http://127.0.0.1:8000","Mozilla PDF.js","Apache 2.0"):assert term in text,term
                required={"Bibliography":"/read/bibliography","Image attributions":"/read/image-attributions","Source conversion audit":"/edition/data/build-audit.json","Original print desk (PDF)":"/reader.html"}
                for label,path in required.items():assert p.get_by_role("link",name=label,exact=True).get_attribute("href")==path
                ext=p.locator(".library-page a[href^='http']").evaluate_all("els=>els.map(a=>[a.textContent,a.target,a.rel])")
                assert all(t.count("↗")==1 and target=="_blank" and set(rel.split())=={"noopener","noreferrer"} for t,target,rel in ext),ext
                assert p.get_by_role("link",name="Download the portable offline edition (ZIP)").get_attribute("href")=="/downloads/napkin-atlas.zip"
                width(p,w);p.screenshot(path=output/f"about-colophon-{w}-{h}-{theme}.png")
            # Legacy print desk: save old v1 notebook, open correct current interactive chapter.
            if suite in ("all","legacy") and w in (1280,375):
                go(p,"/reader.html#c=15&p=2")
                p.locator("#rTitle").wait_for();p.wait_for_function("document.querySelector('#fluidReader').getAttribute('href')==='/read/ch-15-duals-adjoint-and-transposes'")
                assert p.get_by_role("link",name="Interactive edition →").get_attribute("href")=="/"
                assert p.locator("#pageInput").input_value()=="2"
                p.locator("#toggleNotes").click();p.locator("#note").fill("Legacy v1 scoped roundtrip "+str(w))
                notebook=p.evaluate("localStorage.getItem('napkin-atlas-notebook-v1')")
                assert json.loads(notebook)["notes"]["15:2"]=="Legacy v1 scoped roundtrip "+str(w)
                p.locator("#pageCanvas").wait_for();p.wait_for_function("document.querySelector('#pageCanvas').getAttribute('aria-label')==='Typeset page 2' && document.querySelector('#status').textContent==='' && document.querySelector('#textLayer').childElementCount>0",timeout=30000)
                width(p,w);p.screenshot(path=output/f"legacy-print-desk-{w}-{h}-{theme}.png")
                p.get_by_role("link",name="Fluid Reader →").click();p.wait_for_function("(location.pathname.endsWith('/')?location.pathname.slice(0,-1):location.pathname)==='/read/ch-15-duals-adjoint-and-transposes'");p.locator(".nr-chapter-head").wait_for();print("LEGACY TRUE FLUID READER",w,p.url,flush=True)
                assert "Duals, adjoint, and transposes" in p.locator(".nr-chapter-head").inner_text()
                assert p.evaluate("localStorage.getItem('napkin-atlas-notebook-v1')")==notebook
                backup=p.evaluate("async()=>{const {exportData}=await import('/edition/storage.js?v=connected-1');return await exportData()}")
                assert backup["legacyNotebook"]==notebook and len(backup["data"])==10
                go(p,"/compactness.html");assert p.get_by_role("link",name="Typeset chapter ↗").get_attribute("href")=="/reader.html#c=8&p=1"
                assert p.locator(".brand").get_attribute("href")=="/"
                go(p,"/studies.html");assert p.locator("#continue").get_attribute("href").startswith("/reader.html#c=")
                assert p.get_by_role("link",name="← Subject map").get_attribute("href")=="/"
                go(p,"/about.html");assert p.get_by_role("link",name="Interactive edition →").get_attribute("href")=="/"
            ctx.close()
        b.close()
    srv.shutdown()
    assert not errors,errors;assert not outside,outside;assert not http_errors,http_errors
    audit={"status":"PASS","statefulPins":sum(bool(r.get("pinnedStateExact")) for r in results),"animatedPinSnapshots":sum(bool(r.get("actualAnimatedSnapshot")) for r in results),"results":results,"threeGalleryViewports":suite in ("all","labs"),"aboutAllViewports":suite in ("all","about") and not skip_about,"legacyV1NotebookRoundtrip":suite in ("all","legacy"),"pageErrors":errors,"offsite":outside,"httpErrors":http_errors}
    (output/"audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf8");print(json.dumps({k:v for k,v in audit.items() if k!="results"},ensure_ascii=False),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--skip-about",action="store_true");p.add_argument("--suite",choices=["all","labs","about","legacy"],default="all");a=p.parse_args();run(a.output,a.skip_about,a.suite)
