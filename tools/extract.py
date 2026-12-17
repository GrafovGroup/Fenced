#!/usr/bin/env python3
"""Create editorial exports and migration audit from saved HTTP responses.
Run from the repo root with Python 3.9+ and lxml. Never runs archived JavaScript.
"""

import argparse
import csv
import hashlib
import html
import io
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict, deque
from pathlib import Path
from urllib.parse import parse_qs, unquote, urldefrag, urljoin, urlsplit

from lxml import html as dom

ROOT = "https://fenced.ca"
LANGS = ("en", "fr")
SECTIONS = {
    "fences": "product",
    "clotures": "product",
    "cities": "city",
    "villes": "city",
    "industries": "industry",
    "secteurs": "industry",
    "by-province": "region",
    "par-province": "region",
    "blog": "article",
    "blogue": "article",
    "guides": "guide",
    "conseils": "guide",
}
SINGLES = {
    "quote": "quote",
    "soumission": "quote",
    "location": "rental",
    "rental": "rental",
    "about": "about",
    "a-propos": "about",
    "faq": "faq",
    "privacy": "privacy",
    "confidentialite": "privacy",
    "terms": "terms",
    "conditions": "terms",
    "contact": "contact",
    "nous-joindre": "contact",
}
INTENT = {
    "home": "National fence supplier and services",
    "product": "Compare material, specifications, cost and installation",
    "service": "Request this material for supply, installation or hire",
    "industry": "Choose a solution by application or industry",
    "region": "Review regional coverage and regulations",
    "city": "Plan a local project using climate, permits and rates",
    "city-topic": "Find a local product or service",
    "article": "Research an editorial topic",
    "guide": "Compare costs, methods, materials or regulations",
    "rental": "Review temporary fencing hire and terms",
    "about": "Identify the supplier",
    "contact": "Reach the company",
    "quote": "Request project pricing",
    "faq": "Resolve a buying or project question",
    "terms": "Review terms",
    "privacy": "Review data practices",
}


def topic(path):
    segments = [s for s in path.split("/") if s]
    if segments and segments[0] == "fr":
        segments = segments[1:]
    if not segments:
        return "home"
    group = SECTIONS.get(segments[0])
    if len(segments) == 1:
        return group + "-directory" if group else SINGLES.get(segments[0], "other")
    if group == "product" and len(segments) == 3:
        return "service"
    return group or "city-topic"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def read(row):
    p = Path(row["file"])
    assert not p.is_absolute() and ".." not in p.parts
    raw = p.read_bytes()
    assert sha(raw) == row["sha256"] and len(raw) == row["size"], p
    return raw.decode("utf8")


class Output:
    def __init__(self, folder, check):
        self.folder, self.check = folder, check
        self.inventory = {}

    def write(self, filename, text):
        assert filename.startswith(("content/", "seo/")) and ".." not in Path(filename).parts
        assert filename not in self.inventory
        data = text.encode("utf8")
        f = self.folder / filename
        if self.check:
            if f.read_bytes() != data:
                raise ValueError(f"Export has changed at {filename}")
        else:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
        assert len(data) < 95000000, filename
        self.inventory[filename] = {"size": len(data), "sha256": sha(data)}

    def json(self, filename, data):
        self.write(filename, json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    def csv(self, filename, rows, fields=None):
        data = io.StringIO(newline="")
        w = csv.DictWriter(data, fieldnames=fields or list(rows[0]), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: compact(v) if isinstance(v, (dict, list)) else v for k, v in r.items()})
        self.write(filename, data.getvalue())


def norm(s):
    return " ".join(s.split())


def chars(s):
    return "".join(s.split())


def address(url):
    if not url:
        return ""
    u = urlsplit(url)
    return u._replace(path=u.path or "/").geturl()


def source_url(url):
    return urlsplit(url)._replace(query="", fragment="").geturl()


def classes(el):
    return el.get("class", "").split()


SEP = set(
    "p li ol ul h1 h2 h3 h4 h5 h6 div section article nav aside header footer main "
    "button form select label option br table tr th td blockquote dt dd details summary".split()
)
GROUPS = set("p li h1 h2 h3 h4 h5 h6 label summary td th button option dt dd figcaption".split())


def words(el):
    def emit(e):
        if isinstance(e.tag, str):
            yield e.text or ""
            for c in e:
                if c.tag in SEP:
                    yield " "
                yield from emit(c)
                if c.tag in SEP:
                    yield " "
                yield c.tail or ""

    return norm("".join(emit(el)))


def area(e):
    for node in [e, *e.iterancestors()]:
        c = classes(node)
        if "site-header" in c:
            return "navigation"
        if "site-footer" in c:
            return "footer"
        if "mobile-sticky-cta" in c:
            return "mobile"
        if node.get("id") == "main":
            return "main"
    return "other"


def chunks(el, region="other", section=None):
    if not isinstance(el.tag, str):
        return
    if el.tag in ("header", "footer", "main") or "mobile-sticky-cta" in classes(el):
        region = area(el)
    if el.tag == "section" or (el.tag == "header" and region == "main"):
        section = el
    one = (
        el.tag in GROUPS
        or (el.tag == "span" and not any(c.tag in SEP for c in el.iterdescendants()))
        or (el.tag == "a" and not any(c.tag in SEP for c in el.iterdescendants()))
    )
    if one:
        value = words(el)
        if value:
            yield region, section, el.tag, value
        return
    if norm(el.text or ""):
        yield region, section, el.tag, norm(el.text)
    for child in el:
        yield from chunks(child, region, section)
        if norm(child.tail or ""):
            yield region, section, el.tag, norm(child.tail)


def flat_jsonld(blocks):
    return [x for b in blocks for x in (b if isinstance(b, list) else [b])]


def schema_nodes(node):
    if isinstance(node, list):
        for item in node:
            yield from schema_nodes(item)
    if isinstance(node, dict):
        if "@type" in node:
            yield node
        for item in node.values():
            yield from schema_nodes(item)


def tables(doc):
    for t in doc.xpath('//table|//*[@role="table" or @class="cmp-table" or @class="trust-grid"]'):
        if t.tag == "table":
            kind = "table"
            rows = [[words(x) for x in tr.xpath("./th|./td")] for tr in t.xpath(".//tr")]
        else:
            kind = t.get("class")
            rows = [
                [words(x) for x in tr if isinstance(x.tag, str)] for tr in t if isinstance(tr.tag, str)
            ]
        yield {"kind": kind, "class": t.get("class", ""), "label": t.get("aria-label", ""), "rows": rows}


def parse(r):
    url = r["url"]
    path = urlsplit(url).path
    lang = r["language"]
    kind = topic(path)
    doc = dom.fromstring(read(r))
    links = [dict(e.attrib) for e in doc.iter("link")]
    canonicals = [e["href"] for e in links if e.get("rel") == "canonical"]
    alt = {e["hreflang"]: e["href"] for e in links if "hreflang" in e}
    meta = [dict(e.attrib) for e in doc.iter("meta")]
    tags = {m.get("name", m.get("property", "")): m["content"] for m in meta if "content" in m}
    ld = [json.loads(e.text) for e in doc.xpath('//script[@type="application/ld+json"]')]
    schema = flat_jsonld(ld)
    heads = [
        {"level": int(e.tag[1]), "text": words(e), "area": area(e)}
        for e in doc.iter("h1", "h2", "h3", "h4", "h5", "h6")
    ]
    seo = dict(
        title=doc.xpath("//title")[0].text_content(),
        htmlLang=doc.get("lang"),
        xRobotsTag=r["headers"].get("x-robots-tag", ""),
        meta=meta,
        canonical=canonicals,
        alternates=alt,
        linkTags=links,
        scripts=doc.xpath("//script/@src"),
        headings=heads,
        jsonLD=ld,
    )
    assert not doc.xpath("//*[@itemscope or @itemprop or @typeof or @vocab]"), url
    for e in doc.xpath("//script|//style|//title"):
        e.drop_tree()
    body = doc.find("body")
    anchors = [
        {
            "area": area(e),
            "href": e.get("href"),
            "text": words(e),
            **{k: e.get(k) for k in ("rel", "title", "aria-label", "target") if k in e.attrib},
        }
        for e in doc.xpath("//a[@href]")
    ]
    media = [
        dict(tag=e.tag, attrs=dict(e.attrib))
        for e in doc.iter("img", "video", "audio", "source", "iframe", "object")
    ]
    controls = [
        {
            "kind": e.tag,
            "text": words(e),
            "area": area(e),
            "attrs": {k: v for k, v in e.attrib.items() if k not in ("class", "style")},
        }
        for e in doc.iter("form", "select", "input", "textarea", "button", "label", "option", "legend")
    ]
    access = [
        {
            **{"tag": e.tag},
            **{k: v for k, v in e.attrib.items() if k in ("title", "aria-label", "placeholder", "alt")},
        }
        for e in doc.xpath("//*[@aria-label or @title or @placeholder or @alt]")
    ]
    groups = []
    previous = None
    for region, section, tag, value in chunks(body):
        if not groups or groups[-1]["area"] != region or previous is not section:
            label = (
                (
                    section.get("id")
                    or section.get("data-screen-label")
                    or section.get("class", "").strip()
                )
                if section is not None
                else ""
            )
            groups.append(dict(area=region, section=label, blocks=[]))
            previous = section
        groups[-1]["blocks"].append([tag, value])
    assert chars("".join(v for g in groups for _, v in g["blocks"])) == chars(body.text_content()), url
    main = [v for g in groups if g["area"] == "main" for _, v in g["blocks"]]
    faq = []
    for e in doc.xpath("//details"):
        (summary,) = e.xpath("./summary")
        q = words(summary).rstrip("+").strip()
        a = " ".join(words(x) for x in e if x.tag != "summary")
        faq.append(dict(question=q, answer=a, expanded="open" in e.attrib))
    structured = [
        dict(question=q["name"], answer=q["acceptedAnswer"]["text"])
        for s in schema
        if s["@type"] == "FAQPage"
        for q in s["mainEntity"]
    ]
    testimonials = []
    for e in doc.xpath('//article[@class="tm-card"]'):
        item = {
            k: words(e.xpath(f'.//*[contains(@class,"tm-{k}")]')[0])
            for k in ("city", "quote", "name", "role")
        }
        item["rating"] = e.xpath('.//*[@class="tm-stars"]/@aria-label')[0]
        testimonials.append(item)
    content = dict(
        url=url,
        path=path,
        lang=lang,
        template=kind,
        original=r["file"],
        originalSHA256=r["sha256"],
        seo=seo,
        sections=groups,
        links=anchors,
        media=media,
        controls=controls,
        accessibility=access,
        tables=list(tables(doc)),
        faq=faq,
        structuredFAQ=structured,
        testimonials=testimonials,
        keyPoints=[words(e) for e in doc.xpath('//blockquote[@class="keytakeaways"]//li')],
    )
    h1 = [h["text"] for h in heads if h["level"] == 1]
    row = dict(
        url=url,
        path=path,
        lang=lang,
        template=kind,
        title=seo["title"],
        description=tags.get("description", ""),
        h1=" | ".join(h1),
        h1Count=len(h1),
        robots=tags.get("robots", ""),
        googlebot=tags.get("googlebot", ""),
        xRobotsTag=seo["xRobotsTag"],
        htmlLang=seo["htmlLang"],
        canonical=next(iter(canonicals), ""),
        canonicalTags=len(canonicals),
        enCA=alt.get("en-CA", ""),
        frCA=alt.get("fr-CA", ""),
        xDefault=alt.get("x-default", ""),
        switchHTML=next(
            (a["href"] for a in anchors if a["area"] == "navigation" and a["text"] in ("EN", "FR")), ""
        ),
        headings=len(heads),
        anchors=len(anchors),
        images=len(media),
        tables=len(content["tables"]),
        visibleFAQ=len(faq),
        schemaFAQ=len(structured),
        jsonLD=len(ld),
        types=[s["@type"] for s in schema],
        mainTextSHA256=sha("\n".join(main).encode()),
        originalSHA256=r["sha256"],
        original=r["file"],
    )
    for k, v in tags.items():
        if k.startswith(("og:", "twitter:")) or k == "keywords":
            row[k] = v
    return content, row, doc.xpath("//@id|//a/@name")


def basename(p):
    path = p["path"][3:] if p["lang"] == "fr" else p["path"]
    stem = path.strip("/") or "home"
    assert re.fullmatch(r"[a-zA-Z0-9_%./-]+", stem) and ".." not in stem, stem
    if urlsplit(p["url"]).query:
        stem += "--" + sha(p["url"].encode())[:12]
    return "content/" + p["lang"] + "/pages/" + stem


def markdown(p):
    lines = [
        "[Source](" + p["url"] + ") · " + p["lang"] + " · " + p["template"],
        html.escape(p["seo"]["title"], quote=False),
    ]
    for g in p["sections"]:
        if g["area"] != "main":
            continue
        lines.append("---")
        for tag, raw in g["blocks"]:
            v = html.escape(raw, quote=False)
            if re.fullmatch("h[1-6]", tag):
                v = "#" * int(tag[1]) + " " + v
            elif tag == "li":
                v = "- " + v
            elif tag in ("label", "summary", "th"):
                v = "**" + v.replace("*", "&#42;") + "**"
            elif v in ("-", "*", "+"):
                v = "\\" + v
            lines.append(v)
    return "\n\n".join(lines) + "\n"


JS_TOKEN = re.compile(r""""(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|[A-Za-z_$][\w$]*(?=:)|[][{}]""")
ESCAPE = re.compile(r"""\\(x[0-9a-fA-F]{2}|u[0-9a-fA-F]{4}|[\\'"bfnrt/])""")


def js_string(quoted):
    def expand(m):
        e = m[1]
        if e.startswith(("u", "x")):
            return chr(int(e[1:], 16))
        return {"n": "\n", "r": "\r", "t": "\t", "b": "\b", "f": "\f"}.get(e, e)

    assert "\\" not in ESCAPE.sub("", quoted[1:-1])
    return ESCAPE.sub(expand, quoted[1:-1])


def literal(src, start):
    """Read only this bundle's strings, numbers, arrays and plain object literals."""
    parts, depth, cursor = [], 0, start
    for match in JS_TOKEN.finditer(src, start):
        parts.append(src[cursor : match.start()])
        item = match.group()
        if item in ("[", "{"):
            depth += 1
        elif item in ("]", "}"):
            depth -= 1
        elif item[0] in ("'", '"'):
            item = json.dumps(js_string(item))
        else:
            item = json.dumps(item)
        parts.append(item)
        cursor = match.end()
        if not depth:
            return json.loads("".join(parts)), cursor
    raise ValueError(start)


def bundled(out, records):
    data, origins = {}, {}
    for r in records.values():
        if (
            not r["url"].startswith(ROOT + "/_next/static/chunks/")
            or r["kind"] != "asset"
            or not r["url"].endswith(".js")
        ):
            continue
        src = read(r)

        def keep(name, value, start, end):
            origins.setdefault(name, []).append(
                {
                    "url": r["url"],
                    "file": r["file"],
                    "sourceSHA256": r["sha256"],
                    "startCharacter": start,
                    "endCharacterExclusive": end,
                    "literalSHA256": sha(src[start:end].encode()),
                }
            )
            if name in data:
                assert value == data[name], name
                return
            data[name] = value
            out.json("content/browser/" + name + ".json", value)

        if '{"domain":"fenced.ca"' in src:
            names = [
                "site",
                "products",
                "industries",
                "cities",
                "calls-to-action",
                "en/strings",
                "fr/strings",
            ]
            matches = list(re.finditer(r"""JSON\.parse\(('(?:[^'\\]|\\.)*')\)""", src))
            assert len(names) == len(matches)
            for name, m in zip(names, matches):
                keep(name, json.loads(js_string(m[1])), m.start(), m.end())
        for name, anchor in [
            ("testimonials", '[{name:"Daniel Rousseau"'),
            ("featured-testimonials", '["Daniel Rousseau",'),
            ("hero-scenes", '[{id:"chain-link",route:'),
            ("hero-shortcuts", '[{slug:"chain-link",slugFr:'),
            ("map-pins", '[{id:"BC",left:'),
            ("trust-logos", '["Stelco","Algoma"'),
            ("en/promises", '[["Quote in 24h",'),
            ("fr/promises", '[["Devis en 24 h",'),
            ("featured-cities", '["toronto","montreal"'),
            ("featured-materials", '["chain-link","wood"'),
            ("featured-industries", '["residential","commercial"'),
            ("hero-services", '[{value:"supply"'),
            ("service-choices", '["supply","rental","installation","not-sure"]'),
            ("attribution-keys", '["utm_source","utm_medium"'),
        ]:
            start = src.find(anchor)
            if start >= 0:
                result, end = literal(src, start)
                keep(name, result, start, end)
    assert len(data) == 21 and (len(data["products"]), len(data["industries"]), len(data["cities"])) == (
        20,
        8,
        48,
    )
    out.json("content/browser/sources.json", origins)
    return data


def column_union(rows):
    return list(dict.fromkeys(k for row in rows for k in row))


def catalogue(out, data, pages):
    terms = {}
    for name, sections in [
        ("products", ("fences", "fr/clotures")),
        ("industries", ("industries", "fr/secteurs")),
        ("cities", ("cities", "fr/villes")),
    ]:
        for lang, prefix in zip(LANGS, sections):
            enriched = []
            suffix, other = ("En", "Fr") if lang == "en" else ("Fr", "En")
            for d in data[name]:
                slug = d.get("slugFr", d["slug"]) if lang == "fr" else d["slug"]
                url = f"{ROOT}/{prefix}/{slug}"
                assert url in pages
                rec = {"url": url, "lang": lang, "id": d["slug"], "localSlug": slug}
                for key, value in d.items():
                    if key in ("slug", "slugFr") or key.endswith(other):
                        continue
                    if key.endswith(suffix):
                        key = key[:-2]
                    rec[key] = value
                enriched.append(rec)
                terms[url] = rec.get("headTerms", rec.get("intent", ""))
            out.json(f"content/{lang}/{name}.json", enriched)
            out.csv(f"content/{lang}/{name}.csv", enriched, column_union(enriched))
    for lang, key in (("en", "En"), ("fr", "Fr")):
        testimonials = [
            {
                "url": ROOT + ("/" if lang == "en" else "/fr"),
                "lang": lang,
                "name": t["name"],
                "role": t["role"],
                "company": t["company"],
                "city": t["city" + key],
                "rating": t["rating"],
                "quote": t["text" + key],
                "featured": t["name"] in data["featured-testimonials"],
            }
            for t in data["testimonials"]
        ]
        for t in testimonials:
            on_page = [e for e in pages[t["url"]]["testimonials"] if e["name"] == t["name"]]
            assert bool(on_page) == t["featured"]
            if on_page:
                assert norm(t["quote"]) in on_page[0]["quote"]
        out.csv(f"content/{lang}/testimonials.csv", testimonials)
    return terms


def service_areas(out, pages, rows, browser):
    """Export canonical service scopes, lead times and regional coverage in both languages."""
    for lang in LANGS:
        services, regions = [], []
        for u, p in pages.items():
            row = rows[u]
            if p["lang"] != lang or not row["sitemap"]:
                continue
            sections = [g for g in p["sections"] if g["area"] == "main" and g["section"]]
            slug = p["path"].rsplit("/", 1)[-1]
            common = dict(url=u, lang=lang, heading=row["h1"], sourceRecord=row["json"])
            if p["template"] == "region":
                assert len(sections) >= 7 and "pricing" in sections[4]["section"]
                content = {
                    k: [text for _, text in g["blocks"]]
                    for k, g in zip(
                        (
                            "hero",
                            "engineering",
                            "poolRules",
                            "climate",
                            "permitsAndPricing",
                            "coverage",
                            "citiesServed",
                        ),
                        sections,
                    )
                }
                cities = [d["slug"] for d in browser["cities"] if d["provinceSlug"] == slug]
                regions.append(dict(**common, region=slug, cities=cities, **content))
            if p["template"] == "service":
                scope = {
                    g["section"].split("--")[-1]: g["blocks"]
                    for g in sections
                    if "msp-section--" in g["section"]
                }
                price = next(v for tag, v in scope["pricing"] if tag == "p")
                inclusion, lead = p["tables"]
                assert "lead" in lead["class"]
                services.append(
                    dict(
                        **common,
                        product=u.rsplit("/", 1)[0],
                        service=slug,
                        pricingBand=price,
                        purpose=[v for tag, v in scope["intent"] if tag == "p"],
                        scope=inclusion["rows"],
                        process=[v for tag, v in scope["process"]],
                        leadTimes=lead["rows"],
                    )
                )
        assert (
            len(services) == 40 and len(regions) == 13 and sum(len(r["cities"]) for r in regions) == 48
        )
        for name, entries in [("material-services", services), ("regions", regions)]:
            out.json(f"content/{lang}/{name}.json", entries)
            out.csv(f"content/{lang}/{name}.csv", entries)


def export_business(out, pages, rows):
    exports = defaultdict(list)
    schema_counts = Counter()
    for url, p in pages.items():
        row = rows[url]
        base = dict(url=url, lang=p["lang"], template=p["template"], sitemap=row["sitemap"])
        kind = p["template"]

        def add(group, **fields):
            exports[group].append({**base, **fields})

        for n, h in enumerate(p["seo"]["headings"], 1):
            add("seo/headings", position=n, **h)
        for n, record in enumerate(p["media"], 1):
            attrs = record["attrs"]
            src = attrs.get("src", "")
            source = parse_qs(urlsplit(src).query).get("url", [src])[0]
            add(
                "content/media",
                position=n,
                tag=record["tag"],
                source=source,
                alt=attrs.get("alt", ""),
                attrs=attrs,
            )
        for n, t in enumerate(p["tables"], 1):
            for i, values in enumerate(t["rows"], 1):
                add("content/tables", table=n, kind=t["kind"], label=t["label"], row=i, cells=values)
                if t["kind"] in ("spec-table", "trust-grid") and len(values) == 2:
                    add("content/specifications", table=n, row=i, label=values[0], value=values[1])
        for n, point in enumerate(p["keyPoints"], 1):
            add("content/key-points", position=n, claim=point)
        for n, g in enumerate(p["sections"], 1):
            if g["area"] == "main":
                for i, (tag, value) in enumerate(g["blocks"], 1):
                    if "$" in value or re.search(r"\bCAD\b", value):
                        add("content/prices", section=n, block=i, tag=tag, copy=value)
        for n, ld in enumerate(flat_jsonld(p["seo"]["jsonLD"]), 1):
            add(
                "seo/schema",
                position=n,
                type=ld["@type"],
                name=ld.get("name", ld.get("headline", "")),
                subject=ld.get("url", ""),
                record=row["json"],
            )
            schema_counts[ld["@type"]] += 1
            if ld["@type"] == "Service":
                add(
                    "content/services",
                    name=ld.get("name", ""),
                    description=ld.get("description", ""),
                    serviceType=ld.get("serviceType", ""),
                    category=ld.get("category", ""),
                    area=ld.get("areaServed", ""),
                    serviceURL=ld.get("url", ""),
                )
            if ld["@type"] == "Article":
                add(
                    "content/articles",
                    headline=ld.get("headline", ""),
                    description=ld.get("description", ""),
                    published=ld.get("datePublished", ""),
                    modified=ld.get("dateModified", ""),
                    author=ld.get("author", ""),
                    image=ld.get("image", ""),
                    copy=row["markdown"],
                )
        for node in schema_nodes(p["seo"]["jsonLD"]):
            if node["@type"] == "Offer":
                add(
                    "content/offers",
                    name=node.get("name", ""),
                    target=node.get("url", ""),
                    currency=node.get("priceCurrency", ""),
                    price=node.get("price", ""),
                    specification=node.get("priceSpecification", ""),
                    item=node.get("itemOffered", ""),
                )
        if kind in ("industry", "city", "region", "city-topic", "product", "service", "rental"):
            add(
                "content/catalogue",
                name=row["h1"],
                description=row["description"],
                canonical=row["canonical"],
                counterpart=row["counterpart"],
                copy=row["markdown"],
                record=row["json"],
            )
        if kind in ("home", "contact", "about", "quote", "rental"):
            add(
                "content/contact",
                title=row["title"],
                contactLinks=[a for a in p["links"] if a["href"].startswith(("tel:", "mailto:"))],
                copy=row["markdown"],
            )
        qa = p["faq"]
        schema_qa = p["structuredFAQ"]
        for i in range(max(len(qa), len(schema_qa))):
            q = qa[i] if i < len(qa) else {}
            s = schema_qa[i] if i < len(schema_qa) else {}
            result = (
                "schema only"
                if not q
                else (
                    "visible only"
                    if not s
                    else (
                        "matching"
                        if all(norm(q[k]) == norm(s[k]) for k in ("question", "answer"))
                        else "different"
                    )
                )
            )
            add(
                "content/questions",
                position=i + 1,
                question=q.get("question", ""),
                answer=q.get("answer", ""),
                expanded=q.get("expanded", ""),
                schemaQuestion=s.get("question", ""),
                schemaAnswer=s.get("answer", ""),
                comparison=result,
            )
    for filename, entries in exports.items():
        out.csv(filename + ".csv", entries)
    return dict(
        schemaTypes=schema_counts,
        faqComparisons=Counter(q["comparison"] for q in exports["content/questions"]),
        tables=Counter(t["kind"] for p in pages.values() for t in p["tables"]),
        csvRows={k + ".csv": len(v) for k, v in exports.items()},
    )


def distance(graph):
    seen = {ROOT + "/": 0, ROOT + "/fr": 0}
    q = deque(seen)
    while q:
        u = q.popleft()
        for v in graph[u]:
            if v not in seen:
                seen[v] = seen[u] + 1
                q.append(v)
    return seen


def audit(out, records, pages, rows, ids, sm, terms):
    incoming, graph = defaultdict(set), defaultdict(set)
    issues, links, external, pairs, aliases, targeting, fixes = [], [], [], [], [], [], {}
    repairs = {
        ROOT
        + "/fr/conseils/estimateur-prix-cloture-canada": ROOT
        + "/fr/conseils/estimateur-cout-cloture-canada",
        ROOT + "/fr/industries": ROOT + "/fr/secteurs",
        ROOT + "/installation": ROOT + "/fences",
        ROOT + "/fr/installation": ROOT + "/fr/clotures",
    }
    duplicates = {
        k: Counter(r[k] for r in rows.values() if r["sitemap"]) for k in ("title", "description", "h1")
    }
    for url, p in pages.items():

        def issue(reason, detail=""):
            issues.append(dict(url=url, issue=reason, detail=detail))

        r = rows[url]
        c = address(r["canonical"])
        en = address(r["enCA"])
        fr = address(r["frCA"])
        canonical = rows.get(c, {})
        self_link = en if r["lang"] == "en" else fr
        counterpart = fr if r["lang"] == "en" else en
        reciprocal = (
            all(
                v in rows and address(rows[v]["enCA"]) == en and address(rows[v]["frCA"]) == fr
                for v in [en, fr]
            )
            and c == self_link
        )
        switch = address(urljoin(url, r["switchHTML"]))
        switch_status = records.get(switch, {}).get("status")
        if switch != counterpart:
            issue("switch via alias" if switch_status == 200 else "broken language switch", switch)
            if switch_status != 200 and counterpart in pages:
                assert switch not in repairs or repairs[switch] == counterpart
                repairs[switch] = counterpart
        same_text = canonical.get("mainTextSHA256") == r["mainTextSHA256"]
        r.update(
            selfCanonical=url == c,
            canonicalMainMatch=same_text,
            counterpart=counterpart,
            reciprocal=reciprocal,
            switchHTTP=switch_status,
            switchDirect=switch == counterpart,
        )
        if c != url:
            aliases.append(
                dict(
                    url=url,
                    lang=r["lang"],
                    template=r["template"],
                    canonical=c,
                    sameMainText=same_text,
                    sameTitle=r["title"] == canonical.get("title"),
                    sameDescription=r["description"] == canonical.get("description"),
                    sameJSONLD=p["seo"]["jsonLD"] == pages.get(c, {}).get("seo", {}).get("jsonLD"),
                    sameLinks=p["links"] == pages.get(c, {}).get("links"),
                )
            )
        if r["canonicalTags"] != 1:
            issue("canonical tag count", p["seo"]["canonical"])
        if c not in pages or len(set(map(address, p["seo"]["canonical"]))) != 1:
            issue("canonical conflict", p["seo"]["canonical"])
        if c != url and not same_text:
            issue("alias text differs", c)
        if not reciprocal or address(r["xDefault"]) != en:
            issue("alternate mismatch", r["counterpart"])
        if r["sitemap"] and any(
            address(href) != address(p["seo"]["alternates"].get(k)) for k, href in sm[url].items()
        ):
            issue("sitemap alternate mismatch", sm[url])
        if r["htmlLang"] != r["lang"] + "-CA" or r["og:locale"] != r["lang"] + "_CA":
            issue("language mismatch", r["htmlLang"])
        for k in ("title", "description", "h1"):
            if not r[k] or (k == "h1" and r["h1Count"] != 1):
                issue("missing or nonunique " + k, r[k])
            if r["sitemap"] and duplicates[k][r[k]] > 1:
                issue("repeated " + k, r[k])
        if address(r["og:url"]) != c:
            issue("social URL differs from canonical", r["og:url"])
        for key in ("og:image", "twitter:image"):
            if records.get(r[key], {}).get("status") != 200:
                issue("missing " + key, r[key])
        published = p["faq"]
        machine = p["structuredFAQ"]
        missing = sum(not (q["question"] and q["answer"]) for q in machine)
        if missing:
            issue("empty FAQ structured entries", missing)
            if missing == len(machine) == len(published) and all(
                q["question"] and q["answer"] for q in published
            ):
                fixes[url] = {
                    "@context": "https://schema.org",
                    "@type": "FAQPage",
                    "mainEntity": [
                        {
                            "@type": "Question",
                            "name": q["question"],
                            "acceptedAnswer": {"@type": "Answer", "text": q["answer"]},
                        }
                        for q in published
                    ],
                }
        elif published and not machine:
            issue("FAQ copy without FAQPage", len(published))
        elif len(published) != len(machine) or any(
            norm(q[k]) != norm(s[k]) for q, s in zip(published, machine) for k in ("question", "answer")
        ):
            issue("FAQ copy differs", len(published))
        if any("labels.province" in b[1] for g in p["sections"] for b in g["blocks"]):
            issue("untranslated label", "labels.province")
        if (
            p["lang"] == "fr"
            and p["template"] == "service"
            and re.search(r"\b(supply|rental)\b", r["title"], re.I)
        ):
            issue("English service word in French title", r["title"])
        for position, a in enumerate(p["links"], 1):
            u, frag = urldefrag(urljoin(url, a["href"]))
            u = address(u)
            if urlsplit(u).hostname not in ("fenced.ca", "www.fenced.ca"):
                external.append(
                    dict(url=url, position=position, area=a["area"], href=a["href"], text=a["text"])
                )
                continue
            rec = records.get(u, {})
            target = source_url(rec.get("final_url", u))
            status = rec.get("final_status")
            matches = ids.get(target, []).count(unquote(frag)) if frag else None
            problem = ""
            if status != 200 or target not in pages:
                problem = "destination"
            elif frag and matches != 1:
                problem = "fragment"
            if problem:
                issue("anchor " + problem, a["href"])
            if target in pages and target != url and status == 200:
                incoming[target].add(url)
                graph[url].add(target)
            links.append(
                dict(
                    url=url,
                    position=position,
                    area=a["area"],
                    href=a["href"],
                    text=a["text"],
                    target=u,
                    status=rec.get("status"),
                    finalURL=rec.get("final_url"),
                    finalStatus=status,
                    fragment=frag,
                    fragmentMatches=matches,
                    issue=problem,
                )
            )
        kind = r["template"]
        material = c.rsplit("/", 1)[0] if kind == "service" else c
        targeting.append(
            dict(
                url=url,
                lang=r["lang"],
                template=kind,
                sitemap=r["sitemap"],
                pageHeading=r["h1"],
                title=r["title"],
                intent=INTENT.get(kind, "Browse " + kind.split("-")[0] + " options"),
                browserTermsOrIntent=terms.get(material, ""),
                canonical=c,
                answerCount=r["visibleFAQ"],
            )
        )
    broken = [{**l, "previewDestination": repairs.get(l["target"], "")} for l in links if l["issue"]]
    distances = distance(graph)
    for url, r in rows.items():
        r.update(
            referringPages=len(incoming[url]),
            outgoingPages=len(graph[url]),
            clickDepth=distances.get(url, ""),
        )
        if url not in incoming or not incoming[url]:
            issues.append(
                dict(url=url, issue="no inbound links", detail="No other captured page links here")
            )
        if url not in distances:
            issues.append(
                dict(url=url, issue="unreachable from homepages", detail="No captured HTML anchor path")
            )
        if r["lang"] == "en" and r["selfCanonical"]:
            fr = rows.get(r["counterpart"], {})
            pairs.append(
                dict(
                    english=url,
                    french=r["counterpart"],
                    template=r["template"],
                    reciprocal=r["reciprocal"],
                    sitemapPair=r["sitemap"] and fr.get("sitemap"),
                    englishH1=r["h1"],
                    frenchH1=fr.get("h1"),
                    switchToFrench=r["switchHTML"],
                    statusFR=r["switchHTTP"],
                    switchToEnglish=fr.get("switchHTML"),
                    statusEN=fr.get("switchHTTP"),
                    englishAliases=[a["url"] for a in aliases if a["canonical"] == url],
                    frenchAliases=[a["url"] for a in aliases if a["canonical"] == r["counterpart"]],
                )
            )
    out.csv("seo/links.csv", links)
    out.csv("seo/external.csv", external)
    out.csv("seo/broken-links.csv", broken)
    out.csv("seo/aliases.csv", aliases)
    out.csv("seo/language-pairs.csv", pairs)
    out.csv("seo/issues.csv", issues)
    out.csv("seo/targeting.csv", targeting)
    out.json("seo/proposed-faq.json", fixes)
    out.csv(
        "seo/unreachable.csv",
        [r for r in rows.values() if r["clickDepth"] == ""],
        column_union(rows.values()),
    )
    stats = dict(
        internalAnchors=len(links),
        externalAndContactAnchors=len(external),
        externalDestinations=sorted({e["href"] for e in external}),
        brokenAnchorOccurrences=len(broken),
        brokenAnchorTargets=len({l["target"] for l in broken}),
        fragmentLinks=sum(bool(l["fragment"]) for l in links),
        issueCounts=Counter(i["issue"] for i in issues),
        translationPairs=len(pairs),
        directSwitches=sum(r["switchDirect"] for r in rows.values()),
        aliasPaths=len(aliases),
        aliasesByTemplate=Counter(a["template"] for a in aliases),
        proposedFAQPages=len(fixes),
        proposedFAQEntries=sum(len(v["mainEntity"]) for v in fixes.values()),
        reachability=Counter(str(r["clickDepth"]) or "unreachable" for r in rows.values()),
    )
    return stats, repairs


def migration(out, records, pages, rows, repairs):
    plans = []
    queries = []
    for url, r in records.items():
        parts = urlsplit(url)
        kind = r["kind"]
        if parts.hostname not in ("fenced.ca", "www.fenced.ca") or kind == "asset":
            continue
        dest, action, note = url, "review", ""
        if url in rows:
            page = rows[url]
            if page["selfCanonical"]:
                action = "retain 200"
            else:
                action = "retain alias 200"
                note = "Only consider a permanent redirect after checking incoming links, content and analytics."
        elif kind == "query":
            p, row, _ = parse(r)
            base = rows[source_url(url)]
            params = parse_qs(parts.query, keep_blank_values=True)
            action = "preserve query"
            note = (
                "Client-side selection"
                if "service" in params
                else "SearchAction example, no separate search listing in HTML"
            )
            queries.append(
                dict(
                    url=url,
                    lang=r["language"],
                    params=params,
                    canonical=row["canonical"],
                    sameMainText=base["mainTextSHA256"] == row["mainTextSHA256"],
                    sameMetadata=pages[base["url"]]["seo"] == p["seo"],
                    sameControls=pages[base["url"]]["controls"] == p["controls"],
                    original=r["file"],
                    sha256=r["sha256"],
                    note=note,
                )
            )
            out.json("content/queries/" + sha(url.encode())[:16] + ".json", p)
        elif kind == "redirect":
            action = f"retain {r['status']}"
            dest = r["location"]
        elif kind in ("error", "soft404", "unavailable"):
            dest = repairs.get(url, "")
            if dest:
                action = "fix source links"
                note = (
                    "Proposed fallback only. Review installation copy and destination."
                    if parts.path.endswith("/installation")
                    else "Review for one-hop permanent redirect."
                )
            elif r["status"] == 404:
                action = "keep 404 unless evidence of replacement"
            else:
                action = "investigate"
        elif kind == "discovery":
            action = "retain and regenerate after change"
        plans.append(
            dict(
                url=url,
                kind=kind,
                http=r["status"],
                location=r.get("location"),
                finalURL=r.get("final_url"),
                finalHTTP=r.get("final_status"),
                canonical=rows.get(url, {}).get("canonical", ""),
                action=action,
                destination=dest,
                note=note,
            )
        )
    out.csv("seo/migration.csv", plans)
    out.csv("seo/queries.csv", queries)
    return dict(
        migrationRows=len(plans), migration=Counter(p["action"] for p in plans), queries=len(queries)
    )


def search(out, pages, rows, terms):
    index = []
    for url, p in pages.items():
        r = rows[url]
        copy = " ".join(v for g in p["sections"] for _, v in g["blocks"])
        extra = [
            r["description"],
            r["canonical"],
            terms.get(address(r["canonical"]), ""),
            p["structuredFAQ"],
        ]
        index.append(
            dict(
                path=p["path"],
                title=r["title"],
                description=r["description"],
                lang=p["lang"],
                kind=p["template"],
                alias=not r["selfCanonical"],
                unreachable=r["clickDepth"] == "",
                broken=r["switchHTTP"] != 200,
                copy=copy,
                extra=compact(extra),
                source=p["original"],
                pair=basename(pages[r["counterpart"]])[8:],
                base=basename(p)[8:],
            )
        )
    src = Path(__file__).with_name("extract-search.html").read_text(encoding="utf8")
    out.write("content/index.html", src.replace("__CATALOGUE__", compact(index).replace("<", "\\u003c")))


def error_templates(out, records):
    """Separate non-page HTML from successful addresses and index all 404s."""
    groups, table = {}, []
    for url, r in sorted(records.items()):
        if r["status"] != 404 or r["type"] != "text/html":
            continue
        src = read(r)
        doc = dom.fromstring(src)
        lang = doc.get("lang")
        for e in doc.xpath("//script|//style|//title"):
            e.drop_tree()
        copy = chars(doc.find("body").text_content())
        marker = (lang, copy)
        if marker not in groups:
            p, _, _ = parse({**r, "language": (lang or "und").split("-")[0]})
            p["template"] = "error"
            p["status"] = r["status"]
            if not copy:
                segments = []
                for e in dom.fromstring(src).xpath("//script/text()"):
                    m = re.fullmatch(r"self\.__next_f\.push\((\[.*\])\)", e, re.S)
                    if m:
                        val = json.loads(m[1])
                        if len(val) > 1 and val[0] == 1:
                            segments.append(val[1])
                data = "".join(segments)
                fields = [
                    "404",
                    "Page not found",
                    "That page doesn't exist. Try the materials index, cities list, or the quote form.",
                    "Back to home",
                ]
                p["embeddedErrorStrings"] = [v for v in fields if json.dumps(v) in data]
                assert "Page not found" in p["embeddedErrorStrings"]
            file = "content/errors/" + ("body-" + lang if lang else "streamed")
            groups[marker] = file + ".json"
            out.json(file + ".json", p)
            if copy:
                out.write(file + ".md", markdown(p))
        table.append(
            dict(
                url=url,
                htmlLang=lang,
                hasBodyText=bool(copy),
                example=groups[marker],
                original=r["file"],
                sha256=r["sha256"],
            )
        )
    out.csv("seo/not-found.csv", table)
    return {"errorTemplates": Counter(t["example"] for t in table)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--check", action="store_true", help="Regenerate in memory and byte-compare each file"
    )
    ap.add_argument("--out", type=Path, default=Path("."), help="Destination root for content/ and seo/")
    args = ap.parse_args()
    out = Output(args.out, args.check)
    records = {
        r["url"]: r for r in map(json.loads, Path("archive/responses.jsonl").read_text().splitlines())
    }
    sm = {}
    for e in ET.fromstring(read(records[ROOT + "/sitemap.xml"])).findall("{*}url"):
        url = e.findtext("{*}loc")
        assert url not in sm
        sm[url] = {a.attrib["hreflang"]: a.attrib["href"] for a in e.findall("{*}link")}
    pages, rows, ids = {}, {}, {}
    for url, r in sorted(records.items()):
        if r["kind"] != "page":
            continue
        p, row, ids[url] = parse(r)
        pages[url] = p
        stem = basename(p)
        row.update(sitemap=url in sm, json=stem + ".json", markdown=stem + ".md")
        rows[url] = row
        out.json(row["json"], p)
        out.write(row["markdown"], markdown(p))
    assert set(sm) <= set(pages)
    literals = bundled(out, records)
    terms = catalogue(out, literals, pages)
    stats, repairs = audit(out, records, pages, rows, ids, sm, terms)
    service_areas(out, pages, rows, literals)
    stats.update(export_business(out, pages, rows))
    stats.update(migration(out, records, pages, rows, repairs))
    stats.update(error_templates(out, records))
    search(out, pages, rows, terms)
    out.csv("content/pages.csv", list(rows.values()), column_union(rows.values()))
    summary = dict(
        pages=len(pages),
        languages=Counter(p["lang"] for p in pages.values()),
        sitemap=len(sm),
        templates=Counter(p["template"] for p in pages.values()),
        canonicalTemplates=Counter(p["template"] for u, p in pages.items() if rows[u]["selfCanonical"]),
        distinctMainCopy=len(set(r["mainTextSHA256"] for r in rows.values())),
        jsonLDScripts=sum(r["jsonLD"] for r in rows.values()),
        canonicalVisibleFAQs=sum(r["visibleFAQ"] for r in rows.values() if r["selfCanonical"]),
        canonicalSchemaFAQs=sum(r["schemaFAQ"] for r in rows.values() if r["selfCanonical"]),
        canonicalEmptySchemaFAQs=sum(
            not (q["question"] and q["answer"])
            for url, p in pages.items()
            if rows[url]["selfCanonical"]
            for q in p["structuredFAQ"]
        ),
        canonicalPagesWithEmptySchemaFAQs=sum(
            any(not (q["question"] and q["answer"]) for q in p["structuredFAQ"])
            for url, p in pages.items()
            if rows[url]["selfCanonical"]
        ),
        visibleFAQs=sum(r["visibleFAQ"] for r in rows.values()),
        schemaFAQs=sum(r["schemaFAQ"] for r in rows.values()),
        browserDataFiles=len(literals),
        testimonials=len(literals["testimonials"]),
        featuredTestimonials=len(literals["featured-testimonials"]),
        **stats,
    )
    out.json("content/summary.json", summary)
    out.json("content/files.json", out.inventory)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("Checked" if args.check else "Created", len(out.inventory), "files")


if __name__ == "__main__":
    main()
