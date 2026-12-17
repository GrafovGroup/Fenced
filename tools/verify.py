"""Offline integrity check. The release inventory covers all tracked files except itself."""
import argparse,hashlib,json,gzip,sys
from pathlib import Path
def digest(block):return hashlib.sha256(block).hexdigest()
def check(file,expected):
    p=Path(file)
    if p.is_absolute() or '..' in p.parts or not p.is_file() or p.is_symlink() or digest(p.read_bytes())!=expected:
        raise ValueError('Missing, unsafe or modified file: '+file)
def verify(output):
    todo={}
    for line in Path('SHA256SUMS').read_text().splitlines():
        h,p=line.split('  ',1)
        if p in todo:raise ValueError('Duplicate '+p)
        todo[p]=h;check(p,h)
    print('Verified',len(todo),'release files')
    orig={}
    for name in ('responses','flight'):
        for r in map(json.loads,Path('archive/'+name+'.jsonl').read_text().splitlines()):
            f=r['file']
            if f in orig or todo[f]!=r['sha256'] or Path(f).stat().st_size!=r['size']:raise ValueError(f)
            orig[f]=r
    for n in ('2','3'):
        seen=set()
        for r in map(json.loads,Path('archive/read-'+n+'.jsonl').read_text().splitlines()):
            f=r['file']
            if f in seen or orig[f]['url']!=r['url']:raise ValueError(f)
            seen.add(f)
            if r.get('alternate_file'):
                if digest(gzip.decompress(Path(r['alternate_file']).read_bytes()))!=r['sha256']:raise ValueError(f)
            elif r['sha256']!=orig[f]['sha256']:raise ValueError(f)
        if set(orig)!=seen:raise ValueError('Incomplete recheck '+n)
    print('Verified',len(orig),'originals and both comparison sets')
    if output:
        manifest={p:h for h,p in (line.split('  ',1) for line in Path('verification/export.sha256').read_text().splitlines())}
        files={p.relative_to(output).as_posix():digest(p.read_bytes()) for p in output.rglob('*') if p.is_file()}
        differences=sorted(p for p in files.keys()|manifest.keys() if files.get(p)!=manifest.get(p))
        if differences:raise ValueError('Export differences: '+repr(differences[:10]))
        print('Verified',len(files),'static export files by path and SHA-256')
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export',type=Path)
    verify(parser.parse_args().export)
