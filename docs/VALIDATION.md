# 硬件验证

目标：Seeed reComputer RK3576 Dev Kit。镜像：2026-12-10 r3。内核：6.1.172-vendor-rk35xx。以下来自既有真机记录，上传源码时未重新运行硬件测试。

| 项目 | 已验证范围 |
| --- | --- |
| 新卡首启 | tty1 建号、SSH、Hyprland/Quickshell、HDMI 1080p60、媒体及 CLI 入口 |
| GPU | Mali-G52/Panfrost 实际 EGL/GBM 着色器绘制、像素回读和桌面 |
| 网络 | 专项测试验证有线、Wi-Fi 关联/DHCP/HTTPS、重启自动重连 |
| 蓝牙 | UART 初始化、控制器上电、扫描、重启恢复 |
| USB | 键鼠；摄像头普通用户 raw 640x480 及 1080p MJPEG 采集 |
| 存储/RTC | 短时写入、fsync、回读哈希及 RTC 读写 |
| NPU | 临时 RKNN 运行库及 RK3576 模型，三次合成零输入推理；测试文件已清理 |
| FFmpeg | H.264/H.265 1080p、H.265 4K、10-bit H.265 硬解，测试无解码错误 |
| MPV | rkmpp-copy、窗口、seek、停止后设备释放 |
| 镜像 | GPT、两分区文件系统、完整解压哈希及身份/凭据清理 |

## 边界

- r3 新卡首启没有重新配置 Wi-Fi，也没有重测摄像头和蓝牙；这些项目来自专项测试。
- MPV 直接零拷贝未通过，使用 rkmpp-copy。4K 快速配置约 7/150 帧丢帧，不保证流畅 4K 播放。
- 10-bit 只验证 FFmpeg CLI 解码，未验证 MPV 10-bit 显示。
- 音频只验证静音链路，实际发声/录音未测；蓝牙配对及实际传输未测。
- 第二网口、NVMe/PCIe 扩展、USB3 吞吐、USB-C/DP、MIPI 和 GPIO/I2C/SPI/CAN 未完整验证。
- 断电冷启动/RTC 保持、休眠、长期压力、内核更新回退尚未完整验收。
- NPU 测试不表示镜像预装 RKNN SDK。

## 发布证据

- [发布验证汇总](verification/release-verification.json)
- [r3 新卡首启](verification/fresh-boot-verification.json)
- [硬解结果整理副本](verification/hardware-video-verification.json)
- [Omarchy 及软件目录固定来源](verification/source-manifest.json)
- [媒体源码 commit](verification/video-source-revisions.json)

硬解公开记录去除了网络名称、硬件地址、实验室登录地址及构建用户目录。部分证据路径指向未上传的本地 artifacts，只用于说明原始来源。

早期组装报告或镜像内 profile 仍可能保留首启前的 false 标记；新卡启动结果以较晚的 fresh-boot-verification 为准。完整镜像及校验文件位于 [Hugging Face](https://huggingface.co/datasets/xxymood/omarchy-recomputer-rk3576)。
