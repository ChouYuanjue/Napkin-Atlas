"""Source-backed display renditions of immutable PDF embeds in semantic fragments.

The fragment itself is never rewritten. Render only local pinned-source PDFs.
Vector output comes directly from the original page via PyMuPDF. The single
audited cone PDF needs an exact PNG-in-SVG fallback because direct SVG loses
PDF compositing fidelity; it is not a redrawn or guessed illustration.
"""
from __future__ import annotations
import argparse
import base64
import collections
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tempfile
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import fitz

SVG_NS = "http://www.w3.org/2000/svg"
XLINK = "http://www.w3.org/1999/xlink"
# Verified direct output for this source loses original PDF compositing.
PROVEN_RASTER_FALLBACK = frozenset({"media/cone.pdf"})
VECTOR_RASTER_MAE_LIMIT = 2.0

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def safe_source(raw: str, source: Path) -> Path:
    q = PurePosixPath(raw)
    if (not raw or q.is_absolute() or q.as_posix() != raw or ".." in q.parts
            or "\\" in raw or ":" in raw or q.suffix.lower() != ".pdf"):
        raise ValueError(f"Unsupported/nonlocal PDF embed: {raw!r}")
    p = source.joinpath(*q.parts)
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(source.resolve()):
        raise FileNotFoundError(f"Exact source PDF missing or unsafe: {raw}")
    return p

def find_embeds(site: Path) -> dict[str, list[int]]:
    rows = collections.defaultdict(set)
    for fragment in sorted((site/"semantic").glob("ch-*.fragment.html")):
        match = re.fullmatch(r"ch-(\d+)\.fragment\.html", fragment.name)
        if not match:
            continue
        tree = BeautifulSoup(fragment.read_text(encoding="utf-8"), "html.parser")
        for item in tree.select("embed[src]"):
            rows[item["src"]].add(int(match.group(1)))
    return {raw:sorted(chapters) for raw,chapters in sorted(rows.items())}

def validate_svg(svg: bytes):
    node = ET.fromstring(svg)
    if node.tag != f"{{{SVG_NS}}}svg":
        raise ValueError("Rendition is not an SVG")
    for el in node.iter():
        local = el.tag.rsplit("}",1)[-1]
        if local in {"script","foreignObject","iframe","object","embed","animate","set"}:
            raise ValueError("Unexpected active SVG element")
        for k,value in el.attrib.items():
            name = k.rsplit("}",1)[-1].lower()
            if name.startswith("on"):
                raise ValueError("Unexpected SVG event attribute")
            if name in {"href","src"} and not (value.startswith("#") or value.startswith("data:image/")):
                raise ValueError("Unexpected nonlocal SVG image/link")
    if not any(el.tag.rsplit("}",1)[-1] in {"path","image","rect","circle","ellipse","line","polygon","polyline","text","use"} for el in node.iter()):
        raise ValueError("Empty SVG rendition")
    return node

def raster_metrics(page, svg: bytes, scale: int = 2):
    pdf = page.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
    with fitz.open(stream=svg,filetype="svg") as obj:
        rendered = obj[0].get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
    if (pdf.width,pdf.height,pdf.n)!=(rendered.width,rendered.height,rendered.n):
        return {"sameDimensions":False,"pdfPixels":[pdf.width,pdf.height],"svgPixels":[rendered.width,rendered.height],"meanAbsRGBError":None,"byteIdenticalRaster":False}
    a,b=pdf.samples,rendered.samples
    err=sum(abs(x-y) for x,y in zip(a,b))/len(a)
    return {"sameDimensions":True,"pdfPixels":[pdf.width,pdf.height],"svgPixels":[rendered.width,rendered.height],"meanAbsRGBError":round(err,6),"byteIdenticalRaster":a==b}

def fmtpt(value):return f"{value:.6f}".rstrip("0").rstrip(".")

def embedded_png_svg(page):
    w,h=fmtpt(page.rect.width),fmtpt(page.rect.height)
    pix=page.get_pixmap(matrix=fitz.Matrix(4,4),alpha=False)
    png=pix.tobytes("png")
    payload=base64.b64encode(png).decode("ascii")
    svg=(f'<svg xmlns="{SVG_NS}" xmlns:xlink="{XLINK}" width="{w}pt" height="{h}pt" viewBox="0 0 {w} {h}">'
         f'<image x="0" y="0" width="{w}" height="{h}" preserveAspectRatio="none" xlink:href="data:image/png;base64,{payload}"/>'
         '</svg>\n').encode("utf8")
    node=validate_svg(svg)
    image=node.find(f"{{{SVG_NS}}}image")
    decoded=base64.b64decode(image.get(f"{{{XLINK}}}href").split(",",1)[1],validate=True)
    decoded_pix=fitz.Pixmap(decoded)
    if decoded!=png or (decoded_pix.width,decoded_pix.height,decoded_pix.n)!=(pix.width,pix.height,pix.n) or decoded_pix.samples!=pix.samples:
        raise ValueError("Embedded PNG differs from exact 4x source PDF page pixels")
    return svg,{"scale":4,"pixelSize":[pix.width,pix.height],"pngSha256":sha(png),"pngBytes":len(png),"decodedPixelsEqualSource":True}

def render(source: Path, raw: str, chapters: list[int]):
    p=safe_source(raw,source)
    pdf_bytes=p.read_bytes()
    source_sha=sha(pdf_bytes)
    with fitz.open(stream=pdf_bytes,filetype="pdf") as doc:
        if len(doc)!=1:
            raise ValueError(f"Source embed is not a single-page PDF: {raw}")
        page=doc[0]
        if not (page.rect.width>1 and page.rect.height>1):
            raise ValueError(f"Invalid source page dimensions: {raw}")
        if any(a.type[1]=="3D" for a in (page.annots() or [])):
            raise ValueError(f"3D PDF requires a separate source-backed rendering decision: {raw}")
        width,height=round(page.rect.width,6),round(page.rect.height,6)
        vector=page.get_svg_image(text_as_path=True).encode("utf8")
        if page.get_svg_image(text_as_path=True).encode("utf8")!=vector:
            raise ValueError(f"Unstable direct SVG: {raw}")
        validate_svg(vector)
        direct_metrics=raster_metrics(page,vector)
        fallback_details=None
        if raw in PROVEN_RASTER_FALLBACK:
            svg,fallback_details=embedded_png_svg(page)
            again,_=embedded_png_svg(page)
            if svg!=again:
                raise ValueError(f"Unstable PNG wrapper: {raw}")
            method="PyMuPDF.get_pixmap(scale=4) embedded PNG"
        else:
            if not direct_metrics["sameDimensions"] or direct_metrics["meanAbsRGBError"]>VECTOR_RASTER_MAE_LIMIT:
                raise ValueError(f"Unverified source PDF vector rendering fidelity: {raw}: {direct_metrics}")
            svg=vector
            method="PyMuPDF.get_svg_image(text_as_path=True)"
    # Filename commits to raw path and exact source bytes; relative path stays
    # stable on repeated builds with the same pinned source.
    path_hash=sha(raw.encode("utf8"))[:12]
    name=f"source-pdf-{path_hash}{source_sha[:20]}.svg"
    result={
        "src":f"/semantic/figures/{name}","sourcePath":raw,"sourceSha256":source_sha,
        "sourceBytes":len(pdf_bytes),"sourcePage":1,"pageCount":1,
        "svgSha256":sha(svg),"svgBytes":len(svg),
        "widthPt":width,"heightPt":height,"chapterIds":chapters,
        "conversion":method,"directVectorRasterValidationAt2x":direct_metrics,
    }
    if fallback_details:
        result["rasterFallback"]=fallback_details
    return name,svg,result

def atomic_bytes(path: Path, data: bytes):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,prefix=".embedded-pdf-",delete=False) as f:
        tmp=Path(f.name)
    try:
        tmp.write_bytes(data);os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def build(source: Path,site: Path,check: bool=False,audit: Path|None=None):
    refs=find_embeds(site)
    mapping={};assets={}
    for raw,chapters in refs.items():
        name,svg,record=render(source,raw,chapters)
        if name in assets:
            raise ValueError("Source PDF rendition filename collision")
        assets[name]=svg;mapping[raw]=record
    result={"schema":1,"figures":mapping}
    map_file=site/"edition/data/embedded-pdf-figures.json"
    encoded=(json.dumps(result,sort_keys=True,separators=(",",":"),ensure_ascii=False)+"\n").encode("utf8")
    asset_root=site/"semantic/figures"
    if check:
        if not map_file.is_file() or map_file.read_bytes()!=encoded:
            raise ValueError("Embedded PDF map is missing or differs from deterministic source build")
        for name,data in assets.items():
            current=asset_root/name
            if not current.is_file() or current.read_bytes()!=data:
                raise ValueError(f"Missing or mismatching source PDF rendition: {name}")
    else:
        for name,data in assets.items():
            atomic_bytes(asset_root/name,data)
        atomic_bytes(map_file,encoded)
    vector=[r for r in mapping.values() if r["conversion"].startswith("PyMuPDF.get_svg_image")]
    fallback=[r for r in mapping.values() if "rasterFallback" in r]
    proof={"sourcePdfEmbeds":len(mapping),"renderedModules":len({n for chapters in refs.values() for n in chapters}),
           "vectorSvgCount":len(vector),"exactRasterFallbackCount":len(fallback),
           "maxVectorMeanAbsRGBErrorAt2x":max((r["directVectorRasterValidationAt2x"]["meanAbsRGBError"] for r in vector),default=0),
           "byteIdenticalVectorRastersAt2x":sum(r["directVectorRasterValidationAt2x"]["byteIdenticalRaster"] for r in vector),
           "mapSha256":sha(encoded),"immutableFragments":True,"conversionEngine":fitz.VersionBind,
           "checkOnly":check,"figures":mapping}
    if audit:
        atomic_bytes(audit,(json.dumps(proof,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf8"))
    print(json.dumps({k:v for k,v in proof.items() if k!="figures"},ensure_ascii=False))
    return proof

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--site",type=Path,default=Path(__file__).resolve().parents[1]/"site")
    p.add_argument("--audit",type=Path)
    p.add_argument("--check",action="store_true")
    a=p.parse_args()
    build(a.source.resolve(),a.site.resolve(),a.check,a.audit)

if __name__=="__main__":
    main()
