#!/usr/bin/env python3
"""Optional deterministic import of the archived responses into a new directory.

The reviewed UI contains the hand-written interactions and the inert SVG and
mobile drawer fragments extracted from the live DOM. Normal builds only use
project/ and never run this importer or any archived JavaScript.
"""
import argparse
import collections
import hashlib
import html
import json
from pathlib import Path
import re
import shutil
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
HOST = 'https://fenced.ca'
FIXES = {'/fr/conseils/estimateur-prix-cloture-canada':'/fr/conseils/estimateur-cout-cloture-canada',
         '/fr/industries':'/fr/secteurs', '/installation':'/fences', '/fr/installation':'/fr/clotures'}
IMAGE = re.compile(r'/_next/image\?url=[^\s,"<>]+')
SCHEMA = re.compile(r'<script type="application/ld\+json">(.*?)</script>',re.S)
SCRIPT = re.compile(r'<script\b[^>]*>.*?</script>',re.S)
SWITCH = re.compile(r'href="([^"]+)"(?= class="(?:mobile-)?lang-switch")')
BLOCK = re.compile(r'<nav aria-label="Breadcrumb".*?</nav>|<section class="(?:page-hero |msp-section msp-section--(?:intent|process|pricing|faq)"|section" style="background:var\(--ink-2\);border-top:).*?</section>',re.S)


def save(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    if not isinstance(data,str):
        data = json.dumps(data,ensure_ascii=False,indent=2)
    with path.open('xb') as f:
        f.write((data.rstrip() + '\n').encode('utf-8'))


def payload(record):
    data = (ROOT / record['file']).read_bytes()
    if hashlib.sha256(data).hexdigest() != record['sha256']:
        raise ValueError('Modified archive file ' + record['file'])
    return data


def lines(s):
    # Keep text and inline spacing intact. Only indent between block elements.
    return re.sub(r'(?<=>)(?=<(?:/?(?:section|article|nav|ul|ol|table|tbody|thead|tr|form|details)|h[1-6]|li|p|div)\b)', '\n', s)


def assets(output, records):
    target = output / 'assets'
    paths, variants, redirects, hosts = {}, {}, {}, {}
    def copy(url, path):
        data = payload(records[url])
        dest = target / path
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists() and dest.read_bytes()!=data:
            raise ValueError('Conflicting assets ' + path)
        dest.write_bytes(data)
        paths[url] = '/' + path
    for url, record in records.items():
        parsed = urlsplit(url)
        if record['kind']=='redirect' and parsed.netloc in ('fenced.ca','www.fenced.ca') and record['status']==301:
            assert urlsplit(record['location']).netloc in ('fenced.ca','www.fenced.ca')
            hosts[url] = [record['status'],record['location']]
            continue
        if parsed.netloc!='fenced.ca' or parsed.scheme!='https':
            continue
        if record['kind']=='redirect':
            dest = urlsplit(record['location'])
            assert dest.netloc=='fenced.ca' and not parsed.query
            redirects[parsed.path] = [record['status'], dest.path + ('?' + dest.query if dest.query else '')]
            continue
        if record['status']!=200:
            continue
        path = parsed.path.lstrip('/')
        if path=='_next/image':
            q = parse_qs(parsed.query)
            source = Path(q['url'][0].lstrip('/'))
            width,quality = int(q['w'][0]),int(q['q'][0])
            assert source.parts[0]=='images' and '..' not in source.parts and record['type']=='image/webp'
            name = f'{source.stem}-{width}-q{quality}.webp'
            copy(url, str(Path('responsive') / source.parent.relative_to('images') / name))
            variants[parsed.path+'?'+parsed.query] = paths[url]
        elif path.startswith('_next/static/css/') and record['type']=='text/css':
            copy(url,'css/base.css')
        elif path.startswith(('images/','css/')) or path in ('icon.svg','og-image.jpg','robots.txt','sitemap.xml','llms.txt','llms-full.txt'):
            copy(url,path)
    # Keep the valid SVG monogram in place of the two missing manifest PNGs.
    manifest = json.loads(payload(records[HOST + '/manifest.webmanifest']))
    if all(records[HOST + icon['src']]['status']==404 for icon in manifest['icons']):
        manifest['icons'] = [{'src':'/icon.svg','sizes':'any','type':'image/svg+xml'}]
    save(target / 'manifest.webmanifest',manifest)
    fonts = next(row for row in records.values() if row['url'].startswith('https://fonts.googleapis.com/'))
    css = payload(fonts).decode('utf-8')
    for font in sorted(set(re.findall(r'https://fonts\.gstatic\.com/[^)]+',css))):
        assert payload(records[font]).startswith(b'wOF2')
        copy(font, 'fonts/' + records[font]['sha256'][:24] + '.woff2')
        css = css.replace(font,paths[font])
    assert 'https:' not in css
    save(target / 'css/fonts.css',css)
    for name in ['archivonarrow','ibmplexmono','inter']:
        license = name + '-OFL.txt'
        shutil.copyfile(ROOT / 'docs/licenses' / license, target / 'fonts' / license)
    save(output / 'asset-map.json', paths)
    save(output / 'redirects.json', {'trailingSlash': redirects['/fr/'][0], 'paths':redirects, 'hosts':hosts})
    return variants


def fields(block):
    values = {}
    counters = collections.Counter()
    def field(m):
        label = m[1]
        if not label:
            tag = re.findall(r'<([\w-]+)(?: |>)',block[:m.start()])[-1]
            label = {'summary':'question', 'div':'answer', 'p':'paragraph', 'a':'link',
                     'span':'label', 'td':'cell', 'th':'column'}.get(tag,tag)
        counters[label] += 1
        key = label + '_' + str(counters[label])
        values[key] = html.unescape(m[2] if m[1] else m[3])
        token = '{{' + key + '}}'
        return m[1] + '="' + token + '"' if m[1] else token
    template = re.sub(r'(href|alt|srcSet|src)="([^"]*)"|(?<=>)([^<>]+)(?=<)',field,block)
    return template, values


def extract(route, text, pages, shared, variants, changes):
    lang, = re.findall(r'<html lang="(en|fr)-CA">',text)
    schemas,blocks = [], {}
    def schema(m):
        schemas.append(json.loads(m[1]))
        return '{{schema' + str(len(schemas)) + '}}'
    text = SCRIPT.sub('', SCHEMA.sub(schema,text))
    text = re.sub('<!--.*?-->','',text,flags=re.S)
    text = IMAGE.sub(lambda m:variants[html.unescape(m[0])],text)
    text = re.sub(r'<template id="B:\d+"></template>|<div hidden id="S:\d+"></div>', '', text)
    head,rest = text.split('</head>')
    head = head.split('<head>')[1]
    head = re.sub(r'<meta (?:charSet|name="viewport")[^>]*>|<link [^>]*(?:as="script"|rel="stylesheet"|rel="preconnect")[^>]*>','',head)
    body,end = rest.split('<main id="main">',1)[1].rsplit('</main>',1)
    actions,metadata = end.split('<title>',1)
    head += '<title>' + metadata.split('</body>')[0]
    assert '<div' not in head and '<script' not in head and '<script' not in body
    header, = re.findall('<header class="site-header">.*?</header>',body,re.S)
    footer, = re.findall('<footer class="site-footer">.*?</footer>',body,re.S)
    body = body.replace(header,'{{header}}').replace(footer,'{{footer}}')
    original,second = SWITCH.findall(header)
    assert original == second
    other = 'fr' if lang=='en' else 'en'
    alternatives = dict(re.findall(r'<link rel="alternate" hrefLang="(en|fr)-CA" href="([^"]+)"',head))
    switch = (urlsplit(alternatives[other]).path or '/') if route!='/404' else original
    assert switch in pages
    if switch != original:
        changes.append(dict(route=route,kind='language',original=original,local=switch,count=2))
    active = re.findall(r'href="([^"]+)" class="nav-link" aria-current="page"',header)
    header = SWITCH.sub('href="{{alternate}}"',header).replace(' class="nav-link" aria-current="page"', ' class="nav-link"')
    header = header.replace('aria-label="Passer au français"', 'aria-label="Passer à l’anglais"')
    for name,part in [('header',header),('footer',footer),('actions',actions)]:
        assert shared.setdefault(name + '-' + lang,part)==part, (route,name)
    for source, dest in FIXES.items():
        old = 'href="' + source + '"'
        if old in body and source not in pages:
            assert dest in pages
            changes.append(dict(route=route,kind='link',original=source,local=dest,count=body.count(old)))
            body = body.replace(old,'href="' + dest + '"')
    body = body.replace('<form ', '<form method="dialog" ')
    if route in ('/','/fr'):
        order = iter([i for i in range(1,10) for _ in (0,1)] + list(range(1,10)))
        body,n = re.subn(r'<div class="(?:fence-half fence-half-[lr]|conv-cell)">',
                         lambda m:m[0] + '{{fence' + str(next(order)) + '}}',body)
        assert n==27
    def component(m):
        raw = m[0]
        if raw.startswith('<nav'):
            name = 'breadcrumb-' + str(raw.count('<a ') + 1)
        elif raw.startswith('<section class="page-hero'):
            if raw.startswith('<section class="page-hero  has-image"'):
                name = 'city-hero'
            elif raw.startswith('<section class="page-hero  "'):
                name = 'hero'
            else:
                return raw
        elif raw.startswith('<section class="msp-section'):
            if not re.fullmatch(r'(?:/fr)?/(?:fences|clotures)/[^/]+/[^/]+',route):
                return raw
            name = 'service-' + raw.split('msp-section--')[1].split('"')[0]
            if name=='service-process':
                name += '-' + route.rsplit('/',1)[1] + '-' + lang
                assert shared.setdefault(name,raw)==raw
                return '{{' + name + '}}'
        else:
            name = 'quote-banner-' + lang
            if shared.setdefault(name,raw)!=raw:
                return raw
            return '{{' + name + '}}'
        template,data = fields(raw)
        if shared.setdefault(name,template)!=template or name in blocks:
            return raw
        blocks[name] = data
        return '{{' + name + '}}'
    body = BLOCK.sub(component,body)
    return dict(language=lang, switch=switch, active=active[0] if active else None), (
        head.replace('><','>\n<'), lines(body), dict(blocks=blocks,schemas=schemas))


def run(output,records):
    variants = assets(output,records)
    shared,routes,changes = {},{},[]
    pages = {urlsplit(url).path:r for url,r in records.items() if r['kind']=='page' and url.startswith(HOST+'/')}
    seen = {}
    # Prefer the sitemap spelling for the shared editable source.
    primary = set(re.findall(r'<loc>(.*?)</loc>',payload(records[HOST+'/sitemap.xml']).decode('utf-8')))
    ordered = sorted(pages.items(),key=lambda item:(HOST+item[0] not in primary,item[0]))
    for route, record in ordered + [('/404',records[HOST+'/404'])]:
        entry,(head,body,data) = extract(route,payload(record).decode('utf-8'),pages,shared,variants,changes)
        lang = entry['language']
        stem = lang + '/' + ((route[3:] if lang=='fr' else route).lstrip('/') or 'home')
        # Share only completely identical content, metadata, schema and controls.
        digest = hashlib.sha256(json.dumps([entry,head,body,data],ensure_ascii=False).encode()).hexdigest()
        if digest not in seen:
            seen[digest] = stem
            save(output / 'pages' / (stem + '.html'),body)
            save(output / 'pages' / (stem + '.head.html'),head)
            save(output / 'pages' / (stem + '.json'),data)
        entry['source'] = seen[digest]
        if route=='/404':
            save(output / 'error.json',entry)
        else:
            routes[route] = entry
    for name,template in shared.items():
        save(output / 'templates' / (name+'.html'),lines(template))
    save(output / 'routes.json',dict(sorted(routes.items())))
    save(output / 'link-changes.json',sorted(changes,key=lambda r:r['route']))
    shutil.copytree(ROOT / 'project/ui',output / 'ui')
    for filename in ('layout.html','README.md'):
        if (ROOT / 'project' / filename).exists():
            shutil.copyfile(ROOT / 'project' / filename,output / filename)
    print(f'Imported {len(routes)} routes, {len(seen)-1} sources, {len(shared)} templates, {len(variants)} image variants')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path,help='New project folder, must not exist')
    args = parser.parse_args()
    dest = args.output.resolve()
    dest.mkdir(parents=True)
    records = {r['url']:r for r in map(json.loads,(ROOT / 'archive/responses.jsonl').read_text('utf-8').splitlines())}
    run(dest,records)


if __name__=='__main__':
    main()
