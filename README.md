# Arch Linux for Alioth

面向 Redmi K40（`alioth`，国行 `M2012K11AC`）的原生 AArch64 Arch Linux ARM 移植项目，基于官方 Linux Stable 主线内核。

目标定位为本地 UFS/Btrfs 服务器：以 Wi-Fi 为主网络，启动与核心服务独立于 NAS，按需挂载外部存储。

## 当前已验证状态

目标机已在槽位 B 跑通主线 `7.3.7-alioth-bringup`（槽位 A 保留原安卓系统，0 个未完成 deferred probe）：

- **调试通道**：USB NCM（`192.168.77.2/30`，Dropbear SSH）、USB ACM（`/dev/ttyACM0`）与 `simpledrm` 屏幕日志控制台（`tty0`）均已可用。
- **核心硬件**：UFS（`WDC SDINFDK4-128G`，6 个 LUN）、PCIe Gen2 x1 + QCA6390 Wi-Fi（加载 `OS1.0.3.0.TKHCNXM` 固件并注册 `wlan0`）、PM8150B 电源/电池遥测、5 路已贴片板载热敏电阻、`/dev/watchdog0` 均已验证通过。
- **待完善项**：`cpu7` 3.187 GHz OPP、Ramoops 暖重启保留、`wlan0` 持久 MAC 与联网验证，以及 GPU / VPU / DSP 独立验收。详见 [目标机硬件记录](devices/alioth/research/target-unit.md)。

## 构建内核

在 Arch Linux x86_64 宿主机安装编译依赖并克隆一次官方 Linux Stable 仓库（如需更新标签，修改 [device.conf](devices/alioth/device.conf) 并在 `sources/linux` 拉取对应 tag）：

```bash
sudo pacman -S --needed base-devel extra/clang extra/llvm extra/lld extra/bc kmod openssl uv swig
git clone https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git sources/linux
uv venv out/toolchain/dtschema
uv pip install --python out/toolchain/dtschema/bin/python dtschema==2026.9
export PATH="$PWD/out/toolchain/dtschema/bin:$PATH"
./scripts/build-kernel alioth bringup
./scripts/build-kernel alioth production
```

当前跟踪 `linux-7.3.y` 并固定在 `v7.3.7`。构建使用 `ARCH=arm64 LLVM=1`，产物分 profile 存放在 `out/alioth/<tag>/`（可通过 `JOBS` 覆盖默认 16 并发）。构建流程在编译内核前会先校验 Alioth DTB schema 与保留内存区间。`sources/` 与 `out/` 均已加入 `.gitignore`。参见 [内核配置说明](devices/alioth/kernel-config.md) · [构建产物路径](docs/stage-3.2-kernel-build.md)。

## 构建 Bring-up 启动镜像

先准备 AArch64 initramfs 工具链，再编译 `bringup` 内核并打包 `boot.img`：

```bash
./scripts/prepare-bringup-userspace
./scripts/build-kernel alioth bringup
./scripts/build-boot-image alioth /path/to/id_ed25519.pub
```

生成的镜像位于 `out/alioth/<tag>/bringup/boot-image/boot.img`，部署到非活动槽位 B（擦除 `dtbo_b`、写入 `boot_b`、切换到槽位 B），不改动槽位 A。完整部署与恢复流程见 [Bring-up 镜像与上机指南](docs/stage-3.3-first-boot.md)。

## 构建原生 Arch Linux ARM 系统镜像（阶段 B）

构建 `production` 启动镜像（带 Btrfs `switch_root` initramfs，规避 ABL 追加 `init=/init`）与原生 AArch64 Arch Linux ARM Btrfs 根文件系统镜像（集成生产内核模块、K11A Wi-Fi/加速固件、`systemd-networkd` + `iwd`、首次启动自动扩容/从 `persist` 写入原机 MAC/标记 A/B 槽位 `successful` 与 `qcom_wdt` 硬件看门狗）：

```bash
./scripts/build-kernel alioth production
./scripts/build-production-boot-image alioth
sudo ./scripts/build-rootfs alioth \
    --ssh-key /path/to/id_ed25519.pub \
    --wifi-psk /path/to/your-wifi.psk
```

完整设计与部署注意事项见 [Arch Linux ARM 根文件系统与生产镜像指南](docs/stage-4-arch-rootfs.md)。

## 验证与 CI

GitHub Actions 在代码/配置变更时并行构建 `bringup` 与 `production` 两个 profile（跳过纯文档改动），并在构建前完成 Kconfig 严格合并与 DTB schema / 保留内存校验。详见 [测试说明](docs/testing.md)。

## 项目文档

- [板级适配总览](devices/alioth/README.md) · [目标机真机记录](devices/alioth/research/target-unit.md)
- [硬件调研与驱动覆盖](devices/alioth/research/README.md) · [Wi-Fi、电源与温控](devices/alioth/server-hardware.md) · [硬件加速](devices/alioth/acceleration.md)
