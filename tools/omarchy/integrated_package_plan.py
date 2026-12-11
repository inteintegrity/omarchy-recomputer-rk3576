from pathlib import Path
import json,tarfile,re,hashlib
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-integrated'
rows_by_file={}
for repo in ['omarchy','core','extra','alarm']:
 with tarfile.open(OUT/f'sources/{repo}.metadata.tar') as tar:
  for entry in tar:
   if not entry.isfile() or not entry.name.endswith('/desc'):continue
   text=tar.extractfile(entry).read().decode();fields={}
   for block in re.split(r'\n\s*\n',text.strip()):
    lines=block.splitlines()
    if lines and lines[0].startswith('%'):fields[lines[0].strip('%')]=lines[1:]
   filename=fields['FILENAME'][0]
   rows_by_file.setdefault(filename,{'name':fields['NAME'][0],'filename':filename,'version':fields['VERSION'][0],'sha256':fields['SHA256SUM'][0],'bytes':int(fields['CSIZE'][0]),'installed_bytes':int(fields.get('ISIZE',['0'])[0]),'signature_base64':fields.get('PGPSIG',[''])[0],'repository':repo})
urls=[s for s in (OUT/'download-plan.urls').read_text().splitlines() if s.startswith('https://')]
assert urls
rows=[]
for url in urls:
 assert url.startswith(('https://pkgs.omarchy.org/stable/aarch64/','https://arm-stable-mirror.omarchy.org/aarch64/'))
 item=rows_by_file[url.rsplit('/',1)[-1]];rows.append({**item,'url':url})
names={row['name']:row for row in rows}
assert names['omarchy']['version'].split('-')[0]==names['omarchy-settings']['version'].split('-')[0]=='4.6.0'
assert not any(n.startswith(('linux-aarch64','linux-rpi','linux-omarchy','limine','omarchy-boot')) for n in names)
plan={'count':len(rows),'bytes':sum(x['bytes'] for x in rows),'installed_bytes':sum(x['installed_bytes'] for x in rows),'packages':rows,'paired_omarchy_version':'4.6.0','source_commit':'1b37ae97a9c2f52ed8ad156182f6b6505175d10e','scope':'Core desktop, Chinese input, networking and audio; not the entire preinstalled application catalog','metadata_sha256':{repo:hashlib.file_digest((OUT/f'sources/{repo}.db').open('rb'),'sha256').hexdigest() for repo in ['omarchy','core','extra','alarm']}}
(OUT/'download-plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
print('Resolved',plan['count'],'packages, download',round(plan['bytes']/1024**2),'MiB, installed',round(plan['installed_bytes']/1024**2),'MiB')
for name in ['omarchy','omarchy-settings','hyprland','quickshell','qt6-base','owe']:print(name,names.get(name,{}).get('version'))
