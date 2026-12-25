# An Infinitely Large Napkin · Interactive Edition

[Open the Napkin Canvas](https://napkin.runnelzhang.com/) · [Read Groups](https://napkin.runnelzhang.com/read/ch-01-groups#def:group) · [Try the mathematics labs](https://napkin.runnelzhang.com/labs) · [Download the portable edition](https://napkin.runnelzhang.com/downloads/napkin-atlas.zip)

Read Evan Chen’s *An Infinitely Large Napkin* as a connected book, a prerequisite atlas, and a sheet of paper you can write on.

| Canvas | Reader | Labs |
|---|---|---|
| Explore 19 subjects connected by the author’s prerequisite diagram. Select an island to open a chapter or trace its prerequisites. On your own board, pin statements, connect them, add notes or draw with ink. | Read the full book with native mathematical notation and source figures, open definitions without losing your place, unfold hints, and keep a local scratchpad. | Twelve mathematical experiments run in the browser. Compare cosets, deform contours, build a small quantum circuit, or lift a loop around the circle. |

The print and semantic editions share the same pinned source: [vEnhance/napkin at `905d550`](https://github.com/vEnhance/napkin/tree/905d550127c20da701c079abf5a248a77bfa6235). There are **95 numbered chapters, 129 addressable book modules and 1,056 original PDF pages**. The original [print desk](https://napkin.runnelzhang.com/reader.html) and any notebook stored there remain available.

## Run it locally

**Portable ZIP.** Extract [the downloadable edition](https://napkin.runnelzhang.com/downloads/napkin-atlas.zip), change into its `NapkinAtlas` directory, and run:

```sh
python serve.py
```

Open <http://127.0.0.1:8000>. On Windows, `py serve.py` also works. Python’s standard library is sufficient. Fonts, math, figures, labs and PDFs are bundled; no login, API key, CDN or TeX installation is needed.

**Docker.** From a clone or portable bundle, run `docker compose up -d` and open <http://127.0.0.1:8080>. Stop with `docker compose down`. Alternatively, serve the complete `site/` folder with a normal static HTTP server. The generated directory indexes preserve deep links without custom server rewrite rules.

## Reading and private work

- Desktop opens at the atlas. On a phone, continue reading or pick a part from the home screen; **Open Infinite Napkin Atlas** enters the spatial view explicitly.
- Search with **Ctrl/Cmd+K**. The **?** menu includes tools, theme controls, the [problem bank](https://napkin.runnelzhang.com/problems), the [glossary](https://napkin.runnelzhang.com/glossary), and workspace export/import.
- New boards, ink, progress and notes live in IndexedDB in this browser. Export a **.napkin.json** backup before clearing website data; you can import it on another device. No account or note-sync service is involved. Browser storage is specific to the origin: localhost and the public site do not share it.
- The service worker caches visited material. To carry the **entire** book offline from the start, download the ZIP. Old print-edition notebooks are kept separately and are never erased by a new-edition reset.

## Source and verification

`scripts/build_catalog.py` and the semantic conversion scripts produce the pinned complete book and vector illustrations. `scripts/reader_sources.py` attaches original TeX statements. `scripts/build_atlas_graph.py` generates the subject graph from the original dependency diagram. `scripts/edition_index.py` creates searchable records and `scripts/edition_routes.py` builds static routes. See [the conversion workflow](docs/semantic-prototype.md) for the underlying TeX tools, [the build audit](site/edition/data/build-audit.json) and [deployment notes](docs/deployment.md).

```sh
python scripts/check.py
python scripts/check_semantic.py
python scripts/package.py
# With the site running locally and Playwright installed:
python scripts/edition_smoke.py http://127.0.0.1:8000/
python scripts/edition_labs_smoke.py http://127.0.0.1:8000/
```

## Credits

An independent implementation of the ideas discussed in [issue #276](https://github.com/vEnhance/napkin/issues/276) and [issue #116](https://github.com/vEnhance/napkin/issues/116), not an official release of Evan Chen’s project. [Book text and adapted figures](https://github.com/vEnhance/napkin/blob/main/LICENSE.md): CC BY-SA 4.0; original TeX source: GPLv3. Cover art: Jenny Chu and Lanie Deng. Original image-specific credits and the bibliography are retained in the book. New application code: MIT. Vendored software and fonts retain their original licenses.
