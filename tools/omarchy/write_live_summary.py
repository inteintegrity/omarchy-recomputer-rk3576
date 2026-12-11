"""Write delivery details only after the image and independent checks pass."""
from pathlib import Path
import hashlib
import json

BASE = Path(__file__).resolve().parents[2]
OUT = BASE / 'artifacts/2026-12-10-omarchy-live'
image = json.loads((OUT / 'image-verification.json').read_text())
checks = json.loads((OUT / 'image-file-checks.json').read_text())
native = json.loads((OUT / 'native-validation.json').read_text())
owner = json.loads((OUT / 'owner-flow-test.json').read_text())
assert image['complete_gzip_decompression_hash_passed'] and image['gpt_crc_and_partition_arrays_passed']
assert checks['panfrost_in_initramfs_and_not_blacklisted'] and checks['graphical_target_and_owner_gate_checked']
assert native['nested_hyprland_quickshell_foot'] and owner['chosen_password_verified']
archive = OUT / (Path(image['compressed']).name)
assert hashlib.file_digest(archive.open('rb'), 'sha256').hexdigest() == image['compressed_sha256']
text = f'''Seeed reComputer RK3576 / Omarchy 4.6.0 图形镜像
构建日期：2026-12-10；修订 r3（首启、无线、蓝牙、设备权限、GPT、OpenCode 自动安装与视频硬解）

镜像：{archive.name}
压缩大小：{archive.stat().st_size / 1024**3:.2f} GiB
展开大小：12 GiB；使用 16GB 或更大的存储卡。
压缩包 SHA-256：{image['compressed_sha256']}
展开镜像 SHA-256：{image['raw_sha256']}

使用
1. 将该 .img.gz 写入备用存储卡，并验证写入结果。
2. 接入 HDMI、键盘和有线网络，上电启动。
3. 首次启动在 tty1 创建账号和至少 8 字符的密码。
4. 账号初始化完成后进入 Omarchy 图形登录，用自己的账号登录。
5. SSH 在建号后自动开放；有线网由 NetworkManager 自动获取地址。Wi-Fi 与蓝牙在开机时自动初始化。
没有默认账号、默认密码或预置 SSH 主机密钥。root 锁定。

构建组成
Arch Linux ARM + Omarchy/Settings 4.6.0、Hyprland 0.57.2、Quickshell、
Mesa 26.3.1、foot、文件管理器、PipeWire、Fcitx5 中文输入法和字体。
使用配套 6.1.172-vendor-rk35xx 内核、模块、固件及现有 loader。
默认板级 DTB 与新刷 Armbian 实机的原版 DTB 完全相同，没有应用 GPU 供电补丁。
与 2026-12-09 的控制台底座相比：移除 GPU 黑名单，在新镜像 initramfs 中提前
加载 Panfrost；建号后启动 greetd 图形登录；HDMI 桌面初始设置为 1080p60、缩放 1。

本次通过
- 修复后的实机已独立启动并完成重启复验；SSH、图形登录、Wi-Fi 自动重连和蓝牙均自动恢复。
- Wi-Fi 关联、DHCP、网关和 HTTPS 通过；蓝牙控制器上电与短时扫描通过。
- USB 键盘鼠标、GPU 着色器绘制回读、SD 8MiB 写入/fsync/读回哈希、RTC 读写通过。
- USB 摄像头普通用户采集通过：640x480 原始 10 帧；1080p MJPEG 自动曝光 90 帧约 20fps；
  手动 10ms 曝光测试 60 帧约 30fps，之后恢复自动曝光。测试未保存图像或视频。
- 经用户明确授权，临时 RKNN 2.5.0 库和 RK3576 模型完成三次合成输入推理；测试文件已删除。
- 板端独立前缀验证 ffmpeg-rockchip/MPP/RGA：H.264 1080p、H.265 1080p、H.265 4K 硬解通过；
  MPV 以 rkmpp 播放窗口、seek 和播放后设备释放通过。
- 新增交互式 bash 的 command_not_found 自动安装钩子；镜像未预装 opencode 时，
  联网首次输入 opencode 会走官方安装。
- 首次开机保留时间下限、密钥初始化完成标记、依赖服务重试，以及蓝牙 UART 和 GPT 自动位置校正已加入。
- 已连接真机，Armbian 中 Mali-G52/Panfrost 硬件渲染和短时 glmark2 渲染通过。
- 相同实机内核上，Omarchy 根文件系统中的 Arch Mesa 原生 EGL/GBM 硬件渲染通过。
- 在现有 GNOME 内嵌套运行 Hyprland：Quickshell 背景、顶栏、Dock 和 foot 窗口存在。
- 真实首次建号程序、弱密码/重试规则、用户初始化、Lua 配置、SSH/sudo 策略通过。
- GPT、两分区 ext4、loader/内核/原 DTB、uInitrd、Panfrost 模块、首次启动依赖通过。
- 完整 gzip 解压 SHA-256 与原始 12GiB 镜像一致；独立读取成品文件系统检查通过。
- 成品内没有测试账号、密码、网络凭据、machine-id、SSH 主机密钥或构建用私钥。

验证边界
修复配置已在真机验证；本次重新生成的 r3 文件仍需重新刷卡进行首次启动验收。
真机已验证直接 HDMI/KMS 登录与重启；断电冷启动、长期稳定性和 r3 全新介质首启仍待验收。
模拟声卡和 HDMI 的静音链路通过，实际发声/录音未测；蓝牙配对、音频与数据传输未测。
没有全量安装官方应用目录：浏览器、办公和 AI 应用等并非全部预装。RKNN SDK/运行库仍需另行安装。
系统 FFmpeg 未被替换；硬解通过 /opt/recomputer-video 的独立前缀与 ffmpeg-rk/ffprobe-rk/mpv-rk 入口提供。
OpenCode 未预装进镜像，首次输入命令时由官方源安装。
采用 U-Boot + ext4，未移植 EFI/Btrfs 快照、工厂重置、休眠及通用引导器切换。
滚动升级入口与包升级/删除事务保留打样保护；尚无板级升级回退方案。
首次启动会按实际 SD 卡位置校正 GPT 备份头；没有自动扩容，较大卡剩余空间不会分配给根分区。
本次修复真机 Omarchy 服务和设备配置，并按用户明确授权校正 GPT 元数据；未替换内核/DTB、未移动分区或克隆个人系统。
2026-12-10 构建后清理：未压缩整盘镜像、partitions/ 中间文件、电脑侧原生测试包以及
板端 /media/root-rw/omarchy-live-20261210 测试目录已清理；其辅助进程已结束。
成品 .img.gz、校验文件、构建 rootfs、软件缓存和验证记录保留。原生测试包可从保留的
集成 rootfs 重新生成，未压缩镜像可重新解压，分区中间文件可从镜像提取或重建。

证据
native-validation.json：实机原生 EGL 与嵌套桌面证据、范围及日志哈希。
owner-flow-test.json：当前镜像配置下的真实首次建号验证。
image-verification.json：GPT、分区与完整压缩/解压校验。
image-file-checks.json：从成品文件系统独立读取的核对结果。
source-manifest.json、installed-packages.txt：固定来源和软件版本。
build-decisions.json：初版保留原 DTB 的构建决策。\nfirstboot-recovery.json：r2 首启修复与实际 systemd 失败恢复测试。\n../2026-12-10-gui-repair/function-audit.json：重建前完成的整机及摄像头检查。\n../2026-12-10-video-hwaccel/verification.json：板端硬解构建、FFmpeg/MPV 验收与 CPU 对比。\n../2026-12-10-opencode-autoload/verification.json：opencode 安装与终端自动安装钩子验收。

复现入口
tools/omarchy/prepare_live.sh：复制旧集成根文件系统，生成独立真机测试包。
tools/omarchy/native_prepare.sh / native_nested.sh：在独立目录执行真机测试。
tools/omarchy/record_native_validation.py：核对采集的原生图形证据。
tools/omarchy/configure_live.py：生成独立 UUID 和图形启动配置。
tools/omarchy/finalize_live.sh / test_live_owner.sh：initramfs、包状态和首次建号检查。
tools/omarchy/make_filesystems.sh --live：构建两个文件系统和整盘压缩镜像。
tools/omarchy/check_live_image.py / write_live_summary.py：成品验证及本文档。
'''
(OUT / 'README.txt').write_text(text, 'utf-8')
print(json.dumps({'image': str(archive.resolve()), 'compressed_gib': round(archive.stat().st_size / 1024**3, 2),
                  'raw_gib': 12, 'readme': str((OUT / 'README.txt').resolve())}, ensure_ascii=False))
