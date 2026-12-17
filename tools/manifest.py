"""Record an export, or reviewed files already in Git's index, by path and digest."""
from pathlib import Path
import argparse,subprocess,hashlib
def write(items,path):
    lines=[hashlib.sha256(p.read_bytes()).hexdigest()+'  '+label+'\n' for label,p in sorted(items)]
    path.write_bytes(''.join(lines).encode())
    print(len(lines),'files in',path)
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--export',type=Path)
    g.add_argument('--release',action='store_true')
    args=ap.parse_args()
    if args.export:
        root=args.export
        assert (root/'index.html').is_file()
        write(((f.relative_to(root).as_posix(),f) for f in root.rglob('*') if f.is_file()),Path('verification/export.sha256'))
    else:
        out=Path('SHA256SUMS')
        files=[Path(p) for p in subprocess.check_output(['git','ls-files','-z']).decode().split('\0') if p and p!=str(out)]
        assert files and not any(p.parts[0] in ('dist','private','recovery-checks') or p.is_symlink() or p.suffix in ('.zip','.local') for p in files)
        subprocess.run(['git','diff','--exit-code','--quiet','--','.'],check=True)
        write(((str(p),p) for p in files),out)
if __name__=='__main__':main()
