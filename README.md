# Omarchy for Seeed reComputer RK3576

在 **Seeed Studio reComputer RK3576 Dev Kit** 上运行 Omarchy 的社区移植项目。当前镜像为 **2026-12-10 r3**，基于 Arch Linux ARM 和 Omarchy 4.6.0。

**[下载系统镜像](https://huggingface.co/datasets/xxymood/omarchy-recomputer-rk3576)** · [构建说明](docs/BUILD.md) · [硬件验证](docs/VALIDATION.md) · [组件来源](docs/COMPONENTS.md)

![Omarchy desktop on reComputer RK3576](docs/images/desktop.png)

这是针对该板型的社区镜像和移植工具集，尚未成为 Omarchy 官方硬件支持。RK3588 尚未验证。

## 当前可用

- HDMI 1080p60 Hyprland / Quickshell 桌面，Panfrost / Mesa 硬件渲染。
- 首次启动创建自己的账户，随后进入图形登录；没有默认账号或密码。
- 有线网络、Wi-Fi 联网及重启自动重连。
- 蓝牙控制器启动和扫描，USB 键鼠及 USB 摄像头采集。
- FFmpeg RKMPP 硬解，MPV 使用 `rkmpp-copy` 播放；系统 FFmpeg 保持原样。
- PipeWire、Fcitx5 中文输入、foot 终端及 AI CLI 按需安装钩子。
- GPT、文件系统、完整解压哈希及全新卡首次启动验证。

## 下载和启动

1. 从 Hugging Face 下载 `rk3576-omarchy-desktop-20261210.img.gz` 和对应 `.sha256` 文件，验证下载哈希。
2. 将镜像写入用于这块板的存储卡，使用 **16GB 或更大**的卡。压缩约 **2.49GiB**，展开 **12GiB**。
3. 接入 HDMI、键盘和有线网络，启动后在 tty1 创建账户和至少 8 字符的密码。
4. 建号后进入图形登录；SSH 在初始化后开放。root 账户锁定。

压缩镜像 SHA-256：

```text
951064de161ccc4ce97655389552450503bc9d7c9dddf44d4af8bf822747389e
```

镜像和校验文件保存在 [Hugging Face](https://huggingface.co/datasets/xxymood/omarchy-recomputer-rk3576)。GitHub 保存移植脚本、文档和精选验证材料。

## 支持边界

当前使用配套 `6.1.172-vendor-rk35xx` BSP、原版板级 DTB、U-Boot 和 ext4。未应用候选 GPU 供电补丁；Panfrost 在 initramfs 中提前加载。

- 通用滚动升级、引导器切换和工厂重置保留打样保护，尚无验证完成的板级更新回退方案。
- 没有 Btrfs 快照或自动根分区扩容，完整官方应用目录未全部预装。
- MPV 直接零拷贝未通过；4K 快速配置仍有掉帧。10-bit H.265 只验证了 FFmpeg 解码。
- 实际音频发声/录音、蓝牙配对传输、断电冷启动、休眠和长期稳定性尚未完整验证。
- NPU 曾用临时 RKNN 运行库完成合成输入推理；镜像不预装完整 RKNN SDK。

完整证据及测试条件见 [硬件验证](docs/VALIDATION.md)。

## 源码结构

| 路径 | 内容 |
| --- | --- |
| `tools/omarchy/` | BSP 打包、根文件系统配置、initramfs、镜像组装与验证工具 |
| `tools/recomputer_firstboot.sh` | 被配置脚本复用的首启建号基础模板 |
| `tools/rk3576_image_remote.py` | 历史真机测试的 SSH 传输辅助工具 |
| `docs/` | 构建依赖、组件来源和验证说明 |
| `checksums/` | 发布镜像 SHA-256 |

脚本仍依赖原始 BSP 归档、阶段元数据和既有构建根目录，**当前不是克隆后即可一键完整重建的构建系统**。缺失输入和原始流程见构建说明。

## 反馈与许可

报告问题时请提供板型、镜像日期、内核版本、复现步骤和相关日志，并移除凭据。

感谢 Omarchy、Arch Linux ARM、Armbian、Seeed、Mesa 和 Rockchip 媒体栈项目。各组件及引用代码保留各自上游许可，本仓库不对第三方组件重新授权，详见 [组件说明](docs/COMPONENTS.md)。
