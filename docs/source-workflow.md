# Source workflow

This companion follows the pinned upstream Napkin source in `upstream.lock.json`.
Running the existing edition and compiling a new edition are separate tasks.
The normal runtime never requires a compiler, Nix or TeX. Serving the extracted bundle via Python works offline; initial Docker image provisioning may need its small base image.

## 1. Read the bundled edition

Extract the portable ZIP (or clone this companion), then in its `NapkinAtlas` directory:

```sh
python serve.py
```

Open <http://127.0.0.1:8000>. Alternatively run `docker compose up -d` and open
<http://127.0.0.1:8080>. The normal Compose profile starts only the small,
standard-library Python runtime. It does not build or start the optional builder.
Use a browser's local backup function before clearing its storage; compilation
does not read or migrate your private browser workspace.

## 2. Rebuild from the original book

### Acquire inputs once, separately from compilation

The canonical source is **`f7c49189ea15eba131e8b97f14f5d98abefd2887`**,
edition `v1.6.20261225`. The lock contains the source-file tree hash, expected
counts, and the exact author PDF digest used by this edition.

```sh
git -c core.autocrlf=false clone --no-checkout https://github.com/vEnhance/napkin.git .upstream
git -C .upstream -c core.autocrlf=false checkout --detach f7c49189ea15eba131e8b97f14f5d98abefd2887
```

Alternatively supply a local archive or checked-out copy of that exact source.
The builder does not fetch repositories, PDFs, TOCs, figures or dependencies.
Source acquisition and toolchain provisioning are separate online operations.
A locked full build compiles into a staging workspace; only a successful full
audit permits the default atomic replace of `site/`.

### A. Strict full-TeX build (default)

**Container builder.** The separate `Dockerfile.builder` provisions native
`latexmk`, `pdflatex`, `biber`, `asy`, Ghostscript, Pandoc, and Python rendering
dependencies. Its image is intentionally much larger than the runtime.
Build/provision it once on a suitable machine with network access:

```sh
mkdir -p .build-cache
export NAPKIN_UPSTREAM="$(cd .upstream && pwd)"
export NAPKIN_UID="$(id -u)"
export NAPKIN_GID="$(id -g)"
docker compose --profile build build builder
docker image inspect napkin-atlas-builder:upstream-f7c4918
```

On PowerShell, create the cache directory and specify the source path using
`New-Item -ItemType Directory -Force .build-cache` and
`$env:NAPKIN_UPSTREAM = (Resolve-Path .upstream).Path` instead of the
shell-specific environment commands above. Docker Desktop must have access to
that host directory. The builder trusts only the explicitly selected, read-only
`/upstream` Git mount when Docker assigns a different numeric owner; it does not
change your host's Git configuration.

Once the image is available locally, the actual full build requires no network.
The builder service sets `pull_policy: never`, so it fails if the image is
missing rather than acquiring it. These commands also work with Compose 2.27:

```sh
docker compose --profile build run --rm --no-deps builder
```

The profile binds the source at `/upstream:ro`, your companion at
`/workspace`, and the persistent cache at `/workspace/.build-cache`.
`network_mode: none` prevents outbound traffic for the running build container.
The image default is `python scripts/napkin_pipeline.py build --mode full-tex
--upstream /upstream --jobs 1`. The runtime Docker image remains entirely
separate. The builder defaults to one CPU and a 2 GiB RAM limit; raise
`NAPKIN_BUILDER_CPUS`, `NAPKIN_BUILDER_MEMORY` and `--jobs` only on machines
with sufficient capacity.

For an isolated build that leaves the working website intact, override the
command:

```sh
docker compose --profile build run --rm --no-deps builder \
  python scripts/napkin_pipeline.py build --mode full-tex \
  --upstream /upstream --stage .build-cache/full-stage --jobs 1
```

**Native host.** On Linux or other hosts with the full toolchain already
installed, use the same CLI without Docker:

```sh
python scripts/napkin_pipeline.py build --mode full-tex --upstream .upstream --jobs 1
```

A Nix host can provision the same pinned dependency expression without Docker,
then invoke its wrapper. Provisioning is online; the subsequent build runs
local tools and does not fetch anything:

```sh
mkdir -p .build-cache
nix-build scripts/builder-toolchain.nix -o .build-cache/toolchain \
  --option max-jobs 1 --option cores 1
.build-cache/toolchain/bin/napkin-builder python scripts/napkin_pipeline.py \
  build --mode full-tex --upstream .upstream --jobs 1
```

Native alternatives need Python ≥3.11, PyMuPDF, lxml, BeautifulSoup4 and Pillow,
Pandoc ≥3.1, and the TeX/Asymptote/Biber/Ghostscript tools described below.
Install those dependencies before invoking the builder. The strict mode
**does not accept prebuilt PDFs or prebuilt Asymptote figures**. Missing
executables are reported before the live site is touched.

### B. Explicit offline hybrid-source build

For a constrained machine with Pandoc and a working standalone PDFLaTeX but
without the full upstream document toolchain, a separate hybrid mode is
available. It is not a full TeX build.

The full-book **author PDF** and every **author Asymptote PDF** must be acquired
and validated before building. For the currently pinned edition, the author
PDF has SHA-256
`dd4637674d8c89feff00cbe4929de26caf0167ea17764ac3615b4c908c20d3ee`
(8,961,831 bytes). The input acquisition utility checks the PDF hash and
locally converts each author figure PDF to SVG, matching the verified
published SVG for its identifier. It writes a figure manifest with provenance
and file hashes. This acquisition step is explicitly online:

```sh
mkdir -p .build-cache/author-fixtures
# Use the pinned author PDF you already have; do not silently substitute a newer edition.
# If downloading, check its SHA-256 against upstream.lock.json before using it.
python scripts/acquire_author_asy.py --upstream .upstream --published-site site \
  --book-pdf .build-cache/author-fixtures/Napkin.pdf \
  --output .build-cache/author-fixtures/f7c4918-asy --jobs 1
```

With those matching inputs present, the actual rebuild is offline:

```sh
python scripts/napkin_pipeline.py build --mode hybrid-source \
  --upstream .upstream --pdf .build-cache/author-fixtures/Napkin.pdf \
  --asy-dir .build-cache/author-fixtures/f7c4918-asy \
  --stage .build-cache/hybrid-stage --jobs 1
```

On Windows with an existing WSL Ubuntu PDFLaTeX installation, point to a
real local Pandoc executable if it is not on PATH:

```powershell
python scripts/napkin_pipeline.py build --mode hybrid-source --upstream .upstream `
  --pdf .build-cache/author-fixtures/Napkin.pdf `
  --asy-dir .build-cache/author-fixtures/f7c4918-asy `
  --pandoc "C:/path/to/pandoc.exe" --wsl-distribution Ubuntu `
  --stage .build-cache/hybrid-stage --jobs 1
```

This mode partitions the matching author PDF using its local outline,
converts the verified author Asymptote PDFs locally, and actually runs
Pandoc from raw TeX, local PDFLaTeX for pending diagrams/math, reader source
extraction, graph/layout compilation, indexing, and auditing. The manifest
records the mode and separate artifact origins. Author-supplied PDFs are
never described as locally compiled; no original chapter or mathematical
figure is replaced by a guessed rendering. No bibliography/web resources
are opened automatically.

After semantic fragments are complete, S5b derives addressed section display titles from their actual MathML-aware headings, preserving all pre-existing PDF page/level addresses; modules without matching PDF sections keep their original entries. The generated search, notation and problem indexes preserve native MathML and retain TeX as non-displayed search metadata. The original semantic fragments and source anchors remain unchanged. S5c also derives browser-safe figure renditions from the pinned book's one-page PDF embeds, with exact source and rendition hashes and a source-raster fallback if vector conversion fails its fidelity check. Original embed markup stays in the semantic edition; Reader maps it only at display time. S6 uses the same source-derived heading extractor for Topic Map chapter blueprints, and verifies display strings contain no raw LaTeX commands. Author and image bibliography URL fields retain their literal source bytes (including home-directory tildes); the source graph audit records exact URL-field matches and rejects whitespace-corrupted addresses.

For incremental re-runs, keep the same `--stage` and inputs, adding
`--incremental`. The cache keeps hash-addressed Pandoc inputs and TeX render
fragments, and writes a cache report; an unchanged, verified output can
be reused when all input and output fingerprints match. Cache records and
author-supplied build fixtures are not included in the distributable ZIP.

## 3. Evaluate a newer source safely

Acquire a candidate revision in a separate local repository or source archive
first. **No checkout, fetch or clone is performed over the network by the
pipeline.** The `--commit` option selects content from an already available
local Git object; when there is no Git repository, use an explicitly prepared
source copy. Then run the requested build mode in mandatory dry-run
evaluation mode:

```sh
python scripts/napkin_pipeline.py update --dry-run --mode full-tex \
  --upstream /path/to/candidate-source --commit <LOCAL-COMMIT-SHA> \
  --baseline-upstream .upstream --stage .build-cache/review-next --jobs 1
```

For a constrained hybrid update, additionally pass `--mode hybrid-source`,
the candidate's **matching, verified** `--pdf` and `--asy-dir`, and its
local `--pandoc`/WSL settings as needed. A changed author figure cannot
silently use an unrelated old fixture.

Read `update-diff-report.md` and `update-diff.json` in the review stage
before updating the lock or promoting any artifact. The report includes source
changes, output deltas and verification status and checks that the existing
published site was not changed. For an archive without local Git history, use
an explicit baseline path for the per-file comparison. To compare against a
previously verified staged rebuild in addition to the deployed edition, pass
`--baseline-stage /path/to/verified-stage`.

Human review remains mandatory for page-address changes, unsupported source
constructs or failed TeX renderings, changed domain topology/IDs, or changed
application-curated labs/starter trails. External reference and image
attributions are preserved rather than fabricated. Update the source pin and
review the upstream TeX dependency lock when the book edition genuinely changes.

## Keytheorems review for #365 and #366

The migration baseline was `905d550`. The builder combines the
36 packages in the new upstream list with `thmtools` for the 35-package
legacy list and the renderer additions. Run `check_builder_contract.py`
against each checkout. Docker provisioning also resolves all three style files.

The upstream HTML target uses make4ht, its own temporary TeX tree and
postprocessing. Atlas continues to build Pandoc fragments, MathML, diagrams,
the graph, reader anchors, offline assets and Lab routes from source. In
particular, #366 moves the cellular homology macro into shared macros.

### Reproduce the candidate review

Use a separate 905d550 Atlas baseline for the comparison commands below. Use clean LF checkouts of the two revisions. The official PDF and figures
are mutable downloads. Obtain the matching PDF from the author's
[distribution](https://napkin.evanchen.cc/Napkin.pdf) or a verified local
archive. For the December 25 capture the PDF has 8,961,831 bytes. The following
acquisition verifies the supplied PDF digest and compares every rendered
Asymptote SVG with the baseline. Prepopulate the output directory with the
corresponding 219 author PDFs to use a local capture. The helper fetches
missing figures online. Review the resulting lock separately from the inputs
before the offline run. A changed drawing needs a new review.

```sh
commit=f7c49189ea15eba131e8b97f14f5d98abefd2887
pdf=.build-cache/official-366.pdf
fig=.build-cache/asy-366
stage=.build-cache/review-keytheorems
python scripts/acquire_author_asy.py --upstream .candidate --published-site site \
  --book-pdf "$pdf" --output "$fig" --jobs 1 --candidate-commit "$commit" \
  --candidate-pdf-sha256 dd4637674d8c89feff00cbe4929de26caf0167ea17764ac3615b4c908c20d3ee \
  --candidate-last-modified "Fri, 25 Dec 2026 20:33:13 GMT"
```

For this capture the source tree digest is
`912bb8cd54e2c02aa7d1a55491c81f8d0c45d427f8394eabd26c47a4ec19d56c`.
The SHA-256 of `candidate-lock.json` with PyMuPDF 1.26.4 is
`58dc3f42c7bafaa649a919c34b1ba1c150819acf6b00056a49364396fce6fba2`.
The PDF was published after #366. Later upstream website commits through
`e518818` have identical book TeX and figure sources. The PDF itself does
not attest a Git revision.

```sh
python scripts/napkin_pipeline.py update --dry-run --mode hybrid-source \
  --upstream .candidate --commit "$commit" --baseline-upstream .old-905d550 \
  --pdf "$pdf" --asy-dir "$fig" --candidate-asy-lock "$fig/candidate-lock.json" \
  --stage "$stage" --jobs 1
python scripts/napkin_pipeline.py verify --stage "$stage" --upstream "$stage/source"
python scripts/check_keytheorems.py --stage "$stage"
python scripts/test_upstream_review.py
python scripts/test_v7_registry.py --site "$stage/site"
python scripts/test_keytheorems_notes.py --new "$stage/site"
python scripts/test_v7_warm_upgrade_mixed_modules.py --old site --old-ver 7 \
  --new "$stage/site" --output .build-cache/warm-review --strict
```

Use the actual stage path printed by the CLI. Repeating a review with the
same name creates a sibling directory. The candidate lock is accepted only
for hybrid dry runs. The source commit, tree digest, full PDF digest and
edition must agree. S1 checks the canonical manifest and each source program
and figure digest. A dry run with the pinned inputs and new TeX is labelled
`pinned-control` and only exercises the parser. The #365 control used
`da814fdf27d34eaaf96536b940468fa00cf94740` with the pinned inputs.

### Review results

| Check | #366 hybrid candidate |
| --- | --- |
| Structure | 95 numbered chapters, 129 modules, 1,056 pages. All module boundaries retained |
| Graph | 2,705 primary statements, 650 attached blocks, 4,486 indexed anchors. No lost or added statement IDs, edges or aliases |
| Numbering | 2,554 destinations compared by environment, number and chapter range. Eight Step headings match two printed runs of 1–4. Twenty appendix E index numbers regained their prefix |
| Links | 1,218 reader references retain the same chapter, target and text. 2,432 named PDF annotations resolve. Problem 8F, Theorem 9.7.6 and Lemma 22.1.2 point to physical pages 133, 152 and 265 |
| Figures | 219 matching Asymptote renderings, 163 TeX fragments, zero unrendered. All 406 figure digests match as a multiset after SVG newline normalization. 401 inline uses retain order and content. The 12 embedded-PDF mappings match |
| Labs | 103 module imports, 109 chapter and heading bindings, 278 browser cases and 556 control changes |
| Persistence | Isolated Chromium profiles. Ten stores round-tripped, 12 legacy Labs and 13 pins retained. Warm V7 upgrade exercised normal responses, stale 200, conditional 304 and connection failure. Normal upgrade also reopened a reader chapter and Lab offline |

The source update changes 479 physical pages under the catalog comparison.
On 50 pages extracted text differs. Another 429 pages differ at raster level.
The chapter-relative destination for **Closed sets** in chapter 2 moves from
10 to 9. In chapter 92 **A few harder problems to think about** moves from
12 to 11. Check `outputDiff.changedSections` and `pageAddressAudit` before
promoting a new book. A stored PDF page may now display a different passage.
No blanket page migration was applied. The release uses the reviewed #366 PDF and figure manifest. The strict full-TeX image was checked
statically only. Browser tests used synthetic data in isolated profiles.

All eight former Step titles were also tested as exact stored highlights
alongside the grouped theorem title in chapter 15. The reader displays the
corrected Step number and keeps the original quote in IndexedDB. All nine
records, annotation buttons and marks survived the switch. The Lab browser
run used the same immutable release `e3eb7d50055c2df38f540b65` and identical
Lab entry points as the final dry run. The cellular homology diagram in
chapter 74 was compiled again with an empty fragment cache. Its existing
repair path produced an identical SVG. The pinned hybrid rebuild passed
source parity and semantic equivalence and produced a portable archive.

For the full browser checks, point `CHROMIUM_PATH` at a compatible Chromium
binary if Playwright has no matching default installation. Serve the
candidate stage with its own `serve.py --port 18966` for the Lab test.
The upgrade tests create their own loopback servers.

```sh
python scripts/test_v7_all_labs.py --base http://127.0.0.1:18966 \
  --output .build-cache/review-labs
python scripts/verify_v7_compat_offline.py --suite upgrade \
  --v6-site .build-cache/v6-final/site --v7-site "$stage/site" \
  --output .build-cache/review-workspace
```

The last command requires an archived V6 build. Keep test workspaces outside
the distributed edition.

## Print desk migration from 905d550

The f7c4918 author PDF retains all chapter boundaries. On 50 pages across
31 modules the extracted text changed. The full ordered chapter comparison
matched after accounting for the two updated table-of-contents destinations
(including part listings), line-break hyphens, running headers and a relocated
footnote in chapter 31. Run `python scripts/check_pdf_reflow.py OLD.pdf
site/books/Napkin.pdf site/catalog.json` with the original author PDF.

The print notebook stores chapter-relative pages without a scroll offset.
For old chapter 2 pages 4, 5, 7, 8, 9 and 10 and chapters 31 and 92 page 12,
resume one page earlier to include the previous page opening. The desk keeps
an original-page link and exposes the old page note from the earlier page.
Notes retain their keys to avoid merging unrelated annotations. Imports and
stored positions use the same revision marker. Explicit page URLs always
address the current PDF. Run `python scripts/test_print_migration.py` with
Playwright and Chromium to exercise the migration in a temporary profile.

## 4. Verify and package

```sh
python scripts/napkin_pipeline.py verify --stage .build-cache/hybrid-stage --upstream .upstream
python scripts/napkin_pipeline.py package --stage .build-cache/hybrid-stage
```

The builder contract can also be independently checked against the exact
upstream package list and a real portable archive:

```sh
python .build-cache/hybrid-stage/scripts/check_builder_contract.py \
  --upstream .upstream --zip .build-cache/hybrid-stage/site/downloads/napkin-atlas.zip
```

Omit `--stage` to verify/package the current working edition. To run the
extra browser suite on a host with Playwright and Chromium installed, add
`--with-browser` to `verify` (the compilation container intentionally does
not provision a browser).

Inspect `site/edition/data/pipeline-manifest.json`, the staged
`pipeline-manifest.json`, `graph-deep-audit.json`, and
`panorama-audit.json`, and the stage's package receipt. A portable release
contains `site/`, the serving and conversion scripts, docs, license, pinned
source manifest, and both runtime and builder recipes. It does not contain
private workspaces, the source checkout, dependency caches, or downloaded raw
build fixtures. Extract the ZIP and use `python serve.py` to run it without
any TeX packages.

## 5. Toolchain pin and verification evidence

The Docker builder recipe covers both upstream `flake.nix` TeX package
lists and native `buildInputs`, with additional `standalone` and
`derivative` support for the website's TeX renderer, Pandoc, and a Python 3.12
environment with PyMuPDF, lxml, BeautifulSoup4 and Pillow.

| Input | Exact pin |
| --- | --- |
| Official Nix base image | `nixos/nix:2.28.4@sha256:85169a7ff4ac6928b70b15ced20c74770e07e8fbc7f97e92f64c1fca47ea9486` (registry manifest, amd64/arm64) |
| Upstream Nixpkgs | `fdc7b8f7b30fdbedec91b71ed82f36e1637483ed` |
| Upstream Nix tarball hash | `sha256-WLxi1vfcykjq9Yb2umqBJs6lVM6MpV2tXfcrAjroxUk=` |
| Pin source | Upstream `flake.lock`; matching recipe in `scripts/builder-toolchain.nix` |

The container provision command also checks executable versions and resolves
the standalone renderer packages using `kpsewhich`; dependency installation
failure is distinct from an actual source build failure.

**Observed host evidence for this revision:** Windows with WSL2 Ubuntu 24.04.3
(amd64); Windows Pandoc **3.9**; WSL pdfTeX **1.40.25 / TeX Live 2023**;
PyMuPDF **1.26.4**, BeautifulSoup4 **4.12.3**, and lxml **6.1.1**. Actual
`kpsewhich` resolved `standalone.cls`, the AMS fonts/environments,
`mathrsfs`, `stmaryrd`, `wasysym`, `braket`, `derivative`, `tikz`,
`tikz-cd` and `xy` among the checked prerequisites. The same host lacked
`latexmk`, `asy`, `biber` and `gs`; strict full mode must report these
rather than silently switching to hybrid.

The pinned Docker registry manifest exists and the Compose definition was
parsed using actual Docker Compose 2.27: default service list contains only
`napkin`; the explicit builder profile uses network none, read-only source,
read-write cache, and a one-job full-TeX command. **No Docker builder image
was built on the constrained development host (Docker unavailable), and no
heavy builder image was pulled onto the production server.** The builder
recipe is provided for an appropriate Docker/Linux/Nix environment; do not
interpret this Compose configuration check as a completed full-TeX build.
The actual local hybrid build and cache/update results are recorded in their
pipeline manifests and audit receipts.
