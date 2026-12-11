"""Relocate only the backup GPT metadata of this two-partition SD image."""
from pathlib import Path
import hashlib,json,os,struct,subprocess,zlib
assert os.geteuid()==0
profile=Path('/etc/recomputer-omarchy.json')
if not profile.exists():raise SystemExit('Not an RK3576 Omarchy image')
assert json.loads(profile.read_text())['profile']=='rk3576-omarchy-desktop-20261210'
root_source=subprocess.check_output(['findmnt','-n','-o','SOURCE','/'],text=True).strip()
if root_source!='/dev/mmcblk1p2':
 print('GPT relocation skipped: root is not this SD image');raise SystemExit(0)
disk=Path('/dev/mmcblk1');last=int(Path('/sys/class/block/mmcblk1/size').read_text())-1
def header_ok(h):
 assert h[:8]==b'EFI PART'
 size=struct.unpack_from('<I',h,12)[0];assert 92<=size<=512
 expected=struct.unpack_from('<I',h,16)[0]
 assert zlib.crc32(h[:16]+bytes(4)+h[20:size])==expected
with disk.open('rb',buffering=0) as f:
 prefix=f.read(34*512);h=prefix[512:1024];header_ok(h)
 old_backup=struct.unpack_from('<Q',h,32)[0]
 assert struct.unpack_from('<Q',h,72)[0]==2 and struct.unpack_from('<II',h,80)==(128,128)
 table=prefix[1024:1024+16384]
 assert zlib.crc32(table)==struct.unpack_from('<I',h,88)[0]
 partitions=[struct.unpack_from('<QQ',table,i*128+32) for i in range(128) if table[i*128:i*128+16]!=bytes(16)]
 assert len(partitions)==2 and partitions[0]==(32768,1081343) and partitions[1][0]==1081344
 assert partitions[1][1]<last-33 and old_backup<=last
 if old_backup==last:
  f.seek(last*512);header_ok(f.read(512))
  print('GPT backup already at device end');raise SystemExit(0)
 f.seek((old_backup-32)*512);old_tail=f.read(33*512);header_ok(old_tail[-512:])
backup=Path('/var/lib/recomputer-gpt-backup');backup.mkdir(mode=0o700,exist_ok=True)
(backup/'primary-before.bin').write_bytes(prefix)
(backup/'backup-before.bin').write_bytes(old_tail)
(backup/'layout-before.json').write_text(json.dumps({'old_backup_lba':old_backup,'backup_start_lba':old_backup-32,'sector_size':512},indent=2))
subprocess.run(['sfdisk','--no-reread','--no-tell-kernel','--relocate','gpt-bak-std',str(disk)],check=True)
with disk.open('rb',buffering=0) as f:
 after=f.read(34*512);new_header=after[512:1024];header_ok(new_header)
 assert after[1024:1024+16384]==table and new_header[56:72]==h[56:72]
 assert struct.unpack_from('<Q',new_header,32)[0]==last
 f.seek(last*512);header_ok(f.read(512))
print(json.dumps({'gpt_backup_relocated':True,'partition_entries_unchanged':True,'last_lba':last}))

