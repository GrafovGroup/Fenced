#!/usr/bin/env python3
"""Independent standard-library audit of the Fenced.ca editorial and SEO exports.
Run at the repository root, with Python 3.9+ and assertions enabled.
No network traffic, execution of archived scripts, or writes.
"""

import ast
import csv
import hashlib
import html
from html.parser import HTMLParser
import io
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urljoin, urldefrag, urlsplit

if not __debug__:
    raise RuntimeError("Run Python with assertions enabled")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def chars(value):
    return "".join(value.split())


def get(path):
    return json.loads(Path(path).read_bytes())


def rows(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


class Page(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=True)
        self.text, self.links, self.meta, self.resources, self.media = [], [], [], [], []
        self.headings, self.ld, self.scripts, self.controls, self.faq = [], [], [], [], []
        self.suppress = self.title = self.block = self.lang = ""
        self.heading = None
        self.tables = 0
        self.in_body = False
        self.in_faq = None
        self.feed(raw)
        self.close()

    def handle_starttag(self, tag, items):
        a = {k: v or "" for k, v in items}
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "body":
            self.in_body = True
        if tag in ("title", "script", "style"):
            self.suppress = tag
            self.collect_json = tag == "script" and a.get("type") == "application/ld+json"
        if tag == "meta":
            self.meta.append(a)
        if tag == "link":
            self.resources.append(a)
        if tag == "script" and "src" in a:
            self.scripts.append(a["src"])
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
        if tag in ("img", "video", "source", "audio", "iframe", "object"):
            self.media.append({"tag": tag, "attrs": a})
        if re.fullmatch(r"h[1-6]", tag):
            self.heading = [int(tag[1]), ""]
        if tag in ("input", "form", "select", "textarea", "button", "label", "option", "legend"):
            self.controls.append((tag, {k: v for k, v in a.items() if k not in ("class", "style")}))
        if tag == "table" or a.get("role") == "table" or a.get("class") in ("cmp-table", "trust-grid"):
            self.tables += 1
        if tag == "details":
            self.in_faq = 0
            self.faq.append(["", ""])

    def handle_data(self, data):
        if self.suppress:
            if self.suppress == "title":
                self.title += data
            elif self.collect_json:
                self.block += data
            return
        if self.in_body:
            self.text.append(data)
        if self.heading:
            self.heading[1] += data
        if self.in_faq is not None:
            self.faq[-1][self.in_faq] += data

    def handle_endtag(self, tag):
        if tag == self.suppress:
            if self.collect_json:
                self.ld.append(json.loads(self.block))
                self.block = ""
            self.suppress = ""
        if tag == "body":
            self.in_body = False
        if self.heading and tag == "h" + str(self.heading[0]):
            self.headings.append((self.heading[0], chars(self.heading[1])))
            self.heading = None
        if tag == "summary":
            self.in_faq = 1
        if tag == "details":
            self.in_faq = None


def check_page(source, p):
    url = source["url"]
    assert p["url"] == url and p["original"] == source["file"]
    data = Path(source["file"]).read_bytes()
    assert sha(data) == source["sha256"] == p["originalSHA256"], url
    raw = Page(data.decode("utf-8"))
    seo = p["seo"]
    assert (raw.lang, raw.title) == (seo["htmlLang"], seo["title"]), url
    assert raw.ld == seo["jsonLD"] and raw.scripts == seo["scripts"], url
    assert raw.meta == seo["meta"] and raw.resources == seo["linkTags"], url
    assert raw.headings == [(h["level"], chars(h["text"])) for h in seo["headings"]], url
    assert raw.links == [a["href"] for a in p["links"]], url
    assert raw.media == p["media"], url
    assert raw.controls == [(c["kind"], c["attrs"]) for c in p["controls"]], url
    assert raw.tables == len(p["tables"]), url
    assert chars("".join(raw.text)) == chars(
        "".join(v for g in p["sections"] for _, v in g["blocks"])
    ), url
    assert len(raw.faq) == len(p["faq"]), url
    for (q, a), f in zip(raw.faq, p["faq"]):
        assert chars(q).rstrip("+") == chars(f["question"]) and chars(a) == chars(f["answer"]), url
    return raw


def check_markdown(p, file):
    md = Path(file).read_text(encoding="utf-8").split("\n\n")
    assert p["url"] in md[0] and html.unescape(md[1]) == p["seo"]["title"]
    expected = []
    for g in p["sections"]:
        if g["area"] == "main":
            expected.append("---")
            for tag, text in g["blocks"]:
                if tag in ("th", "summary", "label"):
                    text = "**" + text + "**"
                elif re.fullmatch(r"h[1-6]", tag):
                    text = "#" * int(tag[1]) + " " + text
                elif tag == "li":
                    text = "- " + text
                elif text in ("+", "*", "-"):
                    text = "\\" + text
                expected.append(text)
    assert [html.unescape(v.rstrip("\n")) for v in md[2:]] == expected, file


def check_files():
    inventory = get("content/files.json")
    assert set(inventory) == {
        p.as_posix()
        for d in ("content", "seo")
        for p in Path(d).rglob("*")
        if p.is_file()
        and p.name not in ("README.md", ".DS_Store")
        and p.as_posix() != "content/files.json"
    }
    totals = Counter()
    counts = {}
    for f, r in inventory.items():
        path = Path(f)
        data = path.read_bytes()
        assert len(data) == r["size"] and sha(data) == r["sha256"], f
        totals[path.suffix] += 1
        if path.suffix == ".csv":
            reader = csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True)
            fields = next(reader)
            assert len(set(fields)) == len(fields)
            n = 0
            for row in reader:
                assert len(row) == len(fields), f
                n += 1
            counts[f] = n
        if path.suffix == ".json":
            json.loads(data)
    summary = get("content/summary.json")
    assert all(counts[f] == n for f, n in summary["csvRows"].items())
    return dict(checkedFiles=len(inventory), formats=totals, csvRows=sum(counts.values()))


def check_literals():
    captured = get("content/browser/sources.json")
    for stem, entries in captured.items():
        expected = get("content/browser/" + stem + ".json")
        for item in entries:
            src = Path(item["file"]).read_bytes()
            assert sha(src) == item["sourceSHA256"]
            code = src.decode("utf-8")[item["startCharacter"] : item["endCharacterExclusive"]]
            assert sha(code.encode()) == item["literalSHA256"]
            if code.startswith("JSON.parse("):
                # Only Python literal data, never eval or execute the archived script.
                value = json.loads(ast.literal_eval(code[len("JSON.parse(") : -1]))
            else:
                tokens = re.compile(r""""(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|\b[A-Za-z_$]\w*(?=:)""")
                value = ast.literal_eval(
                    tokens.sub(lambda m: m[0] if m[0][0] in ('"', "'") else repr(m[0]), code)
                )
            assert value == expected, stem
    for lang in ("en", "fr"):
        for dataset in ("products", "cities", "industries"):
            data = get(f"content/{lang}/{dataset}.json")
            original = get(f"content/browser/{dataset}.json")
            csv_rows = rows(f"content/{lang}/{dataset}.csv")
            assert len(data) == len(original) == len(csv_rows)
            for d, o, c in zip(data, original, csv_rows):
                assert d["id"] == o["slug"] == c["id"]
                assert d["description"] == o["description" + lang.title()] == c["description"]
    return len(captured)


def main():
    records = {
        r["url"]: r for r in map(json.loads, Path("archive/responses.jsonl").read_text().splitlines())
    }
    files = check_files()
    data = rows("content/pages.csv")
    assert len(data) == len({r["url"] for r in data})
    assert {r["url"] for r in data} == {url for url, r in records.items() if r["kind"] == "page"}
    sm = {e.text for e in ET.parse("site/sitemap.xml").findall(".//{*}loc")}
    assert sm == {r["url"] for r in data if r["sitemap"] == "True"}
    pairs = rows("seo/language-pairs.csv")
    addresses = [
        u
        for r in pairs
        for u in [
            r["english"],
            r["french"],
            *json.loads(r["englishAliases"]),
            *json.loads(r["frenchAliases"]),
        ]
    ]
    assert Counter(addresses) == Counter(r["url"] for r in data)
    search = Path("content/index.html").read_text(encoding="utf-8")
    docs = json.loads(search.split('id="data">')[1].split("</script>")[0])
    assert len(docs) == len(data)
    questions = defaultdict(list)
    for r in rows("content/questions.csv"):
        questions[r["url"]].append(r)
    linkmap = {}
    for f in ("seo/links.csv", "seo/external.csv"):
        for r in rows(f):
            key = (r["url"], int(r["position"]))
            assert key not in linkmap
            linkmap[key] = r
    counts = Counter()
    proposed = get("seo/proposed-faq.json")
    for r, item in zip(data, docs):
        url = r["url"]
        p = get(r["json"])
        raw = check_page(records[url], p)
        check_markdown(p, r["markdown"])
        assert item["path"] == r["path"] and item["base"] + ".json" == r["json"][8:]
        assert chars(item["copy"]) == chars("".join(raw.text))
        assert Path("content/" + item["pair"] + ".json").is_file()
        assert len(questions[url]) == len(raw.faq)
        for q, f in zip(questions[url], p["faq"]):
            assert q["question"] == f["question"] and q["answer"] == f["answer"]
        if url in proposed:
            faq = proposed[url]["mainEntity"]
            assert len(faq) == len(raw.faq)
            for q, f in zip(faq, p["faq"]):
                assert q["name"] == f["question"] and q["acceptedAnswer"]["text"] == f["answer"]
        for i, href in enumerate(raw.links, 1):
            link = linkmap.pop((url, i))
            assert href == link["href"]
            if "target" in link:
                target, frag = urldefrag(urljoin(url, href))
                assert link["target"] == target and link["fragment"] == frag
                assert int(link["status"]) == records[target]["status"]
        counts.update(
            dict(
                pages=1,
                anchors=len(raw.links),
                headings=len(raw.headings),
                media=len(raw.media),
                tables=raw.tables,
                jsonLDScripts=len(raw.ld),
                visibleFAQ=len(raw.faq),
            )
        )
    assert not linkmap
    queries = list(Path("content/queries").glob("*.json"))
    assert {get(f)["url"] for f in queries} == {u for u, r in records.items() if r["kind"] == "query"}
    for f in queries:
        p = get(f)
        check_page(records[p["url"]], p)
    errors = rows("seo/not-found.csv")
    assert {r["url"] for r in errors} == {
        u for u, r in records.items() if r["status"] == 404 and r["type"] == "text/html"
    }
    for f in sorted({r["example"] for r in errors}):
        p = get(f)
        check_page(records[p["url"]], p)
        if p["sections"]:
            check_markdown(p, Path(f).with_suffix(".md"))
    print(
        json.dumps(
            dict(
                result="PASS",
                **files,
                **counts,
                translations=len(pairs),
                searchRecords=len(docs),
                queryVariants=len(queries),
                notFoundResponses=len(errors),
                browserData=check_literals(),
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
