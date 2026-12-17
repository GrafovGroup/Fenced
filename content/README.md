# Fenced.ca editorial archive

[Open the offline catalogue](index.html) · [Page inventory](pages.csv) · [Translations](../seo/language-pairs.csv) · [Search audit](../docs/SEO-AEO.md) · [Counts](summary.json)

The archive contains **492 public page paths**, split evenly between English and French. The 356 canonical pages form 178 pairs. The other 136 paths use alternate slugs. For a single copy of each page in each language, filter `pages.csv` on `selfCanonical=True`. Every row identifies its saved response, SHA-256, JSON record and Markdown file. Paths in CSV and JSON records start at the repository root.

## Find, reuse or change a page

1. Open [index.html](index.html) from disk. Search by path, title, text, catalogue terms or answer. Filter by language, type or URL status. The **Preview** link uses the local server on port 8877. Other catalogue controls work offline without a server.
2. Read the Markdown for main copy. Open the accompanying JSON for the full text, headings, navigation, structured data, links, controls, labels, image references and table rows. Each `sections[].blocks` entry stores a tag and its text in reading order. Whitespace is normalized. The JSON includes the header, footer, skip link, responsive controls and collapsed answers. Use the original HTML as text for exact markup, comments, whitespace and inline graphics.
3. Edit a copy of the extracted material for planning or import. To change the runnable site, find the path in [project/routes.json](../project/routes.json). Its `source` identifies the editable template, metadata and data files under [project/pages](../project/pages/). The builder reads the project. Changes to these editorial exports alone have no effect on the generated website.

For example, compare [Toronto in English](en/pages/cities/toronto.md) and [Toronto in French](fr/pages/villes/toronto.md). The corresponding [English record](en/pages/cities/toronto.json) retains city coordinates inside its JSON-LD and [French record](fr/pages/villes/toronto.json) retains the French page's original anchors, including broken links. See [link changes](../project/link-changes.json) for repairs in the working project.

## Reusable catalogues

| Dataset | English | Français | Contents per language |
| --- | --- | --- | --- |
| Materials | [JSON](en/products.json) · [CSV](en/products.csv) | [JSON](fr/products.json) · [CSV](fr/products.csv) | 20 products with descriptions, specifications in prose, service options, categories, keywords and taglines |
| Material and service combinations | [JSON](en/material-services.json) · [CSV](en/material-services.csv) | [JSON](fr/material-services.json) · [CSV](fr/material-services.csv) | 40 pages with pricing bands, scope tables, steps and regional lead times |
| Industries | [JSON](en/industries.json) · [CSV](en/industries.csv) | [JSON](fr/industries.json) · [CSV](fr/industries.csv) | Eight applications with primary materials, audience and intent |
| Cities | [JSON](en/cities.json) · [CSV](en/cities.csv) | [JSON](fr/cities.json) · [CSV](fr/cities.csv) | 48 cities with coordinates, population, climate, regulations, local copy, labour and permit ranges |
| Regions | [JSON](en/regions.json) · [CSV](en/regions.csv) | [JSON](fr/regions.json) · [CSV](fr/regions.csv) | Ten provinces and three territories with city keys, climate, engineering, pool rules, pricing and coverage |
| Testimonials | [CSV](en/testimonials.csv) | [CSV](fr/testimonials.csv) | Six records embedded in the browser bundle. Four have `featured=True` and appear on each homepage. |

The material, industry and city tables use the original English slug for `id` and keep the route spelling in `localSlug`. Shared fields retain their published values, including English labels used on French pages. Read arrays and objects in CSV cells as JSON. Use UTF-8 and import phone numbers, dates, units, ranges and identifiers as text to avoid spreadsheet conversion.

### Copy and structured data

- [Catalogue](catalogue.csv) lists products, services, industries, local landing pages, cities, regions and rental pages. [Articles](articles.csv) links the blog and guide pages to their publication dates, authors, image declarations and Markdown. Filter on `sitemap=True` to obtain 24 guides and 18 blog pages across both languages.
- [Questions](questions.csv) aligns visible answers with FAQPage fields by source order. [Key points](key-points.csv) preserves 488 list entries from marked takeaway blocks. The [search audit](../docs/SEO-AEO.md) explains empty structured answers.
- [Tables](tables.csv) retains 4,672 ordered rows from 304 HTML tables, 76 specification tables, 76 comparison grids and 220 local fact grids. [Specifications](specifications.csv) gives 1,488 label/value pairs. [Prices](prices.csv) identifies 2,173 main-copy blocks containing a dollar sign or CAD, including repeated text and examples. Use the surrounding page for units and scope. These numbers are archived claims and may be outdated.
- [Services](services.csv) indexes 380 top-level Service objects. [Offers](offers.csv) indexes 712 Offer occurrences including nested catalogue data. These totals include repeated descriptions, alternate routes and both languages.
- [Media](media.csv) connects 300 image placements to their page, original source and responsive attributes. See the [asset inventory](../docs/images.csv) for pixel dimensions and hashes. Page HTML also contains inline SVG.
- [Contact](contact.csv) indexes home, about, contact, rental and quote pages. [Site settings](browser/site.json) and [calls to action](browser/calls-to-action.json) preserve public contact details, form configuration and response-time copy. Configuration can describe options that the site never displayed. The published contact address does not establish where leads were delivered.

### Browser data and other responses

The [literal inventory](browser/sources.json) maps each of 21 data files to the downloaded script, URL, source digest and exact character interval, starting at zero and excluding the end. The [English](browser/en/strings.json) and [French](browser/fr/strings.json) dictionaries, [homepage scenes](browser/hero-scenes.json), [shortcuts](browser/hero-shortcuts.json) and [map pins](browser/map-pins.json) may help with editing. The extraction tools parse literals as data without running the application.

[Query records](queries/) cover eight quote choices and three search examples. [Error examples](errors/) cover distinct 404 body layouts and the empty initial response body that uses streamed application data. The [404 index](../seo/not-found.csv) links each example to the original response for every tested missing URL. Neither set contributes to the 492 page count.

## Reproduce the audit

From the repository root, use Python 3.9 or later with assertions enabled. The first command uses only the standard library. It checks the [file inventory](files.json), parses each CSV and JSON, independently reads all captured page bodies with Python's HTML parser, and compares the exports, structured data, link records, search records and browser data to their sources.

```sh
python3 tools/check_content.py
```

For regeneration, install `lxml` in an isolated Python environment. The capture run used lxml 6.1.1. Running the extractor with no options rewrites generated exports, so use a separate output folder when editing.

```sh
python3 tools/extract.py --check
python3 tools/extract.py --out ../Fenced-editorial-copy
```

The capture and the independent project remain separate. No network connection is needed by either Python script when its interpreter and dependencies are present.
