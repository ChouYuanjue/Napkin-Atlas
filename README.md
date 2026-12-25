# An Infinitely Large Napkin · Interactive Edition

[Open the Napkin Canvas](https://napkin.runnelzhang.com/) · [Read Groups](https://napkin.runnelzhang.com/read/ch-01-groups#def:group) · [Try the mathematics labs](https://napkin.runnelzhang.com/labs) · [Download the portable edition](https://napkin.runnelzhang.com/downloads/napkin-atlas.zip)

Read Evan Chen’s *An Infinitely Large Napkin* as a connected book, a prerequisite atlas, and a sheet of paper you can write on.

| Canvas | Reader | Labs |
|---|---|---|
| Explore 19 subjects connected by the author’s prerequisite diagram. Select an island to open a chapter or trace its prerequisites. On your own board, pin statements, connect them, add notes or draw with ink. | Read the full book with native mathematical notation and source figures, open definitions without losing your place, unfold hints, and keep a local scratchpad. | Twelve mathematical experiments run in the browser. Compare cosets, deform contours, build a small quantum circuit, or lift a loop around the circle. |

The print and semantic editions share the same pinned source: [vEnhance/napkin at `905d550`](https://github.com/vEnhance/napkin/tree/905d550127c20da701c079abf5a248a77bfa6235). There are **95 numbered chapters, 129 addressable book modules and 1,056 original PDF pages**. The original [print desk](https://napkin.runnelzhang.com/reader.html) and any notebook stored there remain available.

## The living mathematical web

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

`scripts/build_catalog.py` and the semantic conversion scripts produce the pinned complete book and vector illustrations. `scripts/reader_sources.py` attaches original TeX statements. `scripts/build_atlas_graph.py` generates the subject graph from the original dependency diagram. `scripts/build_deep_graph.py` compiles the statement/reference graph, bibliography, provenance audit and identical compressed graph from the pinned source and rendered corpus. `scripts/edition_index.py` creates searchable records and `scripts/edition_routes.py` builds static routes. See [the conversion workflow](docs/semantic-prototype.md) for the underlying TeX tools, [the build audit](site/edition/data/build-audit.json) and [deployment notes](docs/deployment.md).

```sh
python scripts/check.py
python scripts/check_semantic.py
python scripts/package.py
# With the site running locally and Playwright installed:
python scripts/edition_smoke.py http://127.0.0.1:8000/
python scripts/edition_labs_smoke.py http://127.0.0.1:8000/
python scripts/connected_migration.py
python scripts/connected_sources_smoke.py http://127.0.0.1:8000/
```

## Credits

An independent implementation of the ideas discussed in [issue #276](https://github.com/vEnhance/napkin/issues/276) and [issue #116](https://github.com/vEnhance/napkin/issues/116), not an official release of Evan Chen’s project. [Book text and adapted figures](https://github.com/vEnhance/napkin/blob/main/LICENSE.md): CC BY-SA 4.0; original TeX source: GPLv3. Cover art: Jenny Chu and Lanie Deng. Original image-specific credits and the bibliography are retained in the book. New application code: MIT. Vendored software and fonts retain their original licenses.
