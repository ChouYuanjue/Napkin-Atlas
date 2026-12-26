"""V7 gate 4.2(2): real Chromium, every registered route, state and lifecycle.

Run against a frozen, actually served candidate:
  python scripts/test_v7_all_labs.py --base http://127.0.0.1:18677 --output PATH

This gate measures runtime behavior; it separately runs the actual mathematics
assertion scripts and links their receipts to the modules those scripts import.
No screenshot is a substitute for mathematical assertions. Service-worker tests
belong to gate 4.2(4), not this exact-page, fully observable network audit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "site/edition/labs/registry.js"
REPRESENTATIVES = {
    "gaussian-euclidean-ufd", "jordan-staircase-powers",
    "sylow-simple-sieve", "deutsch-jozsa-interference",
    "padic-ultrametric-tree", "branch-cut-monodromy",
    "fatou-dct-witch-hat", "stokes-cell-pullback",
    "line-bundle-twist-studio", "minkowski-mousetrap-classgrp",
    "chebotarev-frobenius-density", "fundamental-group-loops",
    "snake-lemma-chaser", "cup-product-ring-lab",
    "bezout-hilbert-pascal", "spec-gallery-2d",
    "goodstein-ordinal-stepper", "forcing-tree-names",
}
CONFIGS = [
    ("paper", 1280, 800, False), ("ink", 375, 812, False),
    ("sepia", 1280, 800, True), ("sepia", 375, 812, True),
    ("paper", 375, 812, True), ("ink", 1280, 800, True),
]
STATE = """async id => {
  const {db}=await import('/edition/storage.js');
  const s=await db.get('settings','lab:'+id);
  window.__v7Saved=s;
  return s===undefined?null:JSON.stringify(s,(_,v)=>typeof v==='bigint'?{__bigint:String(v)}:v);
}"""
# Use exact observed visible readout, graphics/table markup, and form controls.
# Normalize only auto-generated local ID references; no math values are masked.
RENDER = r"""root => {
  const vis=e=>e.getClientRects().length>0 && getComputedStyle(e).visibility!=='hidden';
  const norm=s=>String(s??'').replace(/\s+/g,' ').trim();
  const hitSelector='circle[fill="transparent"]:is([data-drag],[data-point],[data-pick])';
  function exactInvisibleHit(e){
    if(!e.matches(hitSelector))return false;
    const cs=getComputedStyle(e),zero=c=>c==='none'||c==='transparent'||/^rgba\([^)]*,\s*0(?:\.0+)?\s*\)$/.test(c);
    return (zero(cs.fill)||Number(cs.fillOpacity)===0) &&
      (zero(cs.stroke)||Number(cs.strokeOpacity)===0||parseFloat(cs.strokeWidth)===0);
  }
  function markup(e,visibleOnly=false){
    const c=e.cloneNode(true);
    if(visibleOnly){const actual=[e,...e.querySelectorAll('*')],copy=[c,...c.querySelectorAll('*')];
      for(let i=0;i<actual.length;i++)if(exactInvisibleHit(actual[i]))copy[i].setAttribute('r','0')}

    const ids=new Map();
    for(const t of [c,...c.querySelectorAll('[id]')])if(t.id){ids.set(t.id,'v7id'+ids.size);t.id=ids.get(t.id)}
    for(const t of [c,...c.querySelectorAll('*')])for(const a of [...t.attributes]){
      let v=a.value.replace(/url\(#([^)]+)\)/g,(_,id)=>'url(#'+(ids.get(id)||id)+')');
      if(v.startsWith('#')&&ids.has(v.slice(1)))v='#'+ids.get(v.slice(1));
      if(v!==a.value)t.setAttribute(a.name,v);
    }
    return c.outerHTML;
  }
  const graphicEls=[...root.querySelectorAll('svg,canvas,table')].filter(vis);
  const getGraphic=(e,visibleOnly)=>e.tagName.toLowerCase()==='canvas'?['canvas',e.width,e.height,e.toDataURL()]:['markup',markup(e,visibleOnly)];
  let graphics=graphicEls.map(e=>getGraphic(e,false)),normalizedGraphics=graphicEls.map(e=>getGraphic(e,true));
  const targets=[...root.querySelectorAll(hitSelector)].filter(vis).map(e=>{
    const box=e.getBoundingClientRect();
    return {key:[e.getAttribute('data-drag'),e.getAttribute('data-point'),e.getAttribute('data-pick'),e.getAttribute('aria-label'),e.getAttribute('cx'),e.getAttribute('cy')],
      r:Number(e.getAttribute('r')),width:box.width,height:box.height,invisible:exactInvisibleHit(e),
      fill:getComputedStyle(e).fill,stroke:getComputedStyle(e).stroke};
  });
  let outputs=[...root.querySelectorAll('.rl-output,.gl-readout,.lab-note,.rl-viz,pre,[role=status],output:not(.rl-slide output),.rl-result,.lab-result')].filter(vis).map(e=>norm(e.innerText||e.textContent));
  const controls=[...root.querySelectorAll('input,select,button,[role=button]')].filter(vis).map(e=>[
    e.tagName,e.getAttribute('aria-label')||norm(e.innerText||e.textContent),
    e.tagName==='BUTTON'?e.getAttribute('aria-pressed'):e.value??e.getAttribute('aria-pressed'),
    e.checked??null,e.disabled??null]);
  const direct=[...root.querySelectorAll('p,div,section')].filter(e=>vis(e)&&!e.closest('label,button,select,input,.rl-description,.gl-caption,.gl-controls,.rl-tools,.rl-sliders,.rl-toggle-row')&&!e.querySelector('svg,canvas,table,button,select,input,p,div,section')).map(e=>norm(e.innerText||e.textContent)).filter(Boolean);
  return {graphics,normalizedGraphics,targets,outputs,direct,controls,visibleText:norm(root.innerText).slice(0,6000)};
}"""
CANDIDATES = r"""root => {
  const query='select,input[type=range],input[type=number],input[type=checkbox],input[type=radio],input:not([type]),input[type=text],button,svg [role=button],svg [data-drag],svg [data-point],svg [data-pick]';
  return [...root.querySelectorAll(query)].map((e,i)=>{
    const rect=e.getBoundingClientRect(), cs=getComputedStyle(e);
    if(!rect.width||!rect.height||cs.visibility==='hidden'||e.closest('[hidden]')||e.disabled||e.getAttribute('aria-disabled')==='true')return null;
    let tag=e.tagName.toLowerCase(),kind=tag==='input'?e.type:tag==='select'?'select':e.hasAttribute('data-drag')||e.hasAttribute('data-point')?'drag':'button';
    if(tag==='input'&&kind==='hidden')return null;
    let label=e.getAttribute('aria-label')||e.title||e.closest('label')?.innerText||e.innerText||e.getAttribute('data-drag')||e.getAttribute('data-point')||e.getAttribute('data-pick')||e.getAttribute('data-el')||tag;
    label=label.replace(/\s+/g,' ').trim().slice(0,130);
    let options=kind==='select'?[...e.options].map((x,i)=>({i,disabled:x.disabled,value:x.value,label:x.text})):null;
    let score=kind==='select'?0:kind==='range'?1:kind==='number'?2:kind==='checkbox'||kind==='radio'?3:kind==='text'?4:kind==='drag'?7:5;
    if(kind==='button'&&/(play|pause|auto|run all|start|reset|clear|export|copy|download|pin|stop)/i.test(label))score=10;
    return {i,query,kind,label,score,value:e.value??null,checked:e.checked??null,min:e.min??null,max:e.max??null,step:e.step??null,selected:e.selectedIndex??null,options};
  }).filter(Boolean).sort((a,b)=>a.score-b.score||a.i-b.i);
}"""
# Scope this instrumentation ONLY to a second, independent mount on the live page.
# Retained handlers on window/document/global targets and live timers/observers
# are dangling. Local handlers on a removed subtree are not live subscriptions.
TRACKER = r"""() => {
 const root=window.__v7ProbeRoot, t=window.__v7Tracker={active:true,timers:new Map(),raf:new Map(),listeners:[],observers:[],probe:root};
 const native={setTimeout,clearTimeout,setInterval,clearInterval,requestAnimationFrame,cancelAnimationFrame};
 const N=EventTarget.prototype,add=N.addEventListener,remove=N.removeEventListener;
 const capture=o=>typeof o==='boolean'?o:!!o?.capture;
 t.restore=[];
 for(const [set,clear,kind] of [['setTimeout','clearTimeout','timeout'],['setInterval','clearInterval','interval']]){
   window[set]=function(fn,delay,...args){if(!t.active)return native[set].call(window,fn,delay,...args);let id;
     const wrapped=typeof fn==='function'?function(...a){if(kind==='timeout')t.timers.delete(id);return fn.apply(this,a)}:fn;
     id=native[set].call(window,wrapped,delay,...args);t.timers.set(id,{kind,delay:Number(delay)||0});return id};
   window[clear]=function(id){t.timers.delete(id);return native[clear].call(window,id)}
 }
 window.requestAnimationFrame=function(fn){if(!t.active)return native.requestAnimationFrame.call(window,fn);let id;id=native.requestAnimationFrame.call(window,ts=>{t.raf.delete(id);fn(ts)});t.raf.set(id,true);return id};
 window.cancelAnimationFrame=function(id){t.raf.delete(id);return native.cancelAnimationFrame.call(window,id)};
 N.addEventListener=function(type,fn,o){if(!t.active||!fn||o?.signal?.aborted)return add.call(this,type,fn,o);
   let existing=t.listeners.find(x=>x.alive&&x.target===this&&x.type===type&&x.fn===fn&&x.cap===capture(o));
   if(existing)return;
   let rec={target:this,type,fn,cap:capture(o),alive:true,signal:o?.signal,once:!!o?.once,inside:this instanceof Node&&root.contains(this)};
   rec.wrapper=rec.once?function(...a){rec.alive=false;return typeof fn==='function'?fn.apply(this,a):fn.handleEvent(...a)}:fn;
   t.listeners.push(rec);return add.call(this,type,rec.wrapper,o)
 };
 N.removeEventListener=function(type,fn,o){const rec=t.listeners.find(x=>x.alive&&x.target===this&&x.type===type&&x.fn===fn&&x.cap===capture(o));if(rec){rec.alive=false;return remove.call(this,type,rec.wrapper,o)}return remove.call(this,type,fn,o)};
 for(const name of ['ResizeObserver','MutationObserver','IntersectionObserver']){
   const Original=window[name];if(!Original)continue;
   const observe=Original.prototype.observe,disconnect=Original.prototype.disconnect,unobserve=Original.prototype.unobserve;
   // Only instrument newly-constructed lab observers, not the existing shell.
   const Wrapped=class extends Original{constructor(...a){super(...a);if(t.active){const q={name,instance:this,targets:new Set()};t.observers.push(q);this.observe=(target,...args)=>{q.targets.add(target);return observe.call(this,target,...args)};this.disconnect=()=>{q.targets.clear();return disconnect.call(this)};if(unobserve)this.unobserve=(target)=>{q.targets.delete(target);return unobserve.call(this,target)}}}};
   window[name]=Wrapped;t.restore.push(()=>{window[name]=Original});
 }
 const propNames=['onclick','onpointerdown','onpointermove','onpointerup','onpointercancel','onkeydown','onkeyup','onresize','onscroll','onwheel','onmessage','oninput','onchange'];
 const globals=[window,document,document.body], baseline=globals.map(x=>propNames.map(p=>x[p]));
 t.report=()=>({
   timers:[...t.timers.values()],animationFrames:t.raf.size,
   externalListeners:t.listeners.filter(x=>x.alive&&!x.signal?.aborted&&!x.inside).map(x=>({type:x.type,target:x.target===window?'window':x.target===document?'document':x.target.nodeName||x.target.constructor.name})),
   detachedSubtreeListeners:t.listeners.filter(x=>x.alive&&!x.signal?.aborted&&x.inside).length,
   activeObservers:t.observers.filter(x=>x.targets.size>0).map(x=>({type:x.name,count:x.targets.size})),
   externalPropertyHandlers:globals.flatMap((x,i)=>propNames.filter((p,j)=>x[p]!==baseline[i][j]&&x[p]!=null).map(p=>[i,p]))
 });
 t.stop=()=>{t.active=false;Object.assign(window,native);N.addEventListener=add;N.removeEventListener=remove;for(const fn of t.restore)fn();
   // Contain a detected leak to the disposable audit page AFTER recording it.
   for(const [id,q] of t.timers)native[q.kind==='timeout'?'clearTimeout':'clearInterval'].call(window,id);
   for(const [id] of t.raf)native.cancelAnimationFrame.call(window,id);
   for(const x of t.listeners)if(x.alive)remove.call(x.target,x.type,x.wrapper,x.cap);
   for(const x of t.observers)x.instance.disconnect();
   globals.forEach((x,i)=>propNames.forEach((p,j)=>{if(x[p]!==baseline[i][j])x[p]=baseline[i][j]}))
 }
}"""
PROBE_MOUNT = """async ({id,replay}) => {
  const {mountLab}=await import('/edition/labs.js');
  const root=window.__v7ProbeRoot;
  window.__v7ProbeChanges=[];
  const previous=window.__v7ProbeSnapshot;
  window.__v7ProbeDispose=mountLab(root,id,{mode:'page',initialState:replay?previous:window.__v7Saved,onStateChange:s=>window.__v7ProbeChanges.push(s)});
}"""
PROBE_SNAPSHOT = """() => {
  const s=window.__v7ProbeDispose.snapshot();
  window.__v7ProbeSnapshot=s;
  return s==null?null:JSON.stringify(s,(_,v)=>typeof v==='bigint'?{__bigint:String(v)}:v);
}"""
WAIT_PROBE = """id => {
 const q=document.querySelector('#v7-audit-probe .lab-interactive');
 return q?.dataset.lab===id && q.childElementCount>0;
}"""


def digest(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def parsed(s):
    return json.loads(s) if s is not None else None


def sem(s):
    return digest(parsed(s))


def snapshot(root):
    # Let the actual ResizeObserver/MutationObserver settle across two live
    # animation frames, rather than sampling an intermediate layout.
    root.evaluate("async e=>{await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))}")
    r = root.evaluate(RENDER)
    return {"resultHash": digest({k: r[k] for k in ("graphics", "outputs", "direct")}),
            "visibleResultHash": digest({"graphics":r["normalizedGraphics"],"outputs":r["outputs"],"direct":r["direct"]}),
            "transparentHitTargets": r["targets"],
            "controlsHash": digest(r["controls"]),
            "text": r["outputs"][:8] + r["direct"][:8],
            "visibleText": r["visibleText"],
            "graphicCount": len(r["graphics"]),
            "controlCount": len(r["controls"])}


def compare_visible(before,after):
    if before["resultHash"]==after["resultHash"]:
        return {"mode":"exact-raw-geometry","pass":True}
    # Neon ruling: permit ONLY an invisible hit circle radius difference
    # of at most one SVG unit, with the centers and every visible element,
    # state, controls and >=44 CSS px boxes independently verified.
    a,b=before["transparentHitTargets"],after["transparentHitTargets"]
    differences=[]
    if before["visibleResultHash"]!=after["visibleResultHash"]:
        return {"mode":"visible-math-difference","pass":False}
    if len(a)!=len(b) or not a:
        return {"mode":"target-count-mismatch","pass":False}
    for first,second in zip(a,b):
        if first["key"]!=second["key"] or not first["invisible"] or not second["invisible"]:
            return {"mode":"nontransparent-or-center-difference","pass":False}
        delta=abs(first["r"]-second["r"])
        if delta>1 or min(first["width"],first["height"],second["width"],second["height"])<44:
            return {"mode":"outside-neon-radius-or-hit-size-bound","pass":False,
                    "before":first,"after":second,"radiusDelta":delta}
        if delta:differences.append({"key":first["key"],"radiusBefore":first["r"],"radiusAfter":second["r"],"radiusDelta":delta,
                "bboxBefore":[first["width"],first["height"]],"bboxAfter":[second["width"],second["height"]]})
    return {"mode":"transparent-radius-only","pass":bool(differences),"differences":differences,
            "visibleGeometryHash":before["visibleResultHash"]}
def bad_hits(targets):
    return [t for t in targets if min(t["width"],t["height"])<44]



# VIS-2 is a direct geometry gate, not an aesthetic guess. Only actual desktop
# standalone grids with two nonzero columns are in its denominator.
DESKTOP_LAYOUT = r"""host => {
  const grid=host.querySelector('.rl-work');
  const box=e=>{if(!e)return null;const r=e.getBoundingClientRect();return {top:r.top,left:r.left,right:r.right,bottom:r.bottom,width:r.width,height:r.height}};
  const shown=e=>{if(!e)return false;const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.display!=='none'&&s.visibility!=='hidden'};
  if(!grid)return {applicable:false,reason:'no Reader-Lab work grid (legacy/custom layout)'};
  const style=getComputedStyle(grid),columns=(style.gridTemplateColumns.match(/[\d.]+px/g)||[]).map(parseFloat).filter(x=>x>0);
  const lead=grid.querySelector(':scope > .rl-description'),stage=grid.querySelector(':scope > .rl-viz'),
    groups=[...grid.querySelectorAll(':scope > .rl-tools,:scope > .rl-sliders')];
  const basic={columns,gridTemplateColumns:style.gridTemplateColumns,gridTemplateRows:style.gridTemplateRows,
    gridTemplateAreas:style.gridTemplateAreas,gridRect:box(grid),leadHidden:!!lead&&!shown(lead),
    declaredSplit:grid.classList.contains('rl-split')};
  if(style.display!=='grid'||columns.length!==2)return {...basic,applicable:false,reason:'not an actual two-column standalone layout'};
  const details=groups.map(e=>{const nonempty=shown(e)&&([...e.children].some(shown)||!!(e.innerText||'').trim());
    const actual=[...e.querySelectorAll('button,select,input:not([type=hidden]),textarea,[role=button]')]
      .filter(x=>shown(x)&&!x.disabled&&x.getAttribute('aria-disabled')!=='true'&&!x.closest('svg,canvas'))
      .map(x=>({tag:x.tagName,ariaLabel:x.getAttribute('aria-label'),label:x.getAttribute('aria-label')||x.innerText?.trim()||x.closest('label')?.innerText?.trim()||'',rect:box(x)}))
      .sort((a,b)=>a.rect.top-b.rect.top);
    return {selector:e.classList.contains('rl-tools')?'rl-tools':'rl-sliders',visible:shown(e),nonempty,rect:box(e),gridArea:getComputedStyle(e).gridArea,actualControls:actual}});
  const firstGroup=details.filter(x=>x.nonempty).sort((a,b)=>a.rect.top-b.rect.top)[0];
  const first=details.flatMap(g=>g.actualControls.map(c=>({...c,group:g.selector}))).sort((a,b)=>a.rect.top-b.rect.top)[0];
  const stageRect=box(stage),firstGraphic=[...(stage?.querySelectorAll('svg,canvas,table')||[])].find(shown);
  const both=shown(stage)&&!!first&&!!firstGroup;
  const gap=both?Math.abs(stageRect.top-first.rect.top):null,groupGap=both?Math.abs(stageRect.top-firstGroup.rect.top):null;
  return {...basic,applicable:true,stageRect,firstGraphicRect:box(firstGraphic),
    controls:details,firstControlGroup:first?.group||null,firstControlGroupRect:firstGroup?.rect||null,
    firstControlRect:first?.rect||null,firstControlLabel:first?.label||null,groupDeltaCssPx:groupGap,deltaCssPx:gap,
    pass:both&&gap<=8};
}"""

def desktop_split_geometry(root):
    return root.evaluate(DESKTOP_LAYOUT)


def read_state(page, slug):
    return page.evaluate(STATE, slug)


def expect_width(page, width, note):
    actual = page.evaluate("document.documentElement.scrollWidth")
    if actual > width:
        raise AssertionError(f"{note}: scrollWidth {actual}>{width}")
    return actual


def open_route(page, url, slug, width):
    r = page.goto(url, wait_until="domcontentloaded")
    assert r is not None and r.ok, f"Navigation returned {r.status if r else 'no response'}"
    page.wait_for_function("window.napkinReady===true")
    host = page.locator(f'.lab-interactive[data-lab="{slug}"]')
    host.wait_for()
    host.locator("button:visible,input:visible,select:visible,svg[role=img]:visible,[role=button]:visible").first.wait_for(state="visible")
    page.evaluate("document.fonts.ready")
    page.wait_for_load_state('networkidle',timeout=5000)
    desc = host.locator(".rl-description,.gl-caption").first
    description = desc.inner_text(timeout=300) if desc.count() else ""
    if not description:
        description = host.locator("p").first.inner_text(timeout=300) if host.locator("p").count() else ""
    return host, description


def act(page, root, c):
    el = root.locator(c["query"]).nth(c["i"])
    el.scroll_into_view_if_needed(timeout=1000)
    k = c["kind"]
    if k == "select":
        opts = [x for x in c["options"] if not x["disabled"] and x["i"] != c["selected"]]
        if not opts:
            return False
        nxt = next((x for x in opts if x["i"] > c["selected"]), opts[0])
        el.select_option(index=nxt["i"], timeout=1000)
    elif k == "range":
        el.focus(timeout=1000)
        el.press("ArrowLeft" if float(c["value"]) >= float(c["max"] or 100) else "ArrowRight", timeout=1000)
    elif k == "number":
        cur = float(c["value"] or 0)
        step = float(c["step"]) if c["step"] not in ("", "any", None) else 1
        val = cur-step if c["max"] not in ("", None) and cur+step>float(c["max"]) else cur+step
        el.fill(str(val), timeout=1000)
        el.press("Tab", timeout=1000)
    elif k == "text":
        # Only edit an existing mathematical value, never inject a Web page or
        # arbitrary source code into controls (there are no text-only commands).
        v = c["value"]
        if not v or not re.fullmatch(r"[-+0-9. ]+", v):
            return False
        el.fill(str(float(v)+1), timeout=1000)
        el.press("Tab", timeout=1000)
    elif k == "drag":
        box = el.bounding_box(timeout=1000)
        if not box:
            return False
        x, y = box["x"]+box["width"]/2, box["y"]+box["height"]/2
        page.mouse.move(x,y); page.mouse.down(); page.mouse.move(x+16,y+12,steps=3); page.mouse.up()
    else:
        el.click(timeout=1000)
    return True


def mutate_twice(page, root, slug):
    steps, attempts = [], []
    tried = set()
    for _ in range(26):
        before = read_state(page, slug)
        visual = snapshot(root)
        candidates = root.evaluate(CANDIDATES)
        candidates = sorted(candidates, key=lambda c: (c["label"] in {a["label"] for a in steps}, c["score"], c["i"]))
        c = next((x for x in candidates if (x["kind"],x["label"],x["i"],str(x["value"]),len(steps)) not in tried), None)
        if not c: break
        tried.add((c["kind"],c["label"],c["i"],str(c["value"]),len(steps)))
        try:
            if not act(page,root,c):continue
        except (PlaywrightTimeout, ValueError) as ex:
            attempts.append({"label":c["label"],"kind":c["kind"],"note":str(ex).splitlines()[0]})
            continue
        # Browser actions must actually persist a different state. Waiting is
        # short because the edition writes IndexedDB directly onStateChange.
        after = read_state(page,slug)
        for i in range(8):
            if after is not None and sem(after)!=sem(before):break
            page.wait_for_timeout(45)
            after=read_state(page,slug)
        current = snapshot(root)
        has_state = after is not None and sem(after)!=sem(before)
        has_result = current["visibleResultHash"]!=visual["visibleResultHash"]
        if has_state and has_result:
            steps.append({"label":c["label"],"kind":c["kind"],
                          "previousState":parsed(before),"state":parsed(after),
                          "beforeResultHash":visual["resultHash"],"resultHash":current["resultHash"],
                          "beforeVisibleResultHash":visual["visibleResultHash"],"visibleResultHash":current["visibleResultHash"],
                          "hitsBefore":visual["transparentHitTargets"],"hitsAfter":current["transparentHitTargets"],
                          "observedOutput":current["text"][:4]})
            if len(steps)>=2:
                return steps,attempts
        else:
            attempts.append({"label":c["label"],"kind":c["kind"],"stateChanged":has_state,"observableResultChanged":has_result,
                             "hitsBefore":visual["transparentHitTargets"],"hitsAfter":current["transparentHitTargets"]})
    return steps,attempts


def run_lifecycle(page,slug):
    # Fully separate fixture using *the same module gateway* as Reader/Board.
    # This is after actual route mutation and reload, not a simulated route.
    data = {}
    for replay in (False,True):
        page.evaluate("""() => {const r=document.createElement('section');r.id='v7-audit-probe';document.querySelector('.library-page').append(r);window.__v7ProbeRoot=r;}""")
        page.evaluate(TRACKER)
        stage={}
        try:
            page.evaluate(PROBE_MOUNT,{"id":slug,"replay":replay})
            page.wait_for_function(WAIT_PROBE,arg=slug,timeout=3000)
            root=page.locator("#v7-audit-probe .lab-interactive")
            stage["snapshot"]=parsed(page.evaluate(PROBE_SNAPSHOT))
            # For a known animation-control button, verify that active work
            # during real user input is also cancelled by dispose.
            anim=root.locator("button").filter(has_text=re.compile(r"^(Play|Auto-step|Animate|Start)(?:\b| )",re.I))
            if replay and anim.count() and anim.first.is_visible() and anim.first.is_enabled():
                try:
                    text=anim.first.inner_text()
                    anim.first.click(timeout=1200)
                    page.wait_for_timeout(120)
                    stage["animationControlExercised"]=text
                    stage["resourcesBeforeDispose"]=page.evaluate("window.__v7Tracker.report()")
                except PlaywrightTimeout:
                    stage["animationControlNotExercised"]="Control was not actionable"
        except Exception as ex:
            stage["error"]=f"{type(ex).__name__}: {ex}"
        finally:
            page.evaluate("""() => {window.__v7ProbeDispose?.();window.__v7ProbeRoot.remove();window.__v7ProbeDispose=null}""")
            page.wait_for_timeout(85)
            stage["resourcesAfterDispose"]=page.evaluate("window.__v7Tracker.report()")
            page.evaluate("window.__v7Tracker.stop()")
        data["remount" if replay else "mount"]=stage
    return data


def no_resources(r):
    return not (r["timers"] or r["animationFrames"] or r["externalListeners"] or r["activeObservers"] or r["externalPropertyHandlers"])


def per_lab(page,task,base,out,events):
    theme,width,height,lab=task;slug=lab["id"];url=f"{base}/labs/{slug}"
    result={"id":slug,"theme":theme,"width":width,"height":height,"legacy":lab["legacy"],
            "url":url,"failures":[]}
    issues=result["failures"];image=out/"lab-screenshots"/f"{slug}-{width}x{height}-{theme}.png"
    for arr in events.values():arr.clear()
    try:
        host,description=open_route(page,url,slug,width)
        result["description"]=description
        result["pageInitial"]=snapshot(host)
        if width==1280:result["desktopLayout"]={"initial":desktop_split_geometry(host)}
        result["initialWidth"]=page.evaluate("document.documentElement.scrollWidth")
        if result["initialWidth"]>width:issues.append(f"initial overflow {result['initialWidth']}>{width}")
        if page.evaluate("document.documentElement.dataset.theme")!=theme:issues.append("theme mismatch")
        steps,attempts=mutate_twice(page,host,slug)
        result["controlMutations"]=steps
        result["unsuccessfulAttempts"]=attempts
        if len(steps)<2:issues.append(f"only {len(steps)} validated state+observable-result mutations")
        result["mutatedWidth"]=page.evaluate("document.documentElement.scrollWidth")
        if result["mutatedWidth"]>width:issues.append(f"mutated overflow {result['mutatedWidth']}>{width}")
        final=read_state(page,slug)
        final_visual=snapshot(host)
        if width==1280:result["desktopLayout"]["mutated"]=desktop_split_geometry(host)
        navigation_nonce=page.evaluate('window.__v7NavNonce')
        result["persistedBeforeReload"]=parsed(final)
        host,_=open_route(page,url,slug,width)
        again=read_state(page,slug);restored=snapshot(host)
        if width==1280:
            result["desktopLayout"]["reloaded"]=desktop_split_geometry(host)
            for phase,g in result["desktopLayout"].items():
                if g["applicable"] and not g["pass"]:issues.append(f"VIS-2 desktop split {phase}: stage/control top delta {g.get('deltaCssPx')} CSS px > 8 or missing visible group")
        result['freshDocumentReloaded']=page.evaluate('window.__v7NavNonce')!=navigation_nonce
        if not result['freshDocumentReloaded']:issues.append('route did not produce a fresh document')
        result["persistedAfterReload"]=parsed(again)
        result["stateRestored"]=final is not None and sem(again)==sem(final)
        result["controlValuesRestored"]=restored["controlsHash"]==final_visual["controlsHash"]
        result["rawResultRestored"]=restored["resultHash"]==final_visual["resultHash"]
        result["visualRestoreEvidence"]=compare_visible(final_visual,restored)
        result["visibleResultRestored"]=result["visualRestoreEvidence"]["pass"] and (result["visualRestoreEvidence"]["mode"]!="transparent-radius-only" or result["stateRestored"] and result["controlValuesRestored"])
        result["restoredHitTargets"]=restored["transparentHitTargets"]
        result["finalHitTargets"]=final_visual["transparentHitTargets"]
        result["hitTargetAudit"]=[]
        checks=[("initial",result["pageInitial"]["transparentHitTargets"]),("mutated",final_visual["transparentHitTargets"]),("reloaded",restored["transparentHitTargets"])]
        for i,entry in enumerate([*steps,*attempts]):
            for when in ("Before","After"):
                if "hits"+when in entry:checks.append((f"interaction-{i+1}-{entry['label']}-{when.lower()}",entry["hits"+when]))
        for label,targets in checks:
            if not targets:continue
            too_small=bad_hits(targets)
            result["hitTargetAudit"].append({"stage":label,"targetCount":len(targets),
                "minWidth":min(t["width"] for t in targets),"minHeight":min(t["height"] for t in targets),"tooSmall":too_small})
        if width==375:
            offending=[x for x in result["hitTargetAudit"] if x["tooSmall"]]
            if offending:issues.append(f"transparent SVG hit targets under 44 CSS px in {len(offending)} actual state(s)")
        result["restoredOutput"]=restored["text"][:5]
        result["restoredWidth"]=page.evaluate("document.documentElement.scrollWidth")
        if not result["stateRestored"]:issues.append("real IndexedDB persisted state did not survive route reload")
        if not result["visibleResultRestored"]:issues.append("visible mathematical output differed after reload")
        if not result["controlValuesRestored"]:issues.append("control state differed after reload")
        if result["restoredWidth"]>width:issues.append(f"restored overflow {result['restoredWidth']}>{width}")
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=str(image),full_page=True,timeout=15000)
        result["screenshot"]=str(image.relative_to(out)).replace("\\","/")
        result["screenshotSha256"]=hashlib.sha256(image.read_bytes()).hexdigest()
        # Re-read saved state because this also stores the real typed object in
        # the browser (BigInts remain BigInts) for the direct mount probe.
        read_state(page,slug)
        life=run_lifecycle(page,slug)
        page.wait_for_load_state('networkidle',timeout=5000)
        result["lifecycle"]=life
        first=life["mount"].get("snapshot");second=life["remount"].get("snapshot")
        result["snapshotRestoresSaved"]=first is not None and digest(first)==digest(parsed(again))
        result["snapshotRemountExact"]=first is not None and second is not None and digest(first)==digest(second)
        if not result["snapshotRestoresSaved"]:issues.append("mountLab snapshot unavailable or not equal to real saved state")
        if not result["snapshotRemountExact"]:issues.append("snapshot → dispose → initialState remount not exact")
        result["disposalClean"]=all(not x.get("error") and no_resources(x["resourcesAfterDispose"]) for x in life.values())
        if not result["disposalClean"]:issues.append("probe did not dispose all scoped active resources")
    except Exception as ex:
        issues.append(f"{type(ex).__name__}: {ex}")
        # Preserve evidence even for a failure; do not count a screenshot of an
        # error page as successful visual coverage.
        try:
            page.screenshot(path=str(image),full_page=True,timeout=5000)
            result["failureScreenshot"]=str(image.relative_to(out)).replace("\\","/")
        except Exception:
            pass
    result["networkAndConsole"]={k:list(dict.fromkeys(v)) for k,v in events.items()}
    for k,v in result["networkAndConsole"].items():
        if v:issues.append(f"{k}: {len(v)}")
    result["status"]="PASS" if not issues else "FAIL"
    return result


def worker(tasks,base,out,chromium):
    # One browser per worker; independent profile per viewport/theme. A blocked
    # service worker makes every fetch observable. Gate 4.2(4) separately tests
    # the *actual* normal service worker/cache behavior.
    results=[]
    with sync_playwright() as pw:
        br=pw.chromium.launch(executable_path=chromium,args=["--disable-background-networking"])
        for config in dict.fromkeys(tuple(t[:3]) for t in tasks):
            theme,width,height=config
            context=br.new_context(viewport={"width":width,"height":height},
                device_scale_factor=1,service_workers="block",reduced_motion="reduce")
            context.add_init_script(f"localStorage.setItem('napkin-edition-theme',{json.dumps(theme)});window.__v7NavNonce=crypto.randomUUID()")
            events={"pageErrors":[],"consoleErrors":[],"failedRequests":[],"httpErrors":[],"offsite":[]}
            origin=urlsplit(base)
            def route(r):
                u=urlsplit(r.request.url)
                if u.scheme in ("http","https") and (u.scheme,u.netloc)!=(origin.scheme,origin.netloc):
                    events["offsite"].append(r.request.url);r.abort()
                else:r.continue_()
            context.route("**/*",route)
            page=context.new_page();page.set_default_timeout(10000)
            page.on("pageerror",lambda e:events["pageErrors"].append(str(e)))
            page.on("console",lambda e:events["consoleErrors"].append(e.text) if e.type=="error" else None)
            page.on("requestfailed",lambda r:events["failedRequests"].append(r.url+" "+str(r.failure)))
            page.on("response",lambda r:events["httpErrors"].append(str(r.status)+" "+r.url) if r.status>=400 else None)
            for task in tasks:
                if tuple(task[:3])!=config:continue
                result=per_lab(page,task,base,out,events);results.append(result)
                print(result["status"],theme,width,result["id"]," | ".join(result["failures"]),flush=True)
                # Immediately persist independently-produced receipts so a
                # session interruption never loses already completed cases.
                receipt=out/"lab-receipts"/f"{result['id']}-{width}x{height}-{theme}.json"
                receipt.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
                if "__v7Tracker" in str(result.get("failures")):
                    # Reload at next case naturally clears any failed probe.
                    pass
            context.close()
        br.close()
    return results


def math_receipts(labs):
    scripts=sorted(ROOT.glob("scripts/test_v7*.mjs"))
    legacy=ROOT/"scripts/test_edition_group_labs.mjs"
    if legacy.exists():scripts.append(legacy)
    receipts=[];ids={x["id"] for x in labs}
    for script in scripts:
        src=script.read_text(encoding="utf8")
        imports=sorted(set(re.findall(r"edition/labs/([a-z0-9-]+)\.js",src))&ids)
        if not imports and script!=legacy:continue
        t=time.monotonic()
        try:
            p=subprocess.run(["node","--experimental-default-type=module",str(script)],cwd=ROOT,capture_output=True,text=True,encoding="utf8",errors="replace",timeout=120)
        except subprocess.TimeoutExpired as ex:
            p=subprocess.CompletedProcess(ex.cmd,124,ex.stdout.decode("utf8","replace") if isinstance(ex.stdout,bytes) else ex.stdout or "", "Math assertion script exceeded 120 seconds")
        receipt={"script":str(script.relative_to(ROOT)).replace("\\","/"),"sha256":hashlib.sha256(script.read_bytes()).hexdigest(),
          "moduleImports":imports,"exitCode":p.returncode,"seconds":round(time.monotonic()-t,2),
          "stdout":p.stdout,"stderr":p.stderr,"status":"PASS" if p.returncode==0 else "FAIL",
          "scope":"Specialized assertion script; consult its source for precise invariant coverage. Not inferred from the browser runtime."}
        receipts.append(receipt);print("MATH",receipt["status"],receipt["script"],p.stdout.strip(),flush=True)
    return receipts


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--base",default="http://127.0.0.1:18677")
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--workers",type=int,default=3)
    ap.add_argument("--chromium",default=os.environ.get("CHROMIUM_PATH"))
    ap.add_argument("--only",nargs="+",help="Debug only these exact slugs (not a complete acceptance)")
    ap.add_argument("--primary-only",action="store_true",help="Skip stratified screenshots in debugging")
    ap.add_argument("--skip-math",action="store_true",help="Debugging only; do not claim the final math gate")
    args=ap.parse_args();base=args.base.rstrip("/");out=args.output.resolve()
    if urlsplit(base).hostname not in ("127.0.0.1","localhost","::1"):raise ValueError("Only the frozen local candidate is approved for this audit")
    raw=REGISTRY.read_bytes()
    with urlopen(base+"/edition/labs/registry.js",timeout=10) as response:served=response.read()
    if raw.replace(b"\r\n",b"\n")!=served.replace(b"\r\n",b"\n"):raise AssertionError("Serving different registry bytes from local source")
    lab_source=raw.decode("utf8");m=re.search(r"export const labs = (\[.*?\]);",lab_source,re.S);labs=json.loads(m[1]);ids={l["id"] for l in labs}
    assert len(labs)==len(ids)==103 and len([l for l in labs if l["legacy"]])==12
    assert REPRESENTATIVES<=ids
    chosen=[l for l in labs if not args.only or l["id"] in args.only]
    if args.only and set(args.only)!={l["id"] for l in chosen}:raise ValueError("Unknown --only slug")
    out.mkdir(parents=True,exist_ok=True);(out/"lab-screenshots").mkdir(exist_ok=True);(out/"lab-receipts").mkdir(exist_ok=True)
    math=[] if args.skip_math else math_receipts(labs)
    tasks=[]
    for theme,w,h,representative in CONFIGS:
        if representative and args.primary_only:continue
        for lab in chosen:
            if representative and lab["id"] not in REPRESENTATIVES:continue
            tasks.append((theme,w,h,lab))
    audit={"status":"RUNNING","sourceGitHead":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
            "base":base,"registrySha256":hashlib.sha256(served).hexdigest(),"registryCount":103,
            "plannedCases":len(tasks),"mode":"explicit debug subset" if args.only or args.primary_only or args.skip_math else "complete",
            "networkPolicy":"Service worker blocked for this network-observable runtime gate; offsite HTTP(S) requests trapped and recorded; real offline SW covered by gate 4.2(4).",
            "mathReceipts":math,"testScope":"Real routes, real browser input, exact IndexedDB reload, actual mountLab snapshot and resource probe. Detached subtree-local handlers are recorded but are not external live subscriptions.",
            "hitTargetPolicy":"Neon acceptance-edge ruling: actual 375px transparent hit circles measured upon load, every attempted and accepted control interaction, and reload; CSS width and height >=44. Only verified invisible hit-circle radius deltas <=1 SVG unit may be excluded from visible-output equality; all centers, other SVG markup, visible math, controls and persisted state must match.", "results":[]}
    output=out/"v7-all-103-labs-audit.json"
    def save():
        temp=output.with_suffix(".json.tmp");temp.write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf8");temp.replace(output)
    save()
    workers=max(1,min(args.workers,len(tasks)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs=[pool.submit(worker,tasks[i::workers],base,out,args.chromium) for i in range(workers)]
        for f in as_completed(jobs):
            audit["results"].extend(f.result());save()
    results=audit["results"]
    results.sort(key=lambda x:(x["id"],x["width"],x["theme"]))
    audit["passedCases"]=sum(r["status"]=="PASS" for r in results)
    audit["failedCases"]=len(results)-audit["passedCases"]
    audit["genuineControlMutations"]=sum(len(r.get("controlMutations",[])) for r in results)
    audit["transparentRadiusOnlyRestorations"]=sum(r.get("visualRestoreEvidence",{}).get("mode")=="transparent-radius-only" and r.get("visibleResultRestored") for r in results)
    audit["actual375HitChecks"]=sum(x["targetCount"] for r in results if r["width"]==375 for x in r.get("hitTargetAudit",[]))
    audit["undersized375HitChecks"]=sum(len(x["tooSmall"]) for r in results if r["width"]==375 for x in r.get("hitTargetAudit",[]))
    audit["desktopLayoutPolicy"]="V7-VIS-2: each actual 1280px standalone two-column Reader-Lab grid: |visual stage top - first actual visible actionable native control top| <= 8 CSS px at initial, interacted and reloaded states; first nonempty visible group rectangle separately recorded. Unsplit/legacy layouts separately recorded, not counted as passes."
    audit["desktopSplitChecks"]=sum(g["applicable"] for r in results for g in r.get("desktopLayout",{}).values())
    audit["desktopSplitFailures"]=sum(g["applicable"] and not g["pass"] for r in results for g in r.get("desktopLayout",{}).values())
    audit["desktopNonSplitChecks"]=sum(not g["applicable"] for r in results for g in r.get("desktopLayout",{}).values())
    audit["descriptionIndex"]={r["id"]:r["description"] for r in results if r.get("description") and r["theme"]=="paper" and r["width"]==1280}
    audit["photoIndex"]=[{k:r[k] for k in ("id","width","height","theme","screenshot","screenshotSha256")} for r in results if "screenshot" in r]
    math_map={l["id"]:[r["script"] for r in math if l["id"] in r["moduleImports"] and r["status"]=="PASS"] for l in labs}
    audit["mathAssociationByLab"]=math_map
    audit["newLabsWithoutPassingSpecializedAssertionImports"]=None if args.skip_math else [l["id"] for l in labs if not l["legacy"] and not math_map[l["id"]]]
    audit["status"]="PASS" if not audit["failedCases"] and len(results)==len(tasks) and (args.skip_math or (all(r["status"]=="PASS" for r in math) and not audit["newLabsWithoutPassingSpecializedAssertionImports"])) else "FAIL"
    if audit["mode"]!="complete" and audit["status"]=="PASS":audit["status"]="DEBUG PASS (NOT FINAL)"
    save()
    (out/"v7-lab-photo-index.json").write_text(json.dumps(audit["photoIndex"],ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps({k:audit[k] for k in ("status","plannedCases","passedCases","failedCases","genuineControlMutations","newLabsWithoutPassingSpecializedAssertionImports")},ensure_ascii=False),flush=True)
    return 1 if audit["status"]=="FAIL" else 0


if __name__=="__main__":
    sys.exit(main())
