#!/usr/bin/env python3
"""Build Fenced.ca from project/ only, with Python 3.9+ and no network."""
import argparse
import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKEN = re.compile(r'{{([\w-]+)}}')


def read(path):
    return path.read_text(encoding='utf-8').rstrip()


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((text + '\n').encode('utf-8'))


def fill(template, fields):
    keys = set(TOKEN.findall(template))
    if keys != set(fields):
        raise ValueError(f'Check placeholders. Missing {keys - set(fields)}, unused {set(fields) - keys}')
    return TOKEN.sub(lambda m: fields[m[1]], template)


def render(project, entry, templates, document_lang=None):
    lang = entry['language']
    stem = entry['source']
    page = project / 'pages'
    body = read(page / (stem + '.html'))
    head = read(page / (stem + '.head.html'))
    data = json.loads(read(page / (stem + '.json')))
    values = {}
    for name, content in data['blocks'].items():
        values[name] = fill(templates[name], {k:html.escape(v) for k,v in content.items()})
    for i, schema in enumerate(data['schemas'], 1):
        raw = json.dumps(schema, ensure_ascii=False, separators=(',',':')).replace('<',r'\u003c')
        values['schema' + str(i)] = '<script type="application/ld+json">' + raw + '</script>'
    header = fill(templates['header-' + lang], {'alternate':html.escape(entry['switch'])})
    if entry.get('active'):
        link = 'href="' + html.escape(entry['active']) + '" class="nav-link"'
        assert header.count(link) == 1
        header = header.replace(link, link + ' aria-current="page"')
    values.update(header=header, footer=templates['footer-' + lang])
    for name in TOKEN.findall(body):
        if name not in values:
            values[name] = templates[name]
    return fill(templates['layout'], dict(language=document_lang or lang, head=head,
        body=fill(body, values), actions=templates['actions-' + (document_lang or lang)]))


def build(project, output):
    shutil.copytree(project / 'assets', output, dirs_exist_ok=True)
    shutil.copyfile(project / 'redirects.json', output / '_redirects.json')
    ui = project / 'ui'
    shutil.copyfile(ui / 'local.css', output / 'css/local.css')
    for lang in ['en','fr']:
        drawer = read(ui / f'drawer-{lang}.html')
        if re.search(r'(?i)<script|javascript:|\son\w+=',drawer):
            raise ValueError('Unsafe drawer markup')
        controller = "(() => {\n'use strict';\nconst drawerHTML = " + json.dumps(drawer, ensure_ascii=False)
        write(output / f'interface-{lang}.js', controller + ';\n' + read(ui / 'interface.js') + '\n})();')
    templates = {t.stem:read(t) for t in (project / 'templates').glob('*.html')}
    templates['layout'] = read(project / 'layout.html')
    templates.update({f'fence{i}':read(t) for i,t in enumerate(sorted((ui / 'illustrations').glob('*.svg')), 1)})
    routes = json.loads(read(project / 'routes.json'))
    for route,entry in routes.items():
        if not re.fullmatch(r'/|(?:/[a-z0-9-]+)+',route) or entry['switch'] not in routes:
            raise ValueError('Check route or switch ' + route)
        try:
            text = render(project, entry, templates)
        except Exception as error:
            raise ValueError(f'Cannot render {route}') from error
        write(output / route.lstrip('/') / 'index.html', text)
    # /fr/* error responses have French document language and quick actions,
    # but share the English 404 page, navigation, and footer.
    error = json.loads(read(project / 'error.json'))
    write(output / '404.html', render(project, error, templates))
    write(output / 'fr/404.html', render(project, error, templates, 'fr'))
    print(f'Built {len(routes)} pages plus two 404 variants at {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, nargs='?', default=ROOT / 'dist')
    parser.add_argument('--project', type=Path, default=ROOT / 'project')
    args = parser.parse_args()
    output,project = args.output.resolve(),args.project.resolve()
    if output in (ROOT, project) or project in output.parents:
        parser.error('Use a separate output folder')
    if output.exists() and any(output.iterdir()) and output != ROOT / 'dist':
        parser.error('Use an empty output folder for a custom export')
    build(project, output)


if __name__ == '__main__':
    main()
