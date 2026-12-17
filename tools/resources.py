"""Build address, media and integrity indexes. Pillow, fontTools and Brotli required."""
import csv,json,hashlib,re,collections,io,xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
from PIL import Image
from fontTools.ttLib import TTFont
R=list(map(json.loads,Path('archive/responses.jsonl').read_text().splitlines()))
F=list(map(json.loads,Path('archive/flight.jsonl').read_text().splitlines()))
A=json.loads(Path('project/asset-map.json').read_text())
urls={r['url']:r for r in R}
def write(p,rows):
    with Path(p).open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
images=[];fonts=[];index=[];deps=[];variants=collections.defaultdict(set);chunks=set()
for r in R+F:
    u=r['url'];p=Path(r['file']);b=p.read_bytes();mime=r['type']
    assert len(b)==r['size'] and hashlib.sha256(b).hexdigest()==r['sha256']
    record={k:r.get(k,'') for k in ('url','kind','language','status','location','final_url','final_status','type','retrieved','size','sha256','file')}
    record['local_export']=A.get(u,'') if r['kind']!='flight' else ''
    record.update(references=len(r['sources']),sample_source=r['sources'][0])
    index.append(record)
    if r['kind']=='flight':
        chunks.update('/_next/'+v for v in re.findall(r'static/chunks/[^" ]+?\.js',b.decode()))
    if urlsplit(u).hostname not in ('fenced.ca','www.fenced.ca'):deps.append(record)
    if mime.startswith('image/'):
        if mime=='image/svg+xml':
            svg=ET.fromstring(b);w,h=svg.get('width'),svg.get('height')
            fmt='SVG'
        else:
            with Image.open(io.BytesIO(b)) as im:
                im.load();w,h=im.size;fmt=im.format
            assert fmt in ('WEBP','JPEG')
        src,width,q=u,None,None
        if urlsplit(u).path=='/_next/image':
            query=parse_qs(urlsplit(u).query);width=int(query['w'][0]);q=int(query['q'][0]);src='https://fenced.ca'+query['url'][0]
            variants[src].add(width)
            assert urls[src]['status']==200 and q==75 and w<=width
        referenced=any(s.split(' ')[0] in ('srcset','imagesrcset','img@src','preload') for s in r['sources'])
        images.append(dict(url=u,original=src,format=fmt,width=w,height=h,requested_width=width,quality=q,html_responsive=referenced,file=str(p),local_export=A[u],sha256=r['sha256']))
    if mime=='font/woff2':
        f=TTFont(io.BytesIO(b));assert f.getBestCmap() and f.getGlyphOrder()
        fonts.append(dict(url=u,family=f['name'].getDebugName(1),postscript=f['name'].getDebugName(6),characters=len(f.getBestCmap()),file=str(p),local_export=A[u],sha256=r['sha256']))
        f.close()
for x in chunks:assert urls['https://fenced.ca'+x]['status']==200
assert all(len(v)==16 for v in variants.values())
write('docs/resources.csv',index);write('docs/images.csv',images);write('docs/fonts.csv',fonts)
write('docs/external.csv',deps)
assets=[r for r in R if r['kind']=='asset']
summary=dict(urls=len(R),flight=len(F),responses=len(index),bytes=sum(r['size'] for r in R+F),kinds=collections.Counter(r['kind'] for r in R),status=collections.Counter(r['status'] for r in R),asset_types=collections.Counter(r['type'] for r in assets),languages=collections.Counter(r['language'] for r in R if r['kind']=='page'),assets=len(assets),unique_assets=len(set(r['sha256'] for r in assets)),images=len(images),unique_images=len(set(r['sha256'] for r in images)),original_webp=len(variants),variants=sum(map(len,variants.values())),html_variants=sum(bool(r['requested_width'] and r['html_responsive']) for r in images),unique_variant_bytes=len(set(r['sha256'] for r in images if r['requested_width'])),external=len(deps),rsc_chunks=len(chunks),fonts=len(fonts),font_names=collections.Counter(r['family'] for r in fonts),maps=len(A))
Path('verification/resources.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
data=json.dumps([[r[k] for k in ('url','kind','status','type','file','size','sha256','local_export','location')] for r in index],ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
Path('docs/resources.html').write_text(Path('tools/resources-template.html').read_text().replace('/*RECORDS*/',data))
