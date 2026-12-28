# An Infinitely Large Napkin · Interactive Edition

[Open the Napkin Canvas](https://napkin.runnelzhang.com/) · [Read Groups](https://napkin.runnelzhang.com/read/ch-01-groups#def:group) · [Try the mathematics labs](https://napkin.runnelzhang.com/labs) · [Download the portable edition](https://napkin.runnelzhang.com/downloads/napkin-atlas.zip)

Read Evan Chen’s *An Infinitely Large Napkin* as a connected book, a prerequisite atlas, and a sheet of paper you can write on.

| Canvas | Reader | Labs |
|---|---|---|
| Explore 19 subjects connected by the author’s prerequisite diagram. Select an island to open a chapter or trace its prerequisites. On your own board, pin statements, connect them, add notes or draw with ink. | Read the full book with native mathematical notation and source figures, open definitions without losing your place, unfold hints, and keep a local scratchpad. | Interactive mathematical experiments span the book, from algebra and topology to analysis, geometry, number theory, and set theory. Search by theorem or chapter, open Labs inline at their source sections, or pin them to a personal board. |

The print and semantic editions share the same pinned source: [vEnhance/napkin at `f7c4918`](https://github.com/vEnhance/napkin/tree/f7c49189ea15eba131e8b97f14f5d98abefd2887). There are **95 numbered chapters, 129 addressable book modules and 1,056 original PDF pages**. The original [print desk](https://napkin.runnelzhang.com/reader.html) and any notebook stored there remain available.

## The living mathematical web

The optional [Full Napkin Panorama](https://napkin.runnelzhang.com/panorama) spreads the entire source structure over one archival canvas. All 95 numbered chapters and 2,705 independent mathematical statements coexist in their source chapter and section reading order; semantically closest views promote individual statements into native MathML cards. The ordinary Topic Map stays unchanged: Panorama is loaded only on an explicit visit. Its provenance legend distinguishes counted explicit cross-references, opt-in vocabulary matches, and the real author/community source shelf. The [Panorama audit](site/edition/data/panorama-audit.json) reconciles the shelf with remaining external links accessible in the inspector.

The book's opening story describes a category-theory conversation that has to unfold homomorphisms and then group axioms onto an ever larger napkin. The [Theorem Web](https://napkin.runnelzhang.com/?lens=web) makes that unfolding spatial: start at a definition, theorem, example, problem or section and reveal its explicit references and backlinks one branch at a time, without losing your starting point. Try the genuinely reciprocal source reference between [Problem 4H](https://napkin.runnelzhang.com/read/ch-04-rings-and-ideals#prob:akizuki) and [Problem 84C](https://napkin.runnelzhang.com/read/ch-84-affine-schemes-the-zariski-topology#prob:artinian).

- **Explicit references:** solid arrows are written cross-references in the book, with source context distinguishing a statement, proof, hint or surrounding prose. Teal dotted arrows lead to bibliography entries and clearly identified companion materials. Amber dashed vocabulary matches can be enabled separately; they are not asserted logical dependencies.
- **Reading connections:** open uses, backlinks and further reading from within the statement. Save a cross-chapter reading trail onto your own spatial board.
- **[Sources & Further Reading](https://napkin.runnelzhang.com/sources):** all 32 author-cited bibliography entries (including four course notes), original Appendix A recommendations, image attributions, community companions and your own private linked bookmarks. Opening an external resource is always an explicit action.

The [source graph audit](site/edition/data/graph-deep-audit.json) accounts for the original 1,218 resolved link occurrences and 3,355 typed mathematical and proof/answer blocks. Deduplication, containment and external targets are reported separately rather than counted as new theorem-level dependencies.

## Run it locally

**Portable ZIP.** Extract [the downloadable edition](https://napkin.runnelzhang.com/downloads/napkin-atlas.zip), change into its `NapkinAtlas` directory, and run:

```sh
python serve.py
```

Open <http://127.0.0.1:8000>. On Windows, `py serve.py` also works. Python’s standard library is sufficient. Fonts, math, figures, labs and PDFs are bundled; no login, API key, CDN or TeX installation is needed.

**Docker.** From a clone or portable bundle, run `docker compose up -d` and open <http://127.0.0.1:8080>. Stop with `docker compose down`. Alternatively, serve the complete `site/` folder with a normal static HTTP server. The generated directory indexes preserve deep links without custom server rewrite rules.

## Reading and private work

- Desktop opens at the **Topic Map**, with a dismissible orientation strip for first-time readers and a resume action for returning readers. The map explains its prerequisite arrows and exposes drawing tools only when **Sketch & Pin** is selected. On a phone, the home and Contents drawer offer directly reachable reading, theorem web, labs, sources and problems.
- Tap a definition or internal reference on a touch screen to peek at it before jumping. In the desktop reader, hover to preview; click to follow. Expand a **Play Lab Here** card to interact with mathematics directly alongside the text. Search with **Ctrl/Cmd+K**, switch Map/Reader with **G**, open Scratchpad with **P**, or fold proofs with **B**. The **?** menu includes tools, theme controls, the [problem bank](https://napkin.runnelzhang.com/problems), the [glossary](https://napkin.runnelzhang.com/glossary), and workspace export/import.
- Boards, ink, progress, statement mastery, jump trails, private external bookmarks and notes live in IndexedDB in this browser. Existing v1 notebooks and backups remain compatible. Export a **.napkin.json** backup before clearing website data; you can import it on another device. No account or note-sync service is involved. Browser storage is specific to the origin: localhost and the public site do not share it.
- The service worker caches visited material. To carry the **entire** book offline from the start, download the ZIP. Old print-edition notebooks are kept separately and are never erased by a new-edition reset.

## Source and verification

The original book revision and expected edition are pinned in [`upstream.lock.json`](upstream.lock.json).
The [maintained source workflow](docs/source-workflow.md) explains a single-command full
rebuild from the original TeX, the offline hybrid mode for a constrained host, and
a safe upstream-update dry run. The optional Docker builder provisions the
pinned compiler dependencies separately from the zero-TeX serving image.

```sh
# From a local copy of the exact pinned upstream source:
python scripts/napkin_pipeline.py build --mode full-tex --upstream .upstream
# Audit the generated edition and create the portable package:
python scripts/napkin_pipeline.py verify --upstream .upstream
python scripts/napkin_pipeline.py package
```

See the [conversion details](docs/semantic-prototype.md), [build audit](site/edition/data/build-audit.json),
[relationship audit](site/edition/data/graph-deep-audit.json) and [deployment notes](docs/deployment.md).

## Credits

An independent implementation of the ideas discussed in [issue #276](https://github.com/vEnhance/napkin/issues/276) and [issue #116](https://github.com/vEnhance/napkin/issues/116), not an official release of Evan Chen’s project. [Book text and adapted figures](https://github.com/vEnhance/napkin/blob/main/LICENSE.md): CC BY-SA 4.0; original TeX source: GPLv3. Cover art: Jenny Chu and Lanie Deng. Original image-specific credits and the bibliography are retained in the book. New application code: MIT. Vendored software and fonts retain their original licenses.
