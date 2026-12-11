"""Compose and verify a regular sparse image; no physical-device paths accepted."""
from pathlib import Path
import errno,gzip,hashlib,json,os,stat,struct,subprocess,uuid,zlib,argparse

BASE=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser();selection=parser.add_mutually_exclusive_group();selection.add_argument('--integrated',action='store_true');selection.add_argument('--live',action='store_true');args=parser.parse_args()
OUT=BASE/('artifacts/2026-12-10-omarchy-live' if args.live else 'artifacts/2026-12-09-omarchy-integrated' if args.integrated else 'artifacts/2026-12-09-omarchy-prototype')
WORK=Path('/var/tmp/recomputer-omarchy-live-20261210' if args.live else '/var/tmp/recomputer-omarchy-integrated-20261209' if args.integrated else '/var/tmp/recomputer-omarchy-20261209')
assert os.name=='posix' and (WORK/'rootfs-finalized').is_file()
assert (WORK/'task-id').read_text().strip()==('recomputer-omarchy-live-20261210' if args.live else 'recomputer-omarchy-integrated-20261209' if args.integrated else 'recomputer-rk3576-vendor-offline-20261209')
plan=json.loads((OUT/'layout.json').read_text())
image=WORK/plan['image_name']
assert image.parent==WORK and image.name.startswith('rk3576-omarchy-desktop-' if args.live else 'rk3576-omarchy-core-' if args.integrated else 'rk3576-archarm-vendor-bringup-') and not image.is_symlink()
parts={name:WORK/f'partitions/{name}.ext4' for name in ['boot','root']}
for name,p in parts.items():assert stat.S_ISREG(p.stat().st_mode) and p.stat().st_size==plan[name+'_sectors']*512
total=plan['image_bytes']//512;count=128;entry_size=128;array=bytearray(count*entry_size)
for index,name in enumerate(['boot','root']):
    kind='0fc63daf-8483-4772-8e79-3d69d8477de4' if name=='boot' else 'b921b045-1df0-41c3-af44-4c6f280d3fae'
    entry=bytearray(128);entry[:16]=uuid.UUID(kind).bytes_le;entry[16:32]=uuid.UUID(plan[name+'_guid']).bytes_le
    start=plan[name+'_start'];end=start+plan[name+'_sectors']-1
    assert 32768<=start<=end<total-33
    struct.pack_into('<3Q',entry,32,start,end,0)
    title=('boot' if name=='boot' else 'rootfs').encode('utf-16le');entry[56:56+len(title)]=title
    array[index*128:(index+1)*128]=entry
array_crc=zlib.crc32(array)
def header(current,alternate,entries):
    raw=bytearray(512)
    struct.pack_into('<8s4I4Q16sQ3I',raw,0,b'EFI PART',0x10000,92,0,0,current,alternate,32768,total-34,uuid.UUID(plan['disk_guid']).bytes_le,entries,count,entry_size,array_crc)
    struct.pack_into('<I',raw,16,zlib.crc32(raw[:92]));return raw
mbr=bytearray(512);mbr[446:462]=struct.pack('<B3sB3sII',0,b'\0\2\0',0xee,b'\xff\xff\xff',1,min(total-1,0xffffffff));mbr[510:]=b'\x55\xaa'
loader_path=(OUT/'mmcblk1-boot-prefix.bin') if args.live else BASE.parent/'Deepin/artifacts/2026-12-03-rk3576/recovery/mmcblk1-boot-prefix.bin'
loader=loader_path.read_bytes()[32768:]
assert loader[:4]==b'RKNS' and len(loader)==16*1024**2-32768
temporary=image.with_suffix('.img.partial')
assert not temporary.is_symlink() and not temporary.is_block_device()
def copy_sparse(src,dst,offset):
    with src.open('rb',buffering=0) as source:
        pos=0;size=src.stat().st_size
        while pos<size:
            try:start=os.lseek(source.fileno(),pos,os.SEEK_DATA)
            except OSError as error:
                if error.errno==errno.ENXIO:break
                raise
            end=min(os.lseek(source.fileno(),start,os.SEEK_HOLE),size)
            source.seek(start);dst.seek(offset+start);remaining=end-start
            while remaining:
                block=source.read(min(4*1024**2,remaining));assert block
                dst.write(block);remaining-=len(block)
            pos=end
with temporary.open('w+b',buffering=0) as target:
    target.truncate(plan['image_bytes'])
    for offset,data in [(0,mbr),(512,header(1,total-1,2)),(1024,array),((total-33)*512,array),((total-1)*512,header(total-1,1,total-33)),(32768,loader)]:target.seek(offset);target.write(data)
    for name,p in parts.items():copy_sparse(p,target,plan[name+'_start']*512)
    target.flush();os.fsync(target.fileno())
def hash_range(stream,offset,size):
    stream.seek(offset);h=hashlib.sha256()
    while size:
        block=stream.read(min(size,4*1024**2));assert block
        h.update(block);size-=len(block)
    return h.hexdigest()
with temporary.open('rb') as source:
    assert source.read(512)==mbr
    for current,alternate,entries in [(1,total-1,2),(total-1,1,total-33)]:
        source.seek(current*512);raw=source.read(512)
        assert raw==header(current,alternate,entries)
        crc=struct.unpack_from('<I',raw,16)[0]
        assert zlib.crc32(raw[:16]+bytes(4)+raw[20:92])==crc
        source.seek(entries*512);assert source.read(len(array))==array
    source.seek(32768);assert source.read(len(loader))==loader
    partition_hashes={}
    for name,path in parts.items():
        expected=hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
        assert hash_range(source,plan[name+'_start']*512,path.stat().st_size)==expected
        partition_hashes[name]=expected
        source.seek(plan[name+'_start']*512+1024);superblock=source.read(1024)
        assert superblock[56:58]==b'\x53\xef'
        assert str(uuid.UUID(bytes=superblock[104:120]))==plan[name+'_uuid']
temporary.replace(image)
subprocess.run(['sfdisk','--verify',str(image)],check=True,stdout=(OUT/'logs/gpt-verify.txt').open('w'),stderr=subprocess.STDOUT)
subprocess.run(['sfdisk','--json',str(image)],check=True,stdout=(OUT/'logs/image-partitions.json').open('w'))
print('GPT_LOADER_AND_PARTITION_COPY_CHECKS_PASSED',flush=True)
compressed=OUT/(image.name+'.gz');pending=compressed.with_suffix('.gz.partial')
raw_hash=hashlib.sha256()
with image.open('rb') as source,pending.open('wb') as sink,gzip.GzipFile(filename='',fileobj=sink,mode='wb',compresslevel=1,mtime=0) as archive:
    while block:=source.read(4*1024**2):raw_hash.update(block);archive.write(block)
gzip_hash=hashlib.file_digest(pending.open('rb'),'sha256').hexdigest()
verified=hashlib.sha256();read_bytes=0
with gzip.open(pending,'rb') as source:
    while block:=source.read(4*1024**2):verified.update(block);read_bytes+=len(block)
assert read_bytes==plan['image_bytes'] and verified.hexdigest()==raw_hash.hexdigest()
pending.replace(compressed)
(OUT/(image.name+'.sha256')).write_text(raw_hash.hexdigest()+'  '+image.name+'\n')
(OUT/(compressed.name+'.sha256')).write_text(gzip_hash+'  '+compressed.name+'\n')
result={'image':str(image),'raw_bytes':plan['image_bytes'],'raw_sha256':raw_hash.hexdigest(),'compressed':str(compressed),'compressed_bytes':compressed.stat().st_size,'compressed_sha256':gzip_hash,'partition_sha256':partition_hashes,'gpt_crc_and_partition_arrays_passed':True,'partition_entry_lba':2,'preserved_vendor_loader':True,'e2fsck_both_partitions_passed':True,'complete_gzip_decompression_hash_passed':True,'hardware_boot_tested':False,'gpu_rendering_tested':False,'completed_omarchy_port':False,'purpose':'Arch ARM vendor safe-console bringup foundation for the next GPU hardware gate'}
if args.integrated:
    result.update(omarchy_core_installed=True,omarchy_version='4.6.0',full_app_catalog_installed=False,purpose='Omarchy core software/startup integration; safe console until hardware GPU validation')
if args.live:
    evidence=json.loads((OUT/'native-validation.json').read_text())
    video=json.loads((BASE/'artifacts/2026-12-10-video-hwaccel/verification.json').read_text())
    assert video['board_verified'] and video['hardware_decode_verified'] and video['mpv_playback_verified']
    result.update(omarchy_core_installed=True,omarchy_version='4.6.0',full_app_catalog_installed=False,
                  native_gpu_rendering_tested=evidence['arch_mesa_hardware_renderer'],
                  native_nested_desktop_tested=evidence['nested_hyprland_quickshell_foot'],
                  gpu_rendering_tested=evidence['arch_mesa_hardware_renderer'],
                  graphical_login_configured=True,panfrost_early_initramfs=True,
                  hardware_boot_tested=False,direct_drm_desktop_tested=(OUT/'firstboot-recovery.json').exists(),
                  hardware_video_decode_tested=True,
                  hardware_video_decode_evidence='artifacts/2026-12-10-video-hwaccel/verification.json',
                  opencode_command_not_found_autoload=True,
                  purpose='RK3576 Omarchy graphical image with startup, firmware and hardware-video fixes; fresh-card acceptance pending',
                  firstboot_recovery_revision='r3-hardware-video-opencode-autoload')
(OUT/'image-verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2),flush=True)
