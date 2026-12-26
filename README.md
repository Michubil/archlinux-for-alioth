# Arch Linux for Alioth

将 Redmi K40（`alioth`，国行 `M2012K11AC`）用作个人云服务器。Arch Linux ARM 直接运行在骁龙 870 上，从机身存储启动。K40 通过 Wi-Fi 联网，通过 SSH 远程管理，USB-C 平时只用于充电。

项目基于 [Linux Stable](alioth.conf)，提供板级设备树、内核配置、启动镜像和 Btrfs 根文件系统的构建工具。

## 快速开始

在 x86_64 Arch Linux 上[准备构建环境](docs/kernel-build.md#host-setup-and-build-options)，然后构建[启动镜像与 Btrfs 根文件系统](docs/system.md#host-build)，安装到内置 UFS 并使用 systemd、OpenSSH 和 Docker 运行服务。

> [!WARNING]
> 写入根文件系统镜像会清空 `userdata`，包括 Android 用户数据。安装前请阅读[存储迁移与恢复](docs/system.md#storage-migration-and-recovery)。

## 文档

- [板级支持](docs/board.md) · [网络与电源管理](docs/server-hardware.md) · [硬件加速](docs/acceleration.md)
- [内核升级](docs/kernel-build.md#upgrading-linux-stable) · [A/B 系统更新](docs/slot-updates.md) · [测试与验收](docs/testing.md)
