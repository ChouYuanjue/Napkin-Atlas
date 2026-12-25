"""Refresh catalog section display titles from the authoritative semantic H2s.

PDF outlines continue to own the physical section address (page and level).
Never synthesize an address for a source heading that has no PDF outline row.
"""
from __future__ import annotations
import argparse
import copy
import json
import os
from pathlib import Path
import re
import tempfile
from bs4 import BeautifulSoup

SECTION_PREFIX = re.compile(r"^§(?:\d+(?:\.\d+)*|[A-Z0-9.]+)\s+")
REMOVED = ("annotation", "annotation-xml", "script", "style")
BINARY_MO = frozenset(("=", "<", ">", "+", "|", "≅", "≇", "≠", "≤", "≥", "∈", "∉", "⊂", "⊆", "→", "↦", "⇒", "⇔", "×", "⊕", "⊗", "⋆", "∘"))
MINUS_MO = frozenset(("-", "−"))
FENCE_OPEN = frozenset(("(", "[", "{"))
FENCE_CLOSE = frozenset((")", "]", "}"))

def spaced_operator(node) -> bool:
    if node.get("form") in ("prefix", "postfix") or node.get("fence") == "true":
        return False
    value = node.get_text().strip()
    if value in BINARY_MO:
        return True
    if value not in MINUS_MO:
        return False
    if node.get("form") == "infix":
        return True
    previous = node.find_previous_sibling()
    following = node.find_next_sibling()
    if previous is None or following is None:
        return False
    prev = previous.get_text().strip() if previous.name == "mo" else ""
    nxt = following.get_text().strip() if following.name == "mo" else ""
    return prev not in BINARY_MO | MINUS_MO | FENCE_OPEN and nxt not in FENCE_CLOSE

def semantic_titles(fragment: Path) -> list[str]:
    soup = BeautifulSoup(fragment.read_text(encoding="utf-8"), "html.parser")
    titles = []
    for heading in soup.find_all("h2"):
        for node in heading.find_all(REMOVED):
            node.decompose()
        for operator in heading.find_all("mo"):
            if spaced_operator(operator):
                operator.string = " " + operator.get_text().strip() + " "
        text = " ".join(heading.get_text().split())
        text = SECTION_PREFIX.sub("", text, count=1).strip()
        if not text:
            raise ValueError(f"Empty source H2 after normalization: {fragment.name}")
        titles.append(text)
    return titles

def derive_titles(catalog: dict, semantic_dir: Path) -> tuple[dict, dict]:
    out = copy.deepcopy(catalog)
    reports = []
    mapped = changed = source_count = fallback = 0
    unaddressed = []
    for module in out["chapters"]:
        n = module["n"]
        fragment = semantic_dir / f"ch-{n}.fragment.html"
        if not fragment.is_file():
            raise FileNotFoundError(f"Missing semantic fragment at {fragment}")
        titles = semantic_titles(fragment)
        sections = module["sections"]
        source_count += len(titles)
        if not titles:
            fallback += len(sections)
            mode = "pdf_outline_fallback_no_h2"
        elif len(titles) == len(sections):
            mapped += len(sections)
            for i, title in enumerate(titles):
                changed += sections[i]["title"] != title
                sections[i]["title"] = title
            mode = "semantic_h2_on_existing_pdf_addresses"
        elif not sections:
            # Opening/front/backmatter presentation H2s have no pre-existing
            # physical section outline address. Keep the source titles in audit,
            # never invent a clickable page location.
            unaddressed.append({"module": n, "titles": titles})
            mode = "source_h2_no_existing_pdf_outline_address"
        else:
            # Count mismatch has no safe positional correspondence; retain PDF rows.
            fallback += len(sections)
            mode = "pdf_outline_fallback_h2_count_mismatch"
        reports.append({"module":n,"kind":module.get("kind"),"sourceH2s":len(titles),"pdfSections":len(sections),"mode":mode})
    # Assert EVERY other catalog value is untouched, including page, level,
    # section row order, chapter/part addresses and legacy reference metadata.
    neutral = copy.deepcopy(out)
    for old, new in zip(catalog["chapters"], neutral["chapters"]):
        if len(old["sections"]) != len(new["sections"]):
            raise AssertionError("PDF section count changed")
        for old_section, new_section in zip(old["sections"], new["sections"]):
            new_section["title"] = old_section["title"]
    if neutral != catalog:
        raise AssertionError("Non-title catalog metadata changed")
    audit = {
        "moduleCount":len(reports), "sourceHeadingCount":source_count,
        "mappedPdfSectionTitles":mapped, "changedDisplayTitles":changed,
        "pdfFallbackTitles":fallback,
        "modulesWithoutPdfSectionAddresses":unaddressed,
        "allNonTitleMetadataAndSectionAddressesPreserved":True,
        "modules":reports,
    }
    return out, audit

def atomic_json(path:Path, value:dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".catalog-titles-",delete=False) as temp:
        tmp=Path(temp.name)
    try:
        tmp.write_bytes(json.dumps(value,ensure_ascii=False,separators=(",",":")).encode("utf-8"))
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--site",type=Path,default=Path(__file__).resolve().parents[1]/"site")
    p.add_argument("--audit",type=Path)
    p.add_argument("--check",action="store_true",help="Verify all existing PDF-addressable titles are already source-derived; do not write catalog")
    a=p.parse_args()
    file=a.site/"catalog.json"
    original=json.loads(file.read_text(encoding="utf-8"))
    result,audit=derive_titles(original,a.site/"semantic")
    if a.check and result != original:
        raise SystemExit(f"Catalog still contains {audit['changedDisplayTitles']} non-source-derived section titles")
    if not a.check and result != original:
        atomic_json(file,result)
    if a.audit:
        atomic_json(a.audit,audit)
    print(json.dumps({**{k:v for k,v in audit.items() if k not in ("modules","modulesWithoutPdfSectionAddresses")},"modulesWithoutPdfSectionAddresses":len(audit["modulesWithoutPdfSectionAddresses"])},ensure_ascii=False))
if __name__=="__main__":
    main()
