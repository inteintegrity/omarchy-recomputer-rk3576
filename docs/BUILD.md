# 构建说明

## 当前状态

本仓库保存 2026-12-09 至 2026-12-10 的实际移植流程源码。脚本使用固定任务目录、标记文件及分阶段输出，不是从空目录自动重建发行版的构建器。

上传源码时未重新构建镜像或修改真机。`tools/omarchy/README.txt` 等历史说明对应早期控制台阶段；r3 的当前状态以根 README 和验证文档为准。

## 原始环境

- Windows 项目：`D:\rk3576\Omarchy`；WSL 中对应 `/mnt/d/rk3576/Omarchy`。
- prototype：`/var/tmp/recomputer-omarchy-20261209`。
- integrated：`/var/tmp/recomputer-omarchy-integrated-20261209`。
- graphical/r3：`/var/tmp/recomputer-omarchy-live-20261210`。
- 原始 BSP：相邻 `Deepin/artifacts/2026-12-03-rk3576`。这是共用资产路径，不是对 Deepin 用户态的依赖。

原始工具包括 Arch WSL、Python 3、QEMU aarch64 用户态模拟、systemd-nspawn、pacman/makepkg、mkinitcpio、U-Boot 工具、设备树工具、e2fsprogs 及 GPT 检查工具。Linux 构建根需要保留所有权、权限、ACL 和 xattr。

## 未放入 Git 的必要输入

| 输入 | 用途与原始位置 |
| --- | --- |
| Image、DTB、kernel.config、System.map | `kernel-bundle/assets/` 中归档的配套 vendor BSP |
| modules.tar.gz、firmware.tar.gz | `kernel-bundle/` 中的内核模块与固件 |
| mmcblk1-boot-prefix.bin | 原始 recovery loader 区，恢复备份未公开 |
| manifest、layout.json 及阶段 JSON | 原始 artifacts 中的校验、布局及阶段状态 |
| Arch Linux ARM rootfs、包缓存 | 原始脚本下载并固定的用户态输入 |
| integrated 根文件系统 | `prepare_live.sh` 的前置阶段输出 |
| prefix.tar.gz | r3 私有视频前缀预编译产物，固定源码版本见组件说明 |

下载已发布的整盘镜像不会自动补齐这些输入。Armbian 或 Rockchip 的任意当前分支也不保证重建出同一份归档 BSP。

## 分阶段入口

以下是流程索引。必须先准备该阶段需要的文件、根目录和任务标记，不能把列表当作可直接执行的完整命令串。

| 阶段 | `tools/omarchy/` 下的主要脚本 |
| --- | --- |
| BSP 核对 | `verify_bsp.py`、`verify_dtb_patch.py` |
| BSP 打包 | `build_bsp_packages.py`、`build_bsp_packages.sh` |
| Arch 基础根 | `prepare_rootfs.sh`、`install_rootfs.sh` |
| Omarchy 集成 | `prepare_integrated.sh`、`install_integrated.sh`、`configure_integrated.py` |
| 图形根 | `prepare_live.sh`、`configure_live.py` |
| 首启及板级修复 | `apply_firstboot_recovery.py`、`apply_board_runtime_fixes.py`、`apply_bluetooth_uart.py`、`configure_gpt_relocation.py` |
| 媒体及 CLI | `apply_video_hwaccel.py`、`apply_command_not_found.py` |
| 最终整理 | `finalize_live.sh`、`test_live_owner.sh` |
| 镜像 | `make_filesystems.sh --live`、`assemble_image.py --live` |
| 成品检查 | `check_live_image.py`、`write_live_summary.py` |

`configure_live.py` 保留原 DTB，并提前加载 Panfrost。候选供电 DTB 不是镜像默认配置。

## 真机工具和后续工作

`tools/rk3576_image_remote.py` 保留历史实验室地址及用户名默认值，使用前按自己的设备调整；密码由调用方传入，没有内置设备密码。不要直接在工作系统上批量执行构建、清理或修复脚本。

后续需要补齐准确 BSP 源码 commit、补丁、工具链与完整输入清单，将固定路径改成配置，并接入板级更新恢复。此部分尚未完成。
