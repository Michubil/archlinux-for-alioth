# Arch Linux for Alioth

面向 Redmi K40（`alioth`，国行 `M2012K11AC`）的原生 AArch64 Arch Linux ARM 移植项目，基于官方 Linux Stable 主线内核。

开发时从笔记本通过 SSH 登录 NAS，再通过 NAS 的 USB 接口刷写和调试 K40。生产系统使用本地 UFS/Btrfs，以 Wi-Fi 为主网络，启动和核心服务独立于 NAS。

## 当前进度

**构建机**　[Linux 7.4.0](devices/alioth/device.conf)（官方标签 `v7.4`）的 bring-up 和 production 均已通过内核编译、设备树校验和启动镜像打包。[本次升级与补丁取舍](devices/alioth/research/sources.md#linux-74-on-alioth) · [升级流程](docs/kernel-build.md#upgrading-linux-stable)

**当前真机**　B 槽已启动 `7.4.0-alioth-production`，Btrfs 根分区读写挂载，Wi-Fi SSH 可用，systemd 无失败单元。电池学习容量和循环次数读取失败。USB 未接入主机，硬件加速仅核对了设备与驱动状态。[7.4 启动记录](devices/alioth/research/target-unit.md#linux-740-production-boot)

**7.3.8 历史验证**　以下结果来自 B 槽的 `7.3.8-alioth-production`，共享分区 `userdata` 已迁移到 Btrfs。正常重启后，主备 GPT 均显示 B 槽已确认，根文件系统写入持久化和 USB SSH 登录通过。[首次生产启动](devices/alioth/research/target-unit.md#first-production-boot-on-linux-738) · [重启记录](devices/alioth/research/target-unit.md#normal-restart-after-confirmation)

- **网络**　5 GHz Wi-Fi 已验证自动联网和重连。USB NCM 全双工合计 346.54 Mbit/s，CPU0 占用降至 1.68%，NAS 端发送丢包计数仍有增加。[无线记录](devices/alioth/research/target-unit.md#wi-fi-station-discovery) · [USB 复测](devices/alioth/research/target-unit.md#ncm-interrupt-processing)
- **存储与供电**　UFS 4 GiB 顺序直读达到 163.21 MiB/s，空闲时可进入 Hibern8。NAS USB 供电下全核负载仍消耗电池电量。[存储复测](devices/alioth/research/target-unit.md#ufs-active-frequency) · [温度与电流](devices/alioth/research/target-unit.md#cpu-and-thermal-measurements)
- **硬件加速**　Adreno 渲染回读和短时灰阶视频处理通过。Venus 编码收尾及调频仍有异常。ADSP 和 CDSP 已分别完成 FastRPC 能力查询。[真机负载记录](devices/alioth/research/target-unit.md#p1-workloads-on-linux-738)

[待验证事项](devices/alioth/research/target-unit.md#remaining-follow-ups) · [验收顺序](docs/testing.md#device-acceptance)

## 构建内核

在 Arch Linux x86_64 宿主机的项目根目录执行。构建和检查脚本使用 Python 3.14。首次准备时安装依赖、克隆官方 Linux Stable 并创建 DT schema 环境。已有 `sources/linux/` 时复用该仓库。

```bash
sudo pacman -S --needed base-devel git extra/clang extra/llvm extra/lld extra/bc kmod openssl python uv swig
git clone https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git sources/linux
./scripts/prepare-dtschema
```

已有仓库升级后，先执行 `source devices/alioth/device.conf` 和 `git -C sources/linux fetch origin tag "$KERNEL_TAG"` 获取固定标签。构建脚本自动加载 DT schema 环境。按需选择构建配置。

```bash
./scripts/build-kernel alioth bringup
./scripts/build-kernel alioth production
```

[内核配置与构建指南](docs/kernel-build.md)说明了[版本固定](devices/alioth/device.conf)、构建参数和产物目录。

## 镜像共用依赖

两种启动镜像都需要上述内核构建环境、[K11A WLAN 原厂文件](devices/alioth/server-hardware.md#firmware-input)和签名的无线监管数据库。安装打包工具并准备共用的 initramfs 用户空间后，按目标选择下方一组命令。将示例路径替换为实际文件路径，SSH 私钥和 iwd 配置保存在仓库外。

```bash
sudo pacman -S --needed android-tools cpio curl dtc gzip libarchive openssh util-linux wireless-regdb
./scripts/prepare-initramfs-userspace
```

打包失败时，输出目录中可能仍有上次生成的镜像。部署前确认本次构建和打包均已成功。生产系统的启动镜像与根文件系统须使用同一次 `production` 内核构建的产物。

## 构建 Bring-up 启动镜像

```bash
./scripts/build-kernel alioth bringup
./scripts/build-boot-image alioth /path/to/id_ed25519.pub
```

产物为 `out/alioth/<tag>/bringup/boot-image/boot.img`。真机操作需要明确授权。[首次上机与恢复指南](docs/bringup.md)中的 B 槽步骤适用于迁移前仍保留 Android 的设备。已迁移的生产系统请参阅[启动槽更新](docs/production.md#boot-slot-updates)。

## 构建生产镜像

构建原生 Arch Linux ARM 系统还需要[上游及原厂加速器固件](devices/alioth/acceleration.md#firmware-staging)和宿主机已启用的 `qemu-aarch64` binfmt 注册项。将上游 `linux-firmware` 放在 `sources/reference/linux-firmware/`，供构建脚本读取 Adreno SQE 和 GMU。QEMU 用于在构建期间安装 AArch64 软件包。根镜像必须通过 `--ssh-key` 提供一把有效的 OpenSSH 公钥。下例使用生产系统专用的 ML-DSA-44 + Ed25519 公钥。首次通过 USB 登录时可省略 `--wifi-psk`。

```bash
sudo pacman -S --needed btrfs-progs qemu-user-static qemu-user-static-binfmt
./scripts/build-kernel alioth production
./scripts/build-production-boot-image alioth
sudo ./scripts/build-rootfs alioth \
    --ssh-key ~/.ssh/K40.pub \
    --wifi-psk /path/to/your-wifi.psk
```

`out/alioth/<tag>/production/` 下生成 `boot-image/boot.img` 和 `rootfs/archlinux-alioth-btrfs.img`。

已有 Btrfs 生产系统只升级内核时，先安装同次构建的[生产模块](docs/production.md#boot-slot-updates)，保留旧版本以便回退，无需重写 `userdata`。

**双槽试启动（待实机验证）**　当前 B 槽继续使用 `@`。运行 `./scripts/build-production-boot-image alioth --slot a` 可生成 `boot-image-a/update/`，供非活动 A 槽使用。候选根来自可写快照，内核模块、系统包和配置随根子卷切换。首次启用 A 槽还需处理原厂 DTBO，切槽需要 USB Fastboot。新系统每次试启动留出 10 分钟供远程登录并手动确认，超时重启后的实际回退取决于 ABL。[双槽升级与恢复](docs/slot-updates.md)

Btrfs 根镜像用于两个槽位共用的 GPT 分区 `userdata`。**写入镜像会覆盖 Android 的 F2FS 文件系统及用户数据。** 切换回槽位 A 无法恢复这些数据。完成迁移前检查后仍须单独授权[存储迁移](docs/production.md#storage-migration-and-recovery)。

首次生产启动后，先通过 USB SSH 登录，确认根文件系统可写、systemd 运行正常且实际槽位符合预期。取得 GPT 写入授权后，在下次重启前[手动确认槽位](docs/production.md#manual-slot-confirmation)。

## 验证与 CI

本地和 GitHub Actions 共用 `./scripts/check-project alioth`，执行静态检查和回归测试。涉及内核的改动还会触发两套配置的构建。[CI 触发条件与真机验收](docs/testing.md)

## 项目文档

- [板级适配总览](devices/alioth/README.md) · [目标机真机记录](devices/alioth/research/target-unit.md)
- [硬件调研与驱动覆盖](devices/alioth/research/hardware.md) · [Wi-Fi、电源与温控](devices/alioth/server-hardware.md) · [硬件加速](devices/alioth/acceleration.md)
