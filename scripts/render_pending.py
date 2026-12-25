"""Use actual LaTeX to render graphics and math our MathML writer cannot yet typeset.
Prepare in an isolated local directory, compile there with pdflatex, then apply verified SVGs.
No guessed graphical layout: the original source expression and packages are used.
"""
import argparse,json,re,shutil
from pathlib import Path
from bs4 import BeautifulSoup
import fitz
P=argparse.ArgumentParser()
P.add_argument('action',choices=['prepare','finish'])
P.add_argument('--source',type=Path,required=True)
P.add_argument('--work',type=Path,required=True)
a=P.parse_args();src=a.source.resolve();work=a.work.resolve()
site=Path(__file__).resolve().parents[1]/'site';out=site/'semantic'
report=json.loads((out/'report.json').read_text(encoding='utf8'))
if a.action=='prepare':
 work.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(src/'tikz-cd.sty',work/'tikz-cd.sty')
 shutil.copyfile(src/'tex/Qcircuit.tex',work/'Qcircuit.tex')
 macros=(src/'tex/macros.tex').read_text(encoding='utf8')
 # Retain the original macros, including the specialized diagram definitions.
 (work/'napkin-macros.tex').write_text(macros,encoding='utf8')
 pre=r'''\documentclass[border=3pt]{standalone}
\usepackage{amsmath,amssymb,amsthm,mathtools,mathrsfs,stmaryrd,wasysym}
\usepackage{graphicx,xcolor,braket,derivative,tikz,tikz-cd}
\input{napkin-macros}
\input{Qcircuit}
\begin{document}
'''
 post='\n'+r'\end{document}'
 manifest=[]
 for c in report['chapters']:
  n=c['n'];p=out/f'ch-{n}.fragment.html'
  if not p.exists():continue
  soup=BeautifulSoup(p.read_text(encoding='utf8'),'html.parser')
  for k,el in enumerate(soup.select('.unrendered,span.math')):
   code=el.select_one('pre').get_text() if el.select_one('pre') else el.get_text()
   if el.name=='figure':
    code=code.removeprefix(r'\[').removesuffix(r'\]').strip()
    content=code
   else:
    code=code.strip().strip('$').strip()
    # Math labels don't affect the formula itself; document labels live in the HTML.
    code=re.sub(r'\\label\{[^}]+\}','',code)
    code=code.replace(r'\begin{align*}',r'\begin{aligned}').replace(r'\end{align*}',r'\end{aligned}')
    code=code.replace(r'\begin{alignat*}',r'\begin{alignedat}').replace(r'\end{alignat*}',r'\end{alignedat}')
    content=r'\(\displaystyle '+code+r'\)'
   name=f'ch{n:02d}-{k:03d}'
   (work/(name+'.tex')).write_text(pre+content+post,encoding='utf8')
   manifest.append(dict(n=n,k=k,file=name,code=code,kind='diagram' if el.name=='figure' else 'display' if 'display' in el.get('class',[]) else 'inline'))
 (work/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
 print(len(manifest),'exact source TeX fragments prepared.')
else:
 manifest=json.loads((work/'manifest.json').read_text(encoding='utf8'))
 bychapter={}
 for row in manifest:bychapter.setdefault(row['n'],[]).append(row)
 rendered=0;failed=[]
 for c in report['chapters']:
  n=c['n'];rows=bychapter.get(n,[])
  if not rows:continue
  path=out/f'ch-{n}.fragment.html'
  soup=BeautifulSoup(path.read_text(encoding='utf8'),'html.parser')
  elements=soup.select('.unrendered,span.math')
  assert len(elements)==len(rows)
  for row,el in zip(rows,elements):
   name=row['file'];pdf=work/(name+'.pdf')
   if not pdf.is_file():
    log=work/(name+'.log');line=''
    if log.exists():line=next((l.strip() for l in log.read_text(errors='ignore').splitlines() if l.startswith('! ')),'No TeX diagnostic')
    failed.append(dict(**row,error=line));continue
   try:
    with fitz.open(pdf) as d:
     assert len(d)==1 and d[0].rect.width>1 and d[0].rect.height>1
     svg=d[0].get_svg_image(text_as_path=True)
     # Reject empty generated documents.
     assert '<path' in svg or '<image' in svg
     f=out/'figures'/(name+'.svg');f.write_text(svg,encoding='utf8')
     image=soup.new_tag('img',src='figures/'+f.name,alt=row['code'],loading='lazy')
     image['class']=['typeset-'+row['kind']]
     image['style']='height:'+str(round(d[0].rect.height*1.33,1))+'px;max-width:100%;object-fit:contain'
   except Exception as exc:failed.append(dict(**row,error=str(exc)));continue
   if row['kind']=='diagram':
    el['class']=['source-figure','compiled-diagram'];el.clear();el.append(image)
   else:
    image['style']+= ';vertical-align:middle' if row['kind']=='inline' else ';display:block;margin:0 auto'
    el.replace_with(image)
   rendered+=1
  path.write_text(str(soup),encoding='utf8')
 result={'total':len(manifest),'rendered':rendered,'failed':failed}
 (out/'render-report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
 print('Rendered',rendered,'of',len(manifest),'pending LaTeX expressions;',len(failed),'failed')
