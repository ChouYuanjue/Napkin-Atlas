# Semantic Napkin canvas — build and validation

This independent worktree is an experiment for vEnhance/napkin [#276](https://github.com/vEnhance/napkin/issues/276) and [#116](https://github.com/vEnhance/napkin/issues/116). The actual request is a spatial reading surface with interactive mathematical modules. The maintainer points to LaTeX-to-HTML conversion and the experimental Typst-web editions of his other books. A dependency diagram with PDF links is only an index, not a semantic edition.

## Reading canvas

Run `python serve.py` in this worktree; open `http://127.0.0.1:8000/canvas.html`.

All numbered chapters and their section locations exist on one continuously pannable, zoomable plane. Near the reading scale, the relevant chapters are materialized as real HTML sections in place. Previously opened modules remain in the same plane. MathML is text-searchable and browser-rendered, actual book theorems and definitions have semantic structure and deep links, proofs/hints/solutions are collapsible, and source references transfer the viewport to another section. A module can retain a page note in the existing reading desk's browser notebook. The original print-oriented reader remains accessible at the root.

## Pinned source and converter

Official source commit: 905d550127c20da701c079abf5a248a77bfa6235, version v1.6.20261225. Every one of the 1,056 physical pages of the authoritative PDF is already available in the main edition, independent of the HTML converter. The macro-aware Pandoc AST build processes all 95 numbered chapter source files, respects active content before `\endinput`, and rebuilds original labeled statement anchors. Original Asymptote diagrams are downloaded from the author's public, matching edition and converted to SVG without redrawing; no manually invented diagrams are substituted.

Build with Python, PyMuPDF, BeautifulSoup and Pandoc 3.9:

```sh
python scripts/build_semantic.py --source /path/to/pinned/napkin --pandoc /path/to/pandoc --workers 1
```

The build writes `site/semantic/report.json` (per-chapter structural coverage, missing labels, unsupported math and graphics, exact source hashes) plus the original-label index and an HTML fragment per chapter. It never treats a retained unsupported TeX expression as verified MathML.

For remaining expressions, `scripts/render_pending.py prepare --source /path/to/pinned/napkin --work /path/to/isolated/build` produces independent source-exact TeX jobs. Run the jobs under ordinary TeXLive (standalone, AMS, TikZ, xypic, derivative, and the book's macros and local TikZ/Qcircuit sources), Retry missing outputs with `scripts/repair_pending.py` and `scripts/compile_pending.sh`, then `render_pending.py finish` to validate and import the resulting vector art. The report distinguishes native MathML, typeset SVG and any unresolved rendering.

`python scripts/semantic_smoke.py` exercises desktop/mobile browsing, actual MathML and diagrams, source-anchor navigation, retaining opened modules, and reuse of the existing notebook. This is a browser smoke test, not a mathematical proof of fidelity. Quality review also compares the source statement IDs, numbering and actual full-book page partition.

Book content remains CC BY-SA 4.0, Evan Chen / Napkin contributors; the upstream source is GPLv3 and should be obtained from its pinned repository. This worktree does not alter upstream.
