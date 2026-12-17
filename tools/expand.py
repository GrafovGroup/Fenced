"""Bounded candidate list from actual public routes and scripts. Produces data only."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,quote
import json,re
def expand():
    sources={}
    def add(u,s):sources.setdefault(u,s)
    paths=[urlsplit(u).path for u in re.findall('<loc>([^<]+)',Path('site/sitemap.xml').read_text())]
    langs=list(zip(paths[::2],paths[1::2]))
    for en,fr in langs:
        assert fr.startswith('/fr')
        for p in (en,fr):
            if p.startswith(('/fences/','/fr/clotures/')) and p.count('/')==(3 if p.startswith('/fr') else 2):
                for opt in ('supply','installation','rental'):add(p+'/'+opt,'service availability')
        if en.count('/')<2:continue
        for src,dest in [(en,fr),(fr,en)]:
            a=src.rstrip('/').split('/')
            b=dest.rstrip('/').split('/')
            i=-2 if a[-1] in ('supply','installation','rental') else -1
            b[i]=a[i]
            add('/'.join(b),'alternate locale slug')
    for p in ('/quote','/fr/soumission'):
        for v in ('supply','rental','installation','not-sure'):add(p+'?service='+v,'quote preselection in client script')
    for p in ('/?q=chain-link','/fr?q=cloture'):add(p,'SearchAction example')
    for p in ('/toronto/wood-fence','/toronto/chain-link','/toronto/wood','/toronto/residential','/cities/toronto/chain-link','/fr/villes/toronto/maille-de-chaine','/fences/chain-link/toronto','/fr/clotures/maille-de-chaine/toronto','/toronto','/fr/toronto','/par-province','/fr/fences','/fr/quote','/fr/contact','/fr/rental','/fr/guides','/conseils','/supply','/fr/vente','/installation','/fr/installation','/fr/sitemap.xml','/fr/llms.txt','/fr/robots.txt','/fr/404','/sitemap','/feed','/blog/feed.xml','/fr/blogue/feed.xml','/apple-touch-icon.png','/site.webmanifest','/manifest.json','/opengraph-image','/twitter-image'):
        add(p,'route pattern check')
    build=re.search(r'\\"b\\":\\"([a-zA-Z0-9_-]+)',Path('site/index.html').read_text())[1]
    for fname in ('_buildManifest.js','_ssgManifest.js'):add('/_next/static/'+build+'/'+fname,'public Next.js build ID')
    add('/_next/static/chunks/pages/_error-94812ad32cad7365.js','public build manifest')
    add('https://app.wtf.ca/hm-record.js','script referenced by hm.js')
    for city in [x[8:] for x in paths if x.startswith('/cities/')]:
        for a,b in langs[-14:]:
            for src in (a,b):
                prefix='/fr/' if src.startswith('/fr/') else '/'
                add(prefix+city+'/'+src.split('/')[-1],'48 cities × 3 sitemap landing patterns per language')
    records=[json.loads(l) for l in open('archive/responses.jsonl')]
    for r in records:
        if r['kind']=='page' and r['url']!='https://fenced.ca/':
            add(urlsplit(r['url']).path+'/','trailing slash')
    for r in records:
        u=urlsplit(r['url'])
        if u.path=='/_next/image' and r['status']==200:
            src=parse_qs(u.query)['url'][0]
            assert src.startswith('/images/') and src.endswith('.webp')
            for w in (16,32,48,64,96,128,256,384,640,750,828,1080,1200,1920,2048,3840):
                add('/_next/image?url='+quote(src,safe='')+'&w='+str(w)+'&q=75','public imageSizes and deviceSizes @ observed quality')
    return sources
if __name__=='__main__':
    src=expand()
    Path('tools/additional.tsv').write_text(''.join(f'{u}\t{reason}\n' for u,reason in src.items()))
    print(len(src),'candidate URLs')
