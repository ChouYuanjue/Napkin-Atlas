"""Regression checks for source-derived catalog titles without physical address drift."""
import tempfile
import unittest
from pathlib import Path
from catalog_section_titles import derive_titles, semantic_titles

class CatalogSectionTitlesTest(unittest.TestCase):
    def test_spacing_and_annotation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"ch-15.fragment.html"
            p.write_text('<h2>§15.2 Natural <math><semantics><mrow><mi>V</mi><mo>≅</mo><msup><mi>V</mi><mo>∨</mo></msup></mrow><annotation encoding="application/x-tex">V \\cong V^\\vee</annotation></semantics></math></h2><h2>§A.1 <math><mrow><mo>(</mo><mo form="prefix">−</mo><mi>x</mi><mo>+</mo><mi>y</mi><mo>-</mo><mi>z</mi><mo>)</mo><mo>,</mo><mi>a</mi><mo>→</mo><mi>b</mi></mrow></math></h2>',encoding="utf8")
            self.assertEqual(semantic_titles(p),["Natural V ≅ V∨","(−x + y - z),a → b"])

    def test_address_and_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for n,h in [(1,"<h2>§1.1 Exact</h2>"),(2,"<h2>Source</h2><h2>Extra</h2>"),(3,"<h2>No physical outline</h2>"),(4,"<p>No heading</p>")]:
                (p/f"ch-{n}.fragment.html").write_text(h,encoding="utf8")
            catalog={"edition":"unchanged","chapters":[
                {"n":1,"sections":[{"title":"old PDF title","page":3,"level":1,"special":"kept"}]},
                {"n":2,"sections":[{"title":"old mismatch","page":7,"level":1}]},
                {"n":3,"sections":[]},
                {"n":4,"sections":[{"title":"old fallback","page":4,"level":2}]}]}
            result,audit=derive_titles(catalog,p)
            self.assertEqual(result["chapters"][0]["sections"],[{"title":"Exact","page":3,"level":1,"special":"kept"}])
            self.assertEqual(result["chapters"][1:],catalog["chapters"][1:])
            self.assertEqual(catalog["chapters"][0]["sections"][0]["title"],"old PDF title")
            self.assertEqual(audit["mappedPdfSectionTitles"],1)
            self.assertEqual(audit["pdfFallbackTitles"],2)
            self.assertTrue(audit["allNonTitleMetadataAndSectionAddressesPreserved"])

if __name__=="__main__":
    unittest.main()
