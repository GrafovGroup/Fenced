"""Read-only Fenced.ca preservation, run in an empty capture directory.
Each URL has an immutable response object. Runs can resume interrupted batches.
Install requests and lxml. Do not execute captured files.
"""
import datetime, json, time, threading, concurrent.futures, re, sys, hashlib, html, csv
from collections import defaultdict,Counter
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urlunsplit,urldefrag,parse_qs,unquote
import requests
import lxml.html
ROOT='https://fenced.ca'
HOST='fenced.ca'
BASE=Path('archive')
M=BASE/'responses.jsonl'
UA='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36'
def load():
    return {row['url']:row for row in map(json.loads,M.read_text().splitlines())} if M.exists() else {}
records=load()
sources=defaultdict(set,{u:set(r['sources']) for u,r in records.items()})
external=defaultdict(set)
allowed={HOST,'www.'+HOST,'fonts.googleapis.com','fonts.gstatic.com','app.wtf.ca','uhnwi.ai'}
def canon(url):
    u=urlsplit(url)
    return urlunsplit((u.scheme,u.netloc,u.path or '/',u.query,''))
def discover(url,ref,base=ROOT):
    if not url or url.startswith(('#','javascript:','data:','mailto:','tel:','blob:')): return
    url=canon(urljoin(base,url))
    u=urlsplit(url)
    if u.scheme not in ('http','https') or u.netloc not in allowed or (
        u.netloc=='uhnwi.ai' and u.path!='/xp.js') or (u.netloc=='app.wtf.ca' and u.path not in ('/hm.js','/hm-record.js','/xp.js')):
        external[url].add(ref)
        return
    if re.search(r'(?i)^/(api|admin|login|logout|dashboard|checkout|account)(/|$)',unquote(u.path)):return
    if re.search(r'(?i)token|password|session|secret|(?:^|&)key=',u.query) or '..' in unquote(u.path) or '\\' in u.path: return
    sources[url].add(ref)
def sha(b):
    return hashlib.sha256(b).hexdigest()
def destination(url,kind,packet=False):
    u=urlsplit(url)
    tag=sha(url.encode())[:24]
    if packet:return BASE/'flight'/(tag+'.rsc')
    if kind in ('error','redirect','query'):return BASE/kind/(tag+('.txt' if kind=='redirect' else '.html'))
    if u.path=='/_next/image':
        q=parse_qs(u.query)
        return BASE/'variants'/Path(q['url'][0]).stem/(q['w'][0]+'-'+tag+'.webp')
    if u.netloc==HOST:
        if kind=='page':return Path('site')/u.path[1:]/'index.html'
        if u.query:return BASE/'versioned'/(tag+Path(u.path).suffix)
        return Path('site')/u.path[1:]
    return BASE/'external'/u.netloc/(tag+('.css' if u.netloc=='fonts.googleapis.com' else Path(u.path).suffix))
local=threading.local()
def read(url,packet=False,extra=None):
    if not hasattr(local,'session'):local.session=requests.Session()
    h={'User-Agent':UA,'Accept-Language':'en-CA,en;q=0.9,fr;q=0.8','Accept':'*/*'}
    if urlsplit(url).path=='/_next/image':h['Accept']='image/avif,image/webp,image/*,*/*;q=0.8'
    if packet:h['RSC']='1'
    if extra:h.update(extra)
    for i in range(4):
        time.sleep(.26)
        try:
            r=local.session.get(url,headers=h,timeout=(12,45),allow_redirects=False)
            if r.status_code in (429,502,503,504,500) and i<3:
                time.sleep(5*2**i);continue
            b=r.content
            u=urlsplit(url)
            mime=r.headers.get('Content-Type','').split(';')[0]
            kind='asset'
            if r.is_redirect:kind='redirect'
            elif r.status_code!=200:kind='error'
            elif b.startswith(b'wOF2'):kind='asset'
            elif mime=='text/html':kind='query' if u.query else 'page'
            elif u.path in ['/robots.txt','/sitemap.xml','/llms.txt','/llms-full.txt']:kind='discovery'
            elif mime=='text/x-component':kind='flight'
            hd={k.lower():v for k,v in r.headers.items() if k.lower() in ('content-type','content-length','content-encoding','last-modified','vary','cache-control','etag','location','x-robots-tag','link','content-language','date')}
            return dict(url=url,kind=kind,status=r.status_code,headers=hd,type=mime,size=len(b),sha256=sha(b),retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),location=urljoin(url,hd['location']) if r.is_redirect else None),b
        except requests.RequestException as e:
            if i==3: print(url,type(e).__name__,flush=True);return dict(url=url,kind='unavailable',status=0,reason=type(e).__name__,retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')),None
            time.sleep(2**i)
def save(r,b,packet=False):
    if b is None:return
    p=destination(r['url'],r['kind'],packet)
    assert not p.exists() or p.read_bytes()==b, (r,p)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(b);r['file']=str(p)
    if r['kind']=='page' and b'<h1' not in b and (b'NEXT_HTTP_ERROR_FALLBACK;404' in b or b'NEXT_NOT_FOUND' in b or b'<!--$--><!--/$--></main>' in b):r['kind']='soft404'
    if r['status']==200 and urlsplit(r['url']).hostname=='www.'+HOST:r['kind']='mirror'
    if r['kind'] in ('page','query','flight','soft404') or (r['kind']=='mirror' and r['type']=='text/html') or r['status']==308:
        r['language']='fr' if re.match('/fr(/|$)',urlsplit(r['url']).path) else 'en'
def scan(r):
    url=r['url']
    if r.get('location'):discover(r['location'],'redirect '+url)
    if r['kind'] in ('error','unavailable','redirect'):return
    if urlsplit(url).path=='/_next/image':
        discover(parse_qs(urlsplit(url).query)['url'][0],'original '+url)
        return
    p=Path(r['file'])
    def add(v,source):discover(v,source+' '+url,url)
    if r['kind'] in ('page','query') or (r['kind']=='mirror' and r['type']=='text/html'):
        doc=lxml.html.fromstring(p.read_bytes().decode('utf-8'))
        for el in doc.xpath('//*[@href or @src or @poster or @srcset or @data-src or @imagesrcset or @data-srcset]'):
            if el.get('rel') in ('preconnect','dns-prefetch'): continue
            for k in ('href','src','poster','data-src'):
                if el.get(k):add(el.get(k),el.get('rel') or el.tag+'@'+k)
            for k in ('srcset','imagesrcset','data-srcset'):
                for s in el.get(k,'').split(','):
                    if s.strip():add(s.strip().split()[0],k)
        for v in doc.xpath('//meta[@property="og:image" or @name="twitter:image" or @property="og:url" or @property="og:video"]/@content'):add(v,'social')
        for v in doc.xpath('//@style|//style/text()'):css(v,add)
        for v in doc.xpath('//script/text()'):
            for x in re.findall(r'https?://(?:www\.)?fenced\.ca(?:/[A-Za-z0-9_.~%/?&=+-]*)?',v):add(x,'script')
            for x in re.findall(r'(?:/images/|/?_next/static/|static/chunks/)[A-Za-z0-9_.~%/+-]+\.(?:js|css|webp|jpg|jpeg|png|svg|woff2|gif|mp4|pdf)',v):add('/_next/'+x if x.startswith('static/') else '/'+x.lstrip('/'),'hydration')
    elif r['type']=='text/css':css(p.read_text(),add)
    elif url.endswith('/robots.txt'):
        for x in re.findall('(?im)^sitemap: *(.*)$',p.read_text()):add(x.strip(),'robots')
    elif 'manifest' in r['type'] or url.endswith('webmanifest'):
        for v in json.loads(p.read_text()).get('icons',[]):add(v['src'],'manifest')
    elif 'xml' in r['type']:
        for x in re.findall('<loc>(.*?)</loc>',p.read_text()):add(html.unescape(x),'sitemap')
    elif url.endswith('/llms.txt'):
        for x in re.findall(r'https?://[^\s]+',p.read_text()):add(x.rstrip('.)'),'llms')
    elif 'javascript' in r['type'] and urlsplit(url).netloc==HOST:
        for x in re.findall(r'''["'`](/(?:images/|_next/static/)[A-Za-z0-9_.~%/+-]+\.(?:js|css|webp|jpg|jpeg|png|svg|woff2|gif|mp4|pdf))["'`]''',p.read_text()):add(x,'js')
def css(v,add):
    for x in re.findall(r'''(?:url\(\s*|@import\s+)['"]?([^'"\s)]+)''',v):add(x,'css')
def flush():
    for url,r in records.items():
        r['sources']=sorted(sources[url]);chain=[url]
        while records.get(chain[-1],{}).get('location') and len(chain)<10:
            dst=canon(records[chain[-1]]['location'])
            chain.append(dst)
            if dst in chain[:-1]:break
        r['final_url']=chain[-1]
        r['final_status']=records.get(chain[-1],{}).get('status')
    tmp=M.with_suffix('.tmp')
    tmp.write_text(''.join(json.dumps(records[k],ensure_ascii=False)+'\n' for k in sorted(records)))
    tmp.replace(M)
def run():
    while True:
        todo=[u for u in sources if u not in records]
        if not todo:break
        print(len(todo),'to read, sample',todo[:3],flush=True)
        assert len(sources)<12000
        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            for i,(r,b) in enumerate(pool.map(read,todo)):
                save(r,b)
                records[r['url']]=r
                if r['status']!=200:print(r['status'],r['url'],r.get('location'),flush=True)
                scan(r)
                if i%80==0:flush()
        flush()
    flush()
    print(Counter((r['kind'],r['status']) for r in records.values()),flush=True)
def main():
    BASE.mkdir(exist_ok=True)
    for r in list(records.values()):scan(r)
    for x in ('/robots.txt','/sitemap.xml','/llms.txt','/','/fr','/quote','/fr/soumission','/rental','/fr/location','/faq','/cities/toronto','/fences/chain-link','/fences/temporaire','/edmonton/chain-link-fence','/blog','/contact','/manifest.webmanifest','/icon.svg','/css/styles.css','/favicon.ico','/llms-full.txt','/feed.xml','/rss.xml','/sitemap_index.xml','/sitemap-index.xml','/en','/404','/index.html','http://fenced.ca/','http://www.fenced.ca/','https://www.fenced.ca/','https://www.fenced.ca/fr','https://www.fenced.ca/fences/temporary','/fr/','/fr/clotures/piscine'):
        discover(x,'discovery')
    extra=Path('tools/additional.tsv')
    if extra.exists():
        for line in extra.read_text().splitlines():
            if line and not line.startswith('#'):discover(*line.split('\t'))
    run()
    (BASE/'outbound.json').write_text(json.dumps({k:sorted(v) for k,v in sorted(external.items())},indent=1)+'\n')
if __name__=='__main__':main()
