RK3576 vendor 路线二：离线打样工具

后续新增：核心 Omarchy 软件 / 启动集成已独立完成，见 INTEGRATED-README.txt。
下文描述最初的安全控制台底座，其镜像及根文件系统保持不变。

当前产物是 Arch Linux ARM + vendor 6.1.172 的安全控制台/GPU 验证底座，
不是已经完成、经过实机验证的完整 Omarchy 系统。

产物目录：D:\rk3576\Omarchy\artifacts\2026-12-09-omarchy-prototype
WSL 工作目录：archlinux 的 /var/tmp/recomputer-omarchy-20261209
脚本只接受上述任务工作目录，没有物理刷卡或连接开发板的步骤。

已完成的流程
1. verify_bsp.py：按原始 manifest 核对 boot、modules、firmware、loader 归档。
2. download_rootfs.py：从官方 HTTPS 镜像缓存 generic aarch64 rootfs、MD5、签名。
3. prepare_rootfs.sh：检查官网公布公钥指纹和签名，保留 Unix 元数据解包；
   使用 Cortex-A53/A72 的 QEMU 用户态检查。构建工具仅使用既有 Arch WSL，
   在主机侧额外安装 dtc/libyaml，没有升级 Windows 或主机发行版。
4. prepare_dtb.sh / verify_dtb_patch.py：编译 overlay，离线应用到 DTB 副本，
   语义比较只允许 power-controller 新增 gpu-supply；原 DTB 保留。
5. build_bsp_packages.py / build_bsp_packages.sh：生成独立 aarch64 BSP 包。
   内核 pkgrel=2：不把 depmod 会重建的索引当作不可变包文件。
   固件 pkgrel=1：放在 vendor-rk3576 子目录，内核参数指定搜索路径，
   避免直接覆盖 Arch 的固件包；真实外设仍待验证。
6. prepare_download_plan.sh / cache_arm_packages.py：目标 pacman 解析依赖，
   电脑侧并行下载及 SHA-256 核对，再导入 Linux cache，由目标 pacman 验签。
   sync-db 与包清单一并冻结，避免重建时混用滚动版本。
7. install_rootfs.sh：在 ARM 容器中更新基础包，安装最小图形工具和配套 BSP。
   此处没有安装/激活完整 Omarchy 桌面，Omarchy 4.6 清单另行暂存。
8. verify_and_finalize.sh：执行真实首启账号流程、密码边界及 SSH/sudo 策略测试，
   检查图形程序版本、模块版本和 initramfs，并清理所有测试账号/默认凭据。
9. make_filesystems.sh / assemble_image.py：只格式化任务目录的常规文件；
   组装全新 UUID/GUID 的 GPT、保留 loader 区，e2fsck 检查两分区，
   比较分区流哈希，生成 gzip 后完整解压再核对 SHA-256。
10. check_image_files.py：独立读取成品文件系统，检查启动配置、BSP、DTB、
    uInitrd CRC 和账户状态，避免只检查构建目录。

构建目录是任务专用 Linux 根文件系统，配置/清理脚本会修改它。
不要把任何个人使用中的 Linux 根目录放到该路径，也不要拿脚本操作 /dev/sdX。
若重新运行构建，应按完整链重新生成/验证，不把旧验证报告当新镜像的依据。
prepare_download_plan 需要在首次升级之前生成；已有完整缓存时不重新解析旧阶段。

验证镜像默认行为
- 内核：6.1.172-vendor-rk35xx；原 DTB 和已知 boot.scr 为默认。
- 默认 multi-user.target 控制台，Panfrost 自动及显式加载在内核参数中禁用。
- 候选 DTB、dtbo 与 armbianEnv.gpu-test.example 单独存放，没有自动启用。
- 首次启动需 HDMI/键盘创建自己的用户名和至少 8 字符密码；没有默认用户密码。
- root 锁定，SSH 在账号完成后才启动，使用该账号密码；sudo 使用 wheel 组。
- 有线网络 DHCP，无固定 IP；每次安装生成自己的 machine-id 和 SSH host keys。
- 压缩镜像约 1.35GiB，解压后 8GiB；写卡需能容纳完整镜像，普通标称 8GB 卡不够。
- 目前没有自动根分区扩容、完整 Omarchy UI、板级更新回退或已验证休眠能力。

本轮已验证
GPU DTB 编译/引用/单属性语义差异；根文件系统 GPG；BSP/包哈希及签名；
A53/A72 基础用户态仿真；真实建号/弱密码/重试/权限/SSH 规则；
Hyprland/foot 的二进制启动检查；配套模块与 uInitrd；GPT 与文件系统；完整 gzip 哈希。

仍需实机完成
首次启动与控制台/网口/USB；当前板子实际启动固件和 DTB 的身份核对；
受控 GPU 候选试载、延迟加载及多次冷启动；EGL/GBM/DRM 与最小 Hyprland；
随后才接入 Omarchy 4.6、网络服务切换、首启生命周期及更新/回退。
没有板子时，QEMU 用户态不能证明 RK3576 电源域、Mali 或 HDMI 已正常。

原 Deepin 发布镜像和现有物理 SD 卡未被这些脚本修改，也没有上传或提交 GitLab。
