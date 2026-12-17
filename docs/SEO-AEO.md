# Fenced.ca search visibility and migration

This audit covers public responses captured on December 17, 2026. **Retain the 356 canonical pages and keep all 136 alternate paths working.** The original language buttons fail on 54 pages, and 54 canonical French pages expose empty answers to machines despite showing complete answers to readers. Both sets have been mapped for recovery.

[Search the content](../content/index.html) · [Page metadata](../content/pages.csv) · [Language pairs](../seo/language-pairs.csv) · [Migration map](../seo/migration.csv) · [Issue list](../seo/issues.csv) · [Raw resources](resources.html)

## Inventory and URL model

The [sitemap](../site/sitemap.xml) lists 356 URLs. All returned HTTP 200 and declared themselves canonical, normalizing the root slash. Their main text hashes give 356 distinct bodies. Each has one title, description and H1. The alternate spellings add 136 successful addresses, bringing the total to 492, with 246 English and 246 French. Eleven query examples are tracked separately. Coverage is measured against the discovered links, scripts, sitemap and tested route families. Unlisted paths, search traffic and actual search-engine index status remain unknown.

| Page family | English primary | French primary | Extra URL spellings across both languages |
| --- | ---: | ---: | ---: |
| Home, directories, rental, quote, about, contact, FAQ, privacy and terms | 14 | 14 | 0 |
| Materials under `/fences` and `/fr/clotures` | 20 | 20 | 36 |
| Material service pages | 40 | 40 | 72 |
| Industries under `/industries` and `/fr/secteurs` | 8 | 8 | 10 |
| Cities under `/cities` and `/fr/villes` | 48 | 48 | 0 |
| Provinces and territories under `/by-province` and `/fr/par-province` | 13 | 13 | 0 |
| City and material landing pages such as `/edmonton/chain-link-fence` | 14 | 14 | 0 |
| Articles under `/blog` and `/fr/blogue` | 9 | 9 | 18 |
| Guides under `/guides` and `/fr/conseils` | 12 | 12 | 0 |
| **Total** | **178** | **178** | **136** |

The [translation map](../seo/language-pairs.csv) uses reciprocal `en-CA` and `fr-CA` alternate links with English as `x-default`. The sitemap declares the same pairs. Each captured page appears in a single pair as a canonical address or an alias. The [alias checks](../seo/aliases.csv) found the same normalized main text, titles, descriptions, anchors and parsed JSON-LD as each declared primary. For example, the French page `/fr/clotures/chain-link` points to `/fr/clotures/maille-de-chaine`. The [working project](../project/routes.json) maps these addresses to editable sources.

### Search signals

- [Pages](../content/pages.csv) includes HTML language, canonical targets, alternate links, title, description, Open Graph, Twitter cards, robots directives, heading totals and schema types. The per-page JSON linked from the CSV preserves all metadata elements in order. Original HTML stores some metadata toward the end of the body. A head-only parser would miss it.
- [Headings](../seo/headings.csv) lists 12,754 heading occurrences across all 492 paths, including repeated components. All canonical titles and descriptions are unique. The two commercial-industry H1s share the word “Commercial” across languages. The 76 product and 26 industry paths each carry two matching canonical tags. There is no conflicting target. Keep one tag in a future production cleanup after checking page templates.
- All 492 pages share the same [1200 × 630 image](../site/og-image.jpg) for Open Graph and Twitter, matching the Open Graph dimensions. Their social titles and descriptions match their page metadata. Language and Open Graph locale agree. The social URL matches the canonical address.
- No successful page carried a robots or googlebot meta directive or X-Robots-Tag. [robots.txt](../site/robots.txt) allows the general crawler and the listed individual agents, including several AI crawlers. [llms.txt](../site/llms.txt) lists categories, service claims and contact details. `/llms-full.txt` returned 404. The 404 examples contain both noindex and index/follow directives. Keep true HTTP 404 status codes and use an unambiguous noindex directive on a future error template.
- [Targeting](../seo/targeting.csv) combines observed titles, H1s and product or industry vocabulary with a template-based interpretation of intent. The [browser configuration](../content/browser/site.json) contains 12 site-wide terms. Examples include “fence supplier canada”, “fence rental canada”, “clôture piscine” and “treillis”. Individual products carry localized `headTerms` and an `estVolume` field. These values are historical site data. No external ranking data, query volumes, Search Console history or traffic logs were available.
- Commercial searches are served by material pages and 20 supply, 18 installation and two rental combinations per language. City pages add local rates, permits, climate and regional context. Guides and blog pages address prices, repair, comparisons, planning and regulations. The visible FAQ and structured data provide short answers. Review all technical, pricing, regulatory and testimonial claims with the owner before publishing changes.

## Navigation and discovery

[Internal anchors](../seo/links.csv) records 39,524 occurrences, including desktop and mobile duplicates. All 1,054 fragment links had exactly one matching target in the captured source. [Other anchors](../seo/external.csv) records 3,452 phone and email occurrences. The [separate dependency inventory](external.csv) covers external assets.

**The original HTML contains 161 broken link occurrences pointing to 58 distinct URLs.** These have been separated from unrelated 404 probes in the [broken-link map](../seo/broken-links.csv). The changes below apply to the editable frontend. The [original responses](../archive/responses.jsonl) retain the source defects.

| Source defect | Observed occurrences | Local handling |
| --- | ---: | --- |
| Language button uses a missing guide or local route on 54 paths | 108 | Use the declared alternate, including the translated slug |
| French city pages link to `/fr/conseils/estimateur-prix-cloture-canada` | 48 | Use `/fr/conseils/estimateur-cout-cloture-canada` |
| French product pages link to `/fr/industries` | 3 | Use `/fr/secteurs` |
| Estimator guides link to `/installation` and `/fr/installation` | 2 | Route to material directories for selection. Review this fallback before publication. |

The original switch points directly to the preferred translation on 162 paths. It returns a 200 alias on 276 more paths and a 404 on 54. The latter consist of the two guide indexes, 24 guides and 28 city landing pages. [Project changes](../project/link-changes.json) also cover the alias switches, so the working version consistently opens the preferred language path.

A breadth-first walk from both homepages using saved HTML links reached 464 paths within four steps. **The 28 [unlinked local pages](../seo/unreachable.csv) are in the sitemap and have no inbound HTML links from other captured pages.** Each language has four chain-link, seven vinyl and three panel pages. Keep these addresses and consider contextual links from the corresponding city and material pages after migration. A missing city and material combination should remain a 404 unless the owner adds a real page.

## Structured answers and site data

The [schema index](../seo/schema.csv) records 1,537 top-level objects in 1,160 JSON-LD scripts. Each object can be located in the corresponding page JSON under `seo.jsonLD`. Totals include 490 BreadcrumbList, 380 Service, 342 FAQPage, 124 City, 76 Product, 60 Article, 56 Organization, six CollectionPage, two AboutPage and one WebSite. Nested price and catalogue data are indexed separately in [offers.csv](../content/offers.csv).

| FAQ measure | 356 canonical pages | All 492 paths |
| --- | ---: | ---: |
| Visible question and answer pairs | 1,118 | 1,700 |
| Structured question and answer entries | 1,102 | 1,684 |
| Entries matching visible copy | 787 | 1,225 |
| JSON-LD entries with both fields empty | 315 | 459 |
| Visible pairs without a structured entry | 16 | 16 |

[The comparison](../content/questions.csv) aligns entries by source order, trims the disclosure glyph and normalizes whitespace. All 315 canonical blank entries occur in French. There are 119 on `/fr/faq`, 160 across 40 material service pages and 36 across 13 regional pages. Including alternate spellings, 90 paths are affected. The rental and industry directory pages account for the 16 visible-only entries.

[Proposed FAQPage objects](../seo/proposed-faq.json) are keyed by URL and populated solely from the visible question and answer on that path. They are available for a reviewed correction after migration. Replace the empty FAQPage in the applicable source only after verifying the visible content. Avoid introducing a second FAQPage. Original markup and the preservation build retain the original values.

### Additional checks before release

- The public site emits `labels.province` literally in 96 city pages. French material service titles include English `supply` or `rental` on 22 canonical and 20 alias paths. Review visible labels, translated titles, metadata and structured content together. Preserve the service suffixes in both languages.
- The English homepage declares a WebSite SearchAction. The [three captured search queries](../seo/queries.csv) produce the same HTML copy, controls and metadata as their regular homepages. No search interface was identified. Verify or remove the search declaration when preparing a future live site.
- The remaining eight query records cover `?service=supply`, `rental`, `installation` and `not-sure` on both quote routes. They share the base HTML and rely on client-side selection. Preserve those query strings. See [forms and integrations](FUNCTIONALITY.md).

## Cutover and redirect plan

1. **Keep the current domain, canonical host and paths.** Treat [migration.csv](../seo/migration.csv) as the review list for 1,426 observed non-asset addresses. Keep 356 primary and 136 alias pages at 200 initially, preserve the 11 query examples and retain the three discovery resources. Use the [asset inventory](resources.csv) for separate file paths.
2. **Match existing redirects.** Retain the 491 observed trailing-slash 308 redirects to slashless pages. The five observed 301 responses cover the HTTP roots and three HTTPS www examples. Configure the replacement edge to preserve path and query on tested host variants. Verify the full chain and final canonical URL over HTTPS, then reduce extra hops where safe. A local preview cannot verify a future production TLS certificate, host routing or CDN.
3. **Handle missing destinations deliberately.** The [404 inventory](../seo/not-found.csv) lists 424 captured 404 responses. The working project repairs source links to 58 of those addresses. Consider a one-hop permanent redirect only when a destination is equivalent and verified. Confirm the installation fallbacks with the owner. Preserve genuine missing paths as 404 responses. The 366 other observations include speculative route checks and missing discovery or asset files.
4. **Stage the build privately.** Test all links, language switches, metadata, social image URLs, schema, quote validation and backend delivery before enabling public indexing. Recheck any verification tags with the account owner. Keep analytics and experiments disabled until ownership and privacy settings are restored. Avoid exposing the archival HTML, private notes and raw logs as production content.
5. **Validate a release and retain rollback.** Compare response status, canonical destination and text against [pages.csv](../content/pages.csv) and reconcile documented differences. Confirm each language pair on the production hostname. Regenerate the sitemap from the 356 approved primary URLs and check the final crawler directives. Retain domain, DNS, mail and the old service until critical paths work. After cutover, inspect 404s, redirects, indexed URLs, leads and search performance by language. Preserve prior analytics and search reports if the owner can still export them.

The archive establishes what was publicly observable. Search performance, external backlinks, prior redirects absent from the capture and historical private records cannot be reconstructed from these pages alone.
