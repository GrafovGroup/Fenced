"""Preserve Next.js public route representations. Re-run to extend an interrupted capture."""
from capture import Path,records,read,save,BASE,json,Counter,concurrent
def run():
    m=BASE/'flight.jsonl'
    seen={row['url']:row for row in map(json.loads,m.read_text().splitlines())} if m.exists() else {}
    urls=[u for u,r in records.items() if r['kind'] in ('page','query') and u not in seen]
    print(len(urls),'additional public RSC requests')
    with m.open('a') as out, concurrent.futures.ThreadPoolExecutor(2) as pool:
        for r,b in pool.map(lambda url: read(url,True),urls):
            u=r['url']
            if b is None:print('unavailable',u);continue
            save(r,b,True)
            r.update(sources=['RSC: 1 • '+u],final_url=u,final_status=r['status'],request={'RSC':'1'})
            print(json.dumps(r,ensure_ascii=False),file=out,flush=True)
            seen[u]=r
    print(Counter((r['kind'],r['status'],r['type']) for r in seen.values()))
if __name__=='__main__':run()
