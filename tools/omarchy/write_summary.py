from pathlib import Path
import hashlib,json
BASE=Path(__file__).resolve().parents[2]
OUT=BASE/'artifacts/2026-12-09-omarchy-prototype'
def load(name):return json.loads((OUT/name).read_text(encoding='utf-8-sig'))
image=load('image-verification.json');files=load('image-file-checks.json');gpu=load('gpu-dtb-verification.json');owner=load('owner-flow-test.json');privacy=load('privacy-and-defaults.json');root=load('rootfs-source.json');units=load('systemd-unit-verification.json')
assert root['signature_verified'] and gpu['offline_overlay_application_passed'] and len(gpu['semantic_diff'])==1
assert owner['chosen_password_verified'] and owner['short_password_rejected'] and owner['sshd_policy_verified']
assert privacy['no_password_hashes'] and files['uInitrd_crc_and_architecture_verified'] and units['passed']
assert image['complete_gzip_decompression_hash_passed'] and image['gpt_crc_and_partition_arrays_passed']
compressed=OUT/Path(image['compressed']).name
assert compressed.is_file() and compressed.stat().st_size==image['compressed_bytes']
packages=[]
for filename in ['linux-recomputer-rk3576-vendor-6.1.172-2-aarch64.pkg.tar.zst','firmware-recomputer-rk3576-vendor-6.1.172-1-aarch64.pkg.tar.zst']:
    p=OUT/'packages'/filename
    packages.append({'file':filename,'bytes':p.stat().st_size,'sha256':hashlib.file_digest(p.open('rb'),'sha256').hexdigest()})
code_hashes={p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in Path(__file__).parent.iterdir() if p.is_file()}
summary={'date':'2026-12-09','route':2,'offline_foundation_complete':True,'completed_full_omarchy_port':False,'board_contacted':False,'physical_sd_written':False,'gpu_hardware_verified':False,'boot_on_board_verified':False,'image':compressed.name,'compressed_bytes':image['compressed_bytes'],'compressed_gib':round(image['compressed_bytes']/1024**3,3),'raw_bytes':image['raw_bytes'],'raw_sha256':image['raw_sha256'],'compressed_sha256':image['compressed_sha256'],'kernel':'6.1.172-vendor-rk35xx','packages':packages,'rootfs_signature_verified':True,'gpu_dtb_semantic_diff_verified':True,'owner_sudo_ssh_integration_verified':True,'filesystem_gpt_loader_hash_verified':True,'image_files_verified':True,'systemd_unit_syntax_verified':True,'default':'Original DTB, multi-user console, Panfrost blocked; first owner creates account','omarchy_layer':'4.6.0 manifest/reference configuration staged, not activated','code_sha256':code_hashes,'next_hardware_gates':['Safe-console first boot','Actual boot firmware/DTB identity','Controlled GPU supply candidate load and cold boot tests','EGL/GBM and minimal Hyprland rendering'],'existing_deepin_release_unchanged':True}
(OUT/'offline-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
text=f'''RK3576 Omarchy 路线二：离线准备结果（2026-12-09）

当前产物：Arch Linux ARM + vendor 6.1.172 的启动/GPU 验证底座。
它不是完整 Omarchy 桌面发行镜像；没有板子时不能验证首次启动或硬件渲染。

验证镜像：{compressed.name}
压缩大小：{image['compressed_bytes']:,} 字节（{image['compressed_bytes']/1024**3:.3f} GiB）
解压大小：{image['raw_bytes']:,} 字节（8 GiB）
压缩 SHA-256：{image['compressed_sha256']}
解压 SHA-256：{image['raw_sha256']}
原始稀疏镜像保留在 Arch WSL：{image['image']}
同目录 .sha256 文件可用于校验。现有 64GB 卡容量够用；本轮没有写卡。

已完成
- 原始 boot/modules/firmware/loader 归档哈希核对。
- 通用 Arch ARM rootfs 的官方公钥指纹与 GPG 签名验证。
- Cortex-A53/A72 基础用户态仿真，ARM 最小图形工具安装及二进制启动检查。
- GPU overlay 编译、离线应用及单属性语义比较；原 DTB 未改。
- 原内核/模块/DTB 打为 aarch64 本地包，配套 initramfs/uInitrd 生成并检查。
- 真实首启建号、用户名冲突、弱密码、密码不一致重试、sudo 和 SSH 策略检查。
- 无预置普通账户或密码；root 锁定；machine-id、SSH host keys 每卡生成。
- 主备 GPT、分区条目、loader、两分区 e2fsck、成品文件读取和完整 gzip 解压哈希检查。
- 首启/SSH systemd 单元的静态语法及依赖检查（不检查手册页面）。
- Omarchy 4.6 ARM 目标清单、nvim→neovim 映射和后续集成门槛暂存。

默认启动
默认原 DTB + 控制台模式，内核参数阻止 Panfrost 加载。候选 DTB、dtbo
和 armbianEnv.gpu-test.example 单独保留，没有自动启用。
首次启动通过 HDMI/键盘创建自己的账户，之后 SSH 才开放；网络使用有线 DHCP。
没有固定 IP 或默认密码。完整 Omarchy、自动扩容、更新回退和硬件 GPU 不在已验证范围。

板子恢复连接后
先确认安全控制台能启动及实际使用的固件/DTB，再准备串口与回退入口进行
受控候选试载；检查延迟加载、多次冷启动、EGL/GBM 和真实 Mali/Panfrost 渲染。
这些通过后再做完整 Omarchy 层、NetworkManager 接管及启动/更新生命周期。

文件说明
bsp/：原 DTB、候选 DTB、已编译 overlay。
packages/：本地 BSP 包；omarchy-integration/：仅暂存的完整系统集成清单。
*-verification.json、owner-flow-test.json、privacy-and-defaults.json：检查记录。
downloads/、package-recipes/、logs/ 是构建缓存和开发记录，不是要发布的镜像内容。
复现脚本位于 D:\\rk3576\\Omarchy\\tools\\omarchy，使用方法见该目录 README.txt。

本轮没有连接 RK3576、改写物理 SD 卡、修改原 Deepin 发布镜像或提交 GitLab。
'''
(OUT/'离线准备说明.txt').write_text(text,encoding='utf-8')
print(json.dumps({k:summary[k] for k in ['offline_foundation_complete','image','compressed_gib','gpu_hardware_verified','boot_on_board_verified','completed_full_omarchy_port']},ensure_ascii=False,indent=2))
