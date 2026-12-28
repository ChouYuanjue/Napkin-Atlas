"""Replay stored quotes on the same origin across a keytheorems source update."""
import argparse
import json
import os
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright
from verify_v7_compat_offline import BurstServer, Switching, go, db


def check(browser, old, new):
    # The worker/cache path has a separate test. Isolate the quote lookup here.
    Switching.root = old.resolve()
    with BurstServer(("127.0.0.1", 0), Switching) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        context = browser.new_context(service_workers="block")
        try:
            context.route("**/*", lambda route: route.continue_())
            page = context.new_page()
            base = f"http://127.0.0.1:{server.server_port}"
            records = []
            for chapter, route, selector in [
                ("37", "/read/ch-37-lebesgue-integration", ".statement.step .statement-heading"),
                ("15", "/read/ch-15-duals-adjoint-and-transposes", "#ch-15-stmt-4 .statement-heading"),
            ]:
                go(page, base, route)
                page.locator(selector).first.wait_for(state="attached", timeout=6000)
                quotes = page.locator(selector).evaluate_all(
                    "els=>els.map(e=>[e.closest('.statement').id,e.closest('.step') ? e.firstChild.textContent.trim() : e.lastChild.textContent.trim()])")
                for block, quote in quotes:
                    note = dict(id="test-" + block, chapterId=chapter, blockId=block,
                                textQuote=quote, kind="highlight", color="yellow",
                                noteMarkdown="Retain the original quotation", createdAt=1, updatedAt=1)
                    db(page, 7, "await db.set('annotations',arg.id,arg)", note)
                    records.append((route, note))
            assert len(records) == 9, records
            results = {}
            for key, root in [("before", old), ("after", new)]:
                Switching.root = root.resolve()
                missing = []
                for route in dict.fromkeys(r for r, _ in records):
                    go(page, base, route)
                    if "37-" in route:
                        expected = "Step 2" if key == "before" else "Step 1"
                        page.locator(".statement.step .statement-heading").first.wait_for(state="attached")
                        assert page.locator(".statement.step .statement-heading").first.text_content().startswith(expected)
                    for path, note in records:
                        if route != path:
                            continue
                        ident = note["id"]
                        block = page.locator("#" + note["blockId"])
                        block.locator(f'[data-note="{ident}"]').wait_for(state="attached", timeout=6000)
                        assert db(page, 7, "return await db.get('annotations',arg)", ident) == note
                        if not block.locator(f'mark[data-highlight-id="{ident}"]').count():
                            missing.append(note["textQuote"])
                        elif note["chapterId"] == "37":
                            mark = block.locator(f'mark[data-highlight-id="{ident}"]')
                            assert mark.text_content() == block.get_attribute("data-title")
                results[key] = dict(recordsAndChips=len(records), unmatchedQuotes=missing)
            print(json.dumps(results))
            assert not results["before"]["unmatchedQuotes"]
            assert not results["after"]["unmatchedQuotes"]
        finally:
            context.close()
            server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--old", type=Path, default=Path(__file__).resolve().parents[1] / "site")
    parser.add_argument("--new", type=Path, required=True)
    args = parser.parse_args()
    with sync_playwright() as pw:
        with pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH") or None) as browser:
            check(browser, args.old, args.new)
