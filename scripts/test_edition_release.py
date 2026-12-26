"""Release namespace regression: content identity, shell closure, and provenance."""
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import unittest
from edition_release import freeze,canonical_html
from napkin_pipeline import app_asset,app_fingerprint

class EditionReleaseTests(unittest.TestCase):
    def test_complete_immutable_graph_and_repeatable_build(self):
        with TemporaryDirectory() as td:
            root=Path(td); site=root/'site'; edition=site/'edition'
            (edition/'labs').mkdir(parents=True)
            (edition/'data').mkdir()
            (site/'index.html').write_text('<html><head><link rel="stylesheet" href="/edition/a.css"></head><body><script type="module" src="/edition/shell.js?v=old"></script></body></html>',encoding='utf8')
            (edition/'shell.js').write_text("import './labs.js'; import('./labs/'+id+'.js'); fetch('/edition/data/book.json');",encoding='utf8')
            (edition/'labs.js').write_text("export const a=1;",encoding='utf8')
            (edition/'labs'/'test.js').write_text("import '../labs.js';",encoding='utf8')
            (edition/'a.css').write_text("@import url('/edition/b.css');",encoding='utf8')
            (edition/'b.css').write_text("body{}",encoding='utf8')
            (edition/'data'/'book.json').write_text('{"book":1}',encoding='utf8')
            manifest=edition/'data'/'pipeline-manifest.json'
            manifest.write_text('{"output":"old"}',encoding='utf8')
            app0=app_fingerprint(root)
            first=freeze(site); one=site/'edition-release'/first
            self.assertEqual(app0,app_fingerprint(root))
            self.assertIn('/edition-release/'+first+'/shell.js', (site/'index.html').read_text())
            self.assertIn('/edition-release/'+first+'/data/book.json',(one/'shell.js').read_text())
            self.assertTrue((one/'labs'/'test.js').is_file())
            self.assertIn('/edition-release/'+first+'/b.css',(one/'a.css').read_text())
            self.assertFalse((one/'data'/'pipeline-manifest.json').exists())
            self.assertTrue((site/('sw-'+first+'.js')).is_file())
            self.assertEqual((site/'sw.js').read_bytes(),(site/('sw-'+first+'.js')).read_bytes())
            before={f.relative_to(site):f.read_bytes() for f in site.rglob('*') if f.is_file()}
            self.assertEqual(first,freeze(site))
            self.assertEqual(before,{f.relative_to(site):f.read_bytes() for f in site.rglob('*') if f.is_file()})
            manifest.write_text('{"output":"new"}',encoding='utf8')
            self.assertEqual(first,freeze(site))
            self.assertEqual(app0,app_fingerprint(root))
            (edition/'labs.js').write_text("export const a=2;",encoding='utf8')
            second=freeze(site)
            self.assertNotEqual(first,second)
            self.assertFalse(one.exists())
            self.assertFalse((site/('sw-'+first+'.js')).exists())
            self.assertEqual((site/'edition-release'/second/'labs.js').read_text(),"export const a=2;")
            self.assertEqual(canonical_html((site/'index.html').read_text()).count('/edition/'),2)
            self.assertNotEqual(app0,app_fingerprint(root))

    def test_derived_assets_are_not_source_inputs(self):
        for x in ('edition-release/123/shell.js','sw.js','sw-'+'a'*24+'.js','edition/data/pipeline-manifest.json'):
            self.assertFalse(app_asset(x),x)
        self.assertTrue(app_asset('edition/shell.js'))
        self.assertTrue(app_asset('index.html'))

if __name__=='__main__':
    unittest.main()
