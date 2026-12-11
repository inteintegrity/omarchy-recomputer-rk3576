from pathlib import Path
import hashlib,json,shutil

BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
DEST=OUT/'package-recipes'
SOURCE=BASE.parent/'Deepin/artifacts/2026-12-03-rk3576/kernel-bundle'
TOOLS=Path(__file__).resolve().parent
assert json.loads((OUT/'bsp-verification.json').read_text())['kernel_release']=='6.1.172-vendor-rk35xx'
assert json.loads((OUT/'gpu-dtb-verification.json').read_text())['offline_overlay_application_passed']
def prepare(name,sources,description,license,depends,body,release=1):
    d=DEST/name;d.mkdir(parents=True,exist_ok=True)
    hashes=[]
    for filename,path in sources:
        target=d/filename
        if not target.exists():shutil.copyfile(path,target)
        digest=hashlib.file_digest(target.open('rb'),'sha256').hexdigest()
        assert digest==hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
        hashes.append(digest)
    words=lambda a:' '.join("'"+x+"'" for x in a)
    text=f'''pkgname={name}
pkgver=6.1.172
pkgrel={release}
pkgdesc='{description}'
arch=('aarch64')
license=('{license}')
depends=({words(depends)})
options=('!strip' '!debug')
source=({words([x[0] for x in sources])})
noextract=({words([x[0] for x in sources if x[0].endswith('.tar.gz')])})
sha256sums=({words(hashes)})

package() {{
{body}
}}
'''
    (d/'PKGBUILD').write_bytes(text.encode('utf-8'))
    return {'name':name,'pkgrel':release,'recipe':str(d/'PKGBUILD'),'source_hashes':dict(zip([x[0] for x in sources],hashes))}
kernel_sources=[('Image',SOURCE/'assets/Image'),('original.dtb',OUT/'bsp/dtb/original/rk3576-recomputer-rk3576-devkit.dtb'),('gpu-supply-candidate.dtb',OUT/'bsp/dtb/candidate/rk3576-recomputer-rk3576-devkit.dtb'),('modules.tar.gz',SOURCE/'modules.tar.gz'),('kernel.config',SOURCE/'assets/kernel.config'),('System.map',SOURCE/'assets/System.map'),('rebuild-initramfs.sh',TOOLS/'rebuild-initramfs.sh'),('mkinitcpio-rk3576.conf',TOOLS/'mkinitcpio-rk3576.conf'),('90-rk3576-initramfs.hook',TOOLS/'90-rk3576-initramfs.hook')]
kernel=prepare('linux-recomputer-rk3576-vendor',kernel_sources,'Archived matched vendor BSP for RK3576 bringup; GPU candidate untested','GPL-2.0-only',['kmod','mkinitcpio','uboot-tools'],'''  local k=6.1.172-vendor-rk35xx
  install -Dm0644 "$srcdir/Image" "$pkgdir/boot/Image"
  install -Dm0644 "$srcdir/original.dtb" "$pkgdir/boot/dtb/rockchip/rk3576-recomputer-rk3576-devkit.dtb"
  install -Dm0644 "$srcdir/gpu-supply-candidate.dtb" "$pkgdir/boot/dtb/rockchip/rk3576-recomputer-rk3576-devkit-gpu-supply-candidate.dtb"
  install -Dm0644 "$srcdir/kernel.config" "$pkgdir/boot/config-$k"
  install -Dm0644 "$srcdir/System.map" "$pkgdir/boot/System.map-$k"
  install -d "$pkgdir/usr/lib/modules"
  bsdtar -xpf "$srcdir/modules.tar.gz" -C "$pkgdir/usr/lib/modules"
  # These optional links point at absent Debian headers, not this Arch BSP.
  rm -f "$pkgdir/usr/lib/modules/$k/build" "$pkgdir/usr/lib/modules/$k/source"
  # depmod owns these generated indexes; package only the immutable inputs.
  for generated in modules.alias modules.alias.bin modules.builtin.alias.bin modules.builtin.bin modules.dep modules.dep.bin modules.devname modules.softdep modules.symbols modules.symbols.bin modules.weakdep; do
    rm -f "$pkgdir/usr/lib/modules/$k/$generated"
  done
  install -Dm0755 "$srcdir/rebuild-initramfs.sh" "$pkgdir/usr/bin/recomputer-rebuild-initramfs"
  install -Dm0644 "$srcdir/mkinitcpio-rk3576.conf" "$pkgdir/etc/mkinitcpio-rk3576.conf"
  install -Dm0644 "$srcdir/90-rk3576-initramfs.hook" "$pkgdir/usr/share/libalpm/hooks/90-rk3576-initramfs.hook"''',release=2)
firmware=prepare('firmware-recomputer-rk3576-vendor',[('firmware.tar.gz',SOURCE/'firmware.tar.gz')],'Archived board firmware, namespaced to avoid Arch package collisions','LicenseRef-upstream-firmware',[],'''  install -d "$pkgdir/usr/lib/firmware/vendor-rk3576"
  bsdtar -xpf "$srcdir/firmware.tar.gz" -C "$pkgdir/usr/lib/firmware/vendor-rk3576"''')
(OUT/'bsp-package-recipes.json').write_text(json.dumps([kernel,firmware],indent=2),encoding='utf-8')
print('BSP package recipes prepared with pinned SHA-256 sources.')
