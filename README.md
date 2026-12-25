<div align="center">

<img src="site/mark.svg" width="72" alt="Napkin Atlas">

# Napkin Atlas

**An infinite mathematical reading surface for Evan Chen’s _An Infinitely Large Napkin_.**

[**Explore the canvas**](https://napkin.runnelzhang.com/) · [Read the paper edition](https://napkin.runnelzhang.com/reader.html) · [Download and run locally](https://napkin.runnelzhang.com/downloads/napkin-atlas.zip?v=semantic-1)

![Book edition](https://img.shields.io/badge/Napkin-v1.6.20261225-284d65) ![Complete book](https://img.shields.io/badge/Chapters-95-284d65) ![Native mathematics](https://img.shields.io/badge/MathML-29%2C956-284d65) ![Local-first](https://img.shields.io/badge/Notebook-local--first-284d65)

</div>

## The book becomes a space

The canvas is not simply a chapter map. It is an arrangement of mathematical writing. Each chapter and section has a location on one continuous surface. At the scale of the whole book, see the subjects and the chapters they contain. Zoom into a region to materialize its actual prose, mathematical notation, examples and proofs; open references where they belong, without leaving the canvas.

![Source-resolved mathematical writing, with the definition of a group located in Chapter 1](docs/semantic-desktop.png)

### A complete reading edition

- **95 numbered chapters, 23 parts, 129 book modules.** The pinned official edition includes the front matter, appendix, collected hints and solutions, notation glossary, complete bibliography and attributions.
- **Actual mathematics.** A source-level LaTeX converter generates 29,956 native MathML expressions and uses native PDF/LaTeX-generated vector images for 178 remaining equations and diagrams. All 219 published Asymptote figures are retained. Formulas are not screenshots of entire pages.
- **A connected book.** Source labels link to definitions, theorems and sections, including cross-chapter references. Proofs, hints and solutions can be opened within the surrounding mathematics. Search and copy deep links to share a precise location.
- **Your notes stay with you.** Page notes in the canvas are stored in your browser's existing notebook, alongside book marks and reading positions in the print desk. Export or import a notebook, save a chapter for offline reading and keep the original text nearby.
- **The original book has not disappeared.** The print desk retains all **1,056 physical pages**, original numbering and mathematics; every extracted page was checked against the authoritative original PDF.

## Get started

Go to [napkin.runnelzhang.com](https://napkin.runnelzhang.com/) and select a mathematical region, search for a chapter or label, or drag to explore. Desktop: drag blank space, scroll to zoom, or use keyboard arrow keys and plus/minus. Mobile: use the responsive content modules, pan, pinch or tap the zoom controls. The print desk also offers a conventional index and page navigation.

## Run anywhere

Download the [portable edition](https://napkin.runnelzhang.com/downloads/napkin-atlas.zip?v=semantic-1) (includes all book material and rendering assets). Extract it and open a terminal in its directory:

```sh
python serve.py
```

Open <http://127.0.0.1:8000>. Windows users may use `py serve.py`. There is no account, server database, model API or package installation. A local static server is required for browser modules and offline storage; do not open individual HTML files with a file:// URL.

The same release also works with Docker:

```sh
docker build -t napkin-atlas .
docker run --rm -p 127.0.0.1:8000:8000 napkin-atlas
```

Or serve `site/` using any correctly configured static website host. All book assets, scripts and the renderer are bundled.

## From LaTeX to live modules

The build is pinned to the author's official [Napkin repository](https://github.com/vEnhance/napkin) commit `905d550127c20da701c079abf5a248a77bfa6235`, version `v1.6.20261225`.

| Stage | Approach |
| --- | --- |
| Authoritative pagination | Partition the complete PDF into addressable modules, preserve original physical/printed page labels and chapter-relative notebook addresses |
| Semantic conversion | Pandoc's LaTeX parser and MathML backend, using the book's actual macro definitions, theorem environments and labels |
| Original diagrams | Published per-chapter Asymptote exports → SVG; TikZ, Qcircuit and non-native formula expressions → TeXLive → SVG |
| Navigation | Map exact source anchors and statement identities onto spatial modules, with chapter and section search |
| Local study | Browser storage and a service worker; no private note data enters a server |

See [the source conversion and validation workflow](docs/semantic-prototype.md), [deployment notes](docs/deployment.md), and the [per-module conversion report](site/semantic/report.json). For rebuilding, use `scripts/build_catalog.py`, `scripts/build_semantic.py`, the TeX rendering pipeline and `scripts/package.py`. To just run the website, the portable edition is sufficient.

## Credits

This independent reading companion is inspired by [issue #276](https://github.com/vEnhance/napkin/issues/276) and the earlier [HTML edition discussion](https://github.com/vEnhance/napkin/issues/116). Book text, original mathematical figures and adapted page extracts by Evan Chen and Napkin contributors are distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). See the original author's [book homepage](https://web.evanchen.cc/napkin.html) and [license](https://github.com/vEnhance/napkin/blob/main/LICENSE.md). Third-party illustrations retain their original source credits and rights; the few illustrations without a clear separate redistribution license are accessible within the original printed edition rather than copied as separate web assets.

New application code is MIT; Mozilla PDF.js is Apache 2.0. This repository includes neither private notes nor credentials.
