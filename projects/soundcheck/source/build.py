"""Build local plates or finish using existing ones. Requires the dependencies in README.md."""
from pathlib import Path
import os,sys,subprocess
root=Path(__file__).resolve().parent
os.chdir(root)
env=dict(os.environ,DINO_SOURCE=str(root),OPENBLAS_NUM_THREADS='1')
for k in ('SCALE','SIZE','SP'): env.pop(k,None)
def run(*a):subprocess.run(list(map(str,a)),check=True,env=env,cwd=root)
def py(f,*args):run(sys.executable,'-B',f,*args)
def good(p):
    p=Path(p)
    return p.is_file() and p.stat().st_size>10000 and p.read_bytes()[-8:-4]==b'IEND'
def plates():
    head=[n for n in list(range(22))+[23,24,25,26] if not good(f'studio/p{n:02}.png') or not Path(f'studio/p{n:02}.json').is_file()]
    body=[n for n in range(1,28) if not good(f'reaction/r{n:02}.png')]
    if head:py('studio.py',*head)
    if body:py('reply.py',*body)
    py('side.py')
    py('portrait.py',*range(7,46),*range(59,73))
def main():
    job=sys.argv[1] if len(sys.argv)>1 else 'all'
    if job not in ('all','plates','audio','finish','wide','tall'):raise SystemExit('all | plates | audio | finish | wide | tall')
    if job in ('all','plates'):plates()
    if job in ('all','audio','finish','wide','tall'):py('sound.py')
    for aspect in ('wide','tall'):
        if job in ('all','finish',aspect):run('node','edit.cjs',aspect)
if __name__=='__main__':main()
