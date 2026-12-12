# Arch Linux for Alioth

面向 Redmi K40（`alioth`，国行 `M2012K11AC`）的原生 AArch64 Arch Linux ARM 移植项目，基于官方 Linux Stable 主线内核。

开发时从笔记本通过 SSH 登录 NAS，再通过 NAS 的 USB 接口刷写和调试 K40。生产系统使用本地 UFS/Btrfs，以 Wi-Fi 为主网络，启动和核心服务独立于 NAS。

## 当前进度

2026 年 12 月 9 日，目标机从槽位 B 启动 `7.3.7-alioth-bringup`，进入内存中的 BusyBox initramfs，未完成的 deferred probe 数量为 0。槽位 A 保留 Android。

- **实机已验证**　USB NCM（`192.168.77.2/30`，Dropbear SSH）、USB ACM（`/dev/ttyACM0`）和 `simpledrm` 屏幕控制台可用。UFS 枚举出 6 个 LUN，PM8150B 电源和电池遥测、5 路板载热敏电阻均有读数。
- **已识别，待功能验收**　QCA6390 通过 PCIe Gen2 x1 加载原厂固件并注册 `wlan0`，首次启动时 MAC 全为零。仍需验证原机 MAC、5 GHz 联网和重连。看门狗已注册 `/dev/watchdog0`，复位行为待验证。
- **已实现，待实机复测**　`cpu7` 3.1872 GHz OPP、CPU `ACTIVE_ONLY` 互联投票、USB 外设模式与仅受电配置、GPU/USB 稳定性补丁。Ramoops 已预留 1 MiB 内存，驱动绑定和热重启后的日志保留仍待验证。

存储迁移前还需独立验收 GPU、VPU、ADSP 和 CDSP。当前 Bring-up 镜像缺少相应模块和测试工具，临时 RAM 验收环境待实现。详见[实机记录](devices/alioth/research/target-unit.md)和[验收顺序](docs/testing.md#device-acceptance)。

## 构建内核

在 Arch Linux x86_64 宿主机的项目根目录执行。首次准备时安装依赖、克隆官方 Linux Stable 并创建 DT schema 环境。已有 `sources/linux/` 时复用该仓库。

```bash
sudo pacman -S --needed base-devel git extra/clang extra/llvm extra/lld extra/bc kmod openssl python uv swig
git clone https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git sources/linux
uv venv --python /usr/bin/python3 out/toolchain/dtschema
uv pip install --python out/toolchain/dtschema/bin/python dtschema==2026.9
```

每个新终端先设置 `PATH`，再按需构建对应的内核或直接进入下方镜像流程。

```bash
export PATH="$PWD/out/toolchain/dtschema/bin:$PATH"
./scripts/build-kernel alioth bringup
./scripts/build-kernel alioth production
```

内核版本和对应的提交由 [device.conf](devices/alioth/device.conf) 固定。升级时同步更新系列、标签和提交 ID。构建产物位于 `out/alioth/<tag>/<profile>/`。详见[内核配置与构建指南](docs/kernel-build.md)。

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

产物为 `out/alioth/<tag>/bringup/boot-image/boot.img`。真机操作需要明确授权。写入前在设备上确认槽位 B 非活动、槽位 A 可启动且已标记成功。首次部署和后续更新的步骤见[上机与恢复指南](docs/bringup.md)。

## 构建生产镜像

构建原生 Arch Linux ARM 系统还需要[加速器固件](devices/alioth/acceleration.md#firmware-staging)和宿主机已启用的 `qemu-aarch64` binfmt 注册项。QEMU 用于在构建期间安装 AArch64 软件包。以下流程可独立于 Bring-up 镜像执行。

```bash
sudo pacman -S --needed btrfs-progs qemu-user-static qemu-user-static-binfmt
./scripts/build-kernel alioth production
./scripts/build-production-boot-image alioth
sudo ./scripts/build-rootfs alioth \
    --ssh-key /path/to/id_ed25519.pub \
    --wifi-psk /path/to/your-wifi.psk
```

`out/alioth/<tag>/production/` 下生成 `boot-image/boot.img` 和 `rootfs/archlinux-alioth-btrfs.img`。原生系统启动、首次扩容、MAC 配置、网络、Docker、USB 兜底和故障恢复均待生产环境实机验收。

Btrfs 根镜像用于两个槽位共用的 GPT 分区 `userdata`。**写入镜像会覆盖 Android 的 F2FS 文件系统及用户数据。** 切换回槽位 A 无法恢复这些数据。迁移前须完成 P0、P1 验收并取得单独的存储迁移授权。详见[生产镜像与恢复条件](docs/production.md#storage-migration-and-recovery)。

## 验证与 CI

GitHub Actions 在收到拉取请求、推送到 `main` 或手动触发时先运行静态检查。涉及内核构建的变更、手动触发或缺少可比较的提交历史时，CI 会继续并行构建 `bringup` 与 `production`。本地静态检查入口为 `./scripts/check-project alioth`。详见[检查范围和验收流程](docs/testing.md)。

## 项目文档

- [板级适配总览](devices/alioth/README.md) · [目标机真机记录](devices/alioth/research/target-unit.md)
- [硬件调研与驱动覆盖](devices/alioth/research/hardware.md) · [Wi-Fi、电源与温控](devices/alioth/server-hardware.md) · [硬件加速](devices/alioth/acceleration.md)
