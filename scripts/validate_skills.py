"""Validate canonical skills, generated standalone copy and distribution integrity."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import re
import sys
from zipfile import ZipFile
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_distributions import ROOT, SKILLS, MAIN, NAME, VERSION, ORCHESTRATOR, modules

errors = []
checks = 0


def check(ok, message):
    global checks
    checks += 1
    if not ok:
        errors.append(message)


def metadata(text, dirname, label):
    m = re.match(r'\A---\nname: ([^\n]+)\ndescription: ([^\n]+)\n---\n', text)
    check(m is not None, f'{label}: required frontmatter')
    if not m:
        return
    name, description = m.groups()
    check(bool(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name)) and len(name) <= 64,
          f'{label}: invalid name')
    check(name == dirname, f'{label}: folder/name mismatch')
    check(0 < len(description) <= 1024, f'{label}: invalid description')
    check('Mehdi Ramdani' in text and '@ramdanimehdi' in text, f'{label}: attribution')


def local_links(text):
    links = re.findall(r'\[[^\]]*\]\(([^\s)]+)\)', text)
    links += [x for x in re.findall(r'`([^`\n]+\.md)`', text) if '/' in x]
    return [x.split('#')[0] for x in links if not re.match(r'[a-z]+:', x) and x.split('#')[0]]


skills = sorted(SKILLS.glob('*/SKILL.md'))
check(len(skills) == 14, 'Expected exactly 14 canonical skills')
for skill in skills:
    metadata(skill.read_text(encoding='utf-8'), skill.parent.name, str(skill.relative_to(ROOT)))
for path in ROOT.rglob('*.md'):
    if '.git' in path.parts:
        continue
    text = path.read_text(encoding='utf-8')
    check(not re.search(r'training\s+bag', text, re.I), f'{path}: incorrect English naming')
    check('sk-' + 'proj-' not in text, f'{path}: unexpected credential marker')
    for link in local_links(text):
        check((path.parent / link).exists(), f'{path.relative_to(ROOT)}: missing {link}')

for required in ['README.md', 'AGENTS.md', 'CLAUDE.md', 'LICENSE', 'NOTICE.md']:
    check((ROOT / required).is_file(), f'Missing {required}')
check('MIT License' in (ROOT / 'LICENSE').read_text(), 'Original documented MIT license not retained')
check((MAIN / 'references/specialist-modules.md').read_text() == modules(), 'Embedded modules stale')
check((ORCHESTRATOR / 'references/design-matrix.md').read_bytes() == (MAIN / 'references/design-matrix.md').read_bytes(),
      'best-dif-orchestrator design matrix differs from the main skill')
check(re.fullmatch(r'\d+\.\d+\.\d+', VERSION) is not None, 'VERSION must be MAJOR.MINOR.PATCH')
for f in ['README.md', '.agents/skills/' + NAME + '/SKILL.md', '.agents/skills/' + NAME + '/references/workflow.md']:
    found = set(re.findall(r'\b\d+\.\d+\.\d+\b', (ROOT / f).read_text(encoding='utf-8')))
    check(found <= {VERSION}, f'{f}: version mention {sorted(found)} differs from VERSION {VERSION}')
standalone = ROOT / '.claude/skills' / NAME
check(len(list((ROOT / '.claude/skills').glob('*/SKILL.md'))) == 1, 'Expected one unified Claude skill')
for src in MAIN.rglob('*'):
    if src.is_file():
        dst = standalone / src.relative_to(MAIN)
        check(dst.is_file() and dst.read_bytes() == src.read_bytes(), f'Stale Claude copy: {src.name}')
for name in ['LICENSE', 'NOTICE.md']:
    check((standalone / name).read_bytes() == (ROOT / name).read_bytes(), f'Stale {name} in standalone')

with ZipFile(ROOT / 'dist' / f'{NAME}-claude.zip') as z:
    check(z.testzip() is None, 'Claude ZIP CRC failure')
    names = set(z.namelist())
    check(all(PurePosixPath(n).parts[0] == NAME and '..' not in PurePosixPath(n).parts for n in names), 'Unsafe or multi-root ZIP')
    check(f'{NAME}/SKILL.md' in names, 'Missing standalone SKILL.md')
    check(len([n for n in names if n.endswith('/SKILL.md')]) == 1, 'Not a single skill archive')
    for path in standalone.rglob('*'):
        if path.is_file():
            arc = f'{NAME}/{path.relative_to(standalone).as_posix()}'
            check(arc in names and z.read(arc) == path.read_bytes(), f'ZIP differs: {arc}')
            if path.suffix == '.md':
                for link in local_links(path.read_text()):
                    resolved = (path.parent / link).resolve()
                    check(resolved.is_relative_to(standalone.resolve()), f'External standalone dependency: {link}')

with ZipFile(ROOT / 'dist' / f'{NAME}-agent-skills.zip') as z:
    check(z.testzip() is None, 'Full ZIP CRC failure')
    check(len([n for n in z.namelist() if '/.agents/skills/' in n and n.endswith('/SKILL.md')]) == 14, 'Full ZIP missing canonical skills')
    check(not any('/projects/' in n or '/.git/' in n or '/input/' in n for n in z.namelist()), 'Private files in archive')
    for name in z.namelist():
        p = ROOT / PurePosixPath(name).relative_to(NAME)
        check(p.is_file() and z.read(name) == p.read_bytes(), f'Stale source archive: {name}')
plugin = ROOT / 'plugins' / NAME
for f in ['.claude-plugin/marketplace.json','.agents/plugins/marketplace.json']:
    source = json.loads((ROOT/f).read_text())['plugins'][0]['source']
    check(ROOT/(source if isinstance(source,str) else source['path']) == plugin, f'Wrong path {f}')
for f in ['plugin.json','.codex-plugin/plugin.json','.claude-plugin/plugin.json']:
    data = json.loads((plugin/f).read_text())
    check(data['name']==NAME and data['version']==VERSION, f'Invalid identity {f}')
check((ROOT/'dist/training-skill.zip').read_bytes()==(ROOT/'dist'/f'{NAME}-claude.zip').read_bytes(),'Skill mismatch')
with ZipFile(ROOT/'dist/training-plugin.zip') as z:
    check(z.testzip() is None and 'plugin.json' in z.namelist(),'Plugin ZIP')
    for p in standalone.rglob('*'):
        if p.is_file():
            check(z.read(f'skills/{NAME}/'+p.relative_to(standalone).as_posix())==p.read_bytes(),str(p))
for line in (ROOT / 'dist/SHA256SUMS.txt').read_text().splitlines():
    sha, name = line.split('  ', 1)
    check(hashlib.sha256((ROOT / 'dist' / name).read_bytes()).hexdigest() == sha, f'Bad checksum {name}')

for archive in (ROOT/'dist').glob('*.zip'):
    with ZipFile(archive) as z:
        check(not any(n.lower().endswith(('.ttf','.otf','.woff','.woff2','arabic_fonts.py')) for n in z.namelist()), f'Unexpected bundled fonts or installer in {archive.name}')
# Check the actual catalog shipped to every host and the offline feasibility filter.
import runpy
book=(MAIN/'references/methods-76.md').read_text(encoding='utf-8')
ids=[f'M{i:02d}' for i in range(1,77)]
check(re.findall(r'^### (M\d+) · ',book,re.M)==ids,'Catalog missing or duplicated methods')
check(re.findall(r'^\| (M\d+) \|',book,re.M)==ids,'Incorrect methods index')
for code in ids:
    card=book.split('### '+code+' · ')[-1].split('<a id=')[0]
    check(all(t in card for t in ['الاسم الأصلي','BEST','KSA','DIF','DBA','المدرب','المتدرب','التحقق','تنبيه','عن بُعد','أصل الفكرة']),f'Incomplete {code}')
select=runpy.run_path(str(MAIN/'scripts/select_methods.py'))['candidates']
def trial(k,minutes,people=15,parallel=3):
    return {c['code']:c for c in select('E',k,minutes,people,parallel,['متوسطة','دقة مطلوبة','متكرر'],'B2',change=2)}
check(trial('KS',10)['M32']['waves']==1,'Demo capacity')
check('M27' not in trial('S2',24) and 'M27' in trial('S2',25),'Simulation time')
check('M57' not in trial('S2',450) and trial('S2',458)['M57']['waves']==5,'Individual time')
check('M40' in trial('SK',18),'Game')
check(not any(set(trial(k,9999)) & {'M07','M18','M31','M45','M47','M65','M73'} for k in ['K','SK','KS','S1','S2','A']),'Restricted methods')
try:
    select('B','K',10,1,1,[],'D1')
    check(False,'Missing DIF accepted')
except ValueError:
    check(True,'DIF required')
diagram = (ROOT/'docs/mermaid-diagram.webp').read_bytes()
check(diagram[8:12]==b'WEBP' and diagram==(MAIN/'assets/mermaid-diagram.webp').read_bytes(), 'Missing or stale nine-role workflow')
for archive in (ROOT/'dist').glob('*.zip'):
    with ZipFile(archive) as z:
        copies=[n for n in z.namelist() if n.endswith('/mermaid-diagram.webp')]
        check(bool(copies) and all(z.read(n)==diagram for n in copies),f'Stale diagram {archive.name}')
print(f'{len(skills)} canonical skills; 1 standalone Claude skill; {checks} structural checks')
if errors:
    print('\n'.join(errors))
    sys.exit(1)
print('PASS: metadata, references, attribution, generated copies, archives, checksums')
