"""Retry any failed standalone source expressions with the original book's preamble styles."""
import argparse,json,re
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--work',type=Path,required=True)
a=p.parse_args()
w=a.work;up=a.source
preamble=(up/'tex/preamble.tex').read_text(encoding='utf8')
tikz=preamble[preamble.index(r'\usetikzlibrary{arrows,arrows.meta}'):preamble.index('%%fakesection Page layout')]
manifest=json.loads((w/'manifest.json').read_text(encoding='utf8'))
mains=(up/'Napkin.tex').read_text(encoding='utf8')
includes=re.findall(r'\\include\{([^}]+)\}',mains[mains.index(r'\include{tex/frontmatter/salespitch}'):mains.index(r'\part{Appendix}')])
owner=json.loads((Path(__file__).resolve().parents[1]/'site/semantic/anchor-index.json').read_text(encoding='utf8'))
for row in manifest:
 f=w/(row['file']+'.tex')
 if f.with_suffix('.pdf').exists():continue
 s=f.read_text(encoding='utf8')
 if r'\usepackage{multirow,hyperref,cleveref}' not in s:
    s=s.replace(r'\input{napkin-macros}',r'\usepackage{multirow,hyperref,cleveref}'+'\n'+tikz+'\n'+r'\input{napkin-macros}')
 s=re.sub(r'\\(left\\langle|right\\rangle)([A-Za-z])',r'\\\1 \2',s)
 s=s.replace(r'\dot \mathbb P',r'\dot{\mathbb P}')
 if r'\intertext' in s:
    s=s.replace(r'\(\displaystyle \begin{aligned}',r'\begin{minipage}{400pt}\begin{align*}').replace(r'\end{aligned}\)',r'\end{align*}\end{minipage}')
 if r'\Cref{' in s:
    s=re.sub(r'\\Cref\{([^{}]+)\}',lambda m:owner.get(m[1],{}).get('title') or m[1],s)
 if row['n']<len(includes):
    text=(up/(includes[row['n']]+'.tex')).read_text(encoding='utf8')
    macros=[x for x in text.splitlines() if re.match(r'^\s*\\(?:newcommand|renewcommand|DeclareMathOperator)\b',x) and x.count('{')==x.count('}') and x not in s]
    if macros:s=s.replace(r'\begin{document}','\n'.join(macros)+'\n'+r'\begin{document}',1)
 f.write_text(s,encoding='utf8')
print('Added the source diagram preamble and exact notation grouping for failed jobs.')
