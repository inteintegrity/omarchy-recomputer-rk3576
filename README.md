# Omarchy for Seeed reComputer RK3576

A community port of **Omarchy for the Seeed Studio reComputer RK3576 Dev Kit**. The current image is **2026-12-10 r3**, built on Arch Linux ARM and Omarchy 4.6.0.

**[Download the image](https://huggingface.co/datasets/xxymood/omarchy-recomputer-rk3576)** · [Build notes](docs/BUILD.md) · [Hardware validation](docs/VALIDATION.md) · [Component sources](docs/COMPONENTS.md)

![Omarchy desktop on reComputer RK3576](docs/images/desktop.png)

This is a board-specific community image and porting toolkit. It is not official Omarchy hardware support. RK3588 boards have not been validated. The detailed documents linked above are currently in Chinese.

## Features

- Hyprland and Quickshell desktop over HDMI at 1080p60, with Panfrost/Mesa hardware rendering.
- First-boot account creation followed by graphical login; no default account or password.
- Wired networking, Wi-Fi connectivity, and automatic Wi-Fi reconnection after reboot.
- Bluetooth controller initialization and scanning, USB keyboard/mouse support, and USB camera capture.
- FFmpeg hardware decoding through Rockchip MPP and MPV playback using `rkmpp-copy`, without replacing system FFmpeg.
- PipeWire, Fcitx5 Chinese input, the foot terminal, and on-demand AI CLI installation hooks.
- GPT, filesystem, complete decompression hash, and fresh-card first-boot validation.

## Download and boot

1. Download `rk3576-omarchy-desktop-20261210.img.gz` and its `.sha256` file from Hugging Face. Verify the download checksum.
2. Flash the image to a card for this board. Use a **16GB or larger** card. The download is approximately **2.49GiB** and expands to **12GiB**.
3. Connect HDMI, a keyboard, and wired Ethernet. On first boot, create your account on tty1 with a password of at least eight characters.
4. Sign in at the graphical login screen. SSH becomes available after account initialization. The root account is locked.

Compressed image SHA-256:

```text
951064de161ccc4ce97655389552450503bc9d7c9dddf44d4af8bf822747389e
```

Images and checksums are hosted on [Hugging Face](https://huggingface.co/datasets/xxymood/omarchy-recomputer-rk3576). This GitHub repository contains porting scripts, documentation, and selected validation records.

## Current limitations

The image uses the matched `6.1.172-vendor-rk35xx` BSP, the original board DTB, U-Boot, and ext4. The candidate GPU supply DTB patch is not applied; Panfrost loads early in the initramfs.

- Generic rolling upgrades, bootloader switching, and factory reset are guarded. A validated board-specific update and rollback lifecycle is not yet implemented.
- Btrfs snapshots and automatic root partition expansion are not supported. The full official application catalog is not preinstalled.
- MPV direct zero-copy decoding did not pass validation. Playback uses `rkmpp-copy`; 4K playback still drops frames with the fast profile. Only FFmpeg decoding was verified for 10-bit H.265.
- Audible playback, microphone recording, Bluetooth pairing/data transfer, cold power-on, suspend/resume, and long-duration stability have not been fully validated.
- NPU inference passed with a temporary RKNN runtime and synthetic input. The image does not include the complete RKNN SDK.

See [hardware validation](docs/VALIDATION.md) for test conditions and evidence. Wi-Fi, Bluetooth, and camera results come from dedicated hardware tests; those tests were not all repeated during the r3 fresh-card boot session.

## Repository layout

| Path | Contents |
| --- | --- |
| `tools/omarchy/` | BSP packaging, root filesystem configuration, initramfs, image assembly, and validation scripts |
| `tools/recomputer_firstboot.sh` | Base first-boot account-creation template reused by configuration scripts |
| `tools/rk3576_image_remote.py` | SSH transport helper used for historical hardware tests |
| `docs/` | Build dependencies, component provenance, and validation notes |
| `checksums/` | SHA-256 files for the published image |

The scripts still depend on local BSP archives, stage metadata, and existing build roots. **This is not yet a clone-and-build, one-command image builder.** See the build notes for the required inputs and original workflow.

## Reporting issues

Include your board model, image date, kernel version, reproduction steps, and relevant logs. Remove credentials before posting logs.

## Upstream projects and licensing

Thanks to Omarchy, Arch Linux ARM, Armbian, Seeed, Mesa, and the Rockchip media projects. Components and incorporated code retain their respective upstream licenses. This repository does not relicense third-party components; see [component sources and licensing](docs/COMPONENTS.md).
