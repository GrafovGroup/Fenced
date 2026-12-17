# Fenced.ca controls, quote delivery and services

**The local copy validates examples and never delivers a lead.** No quote was submitted to production. The server, delivery inbox, data store and response body could not be verified from the public website. Replacing and testing the lead workflow is essential before a cutover.

## What visitors can do

| Surface | Behaviour recovered from the public site | Local implementation |
| --- | --- | --- |
| Header | Four dropdowns group materials, industries, cities and resources. Pointer hover and a separate disclosure button open a group. Escape restores button focus. Moving focus or pressing outside resets the expanded state. | Original HTML and styles plus a small event controller. The CSS hover state remains while the pointer is over a group. |
| Mobile | At 1024 CSS pixels and below the hamburger opens a scrollable, full-screen dialog with all four lists, primary links, phone, quote and language choices. The underlying page stops scrolling. A close button or Escape dismisses it. Mobile quick actions remain available in the normal page layout. | Two language-specific copies of the rendered drawer, with the alternate URL supplied by the current page. The language and hamburger hit areas are separated. |
| Language | English is rooted at `/` and French at `/fr`. Many live switch links substitute the directory while retaining a slug from the wrong language. | Switches use the declared alternate path. The [link change list](../project/link-changes.json) records both original and local values. Switching languages opens the other document without form state, a query or a fragment. |
| Home | A glow tracks a fine pointer. Nine sequential split-fence animations lead to a grid of all nine materials, followed by testimonials and the closing quote button. | Native scrolling, sticky sections, extracted SVG artwork, progress-based transforms, and a static reduced-motion presentation. See [motion details](#homepage-motion). |
| Quote shortcut | Supply or rental is toggled independently of navigation. Choosing the other replaces the selection. Clicking again clears it. Continue opens the translated quote path with the chosen `service`. The separate hero and bottom quote buttons open the plain form. | Both states, query strings, styling and accessible pressed state are implemented. |
| Material, service and guide pages | Breadcrumbs, in-page section jumps, static tables, related locations and category links. Native FAQ disclosures use `details` and `summary`. Some groups share `name="faq"` for mutually exclusive opening. | Preserved links, native controls, table scrolling and responsive column rules. Comparison tables originally hide columns after the first two on phones. All cells remain in the source and exports. |
| Rental and contact | The rental pages link to the main quote page. Contact, sticky action bar and footer use ordinary phone, email and quote links. | Calls and emails require deliberately following a link and may open another application. No call or message was sent. |
| Site search, filtering and cost estimation | No active search box, filter controls, cart, checkout or live calculation widget appeared in the captured pages. The cost estimator is a written guide. Sample `q` queries returned homepage content. | The [offline inventory](../content/index.html) provides separate search for the archive. No unobserved production feature was added. |

The [original menu code](../site/_next/static/chunks/3944-70ce1fa6b4d1ede4.js), [homepage code](../site/_next/static/chunks/4080-358b921da850a9f4.js), [application data](../site/_next/static/chunks/2133-d2437ccc01e03e5b.js) and [quote client](../site/_next/static/chunks/9412-24518db64486bf39.js) are preserved as evidence. The build runs only the new [interface controller](../project/ui/interface.js).

## Homepage motion

The original uses a Lenis wheel smoother and GSAP ScrollTrigger. The reconstruction preserves the scroll distances and animation curves with native wheel and touch scrolling. The wheel easing and exact animation timing can feel different.

* The [nine live illustrations](../project/ui/illustrations/) were read from the browser after scrolling each homepage. Each artwork was byte-identical after DOM serialization across both fence halves, its matching grid cell and both languages. The build inserts the same image three times in each homepage, in the same order as the live site. Server HTML alone contained empty containers for these illustrations.
* Each pin occupies a full scene height plus a scroll interval. At widths above 768 pixels, odd and even intervals are 160% and 120% of viewport height. Smaller screens use 210% and 160%. The grid uses 180% or 240%. The normalized progress of each interval drives a cubic ease-out from a 35% split, an opacity change, a central spark and the text reveal. Assembly ends at 45% of the interval on desktop and 42% on mobile. The wood illustration pivots and others lift and fade near the end.
* Reduced motion removes the pins, spark and pointer effect. Production left the final grid and copy transparent in this mode. The local stylesheet makes both visible so this content remains readable. The static SVG markup loads immediately instead of waiting for the original IntersectionObserver threshold.

## Quote form contract

The live routes are [English](../site/quote/index.html) and [French](../site/fr/soumission/index.html). Use the local preview to interact with them. The saved HTML is evidence and still references live scripts. The [field labels, bilingual choices and original response copy](../content/browser/calls-to-action.json) are directly reusable.

Each language has the same 11 visible fields, including one optional field. One visually hidden input is also present. Names and option values are shared across languages. The client uses `noValidate` and its own error messages. It checks trimmed values on blur for text, select and textarea controls, and checks all required fields on submit. It marks errors with `aria-invalid`, references a nearby alert, and focuses the first invalid control. The original form sends the entered strings, including leading and trailing spaces, apart from the phone normalization described below.

| Field | HTML type | Browser rule or option values |
| --- | --- | --- |
| `website` | Offscreen text, hidden from accessibility tree, autocomplete off | Included in form data, normally empty. Apparent spam trap. Server behaviour unknown. |
| `name` | Text | Required. Browser autocomplete for name. |
| `email` | Email | Required. One @ with nonempty parts, a dot in the part after @ and at least one following character. No spaces. |
| `phone` | Telephone | Required. See normalization below. |
| `company` | Text | Optional, organization autocomplete. |
| `city` | Text | Required. No client list restriction. |
| `postalCode` | Text | Required. No format check observed. |
| `material` | Select | Required. Starts with an empty option and has 20 category values. |
| `service` | Radio group | Required. `supply`, `rental`, `installation`, `not-sure`. The same four values work as `?service=` presets. Other query values are ignored. |
| `projectSize` | Select | Required. `under-50ft`, `50-200ft`, `200-1000ft`, `over-1000ft`. |
| `timeline` | Radio group | Required. `urgent`, `month`, `season`, `planning`. |
| `details` | Four-row textarea | Required. At least ten JavaScript string units after trimming. No file input appears. |

Material values in display order are `chain-link`, `wood`, `vinyl`, `aluminum`, `wrought-iron`, `steel`, `privacy`, `picket`, `split-rail`, `pool-glass`, `temporary`, `security`, `farm`, `dog`, `electric`, `garden`, `gabion`, `snow`, `silt`, and `driveway-gates`. French labels use the same values.

The phone normalizer keeps digits and plus signs for the initial test. A leading plus accepts 8–15 digits. Domestic numbers with 10 digits gain the +1 prefix. Eleven digits starting with 1 gain a plus. Other nonempty digit counts fail. **The published client accepts a nonblank string containing no digits**, because its normalizer returns an empty string and validation rejects only null. This edge case is preserved in the local simulation for parity. Validate on the replacement server and correct the client before accepting traffic.

### Outgoing request inferred from public JavaScript

The client calls `POST /api/quote` with `Content-Type: application/json`. It flattens `FormData`, adds `locale` (`en` or `fr`) and `page` (`/quote` or `/fr/soumission` without the query), then attaches attribution. The following is an illustrative payload with synthetic values. It was never sent.

```json
{
  "website": "",
  "name": "Example User",
  "email": "test@example.invalid",
  "phone": "+14165550123",
  "company": "",
  "city": "Toronto",
  "postalCode": "M5V 2T6",
  "material": "temporary",
  "service": "rental",
  "projectSize": "50-200ft",
  "timeline": "planning",
  "details": "Local example only.",
  "locale": "en",
  "page": "/quote",
  "attribution": {
    "referrer": null,
    "landing_page": "/quote?service=rental",
    "utm": null
  }
}
```

The original client disables the button while sending. It treats a successful HTTP status as success without consuming a response payload. The form is replaced with a localized thank-you panel, scrolled into view and focused. A network exception or non-success HTTP status displays a localized retry and email message. The client code does not establish how any request is stored, checked for spam, routed to staff, deduplicated or acknowledged by email.

The preview retains validation, resets the form after a valid example and shows a clearly labelled offline status panel. No contact data is sent to a server, written by the controller to browser storage or echoed in the URL. It uses `method="dialog"` as a fallback, prevents submission, and applies `connect-src 'none'` and `form-action 'none'` in the document policy. Browser autofill may still be offered. Use synthetic examples only. The preview does not simulate a delivery failure, a real waiting period or a successful sale.

### Rental configuration found in a script

The browser data includes a separate `rentalQuoteForm` definition. It lists required name, email, phone, company, project type, linear feet, start date, duration and postal code plus optional NET-30 interest. The configuration includes four project types and three duration choices. Neither `/rental` nor `/fr/location` rendered that form. The captured rental pages point to the main form. Retain this configuration for future review. No separate rental submission endpoint was evidenced.

## Attribution and integrations

* The [layout client](../site/_next/static/chunks/app/layout-ed805af1676d55aa.js) stores an attribution object under `lh_attr` in local storage. It takes an external referrer, or null, plus the entry path and query, each clipped to 2,000 characters. Its nullable campaign object accepts [nine keys](../content/browser/attribution-keys.json), each truncated to 500 characters. It keeps an existing attributed visit and can replace an unattributed entry with one containing referrer or campaign data. On storage failure the quote client can reconstruct current attribution. The preview disables this collection.
* The page includes [xp.js](../archive/external/app.wtf.ca/98b25beb23d5914da6d86870.js) from app.wtf.ca with the site identifier `fenced`. The script can set a one-year `xp_vid` cookie, keep experiment state in browser storage, report a visit, assign variants, change the DOM and report clicks, scrolling, leads and errors. Its public code references `/api/visit`, `/api/xp/assign` and `/api/xp/event` on that service. No assignment, dashboard access or historical experiment data was recovered. Screenshots and the reconstruction represent the baseline design.
* [hm.js](../archive/external/app.wtf.ca/c84643d7fd7c9820d88bfa82.js) with the same project identifier supports heatmaps, event batches and sampled session replay. It references [hm-record.js](../archive/external/app.wtf.ca/cadf2c680a068aa30edc323d.js), session storage and `/api/hm/sessions/start`, `/api/hm/sessions/end`, `/api/hm/events/batch` and `/api/hm/rr/batch`. This describes possible behaviour in the script. Actual project settings and events are unknown. Both tracking integrations are omitted from the reconstruction.
* Google Fonts originally supplied Archivo Narrow, IBM Plex Mono and Inter. The preview includes local CSS, 28 WOFF2 files and their [licenses](../project/assets/fonts/). The app manifest, favicon and social metadata are preserved. The two missing PNG manifest icons are replaced locally with the captured scalable site icon. Original canonical, social, alternate and schema URLs remain as metadata. They are not runtime fetches. Search verification metadata proves neither ownership nor access to any account.

## Before accepting real inquiries

1. Obtain private exports of leads, quote history, attachments, consent records and outstanding cases. Confirm where the current staff actually receive and manage leads. The published `quote@fenced.ca` address is a contact link. Its presence cannot identify the API recipient, sender account or mail provider.
2. Confirm quote and rental owners, languages, support hours and promised turnaround. Browser data lists 24 hours for general requests and four business hours for rentals. Phone hours in the homepage closing block differ from the configuration and `llms.txt`.
3. Implement an isolated replacement backend. Check all fields and allowed values on the server. Plan rate limits, anti-spam measures, deduplication, privacy controls, storage, retry behaviour, error logging without message contents, and a monitored delivery route. Keep provider credentials in a private secret store. Configure authenticated mail, a verified sender, safe reply handling and any required CRM destinations.
4. Connect a staging copy of the frontend to the replacement. Replace the offline success handler, adjust the preview-only request policy narrowly, and test success, failure, duplicate and retry cases with approved test recipients. Confirm actual receipt and retention in both languages, including rental leads. Never use the preview's simulated confirmation as evidence of delivery.
5. Decide separately whether to restore measurements and experiments. Recover project access and historical data, review privacy and consent requirements, and validate masking before enabling any tracking. Keep domain, DNS and mail services working through migration.
