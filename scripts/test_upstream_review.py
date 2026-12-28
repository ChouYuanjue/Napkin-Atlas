"""Small offline regression tests for the #365 / #366 migration."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from build_deep_graph import statement_name
from check_keytheorems import pdf_key
from napkin_pipeline import candidate_inputs, diff_sites, dump, sha


class UpstreamReview(unittest.TestCase):
    def test_optional_title(self):
        for title in ("Row rank = column rank", "{Row rank = column rank}"):
            self.assertEqual(statement_name("theorem", "\\begin{theorem}\n\t[" + title + "]"),
                             "Row rank = column rank")
        self.assertEqual(statement_name("example", r"\begin{example}[On $[1,4]$]"), "On $[1,4]$")
        self.assertIsNone(statement_name("lemma", r"\begin{lemma}\begin{enumerate}[(a)]"))
        self.assertIsNone(statement_name("lemma", r"\begin{lemma}[label=lem:a]"))

    def test_problem_counter(self):
        self.assertEqual(pdf_key(dict(kind="dproblem", number="8F")), "dproblem.8.6")
        self.assertEqual(pdf_key(dict(kind="definition", number="E.1.1")), "definition.E.1.1")

    def test_candidate_lock(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf = root / "author.pdf"
            pdf.write_bytes(b"input")
            lock = root / "review.json"
            args = SimpleNamespace(candidate_asy_lock=lock, dry_run=True, mode="hybrid-source",
                                   commit="a"*40, pdf=pdf)
            data = dict(upstreamCommit=args.commit, sourceTreeSha256="tree",
                        bookPdfSha256=sha(pdf), bookVersion="edition", officialLastModified="date")
            dump(lock, data)
            self.assertEqual(candidate_inputs(args, "tree", root), data)
            for key in data:
                with self.subTest(key=key), self.assertRaises(RuntimeError):
                    dump(lock, {**data, key: ""})
                    candidate_inputs(args, "tree", root)
            dump(lock, data)
            args.dry_run = False
            with self.assertRaises(RuntimeError):
                candidate_inputs(args, "tree", root)

    def test_changes_below_the_chapter_level(self):
        with TemporaryDirectory() as tmp:
            old, new = Path(tmp)/"old", Path(tmp)/"new"
            for i, root in enumerate((old, new)):
                dump(root/"catalog.json", {"chapters": [dict(n=2, start=1, end=10,
                     sections=[dict(title="Closed sets", page=10-i)])]})
                dump(root/"edition/data/graph-deep.json", {"statements": {
                    "stable": dict(label=f"Step {2-i}", anchorId="unchanged", labIds=[str(i)])}})
            diff = diff_sites(old, new)
            self.assertFalse(diff["changedChapterPagesOrTitles"])
            self.assertFalse(diff["changedStatementAnchors"])
            for key in ("changedSections", "changedStatementNumbers", "changedLabBindings"):
                self.assertEqual(len(diff[key]), 1)


if __name__ == "__main__":
    unittest.main()
