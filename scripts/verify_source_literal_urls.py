"""Actual browser/source-byte gate for source URL fidelity (never follow external links)."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse,functools,http.server,importlib.util,json,os,re,threading
P=Path(__file__).resolve().parents[1]
def literal_urls(path):
    raw=path.read_bytes()
    entries=list(re.finditer(rb'^@\w+\s*\{\s*([^,\r\n]+),',raw,re.M))
    out={}
    for i,m in enumerate(entries):
        chunk=raw[m.end():entries[i+1].start() if i+1<len(entries) else len(raw)]
        match=re.search(rb'^[ \t]*url[ \t]*=\s*"((?:\\.|[^"\\])*)"',chunk,re.M|re.I)
        if match:out[m[1].strip().decode("utf8")]=match[1].decode("utf8")
    return out
def run(site,source,out):
    out.mkdir(parents=True,exist_ok=True)
    original=literal_urls(source/"references.bib");raw_tildes={k:v for k,v in original.items() if "~" in v}
    assert len(original)==28 and len(raw_tildes)==9
    data=json.loads((site/"edition/data/sources.json").read_text(encoding="utf8"))
    assert {r["id"]:r["url"] for r in data["authorReferences"] if "url" in r}==original
    assert all(not any(c.isspace() for c in r[k]) for g in data.values() for r in g for k in r if k.lower().endswith("url") and isinstance(r[k],str))
    spec=importlib.util.spec_from_file_location("napkin_serve",P/"serve.py");serve=importlib.util.module_from_spec(spec);spec.loader.exec_module(serve)
    class H(serve.Handler):
        def log_message(self,*a):pass
        def copyfile(self,src,dst):
            try:super().copyfile(src,dst)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
    http.server.ThreadingHTTPServer.request_queue_size=128
    srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(H,directory=str(site)));threading.Thread(target=srv.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{srv.server_port}"
    cases=[];shared=[];errors=[];offsite=[];http_errors=[];failed=[]
    with sync_playwright() as pw:
        exe=next((x for x in [os.getenv("CHROMIUM_PATH") or "",pw.chromium.executable_path,r"C:\Program Files\Google\Chrome\Application\chrome.exe",r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe","/usr/bin/chromium"] if Path(x).is_file()),None)
        b=pw.chromium.launch(executable_path=exe)
        ctx=b.new_context(viewport={"width":1280,"height":800},device_scale_factor=1,service_workers="block")
        def block(route):
            if route.request.url.startswith(("https:","http:")) and not route.request.url.startswith(base+"/"):
                offsite.append(route.request.url);route.abort()
            else:route.continue_()
        ctx.route("**/*",block)
        p=ctx.new_page();p.set_default_timeout(35000)
        p.on("pageerror",lambda e:errors.append(str(e)));p.on("console",lambda e:errors.append(e.text) if e.type=="error" else None)
        p.on("response",lambda r:http_errors.append([r.status,r.url]) if r.status>=400 else None)
        p.on("requestfailed",lambda r:failed.append([r.url,r.failure]))
        def go(path):
            r=p.goto(base+path,wait_until="domcontentloaded");assert r.status==200
            p.wait_for_function("window.napkinReady===true")
        def inspect_link(link,expected):
            link.wait_for(state="visible")
            record=link.evaluate("a=>({href:a.getAttribute('href'),resolvedHref:a.href,target:a.target,rel:a.rel,text:a.textContent})")
            assert record["href"]==record["resolvedHref"]==expected,record
            assert record["target"]=="_blank" and {"noopener","noreferrer"}<=set(record["rel"].split()),record
            assert "%20" not in record["resolvedHref"],record
            return record
        go("/sources")
        query=p.get_by_role("searchbox",name="Search sources");query.wait_for()
        for key,expected in raw_tildes.items():
            query.fill(key);card=p.locator(f'.src-card[data-source-id="{key}"]');card.wait_for()
            link=card.locator('.src-actions a[target="_blank"]')
            record=inspect_link(link,expected)
            cases.append({"sourceId":key,"literalBibTeX":expected,"actualDOM":record})
            print("SOURCE EXACT DOM",key,record["href"],flush=True)
            if key=="ref:vakil":
                p.evaluate("document.fonts.ready");card.scroll_into_view_if_needed()
                p.screenshot(path=out/"vakil-sources-1280-paper.png")
                (out/"vakil-card.html").write_text(card.evaluate("e=>e.outerHTML"),encoding="utf8")
        expected=raw_tildes["ref:vakil"]
        go("/?lens=web&seed=ref%3Avakil")
        web=p.locator('.dw-card[data-id="ref:vakil"]').first;web.wait_for()
        link=web.locator('a.dw-extlink');shared.append({"surface":"Theorem Web","actualDOM":inspect_link(link,expected)})
        web.scroll_into_view_if_needed();p.screenshot(path=out/"vakil-theorem-web-1280-paper.png")
        go("/panorama")
        p.wait_for_selector("[data-panorama-ready=true]")
        p.locator(".np-search input").fill("Vakil")
        p.locator(".np-results button").first.wait_for()
        result=p.locator(".np-results button").filter(has_text="The Rising Sea").first
        result.click()
        p.wait_for_function("document.querySelector('.np-root').dataset.panoramaSelected==='ref:vakil'")
        link=p.locator(".np-inspector a.dw-extlink").filter(has_text="Open External").first
        shared.append({"surface":"Panorama","actualDOM":inspect_link(link,expected)})
        p.screenshot(path=out/"vakil-panorama-1280-paper.png")
        go("/read/ch-84-affine-schemes-the-zariski-topology")
        p.locator(".nr-glance").wait_for()
        source_button=p.locator(".nr-glance button").filter(has_text=re.compile(r"external source")).first
        source_button.wait_for();source_button.click()
        row=p.locator(".nr-source-row").filter(has_text="The Rising Sea: Foundations of Algebraic Geometry").first
        row.wait_for();link=row.locator("a.nr-source-open");shared.append({"surface":"Reader Connections","actualDOM":inspect_link(link,expected)})
        row.scroll_into_view_if_needed();p.screenshot(path=out/"vakil-reader-connections-1280-paper.png")
        ctx.close();b.close()
    srv.shutdown()
    assert not errors and not offsite and not http_errors and not failed,(errors,offsite,http_errors,failed)
    proof={"status":"PASS","sourceUrlByteEquality":True,"sourceAuthorUrlCount":len(original),"nineSourceCards":cases,"sharedSourceSurfaces":shared,"pageOrConsoleErrors":errors,"offsiteRequests":offsite,"httpErrors":http_errors,"requestFailed":failed,"externalReachabilityChecked":False,"note":"Author's original URL bytes preserved; no external page was opened or contacted."}
    (out/"source-url-browser-proof.json").write_text(json.dumps(proof,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(json.dumps({**{k:v for k,v in proof.items() if k not in ("nineSourceCards","sharedSourceSurfaces")},"nineSourceCards":len(cases),"sharedSurfaces":len(shared)}),flush=True)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--site",type=Path,default=P/"site");ap.add_argument("--source",type=Path,required=True);ap.add_argument("--output",type=Path,required=True);a=ap.parse_args();run(a.site.resolve(),a.source.resolve(),a.output)
