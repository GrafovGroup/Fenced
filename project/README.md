# Edit Fenced.ca

This is the standalone public frontend. It uses 356 editable page sources, one for each sitemap URL, to generate all 492 observed English and French page paths. The 136 other paths share identical content with the corresponding primary page. Query strings work on their base pages. Two localized 404 variants share the original English error text.

## Start here

From the repository or extracted backup root, use Python 3.9 or later. The build and server use only the Python standard library. No network, Next.js, Node.js, databases or package installation are needed.

```sh
python3 tools/build.py
python3 tools/serve.py
```

Visit [English](http://127.0.0.1:8877/), [French](http://127.0.0.1:8877/fr), a [material](http://127.0.0.1:8877/fences/chain-link) or the [rental quote preset](http://127.0.0.1:8877/fr/soumission?service=rental). Stop the server with Ctrl+C. Use the same commands from a terminal in Codex. Opening an individual HTML file through a file URL will bypass root-relative paths, redirects and error handling.

**No quote is sent.** The local form validates examples and gives a clearly identified preview message. Use fictitious data. Phone and email links can open external applications if selected. The [functionality guide](../docs/FUNCTIONALITY.md) explains client behaviour and the backend work needed before relaunch.

## Where to make a change

Start with [routes.json](routes.json). Find the exact extensionless URL and read its `source` property. This property identifies the three files under `pages/` that generate the requested path. For example, the English service page for supplying chain-link fences uses these files.

| File | Edit here |
| --- | --- |
| [en/fences/chain-link/supply.html](pages/en/fences/chain-link/supply.html) | Body markup, tables, copy, related links and the order of reusable components |
| [en/fences/chain-link/supply.json](pages/en/fences/chain-link/supply.json) | Copy inside `blocks`, including the hero, breadcrumbs, pricing and FAQ. Structured search data is in `schemas`. |
| [en/fences/chain-link/supply.head.html](pages/en/fences/chain-link/supply.head.html) | Title, descriptions, canonical and alternate URLs, metadata, social cards and image preload tags |

The [corresponding French page](pages/fr/clotures/maille-de-chaine/supply.html) has its own [block data](pages/fr/clotures/maille-de-chaine/supply.json) and [metadata](pages/fr/clotures/maille-de-chaine/supply.head.html). Change each language separately. Editing the shared primary source also updates its aliases. The [English home](pages/en/home.html), [French home](pages/fr/home.html), [English form](pages/en/quote.html) and [French form](pages/fr/soumission.html) are good starting points for other work.

* [layout.html](layout.html) is the document shell, style order, restrictive preview policy and skip link. The 22 [shared templates](templates/) include headers, footers, mobile actions, quote banners, breadcrumbs, heroes and service sections. A token such as `{{service-pricing}}` inserts a template populated by the same key in the page JSON. Values in `blocks` are plain text and are HTML-escaped by the builder. The builder reports missing and unused fields. Page-specific markup remains in the body when the layout differs. Tokens such as `{{schema1}}` insert numbered JSON-LD blocks in source order.
* [routes.json](routes.json) also controls the language switch and active navigation link. [link-changes.json](link-changes.json) records repairs for the local build. When adding a page, copy all three source files, update the route, alternate paths and SEO tags, and review the [sitemap](assets/sitemap.xml) and [redirect rules](redirects.json). New URLs must start with a slash and use lowercase letters, digits, hyphens and directory separators.
* [ui/](ui/) holds the interactive controller, mobile menu markup in each language, reviewed mobile and motion fixes, and [nine original fence illustrations](ui/illustrations/). The numbered illustrations are inserted into the two homepages in the same order. Edit the desktop header and corresponding mobile drawer together. To change a phone number, search across both the templates and individual page files, including JSON-LD.
* [assets/css/](assets/css/) holds the original styles and a localized font stylesheet. [assets/fonts/](assets/fonts/) includes all 28 WOFF2 files and three license texts. [assets/images/](assets/images/) contains the 77 original WebPs. [assets/responsive/](assets/responsive/) contains the 1,232 local size variants. The generated filenames include width and quality. To replace a photo, update both the original and its responsive copies, or point the corresponding `src`, `srcset` and preload tags to replacement files. No runtime optimizer generates derivatives. [asset-map.json](asset-map.json) maps original URLs to their byte-identical local equivalents. Localized Google CSS and the adjusted manifest are described in the functionality guide.
* [content/](../content/) and [seo/](../seo/) are separate reference exports. They support lookup and bulk analysis. The build reads the editable files inside this folder only. Changes made here do not update the historical exports, original archive, reports, screenshots or checksums.

## Build another copy

A portable working kit consists of this entire folder and the adjacent `tools/build.py` and `tools/serve.py` in their existing relative locations. Rebuild after edits, then refresh the browser. The default `dist/` can be rebuilt in place. If files or routes were removed, use a new folder to exclude stale outputs.

```sh
python3 tools/build.py fresh-export
python3 tools/serve.py fresh-export --port 8798
```

A custom export directory must be empty or absent. The resulting folder includes all page directories, local assets, JavaScript, 404 files and `_redirects.json`. The server binds to loopback only. It reads the export alone and does not serve other project files. Its response header requests no indexing while the saved page metadata remains intact.

For a new host, configure internal rewrites from extensionless paths to their generated directory index, keep the root slash, and honour the captured 308 rules while preserving queries. Set the five observed host and protocol redirects at the host or proxy layer. The JSON rule file is consumed by the included preview server. Static hosting providers may require conversion to their own syntax. Use the French error document for unmatched `/fr/` paths and the English one elsewhere, both with HTTP status 404. Review the [search migration plan](../docs/SEO-AEO.md) before changing live URLs or indexing.

## Re-import the archived capture only when needed

An optional re-import reconstructs the extracted source files into a separate folder. It requires the complete archive, source manifest, licenses and the reviewed UI and layout from this project. It never runs the archived application scripts. It does not recover unpublished developer files. Never import on top of an edited working copy.

```sh
python3 tools/import_project.py imported-project
python3 tools/build.py imported-export --project imported-project
python3 tools/serve.py imported-export --port 8799
```

This importer is specific to the captured markup. Ordinary editing and rebuilding do not depend on it.
