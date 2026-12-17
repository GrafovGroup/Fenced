"""Reconcile three live reads without changing any recorded body. No network."""
from pathlib import Path
import json,hashlib,gzip,collections,csv,re,sys
def load(name):
    rows=list(map(json.loads,Path('archive/'+name+'.jsonl').read_text().splitlines()))
    indexed={r['file']:r for r in rows}
    assert len(indexed)==len(rows)
    return indexed
def normalize(b):
    # A response-local 21-character React key prefix occurs exactly twice.
    # Keep the v and m suffixes and every other payload byte.
    m=re.search(rb'\["\$","\$1","h",\{"children":\[null,\["\$","\$1","([a-zA-Z0-9_-]{21})v"',b)
    if not m or b.count(m[1])!=2 or b.count(b'"'+m[1]+b'm"')!=1:return b
    return b.replace(m[1],b'<react-key>')
def digest(b):return hashlib.sha256(b).hexdigest()
def compare(a,r):
    assert a['url']==r['url']
    if [a[k] for k in ('status','type','location')]!=[r[k] for k in ('status','type','location')]:return 'headers'
    if a['sha256']==r['sha256']:
        assert r['size']==a['size']
        return 'identical'
    raw=Path(a['file']).read_bytes()
    alt=gzip.decompress(Path(r['alternate_file']).read_bytes())
    assert digest(alt)==r['sha256'] and len(alt)==r['size']
    if a['kind']=='flight' and normalize(raw)==normalize(alt):return 'react-key'
    return 'body'
def main():
    orig={**load('responses'),**load('flight')}; comparisons=[];summary={}
    for i in (2,3):
        secondary=load('read-'+str(i))
        assert set(secondary)==set(orig), (i,len(secondary),len(orig))
        totals=collections.Counter()
        for k,a in orig.items():
            r=secondary[k];result=compare(a,r)
            totals[result]+=1
            comparisons.append(dict(check=i,url=a['url'],kind=a['kind'],status=a['status'],result=result,first=k,first_sha256=a['sha256'],compared_sha256=r['sha256'],retrieved=r['retrieved'],alternate_gzip=r.get('alternate_file','')))
        summary[str(i)]=dict(totals)
    with open('archive/comparisons.csv','w',newline='') as f:
        w=csv.DictWriter(f,list(comparisons[0]));w.writeheader();w.writerows(comparisons)
    errors=[r for r in comparisons if r['result'] not in ('identical','react-key')]
    report=dict(ok=not errors,representations=len(orig),additional_reads=len(comparisons),checks=summary,unresolved=errors)
    Path('verification/live.json').write_text(json.dumps(report,indent=1)+'\n')
    print(summary,len(errors),'unresolved')
    assert not errors
if __name__=='__main__':main()
