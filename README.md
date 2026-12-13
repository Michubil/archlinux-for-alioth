# Arch Linux for Alioth

面向 Redmi K40（`alioth`，国行 `M2012K11AC`）的原生 AArch64 Arch Linux ARM 移植项目，基于官方 Linux Stable 主线内核。

开发时从笔记本通过 SSH 登录 NAS，再通过 NAS 的 USB 接口刷写和调试 K40。生产系统使用本地 UFS/Btrfs，以 Wi-Fi 为主网络，启动和核心服务独立于 NAS。

## 当前进度

2026 年 12 月 12 日，目标机从 B 槽启动 `7.3.8-alioth-production`，在本地 UFS 上运行原生 Arch Linux ARM。共享分区 `userdata` 已迁移为 Btrfs。详见[首次生产启动记录](devices/alioth/research/target-unit.md#first-production-boot-on-linux-738)。

- **系统与存储**　四个 Btrfs 子卷已读写挂载，文件系统自动扩容到 106.30 GiB。已启用 [4 GiB Zstd 压缩交换空间](devices/alioth/research/target-unit.md#compressed-swap)。systemd 状态为 `running`，通过 NAS 的 USB NCM 网络可用密钥登录 `192.168.77.2`。
- **B 槽已确认**　正常重启后，主、备 GPT 均显示 `retry=7 successful=1 unbootable=0`。USB SSH 登录和根分区文件持久化验证通过。[重启记录](devices/alioth/research/target-unit.md#normal-restart-after-confirmation)
- **P0 在线验证**　CPU7 单核负载达到 3.1872 GHz。八核满载 30 秒时 CPU 最高 81°C，NAS USB 供电下电池仍在放电。USB NCM 全双工复测收发合计 346.54 Mbit/s，CPU0 占用 1.68%，两端数据校验通过。NAS 发送丢包计数仍有增加。[传输记录](devices/alioth/research/target-unit.md#ncm-interrupt-processing)
- **存储与温控**　Btrfs 只读校验通过。UFS 启用 IOMMU 批量失效，活动频率下限设为 300 MHz，空闲可进入 Hibern8。重启复测 4 GiB 顺序直读达到 [163.21 MiB/s](devices/alioth/research/target-unit.md#ufs-active-frequency)。10 分钟混合负载期间 CPU 平均占用 41.36%，温度最高 62.8°C，30 秒看门狗持续续期。
- **无线网络**　5 GHz Wi-Fi 6 开机自动联网、网卡开关后自动重连、DNS 和自动校时均通过。经 NAS 局域网完成两轮 SSH 数据回传校验。笔记本也已通过公网 IPv6 直接登录 K40。[无线验证记录](devices/alioth/research/target-unit.md#wi-fi-station-discovery)
- **DSP**　ADSP 和 CDSP 分别通过 FastRPC 能力查询，应用负载待验证。
- **图形与视频**　Adreno 650 通过 OpenGL ES 渲染回读。已用 6 帧灰阶片段验证 Venus 4K HEVC Main 10 解码、GPU 缩放、DMA-BUF 传递及 1080p H.264 编码。编码结束时的固件异常和 4K HEVC 编码调频错误仍需处理。[真机负载记录](devices/alioth/research/target-unit.md#p1-workloads-on-linux-738)

P0 待验证 USB 冷启动与延迟接入、外部供电拔插、正常关机、看门狗复位，以及正式电源下的长期温度与电量变化。Wi-Fi、GPU、VPU、ADSP 和 CDSP 分别验收。详见[验收顺序](docs/testing.md#device-acceptance)。

## 构建内核

在 Arch Linux x86_64 宿主机的项目根目录执行。构建和检查脚本使用 Python 3.14。首次准备时安装依赖、克隆官方 Linux Stable 并创建 DT schema 环境。已有 `sources/linux/` 时复用该仓库。

```bash
sudo pacman -S --needed base-devel git extra/clang extra/llvm extra/lld extra/bc kmod openssl python uv swig
git clone https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git sources/linux
uv venv --python /usr/bin/python3.14 out/toolchain/dtschema-3.14
uv pip install --python out/toolchain/dtschema-3.14/bin/python dtschema==2026.9
```

每个新终端先设置 `PATH`，再按需构建对应的内核或直接进入下方镜像流程。

```bash
export PATH="$PWD/out/toolchain/dtschema-3.14/bin:$PATH"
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

Btrfs 根镜像用于两个槽位共用的 GPT 分区 `userdata`。**写入镜像会覆盖 Android 的 F2FS 文件系统及用户数据。** 切换回槽位 A 无法恢复这些数据。完成迁移前检查后仍须单独授权[存储迁移](docs/production.md#storage-migration-and-recovery)。

首次生产启动后，先通过 USB SSH 登录，确认根文件系统可写、systemd 运行正常且实际槽位符合预期。取得 GPT 写入授权后，在下次重启前[手动确认槽位](docs/production.md#manual-slot-confirmation)。

## 验证与 CI

GitHub Actions 在收到拉取请求、推送到 `main` 或手动触发时先运行静态检查。涉及内核构建的变更、手动触发或缺少可比较的提交历史时，CI 会继续并行构建 `bringup` 与 `production`。本地静态检查入口为 `./scripts/check-project alioth`。详见[检查范围和验收流程](docs/testing.md)。

## 项目文档

- [板级适配总览](devices/alioth/README.md) · [目标机真机记录](devices/alioth/research/target-unit.md)
- [硬件调研与驱动覆盖](devices/alioth/research/hardware.md) · [Wi-Fi、电源与温控](devices/alioth/server-hardware.md) · [硬件加速](devices/alioth/acceleration.md)
