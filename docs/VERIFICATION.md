# Recovery test record

The checks below describe the December 17, 2026 preservation baseline. To reproduce the release, start with [RESTORE.md](RESTORE.md). The local recovery receipts identify the exact pushed commit and ZIP tested. They are issued after packaging so the two tested copies do not need to be changed to add their own digest.

## Live website

| Test | Result | Evidence |
| --- | --- | --- |
| Independent retrievals | 3,342 representations read three times, 10,026 response bodies overall. All statuses, MIME types and redirects agreed. | [Comparisons](../archive/comparisons.csv) · [Result](../verification/live.json) |
| Ordinary HTTP requests | 2,839 of 2,839 original digests matched in both comparisons. This includes discovery files, aliases, query variants, redirects and captured failures. | [Initial records](../archive/responses.jsonl) · [curl](../archive/read-2.jsonl) · [Python](../archive/read-3.jsonl) |
| React Server Component requests | All 503 changed on both reads. Only a 21-character response-local key shared by the viewport and metadata records varied. All 1,006 alternate bodies are retained. | [Originals](../archive/flight.jsonl) · [Alternates](../archive/changed/) · [Matching rule](../tools/live_report.py) |
| Media | Decoded 1,310 raster responses, parsed both SVG responses and inspected font glyph and character mappings in all 28 WOFF2 files. Every responsive source yielded all 16 requested widths. All 54 stream-referenced script paths were present. | [Inventory checks](../verification/resources.json) · [Images](images.csv) · [Fonts](fonts.csv) |
| Browser fetches | All 221 distinct loaded resource URLs matched the archive. Two tracking scripts were blocked during rendering and preserved separately by read-only retrieval. | [Request records](../reference/network.json) · [Rendered pages](../reference/rendered/) |

The rechecks were independent network requests, interleaved in batches to keep concurrency low. Curl used a fresh process for each request. Python used separate sessions. Both used the same request profile and image negotiation as the original, with no automatic redirect following. No secret credentials or form data were supplied. The React comparison recognizes one specific metadata marker and verifies its second occurrence. There is no general stripping of IDs, timestamps, markup or content. All original response hashes remain available.

## Reconstruction

- **[Page parity](../verification/parity.json)** compared all 492 page paths and eleven query responses against both live rendered DOMs and the reconstruction. It checked language, text, links and labels, headings, head fields, all JSON-LD objects, image tags and responsive sets, form controls, HTML tables and disclosure text. Text comparison removes comments and normalizes whitespace. Browser-hoisted metadata is compared with multiplicity regardless of order. The static version preserves the original order of checked metadata. The only anchor exceptions are the [recorded repairs](../project/link-changes.json), checked by old URL, replacement and occurrence count. All 1,349 entries in the asset map matched local bytes. The font stylesheet and manifest are localized separately.
- **[Editorial verification](../verification/content.json)** used a separate standard-library parser and checked the editorial inventory, links, fragments, headings, tables, media, questions, translations, query cases and missing responses. Regeneration matched all 1,073 generated content and SEO files.
- **[Isolation](../verification/isolation.txt)** compared an archive re-import with the working project, then compared two exports to the baseline by path and SHA-256. One test copied only project/ and two standard-library scripts into a separate tree and built with isolated Python, no site packages and a clean environment. The other generated sources anew from the archive plus the reviewed layout and interface files. All 2,465 project files and both sets of 1,850 export files matched.
- **[HTTP](../verification/http.json)** performed 3,273 loopback GETs. These comprised 1,850 export files by path and digest, 503 page and query requests, 424 expected 404s, 491 slash redirects and five host or protocol redirects. For the last five the local server accepted the captured host and scheme via explicit test headers. Absolute destinations were checked without following them. No live DNS cutover was tested.
- **[Chrome](../verification/browser.json)** loaded all 505 documents at 1,440 × 960 and 390 × 844, including both localized error pages. It checked 80,824 internal anchor occurrences, 642 image decodes and all three typefaces. Thirty-two interaction groups exercised dropdowns, the mobile drawer, keyboard dismissal, language switching, selections, all FAQ disclosures on both FAQ pages, scroll effects, reduced motion, form errors and a synthetic local confirmation. No unexpected console errors, uncaught exceptions, missing assets, horizontal overflow or nonlocal requests. Expected 404 responses were explicitly recognized.
- **[File indexes](../verification/indexes.json)** exercised the editorial catalogue, resource search and visual gallery from disk with network blocked at both widths. The gallery includes 426 screenshots, with original PNG digests retained. The [design report](../reference/README.md) and [pixel comparisons](../reference/comparison.json) quantify the remaining differences. [Breakpoint checks](../reference/breakpoints.json) cover all 492 successful routes. A matching page height is only one measure of visual similarity.

All checks are scoped to the captured public material and tested Chrome version. Real handheld devices, Safari, Firefox, historical analytics, link equity, live mail, anti-spam controls, remote storage and private data were not validated. The preview is deliberately configured to prevent delivery and tracking.

## Repeat the tests

For core build, file and HTTP tests, follow [the recovery guide](RESTORE.md). The optional deeper audit uses Python 3.12 with the [pinned packages](../tools/requirements.txt), Node 24, Playwright 1.62.1, Sharp 0.35.6 and locally installed Chrome. Install optional packages into a separate testing environment. No optional tools are needed to build or preview the website.

```sh
python3 tools/extract.py --check
python3 tools/check_content.py
python3 tools/parity.py rebuilt parity-result.json
python3 tools/http_check.py rebuilt http-result.json
node tools/browser.cjs rebuilt browser-result.json
node tools/indexes.cjs index-result.json
```

Each browser drill starts a fresh temporary loopback service, restricts the resolver, allows GETs only to that service, blocks service workers and records rejected requests. The file-index check only opens the three local catalogues. For the separate visual checks, follow the [gallery notes](../reference/README.md).

A new online crawl is unnecessary for recovery. For a separately authorized recapture, use a new empty directory with the tools folder. The capture script reads public URLs and the frozen candidate file, flight.py requests public component representations, and recheck.py accepts pass 2 or 3 plus the desired worker count. live_report.py reads those records offline. The importer, extractor and comparison logic are specific to this release. Do not run a fresh capture over a preserved release or assume a future website has the same routes.
