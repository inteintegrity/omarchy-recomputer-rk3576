# 组件来源与许可

本仓库包含移植、配置及验证脚本，不包含整个 Omarchy/Linux 源码副本、软件包缓存、固件归档或整盘镜像。各组件及引用代码保留原有许可；本文件不对第三方组件重新授权，也不把全部内容统一声明为 MIT/GPL。

| 组件 | 来源/版本 |
| --- | --- |
| Omarchy / Settings | 4.6.0，源记录 commit `1b37ae97a9c2f52ed8ad156182f6b6505175d10e`；https://github.com/omacom/omarchy |
| 用户态 | Arch Linux ARM aarch64；https://archlinuxarm.org/ |
| BSP | 归档配套 `6.1.172-vendor-rk35xx`、原板级 DTB、模块、固件及 loader |
| BSP 来源参考 | https://github.com/armbian/build 和 https://github.com/armbian/linux-rockchip ，当前分支不保证复现归档二进制 |
| 图形 | Hyprland 0.57.2、Quickshell、Mesa 26.3.1 / Panfrost |
| ffmpeg-rockchip | https://github.com/nyanmisaka/ffmpeg-rockchip ，commit `9f4b3ed30399f2fb84579c4597482940638e0442` |
| MPP | https://github.com/nyanmisaka/mpp ，commit `848b885f95587994a53216e435f650041a894e31` |
| RGA | https://github.com/nyanmisaka/rk-mirrors ，commit `1d330cc28551943bed3380261a5a9c6fbd58ff53` |

媒体组件记录版本为 FFmpeg 9.1、MPP 1.3.9、RGA 2.1.0。构建选项、源码归档 SHA-256 与测试见 [硬解记录](verification/hardware-video-verification.json)。

vendor 内核打包脚本封装已归档二进制，尚未实现准确对应内核源码的构建闭环。

Linux、U-Boot、固件和桌面/媒体组件的许可与分发要求，以各组件源码、LICENSE 和软件包元数据为准。原始第三方署名保留在已有文件中。
