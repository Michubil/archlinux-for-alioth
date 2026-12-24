# Arch Linux for Alioth

将 Redmi K40（`alioth`，国行 `M2012K11AC`）用作无头 Linux 服务器。Arch Linux ARM 直接运行在骁龙 870 上，从机身存储启动，通过 Wi-Fi 和 SSH 管理。

项目基于 [Linux Stable](devices/alioth/device.conf)，提供板级设备树、内核配置、启动镜像和 Btrfs 根文件系统的构建工具。

## 快速开始

在 x86_64 Arch Linux 上[准备构建环境](docs/kernel-build.md#host-setup-and-build-options)，按用途选择镜像。

| 镜像 | 用途 |
| --- | --- |
| [Bring-up](docs/bringup.md#host-build-and-artifacts) | 在内存中运行，通过 USB 网络和串口调试硬件。 |
| [Production](docs/production.md#host-build) | 安装到内置 UFS，使用 systemd、OpenSSH 和 Docker 运行服务。 |

> [!WARNING]
> 写入生产根文件系统镜像会清空 `userdata`，包括 Android 用户数据。安装前请阅读[存储迁移与恢复](docs/production.md#storage-migration-and-recovery)。

## 文档

- [板级支持](devices/alioth/README.md) · [网络与电源管理](devices/alioth/server-hardware.md) · [硬件加速](devices/alioth/acceleration.md)
- [内核升级](docs/kernel-build.md#upgrading-linux-stable) · [A/B 系统更新](docs/slot-updates.md) · [测试与验收](docs/testing.md)
