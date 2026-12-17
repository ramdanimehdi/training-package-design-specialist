"""Resolve real installed families. Optionally register bundled OFL fonts in the
current user's Linux font directory. No network, administrator or package manager."""
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

FONTS = Path(__file__).resolve().parents[1]/'assets'/'fonts'
SANS = ('Simplified Arabic','Noto Sans Arabic','Arial','Tahoma','DejaVu Sans')
BODY = ('Traditional Arabic','Noto Naskh Arabic') + SANS

def available():
    if not shutil.which('fc-list'):
        return set()
    result = subprocess.run(['fc-list',':lang=ar','--format=%{family}\\n'],
                            capture_output=True,text=True,check=True)
    return {f.strip() for line in result.stdout.splitlines() for f in line.split(',')}

def choose(names, body=False):
    return next((n for n in (BODY if body else SANS) if n in names),None)

def install():
    if not sys.platform.startswith('linux') or not shutil.which('fc-cache'):
        raise RuntimeError('Use the host font picker or bundled fonts directory')
    dest=Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'fonts'/'ramdani-arabic'
    checks=json.loads((FONTS/'sha256.json').read_text())
    for family in ('NotoSansArabic','NotoNaskhArabic'):
        for weight in ('Regular','Bold'):
            name=family+'-'+weight+'.ttf'
            data=(FONTS/name).read_bytes()
            if hashlib.sha256(data).hexdigest()!=checks[name]:
                raise ValueError(name)
            dest.mkdir(parents=True,exist_ok=True)
            out=dest/name
            if out.exists() and out.read_bytes()==data:
                continue
            with out.open('xb') as stream:
                stream.write(data)
    if not (dest/'OFL.txt').exists():
        shutil.copyfile(FONTS/'OFL.txt',dest/'OFL.txt')
    subprocess.run(['fc-cache','-f',str(dest)],check=True)
    if not {'Noto Sans Arabic','Noto Naskh Arabic'} <= available():
        raise RuntimeError('Could not confirm Arabic fonts in fontconfig')

if __name__=='__main__':
    if sys.argv[1:]==['--install']:
        install()
    names=available()
    print(json.dumps({'titles_and_slides':choose(names),'word_body':choose(names,True),
                      'bundled_fonts':str(FONTS)}))
