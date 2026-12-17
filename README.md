# Fenced.ca public archive and editable website

Captured December 17, 2026. **492 working paths in English and French** share 356 primary page sources. The website rebuilds with Python, local CSS, JavaScript, imagery and fonts. The original HTTP responses, editorial exports and editable site are separate.

[Restore the site](docs/RESTORE.md) · [Edit a page](project/README.md) · [Deletion readiness](docs/DELETION-READINESS.md) · [Verification](docs/VERIFICATION.md)

**Keep production and email running until the lead workflow and private records have been migrated.** The local quote form validates synthetic data and displays an offline confirmation. It cannot submit a lead. No deployment or domain change was made.

## Run it

Use a fresh clone or the extracted private recovery package. From the directory containing this file, run the following with Python 3.9 or newer. No packages, web access or original build system are required.

```sh
python3 tools/verify.py
python3 tools/build.py rebuilt
python3 tools/verify.py --export rebuilt
python3 tools/serve.py rebuilt
```

Open [English](http://127.0.0.1:8877/), [Français](http://127.0.0.1:8877/fr), [a service](http://127.0.0.1:8877/fences/chain-link/supply), [a French city page](http://127.0.0.1:8877/fr/villes/toronto) or [a rental quote](http://127.0.0.1:8877/quote?service=rental). Stop with Ctrl+C. The build expects an empty or new custom output directory.

## Find the preserved material

Open the three HTML indexes from disk after cloning. GitHub displays their source. The site itself needs the local preview server.

| Goal | Start here |
| --- | --- |
| Search pages, answers, services or locations | [Offline catalogue](content/index.html) · [Page inventory](content/pages.csv) · [Editorial guide](content/README.md) |
| Look up an asset, original response or hash | [Response search](docs/resources.html) · [CSV](docs/resources.csv) · [Images](docs/images.csv) · [Fonts](docs/fonts.csv) |
| See the original layout and interactions | [426 screenshots](reference/index.html) · [Design notes and comparisons](reference/README.md) |
| Find a translation or review search performance risks | [178 pairs](seo/language-pairs.csv) · [Search audit](docs/SEO-AEO.md) · [Migration map](seo/migration.csv) |
| Edit shared templates and page data | [Working project](project/) · [Routes](project/routes.json) · [Templates](project/templates/) · [Repairs](project/link-changes.json) |
| Recreate submissions and integrations | [Public contract and backend checklist](docs/FUNCTIONALITY.md) · [Browser data](content/browser/) |
| Inspect original material | [Capture guide](archive/README.md) · [Untouched pages](site/) · [Response manifest](archive/responses.jsonl) · [Application streams](archive/flight.jsonl) |
| Audit a restore | [Checksums](SHA256SUMS) · [Export manifest](verification/export.sha256) · [Live comparisons](archive/comparisons.csv) · [Test reports](verification/) |

Treat archived HTML and scripts as source evidence. They contain production links and external integrations. Preview only an export built from project/. Private recovery notes, lossless screen originals and a ready-built copy are supplied separately in the owner's local ZIP.

![Fenced.ca desktop hero captured from the public site](reference/desktop/home__hero.webp)
