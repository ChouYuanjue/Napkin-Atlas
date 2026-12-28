"""Build the reflow pilot from one pinned upstream LaTeX section. Requires Pandoc 3.9.
Each recognized semantic environment survives; the Asymptote diagram is replaced
by the same construction drawn interactively, not silently dropped.
"""
from pathlib import Path
import urllib.request, subprocess, re, sys, html
ROOT=Path(__file__).resolve().parents[1]
SRC='https://raw.githubusercontent.com/vEnhance/napkin/f7c49189ea15eba131e8b97f14f5d98abefd2887/tex/topology/compactness.tex'
s=urllib.request.urlopen(SRC).read().decode().split(r'\section{')[1].split(r'\section{')[0]
s=s.split('}',1)[1];fig=re.search(r'\\begin\{figure\}.*?\\end\{figure\}',s,re.S);assert fig;s=s[:fig.start()]+'\n\nATLASFIGURE\n\n'+s[fig.end():]
s=s.replace(r'\ii ',r'\item ').replace(r'\vocab',r'\textbf').replace(r'\RR',r'\mathbb{R}').replace(r'\listhack','').replace(r'\Cref{fig:hawaiian}','the figure below').replace(r'\begin{enumerate}[(a)]',r'\begin{enumerate}')
s=re.sub(r'\\prototype\{(.*?)\}',r'\\textit{\1}\n\n',s,flags=re.S)
s=re.sub(r'\\begin\{(definition|example|ques|proposition)\}\s*(?:\[([^\]]+)\])?',lambda m:'\n\n'+r'\textbf{'+({'ques':'Question'}.get(m[1],m[1].capitalize()))+(' · '+m[2] if m[2] else '')+'.} ',s)
s=re.sub(r'\\end\{(definition|example|ques|proposition)\}', '\n\n',s)
res=subprocess.run([sys.argv[1] if len(sys.argv)>1 else 'pandoc','--from=latex','--to=html5','--mathml','--wrap=none'],input=s,text=True,encoding='utf-8',capture_output=True,check=True)
assert 'Could not convert TeX math' not in res.stderr, res.stderr
body=res.stdout;assert len(re.findall(r'<math\b',body))>=15 and 'ATLASFIGURE' in body
fig='''<figure><svg id="ear" role="img" viewBox="-4 -54 110 108" aria-label="Circles of radii one over n tangent to the origin"></svg><figcaption>The Hawaiian earring. All circles meet at one point. <label>Circles shown: <output id="n">15</output> <input aria-label="Number of tangent circles" type="range" min="1" max="60" value="15" id="count"></label></figcaption></figure>'''
body=body.replace('<p>ATLASFIGURE</p>',fig)
script='''const k=document.getElementById("count"),s=document.getElementById("ear");function draw(){s.replaceChildren();for(let i=1;i<=+k.value;i++){let c=document.createElementNS("http://www.w3.org/2000/svg","circle");for(let [a,v] of Object.entries({cx:50/i,cy:0,r:50/i,fill:"none",stroke:"var(--accent)","stroke-width":.6}))c.setAttribute(a,v);s.append(c)}document.getElementById("n").textContent=k.value}k.oninput=draw;draw();try{document.documentElement.dataset.dark=localStorage.getItem("napkin-theme")||(matchMedia("(prefers-color-scheme:dark)").matches?"true":"false")}catch{}'''
head='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Sequential compactness · Napkin Atlas</title><link rel="icon" href="mark.svg"><link rel="stylesheet" href="style.css"><style>.entry{margin:28px auto;max-width:690px;padding:0 18px 40px;font:clamp(17px,2.1vw,21px)/1.65 Georgia,serif}.entry h1{font-size:clamp(32px,5vw,55px);margin:10px 0 20px}.entry figure{margin:18px 0;padding:15px;border:1px solid var(--ln);background:var(--panel);border-radius:6px}.entry figure svg{width:100%;height:200px}.entry figcaption{font-size:14px;color:var(--mut)}.entry figcaption label{display:block}.entry math{font-size:1em}.entry ol{padding-inline-start:1.5em}.source{border-top:1px solid var(--ln);padding-top:12px;font:14px/1.5 system-ui}</style></head><body><header><a class="brand" href="./#map"><img src="mark.svg" width="38" height="38" alt=""><span>Napkin <i>Atlas</i></span></a><a href="./#c=8&p=1">Typeset chapter ↗</a></header><main class="entry"><div class="overline">Reflow edition · Chapter 8, §1</div><h1>Definition of <em>sequential compactness.</em></h1>'''
tail='''<p class="source">Evan Chen, <cite>An Infinitely Large Napkin</cite> · <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. The full first section is re-typeset from the <a href="https://github.com/vEnhance/napkin/blob/f7c49189ea15eba131e8b97f14f5d98abefd2887/tex/topology/compactness.tex">original LaTeX</a> as HTML and native MathML; the figure is redrawn interactively. <a href="./#c=8&p=1">Continue in the typeset chapter →</a></p></main>'''
(ROOT/'site/compactness.html').write_text(head+body+tail+'<script>'+script+'</script></body></html>',encoding='utf-8')
print('HTML/MathML from pinned LaTeX:',body.count('<math '),'formulae, 1 interactive figure')
