"""Independent migration check for the keytheorems PDF and Atlas reader.

Use after update --dry-run. This tests the 905d550 -> #366 transition,
including the author's PDF destinations, independently of the Pandoc counters.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

import fitz
from lxml import html

from napkin_pipeline import diff_sites, load


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def pdf_key(node):
    number = node["number"]
    if node["kind"] in {"problem", "sproblem", "dproblem"}:
        # Printed 8F is destination dproblem.8.6, not problem.8F.
        match = re.fullmatch(r"(\d+)([A-Z])", number)
        require(match, number)
        number = f"{match[1]}.{ord(match[2]) - ord('A') + 1}"
    return node["kind"] + "." + number


def compare_pdf(site, catalog, nodes):
    modules = {str(c["n"]): c for c in catalog["chapters"]}
    with fitz.open(site / catalog["sourcePdf"]) as pdf:
        names = pdf.resolve_names()
        numbered = [n for n in nodes.values() if n["kind"] not in {"step", "moral"}]
        kinds = {n["kind"] for n in numbered}
        actual = Counter(pdf_key(n) for n in numbered)
        expected = Counter(k for k in names if k.partition(".")[0] in kinds)
        require(actual == expected, (actual - expected, expected - actual))
        for node in numbered:
            chapter = modules[node["chapterNumber"]]
            page = names[pdf_key(node)]["page"] + 1
            require(chapter["start"] <= page <= chapter["end"], (node["id"], page))

        # A reset deliberately reuses step.1 to step.4. Compare the printed
        # sequence because named destinations alone cannot distinguish both runs.
        steps = [n for n in nodes.values() if n["kind"] == "step"]
        require({n["chapterNumber"] for n in steps} == {"37"}, "Review Step scope")
        ch = modules["37"]
        printed = [label for i in range(ch["start"] - 1, ch["end"])
                   for label in re.findall(r"\bStep \d+\b", pdf[i].get_text())]
        ordered = sorted(steps, key=lambda n: int(n["domId"].rsplit("-", 1)[1]))
        require(printed == [n["label"] for n in ordered], printed)

        targets = Counter()
        for page in pdf:
            for link in page.get_links():
                key = link.get("nameddest")
                if key:
                    require(key in names and 0 <= link["page"] < len(pdf)
                            and names[key]["page"] == link["page"], (page.number, key))
                    targets[key] += 1
        for key, page in {"dproblem.8.6": 133, "theorem.9.7.6": 152,
                          "lemma.22.1.2": 265}.items():
            require(targets[key] and names[key]["page"] + 1 == page, key)
        return {"numberedDestinations": len(numbered), "stepLabels": printed,
                "namedPdfLinks": sum(targets.values())}


def reader(site):
    def digest(path):
        data = path.read_bytes()
        if path.suffix == ".svg":
            data = data.replace(b"\r\n", b"\n")
        return hashlib.sha256(data).hexdigest()

    root = site / "semantic"
    figures = {p.name: digest(p) for p in (root / "figures").iterdir() if p.is_file()}
    links, images = [], []
    for path in sorted(root.glob("ch-*.fragment.html")):
        doc = html.fragment_fromstring(path.read_text(encoding="utf8"), create_parent="div")
        for a in doc.xpath('.//a[starts-with(@href,"?chapter=")]'):
            links.append((path.name, a.get("href"), a.text_content()))
        for src in doc.xpath('.//img/@src'):
            if src.startswith("figures/"):
                images.append((path.name, figures[src.removeprefix("figures/")]))
    return links, images, Counter(figures.values())


def audit(baseline, stage):
    site = stage / "site"
    report = load(stage / "update-diff.json")
    require(report["candidateBuildVerified"] and report["publishedSiteUnchanged"], "Failed dry run")
    require(report.get("hybridReview") != "pinned-control", "Need the actual candidate PDF")
    delta = diff_sites(baseline, site)
    for key in ("changedChapterPagesOrTitles", "addedChapters", "removedChapters",
                "statementIdsAdded", "statementIdsRemoved", "changedStatementAnchors",
                "sourceIdsAdded", "sourceIdsRemoved", "edgesAdded", "edgesRemoved",
                "changedLabAssets", "changedLabBindings", "starterTrailsChanged", "aliasesChanged"):
        require(not delta[key], key)
    for path in ("semantic/anchor-index.json", "edition/data/embedded-pdf-figures.json"):
        require(load(baseline / path) == load(site / path), path)
    previous = reader(baseline)
    current = reader(site)
    for key, old, new in zip(("reader references", "figure placement", "figure contents"),
                             previous, current):
        require(old == new, key)
    nodes = load(site / "edition/data/graph-deep.json")["statements"]
    require(nodes["ch-15-stmt-4"].get("name") == "Row rank = column rank", "Grouped title")
    catalog = load(site / "catalog.json")
    result = compare_pdf(site, catalog, nodes)
    result.update(anchors=len(load(site / "semantic/anchor-index.json")),
                  referenceOccurrences=len(current[0]), figureUses=len(current[1]),
                  figureFiles=sum(current[2].values()), changedSections=delta["changedSections"],
                  changedNumbers=len(delta["changedStatementNumbers"]),
                  pageDifferences=Counter(x["reason"] for x in catalog["legacyPageMismatchDetails"]))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=Path(__file__).resolve().parents[1] / "site")
    parser.add_argument("--stage", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(audit(args.baseline, args.stage), indent=2))
