from pathlib import Path
import base64,json,tarfile,re
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
ROOT=Path('/var/tmp/recomputer-omarchy-20261209/rootfs')
urls=[line.strip() for line in (OUT/'download-plan.urls').read_text().splitlines() if line.startswith('https://')]
assert urls and all(u.startswith('https://arm-stable-mirror.omarchy.org/aarch64/') for u in urls)
by_filename={}
for repo in ['core','extra','alarm']:
    with tarfile.open(ROOT/f'var/lib/pacman/sync/{repo}.db','r:*') as tar:
        for member in tar:
            if not member.isfile() or not member.name.endswith('/desc'):continue
            text=tar.extractfile(member).read().decode();fields={}
            for block in re.split(r'\n\s*\n',text.strip()):
                lines=block.splitlines()
                if lines and lines[0].startswith('%'):fields[lines[0].strip('%')]=lines[1:]
            by_filename[fields['FILENAME'][0]]={'name':fields['NAME'][0],'filename':fields['FILENAME'][0],'version':fields['VERSION'][0],'sha256':fields['SHA256SUM'][0],'bytes':int(fields['CSIZE'][0]),'signature_base64':fields.get('PGPSIG',[''])[0]}
rows=[]
for url in urls:
    name=url.rsplit('/',1)[-1]
    assert name in by_filename
    rows.append({**by_filename[name],'url':url})
(OUT/'download-plan.json').write_text(json.dumps({'packages':rows,'count':len(rows),'bytes':sum(x['bytes'] for x in rows),'metadata_source':'Isolated target root pacman resolver and frozen sync databases'},indent=2))
print('Resolved package download plan:',len(rows),'packages,',sum(x['bytes'] for x in rows)//1024**2,'MiB')
