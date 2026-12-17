"""Compare a fresh static export with the untouched capture, accounting for reviewed edits only."""
import sys,json,re,hashlib,collections
from pathlib import Path
from urllib.parse import urljoin,urlsplit,unquote
import lxml.html as html
dist,out=map(Path,sys.argv[1:3])
source=Path(sys.argv[3]) if len(sys.argv)>3 else Path('project')
read=lambda p:json.loads(p.read_text())
rows=list(map(json.loads,Path('archive/responses.jsonl').read_text().splitlines()))
asset=read(source/'asset-map.json')
routed=read(source/'routes.json')
changes=collections.defaultdict(dict)
for x in read(source/'link-changes.json'):
    changes[x['route']][x['original']]=(x['local'],x['count'])
rendered={r['route']:r for r in read(Path('reference/layouts.json')) if r['device']=='desktop'}
report={'pages':[],'errors':[],'hydrated':0}
totals=collections.Counter()
def check(condition,where,message):
    if not condition:report['errors'].append([where,message])
def text(x):
    return re.sub(r'\s+',' ',' '.join(x.itertext())).strip()
def snapshot(p):
    root=html.fromstring(p.read_text(),parser=html.HTMLParser(remove_comments=True))
    d={}
    d['lang']=root.get('lang')
    d['titles']=root.xpath('//title/text()')
    d['headings']=[(x.tag,text(x)) for x in root.xpath('//h1|//h2|//h3|//h4|//h5|//h6')]
    d['metadata']=[sorted(x.attrib.items()) for x in root.xpath('//meta[not(@http-equiv)]|//link[@rel="alternate" or @rel="canonical" or @rel="icon" or @rel="manifest"]')]
    d['schema']=[json.loads(t) for t in root.xpath('//script[@type="application/ld+json"]/text()')]
    d['links']=[(x.get('href'),text(x)) for x in root.xpath('//a[@href]')]
    d['images']=[(x.get('alt'),x.get('src'),x.get('srcset'),x.get('sizes')) for x in root.xpath('//img')]
    d['controls']=[(x.tag,x.get('name'),x.get('value'),x.get('type'),text(x)) for x in root.xpath('//input|//select|//textarea|//option|//button')]
    d['tables']=[text(x) for x in root.xpath('//table')]
    d['details']=[text(x) for x in root.xpath('//details')]
    for e in root.xpath('//script|//style|//svg|//title|//template|//noscript'):e.drop_tree()
    d['copy']=text(root.xpath('//body')[0])
    return d
for r in rows:
    if r['kind'] not in ('page','query'):continue
    route=urlsplit(r['url']).path
    a=snapshot(Path(r['file']))
    b=snapshot(dist/route.lstrip('/')/'index.html')
    dom=rendered[r['url'].split('fenced.ca',1)[1]]
    path=Path('reference')/dom['dom']
    assert hashlib.sha256(path.read_bytes()).hexdigest()==dom['domSHA256']
    live=snapshot(path)
    for k in a:
        # Browser hoists/reorders metadata. Preserve multiplicity, compare its values.
        same = sorted(a[k])==sorted(live[k]) if k=='metadata' else a[k]==live[k]
        check(same,r['url'],'rendered '+k)
    report['hydrated']+=1
    n=0
    for old,(new,expected) in changes[route].items():
        count=sum(h==old for h,_ in a['links'])
        check(count==expected,r['url'],['link count',old,count,expected]);n+=count
        a['links']=[(new if h==old else h,t) for h,t in a['links']]
    localized=lambda s:re.sub(r'/_next/image\?[^, ]+',lambda m:asset['https://fenced.ca'+m[0]],s) if s else s
    a['images']=[(alt,localized(src),localized(srcset),sizes) for alt,src,srcset,sizes in a['images']]
    for k in a:
        check(a[k]==b[k],r['url'],k)
    for h,t in b['links']:
        u=urlsplit(urljoin(r['url'],h))
        if u.netloc=='fenced.ca':
            check((u.path or '/') in routed,r['url'],'missing target '+h)
    if r['kind']=='page':
        totals.update({k:len(b[k]) for k in ('links','images','controls','tables','headings','schema','details')})
        totals.update(changedLinks=n)
    report['pages'].append(dict(url=r['url'],adjustments=n,**{k:len(b[k]) for k in ('links','images','controls','tables','headings','schema','details')}))
for u,where in asset.items():
    r=next(x for x in rows if x['url']==u)
    check(hashlib.sha256((dist/where.lstrip('/')).read_bytes()).hexdigest()==r['sha256'],u,'localized bytes')
for p in (dist/'css').rglob('*.css'):
    s=p.read_text()
    for h in re.findall(r'(?:url\(\s*|@import +)[\'"]?([^\s\'")]+)',s):
        if h.startswith(('data:','#','%23')):continue
        u=urlsplit(urljoin('/css/'+p.name,h))
        check(not u.netloc and (dist/unquote(u.path.lstrip('/'))).is_file(),str(p),'missing CSS dependency '+h[:150])
for i in read(dist/'manifest.webmanifest')['icons']:
    check((dist/i['src'].lstrip('/')).is_file(),'manifest',i['src'])
report.update(localized=len(asset),totals=dict(totals),ok=not report['errors'])
out.write_text(json.dumps(report,ensure_ascii=False,indent=1)+'\n')
print(len(report['pages']),report['localized'],totals,len(report['errors']),'errors',report['errors'][:6])
sys.exit(int(not report['ok']))
