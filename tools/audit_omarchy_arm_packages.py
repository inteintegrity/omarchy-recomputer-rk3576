"""Read repository databases only; never install or execute remote packages."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import argparse,csv,hashlib,io,json,re,subprocess,tarfile,urllib.request

OUT=Path(__file__).resolve().parents[1]/'artifacts/2026-12-08-omarchy-research/migration-plan'
CACHE=OUT/'source-cache'
DB=OUT/'repository-metadata'
DB.mkdir(parents=True,exist_ok=True)
parser=argparse.ArgumentParser()
parser.add_argument('--cached',action='store_true')
args=parser.parse_args()
previous=json.loads((OUT/'package-audit.json').read_text(encoding='utf-8')) if args.cached else None
def names(path):
    result=[]
    for line in path.read_text(encoding='utf-8').splitlines():
        line=line.split('#',1)[0].strip()
        if line:result.append(line)
    return result
skips=set(names(CACHE/'stable-x86-only.txt'))
requested=list(dict.fromkeys(names(CACHE/'stable-base.txt')+names(CACHE/'stable-arm.txt')))
requested=[p for p in requested if p not in skips]
repos=[('omarchy','https://pkgs.omarchy.org/stable/aarch64/omarchy.db'),('core','https://arm-stable-mirror.omarchy.org/aarch64/core/core.db'),('extra','https://arm-stable-mirror.omarchy.org/aarch64/extra/extra.db'),('alarm','https://arm-stable-mirror.omarchy.org/aarch64/alarm/alarm.db')]
packages={};providers={};databases=[]
for repo,url in repos:
    print('Reading '+repo+' package metadata',flush=True)
    row={'repository':repo,'url':url}
    try:
        database_path=DB/(repo+'.db')
        if args.cached:
            data=database_path.read_bytes()
            original=next(x for x in previous['databases'] if x['repository']==repo)
            assert hashlib.sha256(data).hexdigest()==original['sha256'],'Cached metadata changed'
            row['http_status']=original['http_status']
            row['downloaded_at']=previous['checked_at']
        else:
            req=urllib.request.Request(url,headers={'User-Agent':'RK3576-Omarchy-feasibility-audit/1.0'})
            with urllib.request.urlopen(req,timeout=30) as response:
                data=response.read(32*1024*1024+1)
                assert len(data)<=32*1024*1024,'Metadata size limit exceeded'
                row['http_status']=response.status
            database_path.write_bytes(data)
        row.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        count=0
        if data.startswith(bytes.fromhex('28b52ffd')):
            converted=DB/(repo+'.metadata.tar')
            subprocess.run(['tar','-cf',str(converted),'@'+str(database_path)],check=True,capture_output=True)
            archive=tarfile.open(converted,mode='r:')
            row['parser']='Windows bsdtar converted zstd archive; metadata not extracted to filesystem'
        else:
            archive=tarfile.open(fileobj=io.BytesIO(data),mode='r:*')
        with archive:
            for member in archive:
                if not member.isfile() or not member.name.endswith('/desc'):continue
                assert member.size<=1024*1024
                desc=archive.extractfile(member).read().decode('utf-8')
                fields={}
                for section in re.split(r'\n\s*\n',desc.strip()):
                    lines=section.splitlines()
                    if lines and lines[0].startswith('%'):fields[lines[0].strip('%')]=lines[1:]
                name=fields['NAME'][0]
                entry={'name':name,'version':fields.get('VERSION',[''])[0],'architecture':fields.get('ARCH',[''])[0],'repository':repo,'filename':fields.get('FILENAME',[''])[0]}
                packages.setdefault(name,entry)
                for value in fields.get('PROVIDES',[]):providers.setdefault(re.split(r'[<>=]',value,1)[0],entry)
                count+=1
        row['package_count']=count
        row['parsed']=True
        print(repo+': '+str(count)+' package entries',flush=True)
    except Exception as error:
        row.update(parsed=False,error=str(error))
        print(repo+': '+str(error),flush=True)
    databases.append(row)
rows=[]
for name in requested:
    entry=packages.get(name) or providers.get(name)
    rows.append({'requested':name,'available_in_checked_metadata':entry is not None,'resolved_name':entry['name'] if entry else '', 'repository':entry['repository'] if entry else '', 'version':entry['version'] if entry else '', 'architecture':entry['architecture'] if entry else ''})
prerequisites={name:packages.get(name) or providers.get(name) for name in ['omarchy','omarchy-settings','linux-aarch64','mkinitcpio','btrfs-progs','cryptsetup','archlinuxarm-keyring','neovim']}
summary={'checked_at':datetime.now(timezone(timedelta(hours=8))).isoformat(),'omarchy_source_tag':'v4.6.0','requested_count':len(requested),'available_count':sum(x['available_in_checked_metadata'] for x in rows),'excluded_by_upstream_arm_policy':sorted(skips),'missing':[x['requested'] for x in rows if not x['available_in_checked_metadata']],'databases':databases,'packages':rows,'additional_prerequisites':prerequisites,'limitations':'Repository-name and PROVIDES availability only; not a recursive dependency solver, signature verification, package installation, ISA compatibility test, or RK3576 runtime test.'}
(OUT/'package-audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
with (OUT/'package-audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
print(json.dumps({k:summary[k] for k in ['requested_count','available_count','excluded_by_upstream_arm_policy','missing']},ensure_ascii=False,indent=2))
for name in ['hyprland','quickshell','mesa','greetd','uwsm','networkmanager','foot','qt6-base','qt6-declarative','xdg-desktop-portal-hyprland','omarchy-nvim']:
    print(json.dumps(packages.get(name) or providers.get(name) or {'name':name,'available':False},ensure_ascii=False))
