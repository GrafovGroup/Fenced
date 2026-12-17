# Restore Fenced.ca without the original service

The runnable site requires Python 3.9 or later and a browser. Python's standard library is enough. The captured server, database, private source, Next.js build system, font service, analytics and hosting provider are unnecessary for a local rebuild. The quote endpoint and mail delivery **remain offline**.

## Start from GitHub

Use a clean directory. The private package's START-HERE.md records the exact release commit for checkout if the branch advances.

```sh
git clone https://github.com/GrafovGroup/Fenced.git fenced-restored
cd fenced-restored
git rev-parse HEAD
python3 tools/verify.py
```

## Start from the recovery ZIP

1. Compare the ZIP against its separate SHA-256 file. In the folder containing both, run `shasum -a 256 -c Fenced.ca-Recovery-2026-12-17.zip.sha256.local`. Use a trusted copy of the digest. Keep both on separate storage.
2. Extract the ZIP to a **new** empty directory with a normal ZIP utility. One command-line option is `python3 -m zipfile -e Fenced.ca-Recovery-2026-12-17.zip fenced-restored`. Do not overlay a working project.
3. In the extracted directory, run `shasum -a 256 -c PACKAGE-SHA256.txt` before making changes. This covers the original release, private notes, lossless screenshots and prebuilt site, excluding the package manifest itself. Run `python3 tools/verify.py` to check the public release subset. Read private/RECOVERY.md before any hosting change. No credentials or Git database are included.

## Build and preview from either copy

Run from the project root containing README.md and the tools directory. Choose an output directory that does not already contain files. A fresh output prevents an old export from masking a mistake.

```sh
python3 -I -S -B tools/build.py rebuilt
python3 tools/verify.py --export rebuilt
python3 tools/check_content.py
python3 tools/http_check.py rebuilt http-result.json
python3 tools/serve.py rebuilt
```

Open [the local site](http://127.0.0.1:8877/), [French site](http://127.0.0.1:8877/fr), [Toronto](http://127.0.0.1:8877/cities/toronto) and a [quote selection](http://127.0.0.1:8877/quote?service=supply). Use Ctrl+C to stop the preview. If this port is busy use `--port 8878` on the server command and change the browser address accordingly. The catalogue's Preview links assume 8877. The ZIP's prebuilt dist folder can also be served directly with `python3 tools/serve.py dist`.

The expected result is 1,850 export files, including 492 HTML routes, two error documents and local assets. [Baseline hashes](../verification/export.sha256) cover the entire export by relative path. The release [inventory](../SHA256SUMS) covers published files except itself. On systems with shasum, `shasum -a 256 -c SHA256SUMS` is an independent release check.

## Make an edit

Copy the recovery tree first. Follow the [editing guide](../project/README.md). Use [routes.json](../project/routes.json) to locate the page's body, head and JSON block data. Common navigation, footers and sections live under project/templates. The builder reads project only. The original capture and editorial exports stay unchanged. After editing, output checksums will differ by design. Track changes in a new commit and retain the baseline. Never regenerate the release manifest to conceal an unexplained mismatch.

For a small portable kit, copy project/ and the two files tools/build.py and tools/serve.py, preserving these directory names. The optional importer described in the editing guide recovers the initial page files from the archived responses plus reviewed UI fragments. It does not recreate the original developer project.

## Hosting and cutover

- Serve only the static export, with extensionless paths, a true 404 response and the redirect rules in `_redirects.json`. Configure your chosen host to apply them. The included preview binds only to loopback and returns an HTTP noindex header. Do not expose the archive root or run its scripts. Do not carry the preview header into production.
- Review [SEO and migration](SEO-AEO.md), [frontend and backend](FUNCTIONALITY.md) and the [deletion checklist](DELETION-READINESS.md). The preview blocks network integrations and submissions. Real quote handling needs a backend, data custody, mail routing and staging tests. Keep existing hosting available through a tested migration.
- A contact link may open a phone or mail application on deliberate activation. The catalogue and reference gallery open as local HTML. Raw pages in site/ can still contain external references and tracking code. Inspect them as text, never as the preview.
