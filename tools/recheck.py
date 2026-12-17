"""Second and third reads against the public archive. Preserve changed response bodies separately."""
from capture import read,UA,sha,BASE,Path,datetime,json,concurrent,time,sys,Counter
from urllib.parse import urlsplit
import gzip, subprocess, tempfile, os
def independent(u,packet):
    # curl through a new process, no cookies or .curlrc, no redirect following.
    with tempfile.TemporaryDirectory() as tmp:
        fn=Path(tmp)/'body'
        args=['curl','-q','-g','-sS','--compressed','--connect-timeout','12','--max-time','55','-A',UA,'-H','Accept-Language: en-CA,en;q=0.9,fr;q=0.8','-o',str(fn),'-w','%{http_code}\n%{content_type}\n%{redirect_url}']
        if packet:args+=['-H','RSC: 1']
        if urlsplit(u).path=='/_next/image':args+=['-H','Accept: image/avif,image/webp,image/*,*/*;q=0.8']
        for i in range(4):
            time.sleep(.25)
            p=subprocess.run(args+[u],capture_output=True,text=True)
            if p.returncode==0:
                s,t,h=p.stdout.split('\n',2)
                if int(s) not in (429,500,502,503,504) or i==3:
                    b=fn.read_bytes()
                    return dict(url=u,status=int(s),type=t.split(';')[0],location=h or None,size=len(b),sha256=sha(b),retrieved=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')),b
            time.sleep(5*2**i)
        raise ValueError('No response '+u)
def run(num,threads=2):
    assert num in (2,3)
    log=BASE/f'read-{num}.jsonl'
    seen={r['file']:r for r in map(json.loads,log.read_text().splitlines())} if log.exists() else {}
    originals=[r for fname in ['responses','flight'] for r in map(json.loads,(BASE/(fname+'.jsonl')).read_text().splitlines()) if r.get('file')]
    todo=[r for r in originals if r['file'] not in seen]
    def compare(a):
        b,body=(independent if num==2 else read)(a['url'],a['kind']=='flight')
        assert body is not None
        keys=['status','type','location','sha256']
        diff=[k for k in keys if a[k]!=b[k]]
        rec=dict(file=a['file'],url=a['url'],differences=diff,**{k:b.get(k) for k in keys+['retrieved','size']})
        if 'sha256' in diff:
            dst=BASE/'changed'/str(num)/(sha(a['file'].encode())[:24]+'.gz')
            dst.parent.mkdir(exist_ok=True,parents=True)
            if dst.exists():assert gzip.decompress(dst.read_bytes())==body
            else:dst.write_bytes(gzip.compress(body,mtime=0))
            rec['alternate_file']=str(dst)
        return rec
    print('read',num,len(todo),'new',len(seen),'previous')
    with log.open('a') as out, concurrent.futures.ThreadPoolExecutor(threads) as pool:
        for i,row in enumerate(pool.map(compare,todo)):
            print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
            seen[row['file']]=row
            if i%250==0:print(i,row['url'])
    print(Counter(tuple(r['differences']) for r in seen.values()))
if __name__=='__main__':run(*map(int,sys.argv[1:]))
