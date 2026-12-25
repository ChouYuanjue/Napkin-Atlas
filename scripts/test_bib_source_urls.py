"""Regression: source URLs are literal BibTeX fields, not normalized prose."""
import tempfile
import unittest
from pathlib import Path
from build_deep_graph import parse_bib, raw_bib_url_bytes, source_url_fidelity

class LiteralBibUrlTest(unittest.TestCase):
    def test_url_preserves_tilde_percent_and_query_but_title_normalizes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'references.bib'
            p.write_bytes(b'@online{ref:test,\n title = "A~title",\n URL = "https://example.org/~alice/path?q=a%20b&n=3",\n}\n@online{ref:other,\n url = {https://example.org/~bob},\n}\n')
            parsed={key:fields for _,key,fields in parse_bib(p)}
            raw=raw_bib_url_bytes(p)
            self.assertEqual(parsed['ref:test']['title'],'A title')
            self.assertEqual(parsed['ref:test']['url'],'https://example.org/~alice/path?q=a%20b&n=3')
            self.assertEqual(parsed['ref:other']['url'],'https://example.org/~bob')
            self.assertEqual({key:row['url'].encode('utf8') for key,row in parsed.items()},raw)

    def test_gate_rejects_changed_url_and_whitespace_any_source(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'references.bib').write_bytes(b'@online{ref:test,\n URL="https://example.org/~alice",\n}\n')
            (p/'images.bib').write_bytes(b'@online{img:test,\n url="https://example.org/image.svg",\n}\n')
            payload={'authorReferences':[{'id':'ref:test','url':'https://example.org/~alice'}],
                     'imageAttributions':[{'id':'img:test','url':'https://example.org/image.svg'}],
                     'communityCompanions':[{'id':'community:test','url':'https://example.org/project'}],
                     'inlineExternalUrls':[{'id':'url:test','url':'https://example.org/inline'}]}
            r=source_url_fidelity(p,payload)
            self.assertEqual(r['authorTildeUrlIds'],['ref:test'])
            self.assertEqual(r['totalUrlFields'],4)
            self.assertEqual(r['whitespaceUrlFields'],0)
            payload['authorReferences'][0]['url']='https://example.org/%20alice'
            with self.assertRaisesRegex(RuntimeError,'Literal URL fidelity failed'):
                source_url_fidelity(p,payload)
            payload['authorReferences'][0]['url']='https://example.org/~alice'
            payload['inlineExternalUrls'][0]['url']='https://example.org/ bad'
            with self.assertRaisesRegex(RuntimeError,'Whitespace in generated source URL'):
                source_url_fidelity(p,payload)

if __name__=='__main__':
    unittest.main()
