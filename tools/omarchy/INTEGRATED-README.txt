Omarchy 核心软件 / 启动集成（在已验证的安全控制台底座之后执行）

2026-12-10 后续：真机原生 Mesa 与嵌套桌面验证、图形登录镜像已完成。
新镜像及说明位于 artifacts/2026-12-10-omarchy-live/README.txt。
对应入口为 prepare_live.sh、native_prepare.sh、native_nested.sh、
record_native_validation.py、configure_live.py、finalize_live.sh、test_live_owner.sh、
make_filesystems.sh --live、check_live_image.py、write_live_summary.py。
下文继续保留 2026-12-09 控制台集成版的历史构建步骤，不代表新镜像默认配置。

独立输出：D:\rk3576\Omarchy\artifacts\2026-12-09-omarchy-integrated
独立 Linux 工作目录：/var/tmp/recomputer-omarchy-integrated-20261209
原底座 /var/tmp/recomputer-omarchy-20261209 不改动。

一次性顺序（Windows python 用于网络下载，其余通过 archlinux WSL root 执行）：
1. Windows: python tools/omarchy/integrated_download_sources.py
2. WSL: bash tools/omarchy/prepare_integrated.sh
3. WSL: bash tools/omarchy/inspect_integrated_sources.sh
4. WSL: python tools/omarchy/prepare_integrated_plan.py
5. Windows: python tools/omarchy/integrated_package_plan.py
6. Windows: python tools/omarchy/cache_arm_packages.py --integrated
7. WSL: bash tools/omarchy/install_integrated.sh
8. WSL: python tools/omarchy/configure_integrated.py
9. WSL: bash tools/omarchy/run_integrated_guest.sh verify
10. WSL: bash tools/omarchy/run_integrated_guest.sh seedtest
11. WSL: python tools/omarchy/finalize_integrated.py
12. WSL: bash tools/omarchy/make_filesystems.sh --integrated
13. WSL: python tools/omarchy/check_image_files.py --integrated
14. Windows: python tools/omarchy/write_integrated_summary.py

Windows 相对路径以 D:\rk3576\Omarchy 为工作目录；WSL 中使用其 /mnt/d/rk3576/Omarchy 前缀。
prepare_integrated.sh 拒绝覆盖已有工作目录；不要在已有最终根文件系统上重新安装。
需要重新构建时，用独立任务目录复核脚本中的路径与哨兵；不复用旧验证结果。
该工具集的网络访问只用于公开包源；没有连接板子或写物理磁盘的命令。

新增/升级依赖由目标 pacman 解析，Windows 以 SHA-256 命名保存，
导入原生 Linux 文件名后由目标 pacman 验签。无需关闭签名验证。
最终根文件系统不保留构建机 pacman 私钥，每台板子首启重新生成。
官方软件包附带的受限 sudo helper 规则保留；任意 sudo 命令仍需密码。

Omarchy 的 EFI/Btrfs 通用生命周期未移植。安全控制台、GPU 黑名单、
升级事务冻结和禁用图形/重置服务都是本阶段显式策略，见集成说明.txt。
