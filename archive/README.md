# Capture record

The primary crawl ran December 17, 2026 UTC. Public GET requests only. No account areas, private API queries, submissions, experiment assignments, playback uploads or website changes. Archive HTML and JavaScript are evidence and may contain active external references. View as text. Use the [static build](../docs/RESTORE.md) for safe browsing.

## File map

| Record | Meaning |
| --- | --- |
| [responses.jsonl](responses.jsonl) | 2,839 URL records. One line per URL with discovery sources, original status, final URL and status, selected headers, retrieval time, MIME, path, byte count and SHA-256. Paths start at the repository root. |
| [site](../site/) | Original HTML and ordinary static files arranged by path. The root response is site/index.html. Search metadata may be streamed at the end of an HTML response. |
| [variants](variants/), [versioned](versioned/), [query](query/) | Image optimizer responses and other query-specific bodies. URL digest suffixes keep filenames distinct. |
| [error](error/), [redirect](redirect/) | 424 captured HTTP 404 bodies and 496 original redirect responses, including 308 bodies. The headers and final chains are in the manifest. |
| [external](external/) | Original font CSS, WOFF2 subsets and three tracking scripts saved as inert archive inputs. The site build does not run these scripts. |
| [flight.jsonl](flight.jsonl), [flight](flight/) | Separate application streams obtained via the same 503 page and query URLs with the public Next.js RSC request header. These supplement the embedded streams left untouched in HTML. |
| [Second read](read-2.jsonl), [third read](read-3.jsonl), [differences](changed/), [comparison table](comparisons.csv) | Fresh reads using curl and an independent Python pass. Alternate bodies are losslessly gzip compressed. Each record ties to the first by file and URL. |
| [Browser reference](../reference/) | Hydrated DOM snapshots stored with a text suffix, network observations, screenshots and measurements. |
| [Response search](../docs/resources.html) · [CSV](../docs/resources.csv) · [image sizes](../docs/images.csv) · [fonts](../docs/fonts.csv) | Searchable file and resource inventories. |

Saved bytes are the response body after HTTP transfer and content decoding. No response text, markup or minification was changed in the primary capture. Transport compression, TLS handshakes, cookies and private headers are outside the archive. A compressed Content-Length can therefore differ from the saved file length. Public verification metadata intended for the page head remains part of the original HTML. Do not treat it as proof of current ownership.

## Discovery and boundaries

The crawl combined robots, sitemap alternates, llms.txt, all anchor and resource attributes, canonical and alternate tags, social metadata, embedded URLs and chunk paths, CSS imports and URLs, manifests, linked images inside the optimizer query strings and scripts. The follow-up used actual route names, the public build identifier and image settings. It checked opposite-language spellings, service availability, both language roots, all 491 non-root slash variants, search and quote parameters, conventional feed and discovery filenames, and the 48 cities crossed with the three sitemap landing patterns in each language. Of those 288 combinations, 28 returned a page and 260 returned 404. The observed 28 were in the sitemap and unlinked from the HTML navigation graph. Public search spot checks also found mixed-language URLs such as /fences/temporaire. Browser observations reconciled the rendered pages and their dependencies.

All 356 sitemap paths were retained along with 136 aliases. The full [candidate list](../tools/additional.tsv) is reproducible with tools/expand.py. Next.js streams referred to 54 distinct client chunk paths. Each was saved. For 77 source WebPs all 16 widths from the client configuration were requested at the only observed quality, 75. There were 672 references to distinct responsive URLs and 560 other successful configured variants. Different widths may return identical content. The social JPEG and two SVG addresses are separate from the optimized imagery. Nine scroll illustrations created at runtime were also extracted to [editable SVGs](../project/ui/illustrations/).

The www host redirected to the apex in sampled requests. No other public Fenced.ca web subdomain appeared in the linked resources or observed site certificate. External sites were limited to rendering dependencies and referenced integration scripts. Phone and mail addresses are in [the link export](../seo/external.csv). No linked PDF, office file, archive download, audio or video was discovered. The optional third-party recorder's two source map comments resolve through a redirect to app.uhnwi.ai and returned 404 in separate checks. They are outside the site response totals. No code maps were referenced by the site's own captured bundles. No attempt was made to obtain the private Next.js project or server code.

HTTP 404s include 58 broken internal anchor destinations and two absent manifest icons. Other checks include speculative routes and one parser artefact from the encoded fragment in an inline CSS SVG, /css/%23n. It is not a failed image request in Chrome. [The migration table](../seo/migration.csv) distinguishes linked errors from candidates. Search parameters delivered homepage content. The live quote presets are client-side selections. Only the observed and bounded variants are claimed. Unknown addresses, unpublished content and dynamic private responses cannot be ruled out.
