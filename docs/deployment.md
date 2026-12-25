# Deployment

Local: extract the portable ZIP and run `python serve.py` (or `py serve.py`). No Python packages or remote font/CDN are needed.

Production: the same static assets are served on 127.0.0.1:18470 on server10 by an isolated unprivileged systemd service. A dedicated Cloudflare Tunnel exposes only napkin.runnelzhang.com. The origin port is not public. No cookies, accounts, analytics, note endpoints, external model calls or database service are needed.

Deploy from a reviewed release, preserving stable chapter IDs and notebook schema. Check the catalog hashes with `python scripts/check.py`. Serve the static release, confirm the root document, module MIME types, a sample chapter and ZIP link before enabling the tunnel. Check the public website and repeat the browser tests. Do not copy private tunnel credentials into a repository or release. To roll back, point the isolated site/service at the previous build and restart only this site's process. In particular, leave the other publishers' routes and configurations untouched.

The portable release can be rebuilt with `python scripts/package.py`. Run `python scripts/ui_smoke.py` with Playwright and a Chromium browser installed to exercise real desktop and mobile layouts, PDF text, notes, backup and offline reader. Add a base URL to test a deployed site.
