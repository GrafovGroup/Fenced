# Fenced.ca visual archive

[Open the gallery](index.html) · [Screenshot index](screens.json) · [Computed layouts](layouts.json) · [Rendered HTML text](rendered/) · [Network log](network.json) · [Local pixel comparisons](comparison.json) · [Responsive tests](breakpoints.json)

Open `reference/index.html` from disk after extraction or cloning. Search either language and filter by screen, page type or interaction. Select a result, use ← and → to browse filtered results, **1:1** to inspect pixels and Escape to close. Thumbnails show the first viewport. The linked files have the entire capture at its original dimensions. The gallery needs no server.

**Start with [English desktop](desktop/home__static.webp) or [French mobile](mobile/fr__static.webp)** to see the nine assembled fences on a single page. Then follow the gallery's **Scroll sequence** filter. [The default homepage](desktop/home.png) holds each fence in place until the visitor scrolls. A full-page image at the top of the document shows separated panels and long blank intervals. Refer to the separate [join](desktop/home__scene-01-50.webp), [release](desktop/home__scene-01-90.webp) and [map](desktop/home__scene-10-50.webp) views for normal motion. In the live site's reduced-motion view the map remains hidden. The reconstruction displays it.

## What was photographed

The two [live sessions](capture.json) ran on December 17, 2026. Chrome 159.0.8154.107 used an English Canadian browser locale, Toronto time zone and device scale factor 1. Desktop used 1440 × 960. Mobile used 390 × 844 with touch and mobile layout emulation. Measurements pertain to this environment. Real phones, OS font rasterization and other browsers can differ.

The gallery includes **426 screenshots**. There are 214 desktop captures and 212 mobile captures, evenly split across the English and French sites with 213 per language. Of these, 324 show pages in their initial state. The additional 102 show interactions, scroll positions or reduced motion. In total 332 cover an entire document and 94 capture one viewport. The GitHub copy contains 418 WebP images and eight PNGs.

| Page type | URLs | Desktop and mobile images |
|---|---:|---:|
| Home and all primary section, corporate, FAQ and legal pages | 28 | 56 |
| All 20 material details and eight industry details in both languages | 56 | 112 |
| Chain-link supply, rental and installation | 6 | 12 |
| All 12 guides and nine blog articles in both languages | 42 | 84 |
| Ontario, Quebec and Nunavut | 6 | 12 |
| Toronto, Montréal, Vancouver and Iqaluit | 8 | 16 |
| Edmonton chain-link and vinyl, Surrey panels | 6 | 12 |
| Quote preselection URLs | 8 | 16 |
| Error pages under both language roots | 2 | 4 |
| **Total default views** | **162** | **324** |

| Additional state | Images |
|---|---:|
| First viewport, footer, reduced-motion long view | 12 |
| Four desktop navigation dropdowns and three positions in the phone drawer | 14 |
| Two service choices in the homepage card | 8 |
| Nine animated fence sections, map and first fence entry and release | 48 |
| First answer visible on FAQ, chain-link and rental pages | 12 |
| Synthetic quote details and incomplete email | 8 |

[Mobile drawer](mobile/fr__menu.webp) · [Desktop dropdown](desktop/home__dropdown-0.webp) · [Quote example](mobile/fr--soumission__filled.webp) · [Invalid email](desktop/quote__invalid.webp) · [Open FAQ](mobile/faq__faq.webp)

The original PNG names and SHA-256 values are in `screens.json` as `original` and `originalSHA256`. The private recovery package has lossless copies in `private/original-screens/`. Public images up to 16,383px per side use full-resolution WebP quality 94. Larger ones retain PNG. To avoid Chrome repeating the first portion of documents taller than 16,000px, the capture tool joins adjacent unscaled document-coordinate strips up to 6,500px high. The scroll position stays fixed during this operation.

### What the live browser recorded

The two sessions captured **505 desktop DOM serializations**, comprising 492 successful page paths, 11 query examples and two error pages. The 162 mobile measurements bring the [layout record](layouts.json) to 667 entries. HTML is stored as UTF-8 text with the suffix `.html.txt` to prevent accidental script execution. Use the editable project to browse the site. The DOM records complement the original HTTP bodies and include hydrated markup. Both homepages were scrolled before serialization to load all 27 SVG fence layers.

The [request inventory](network.json) covers 505 document URLs and **221 loaded assets**. The body hashes of all 151 images, 58 scripts, six stylesheets, five fonts and one favicon matched the archival responses. The sessions reused the asset cache across pages and tabs, with 266 asset reads for 13,799 allowed non-document requests. Each session blocked analytics, writes, API calls, speculative data fetches and service workers. The two tracking script URLs were blocked at the browser boundary. The appearance of those integrations during real visits is outside the visual comparison.

All 522 distinct root-relative link destinations in the initial rendered DOMs appear in the response inventory. The source site returned 200 for 464 of them and 404 for 58. These are destination counts across the rendered sample before interaction. They exclude external, phone, email and fragment-only links.

No input was submitted. The two filled forms contain synthetic values. The short “Demo” details text deliberately exercises blur validation. An additional state shows an incomplete email after leaving the field. The service selector states record the changed Continue destination in `internalLinks`. Quote URLs with `service` set to `supply`, `rental`, `installation` or `not-sure` preserve the corresponding radio choice through `layouts.json` and full-page images. Serialized markup alone does not reliably reflect checked properties.

## Reproducing the visual design

The framework's [compiled CSS](../site/_next/static/css/babd18ecd74a7b68.css) loads before [design tokens](../site/css/tokens.css), the [versioned styles](../archive/versioned/0aac4acddb350442118de1d1.css), the [industrial typography override](../site/css/dark-industrial.css) and [additional components](../site/css/extra.css). Retain the original cascade. The industrial override replaces the earlier editorial font stacks. The [font CSS](../archive/external/fonts.googleapis.com/42be3be42c90c3bcb6648f38.css) lists the actual files supplied by Google.

| Role | Live values |
|---|---|
| Background and panels | Ink `#1F2227`, raised `#272B31`, tertiary `#32363D`. A 180px inline SVG turbulence texture lies beneath the content. |
| Text and rules | Paper `#F5F4EF`, dim and muted text with 74% and 58% opacity, divider rules at 8% or 18%. |
| Accents | Brass `#F08C4F`, steel `#5A6473`, spark `#7AB8FF`. Pool `#3F8FB2`, farm `#C89D52`, security `#3D444E` and prairie `#8A7B4F` tint tokens. |
| Display | Archivo Narrow for headings, editorial accents, cards and branding. Requested weights include 800 and 900. Chrome loaded Archivo faces up through 700. |
| Body | Inter, generally 16px on 25.6px with 18px lead paragraphs. Some product copy explicitly uses Archivo Narrow. |
| Labels | IBM Plex Mono, typically 11px or 12px, often uppercase with additional tracking. |
| Spacing | 4, 8, 12, 16, 24, 32, 48, 64, 96 and 128px tokens. The main container uses the smaller of 1280px and 92vw. |

The following dimensions are computed values for the live English sample. Sizes are in CSS pixels. Text measurements are font size followed by line height.

| Component | 1440px viewport | 390px viewport |
|---|---|---|
| Sticky header and inner width | 74.19 high, 1280 wide | 81 high, 358.8 wide, 48 × 48 drawer target |
| Homepage wordmark | 96 / 91.2, weight 900 | 40 / 38, weight 900 |
| Hero subtitle | 20 / 25.6 | 14 / 18.48 |
| Service picker | 540 × 153.39, padding 12 × 14 | 358 × 146.8, padding 11 × 12 |
| First featured material thumbnail | 92 × 63.59 | 55.33 × 45.34 |
| First scene heading | 68 / 70.72 | 28 / 29.12 |
| Testimonial card | 638 × 347.56, padding 40 × 36 | 356.8 × 361.45, padding 28 × 22 |
| Chain-link product heading | 86.4 / 86.4 | 40 / 40 |
| Cities, FAQ, first cost article and quote headings | 96 / 97.92 | 48 / 48.96 |
| Quote form and email field | 720 wide, input 45 high | 358.8 wide, input 45 high |
| First FAQ summary | 880 × 76.8 | 358.8 × 105.59 |
| Homepage footer | 759.52 high | 2183.33 high |

### Responsive layout and movement

The sticky header uses a 12px backdrop blur, a translucent dark background and a 1px rule. The four desktop dropdowns cover materials, industries, cities and resources. The mobile drawer shows the nested links at once and scrolls to the language, telephone and quote links. The original drawer animates over 220ms. Footer columns and the sticky phone action strip change with viewport size.

| Media condition | Important changes |
|---|---|
| At most 1280px | Homepage wordmark reduces to 88px. |
| At most 1024px | Mobile language link and menu replace horizontal navigation. Homepage wordmark uses 76px. Three- and four-column card grids reduce to two. |
| At least 900px | Product hero places the feature image beside title and copy. |
| At most 900px | Product table of contents moves above the article. Region and coating grids use two columns. |
| At most 768px | Hero uses compact stats and six small material thumbnails. Wordmark uses 40px, or 32px at heights up to 700px. Scene art and text stack. Testimonials and contact layout change. |
| At most 640px | Main card grids and contact trust cards become single columns. |
| At most 600px | Region grid becomes one column. |

Additional queries at 480, 700, 800 and 1100px affect specific components or styles present in the CSS. Selector specificity can override a more general breakpoint. Check `layouts.json` for actual rendering.

The original homepages use Lenis and GSAP ScrollTrigger. On wide screens a pointer can shift the glow by up to 30px horizontally and 20px vertically. The nine animated fence sections pin for alternating intervals of 160% and 120% of the viewport height. On small screens they use 210% and 160%. Two clipped SVG layers travel inward, with a spark near 45% of the interval on desktop or 42% on mobile. The wooden fence rotates slightly in perspective. The tenth scene combines the nine illustrations behind the Canada map over 180% of the viewport height, or 240% on small screens. The visual record includes all ten midpoints, plus 10% and 90% of the first fence. The independent [controller](../project/ui/interface.js) uses browser scrolling and sticky positioning. The [local CSS](../project/ui/local.css) includes the narrow-screen repairs.

## Verification

### Responsive and usability review

Chrome made **5,238 measurements across 492 local page paths** with all nonlocal requests blocked. The [breakpoint report](breakpoints.json) has no script errors, attempted external requests, root-width overflows, detected horizontal text clipping or obscured centres of the tested header controls. The homepage scroll cue remained clear of the thumbnail strip. The [offline gallery test](gallery-check.json) independently matched 426 image hashes, 426 original PNGs and 505 DOM checksums and exercised the viewer at desktop and phone widths.

The layout test measured 72 representative pages at 26 widths from 320 to 1440px, including both sides of the main breakpoints. The other 420 pages were measured at 320, 375, 390, 641, 769, 900, 1025 and 1440px. Both homepages received three extra 390px-wide tests at heights of 664, 700 and 701px. The script checks text ranges against the viewport and clipping ancestors. It excludes scrollable areas, collapsed or hidden content, native input internals and screen-reader-only text. It does not establish that every element on every device is unobscured.

The first review found a 14px overlap between the original phone language control and menu button, and clipping of the quote button near the desktop navigation breakpoint. Product grids, narrow breadcrumbs, some long French titles and the reduced-motion layout also exceeded their boxes at certain widths. Local rules adjust these cases. The visual comparison caught an early fix that stretched service inclusions and split long product titles. After narrowing the rules, all six sampled service details matched the live page dimensions on both screens.

### Live and local image comparison

Chrome repeated all **426 views** with the local site restricted to loopback. It completed without missing captures, blocked requests or rendering errors. The [results](comparison.json) compare the untouched PNGs, before any WebP encoding. The two homepage routes were measured and photographed again after the final change to preserve word boundaries in animated headings. The consolidated report uses those later results.

| Metric | Result |
|---|---:|
| Same image dimensions | 415 of 426 |
| Same PNG bytes | 93 of 426 |
| Same dimensions and all RGB pixels identical | 93 of 426 |
| Pixels compared without rescaling | 2,375,886,090 |
| Pixels changed by any amount | 31,458,486 |
| Pixels differing by more than 16 levels in any channel | 7,055,128 |
| Identical share of compared pixels | 98.6759% |
| Within 16 levels per RGB channel | 99.7031% |

The checker compares only the shared top-left area of images with different dimensions. A line wrapping earlier can shift thousands of otherwise identical pixels lower on the page. The aggregate is weighted by area and includes repeated content. Inspect the per-image results when judging an individual template.

All size differences occurred on mobile. Product and industry rows and longer French labels can take extra lines in the local rendering. The original wide product captures include content beyond a 390px viewport. The local phone layout keeps this content within the page. The original reduced-motion homepages extended 1px beyond the screen. The original convergence map was invisible under that setting. The French mobile homepage uses 1px less pin spacing per fence with the native controller. Its 13 section heights match the original, with a cumulative 9px offset at the map and footer. Desktop and mobile comparison also records small changes due to the language control adjustment, native sticky positioning, glyph rendering, image-layer rounding and animation timing.

| Mobile reference with a size difference | Original pixels | Local pixels |
|---|---:|---:|
| [home__static.webp](mobile/home__static.webp) | 391 × 14699 | 390 × 14699 |
| [fences--pool-glass.webp](mobile/fences--pool-glass.webp) | 418 × 12496 | 390 × 12840 |
| [fences--security.webp](mobile/fences--security.webp) | 390 × 12325 | 390 × 12375 |
| [fr.png](mobile/fr.png) | 390 × 31095 | 390 × 31086 |
| [fr__static.webp](mobile/fr__static.webp) | 391 × 14941 | 390 × 14941 |
| [fr--clotures--jardin.webp](mobile/fr--clotures--jardin.webp) | 390 × 12992 | 390 × 13042 |
| [fr--clotures--maille-de-chaine.webp](mobile/fr--clotures--maille-de-chaine.webp) | 390 × 13737 | 390 × 13811 |
| [fr--clotures--perches-fendues.webp](mobile/fr--clotures--perches-fendues.webp) | 398 × 12375 | 390 × 12618 |
| [fr--clotures--securite.webp](mobile/fr--clotures--securite.webp) | 423 × 12055 | 390 × 12515 |
| [fr--location.webp](mobile/fr--location.webp) | 390 × 9113 | 390 × 9162 |
| [fr--secteurs--municipal.webp](mobile/fr--secteurs--municipal.webp) | 390 × 9723 | 390 × 9753 |

## Repeat the visual checks

The site and gallery themselves run without these packages. Additional capture and verification used Node 24, Playwright 1.62.1, sharp 0.35.6 and installed Google Chrome. From the repository root, build the site and run the loopback server following the restore guide. In a second shell, supply the optional dependencies outside the repository and choose fresh output paths.

```sh
DEPS="$(mktemp -d)"
npm install --prefix "$DEPS" playwright@1.62.1 sharp@0.35.6
export NODE_PATH="$DEPS/node_modules"
mkdir -p recovery-checks
node tools/visual.cjs compare http://127.0.0.1:8877 recovery-checks/visual
node tools/visual-breakpoints.cjs http://127.0.0.1:8877 recovery-checks/layouts.json
```

The comparator automatically uses the original PNGs if they are present under `private/original-screens/`. An alternative folder may be set in `ORIGINAL_SCREENS`. A clone without the private images still checks the exact original PNG hashes. For pixel statistics against the public WebP files it encodes local renders with the same WebP settings first. Each result identifies the comparison format. Missing captures, blocked network attempts or rendering errors cause a nonzero exit. Set `EXACT=1` to also fail on any pixel or dimension difference. Changed PNGs are written to the test folder. Both commands accept an optional final JSON file of selected route strings. For the summary and the combined results, run the following after a full pass. Append further pairs of reports only when retesting a subset of complete routes.

```sh
node tools/visual-report.cjs recovery-checks/summary recovery-checks/visual/comparison.json recovery-checks/layouts.json
```

Run `node tools/gallery-check.cjs` to check the image links, hashes and interactive controls at both widths. To regenerate the thumbnail gallery in a disposable copy, use `node tools/gallery.cjs reference`. To make a new live capture only while the original service exists, keep the archived files and the new files separate.

```sh
node tools/visual.cjs capture https://fenced.ca recovery-checks/new-session
node tools/visual-index.cjs recovery-checks/gallery recovery-checks/originals recovery-checks/new-session
node tools/gallery.cjs recovery-checks/gallery
```
