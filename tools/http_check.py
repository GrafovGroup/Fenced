"""Serve a separate static build. Check every file, route, redirect and captured error over loopback."""
import hashlib,http.client,json,sys,subprocess,re,concurrent.futures
from pathlib import Path
from urllib.parse import urlsplit,urljoin
def run(directory,output):
    service=subprocess.Popen([sys.executable,'-u','tools/serve.py',str(directory),'--port','0'],stdout=subprocess.PIPE,text=True)
    try:
        port=int(re.search(r'127\.0\.0\.1:(\d+)',service.stdout.readline())[1])
        tests=[]
        rows=list(map(json.loads,Path('archive/responses.jsonl').read_text().splitlines()))
        for r in rows:
            if r['kind'] not in ('page','query','error','redirect'):continue
            u=urlsplit(r['url'])
            assert u.hostname in ('fenced.ca','www.fenced.ca')
            path=u.path+('?' + u.query if u.query else '')
            hdrs={}
            if r['status']==301:hdrs={'Host':u.netloc,'X-Forwarded-Proto':u.scheme}
            tests.append((r['url'],path,hdrs,r['status'],r['location'],None))
        for f in sorted(directory.rglob('*')):
            if f.is_file():
                path='/'+f.relative_to(directory).as_posix()
                if path.endswith('/index.html'):path=path[:-11] or '/'
                tests.append((None,path,{},200,None,hashlib.sha256(f.read_bytes()).hexdigest()))
        def test(t):
            original,path,hdrs,expected,location,digest=t
            conn=http.client.HTTPConnection('127.0.0.1',port,timeout=20)
            try:
                conn.request('GET',path,headers=hdrs)
                resp=conn.getresponse(); body=resp.read()
                loc=resp.getheader('Location')
                if loc:loc=urljoin(original,loc)
                ok=resp.status==expected and loc==location and (not digest or hashlib.sha256(body).hexdigest()==digest)
                return {'url':original or path,'status':resp.status,'expected':expected,'location':loc,'ok':bool(ok)}
            finally:conn.close()
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            results=list(pool.map(test,tests))
        errors=[r for r in results if not r['ok']]
        report=dict(ok=not errors,count=len(results),redirects=sum(r['expected'] in (301,308) for r in results),http404=sum(r['expected']==404 for r in results),exportFiles=sum(t[5]!=None for t in tests),failures=errors,tests=results)
        output.write_text(json.dumps(report,indent=1)+'\n')
        print(len(tests),'HTTP checks',report['redirects'],'redirects',report['exportFiles'],'files',len(errors),'failures',errors[:3])
        assert not errors
    finally:
        service.terminate();service.wait()
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
