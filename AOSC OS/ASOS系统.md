# AOSC 安同系统 V1.0

AOSC OS for 龙芯 2K0300 蜂鸟板 —— 镜像说明与安装指南

> 生成日期：2026-12-15
>
> 底色版本：AOSC OS 14.0.2（`linux-kernel-2k0300` 6.12.117）

## 一、准备 U 盘

1. U 盘格式化为 **FAT32**，至少留 **2 GB** 空间；
2. 把 update 整个复制到 U 盘根目录
  3. 如需备用安装方式，再把 install 复制到 U 盘根目录：

```bash
U盘:\
│  fix-setuid.sh
│  README.txt
│  SHA256SUMS
│
├─firmware
│  │  README.txt
│  │  regulatory.db
│  │  regulatory.db.p7s
│  │  SHA256SUMS
│  │
│  └─rtlwifi
│          rtl8192eu_nic.bin
│
└─update
        aosc.ext4
        dtb.bin
        flash-commands.txt
        flash.scr
        mbr.bin
        SHA256SUMS
        u-boot-with-spl.bin
        uImage
```

目录名和文件名均保持。

U 盘接入开发板的 **USB2.0 HOST**（USB-A）口。

## 二、连接串口

- Type-C 数据线连接开发板和主机 USB，终端参数 **115200 8N1，无流控**（MobaXterm、PuTTY 或 minicom 均可）。
- 短按复位按键。

## 三、烧录镜像

上电后，连续按 m 键或按住 `c` 键，串口出现自动启动倒计时，进入调试模式，出现 `=>` 提示符。

### 烧录顺序

按菜单列表文字选择

Update u-boot → (by usb) ；

Update dtb → (by usb) ；

#### 刷入 u-boot/dtb 

第 1 步：  Update u-boot   ->  (by usb)   写 **u-boot-with-spl.bin** 到 SPI；
第 2 步  Update dtb      ->  (by usb)   写 **dtb.bin** 到 SPI

第 3 步 重启按 c 键进入交互模式，因此执行指令

```bash
usb start
fatload usb 0:1 0x9000000003000000 update/flash.scr
source 0x9000000003000000
```

脚本会自动写 25 段（MBR 1 段 + ext4 24 段 × 64 MiB），输出类似：

```
--- block 1/24 pos=0 dst=800 ---
67108864 bytes read in 1234 ms
MMC write: dev # 0, block # 2048, count 131072 ... 131072 blocks written: OK
```

1.6 GB 经 USB 传输约需两三分钟。全程不能出现 `FAIL`、`BLOCK-n-FAIL`、`MBR-FAIL` ；

若出现报错，重新执行：

```
source 0x9000000003000000
```

（脚本可重复执行；若已重启，需要重新 `fatload` 再 `source`。）

第 4 步  Update kernel   ->  (by usb)   写 **uImage** 到 eMMC p1 的 /boot/uImage

顺序不能颠倒：kernel 写进 p1 的 ext4，必须等 rootfs 先把分区和文件系统建好。

更新 u-boot 后首次启动有约 15 秒 DDR 训练，串口无输出属正常。

全部写完后执行 `reset` 重启。

### 固件内容

- `mbr.bin` → eMMC 第 0 块起 1 MiB（p1 起始 2048 扇区、长度 3145728 扇区）
- `aosc.ext4` → eMMC 第 2048 扇区起 1536 MiB
- SPI 里的 u-boot 与 dtb、eMMC 其余空间不动

详细说明见 [README.txt](out/usb-aosc/README.txt) 。

## 四、首次启动

稍等一会儿 systemd 初始化，

串口会自动以 root 登录（密码 `123`）。

检查：

```bash
uname -a             # 应显示 6.12.0.lsgd+
df -h /              # 首启会自动扩到约 7.2 GiB
ip a show eth0       # NetworkManager 自动 DHCP
cat /etc/os-release  # AOSC OS (12.2.2)
```

AOSC 基础系统不带 ssh；网络通了以后执行 `apt install openssh` 即可。

手动扩容：

```bash
printf ',+\n' | sfdisk --force -N 1 /dev/mmcblk0
partx -u /dev/mmcblk0; resizefs /dev/mmcblk0p1
```

镜像文件：[龙芯蜂鸟2K0300安同AOSC系统镜像 | 百度网盘](https://pan.baidu.com/s/134mC2E2xiGTS_cbnAwRGvg?pwd=1234) . 




# AOSC 安同系统 V2.0

AOSC OS 14.0.2 for 龙芯 2K0300 蜂鸟板 —— 镜像说明与安装指南

> 生成日期：2026-12-15　｜　底色版本：AOSC OS 14.0.2（`linux-kernel-2k0300` 6.12.117）
> 产物目录：WSL `~/2k0300/aosc/out/`　→　拷贝到 Windows `out\aosc\`

---

## 1. 这是什么

AOSC OS（安同 OS，dpkg/apt 体系、systemd 的独立发行版）官方为龙芯 2K0300 提供的
**nosimd 无向量指令用户态**，我们把它做成可直接写进蜂鸟板 eMMC 的整盘镜像：

| 文件 | 大小 | 说明 |
|---|---|---|
| `2k0300-emmc.img` | **735,051,776 B = 701 MiB** | 整盘镜像：MBR（label-id `0x3ed52cf5`）+ p1@1MiB ext4（700 MiB，**已裁剪**，见 §2.2） |
| `rootfs.ext4` | 700 MiB | 同一根分区（单独用，WSL 侧 `~/2k0300/aosc/out-trim/`） |
| `uImage` | 10.7 MB | 我们的 BSP2.0 内核 6.12.0.lsgd+（`Linux-6.12.0.lsgd+`，gzip uImage） |
| `dtb.bin` | 23,116 B | 蜂鸟板 `ls2k300_mini_dp` 设备树 |
| `kernel.config` | — | 内核配置（外设全开，见仓库 README §4.2） |
| `SHA256SUMS` / `MD5SUMS` | — | 校验和 |

**为什么不是 Debian 官方包**：2K0300 是 LA264，没有 LSX/LASX 向量扩展；Debian 官方 loong64
基线是 LA64v1.0 + LSX，我们审计过 forky rootfs：231 个包里 167 个含向量指令（829/1621 个 ELF，
17.4 万条），全系统重建工程量太大。详见 `docs/LSX-兼容性报告.md`。

---

## 2. 来源与处理清单

基座就是 AOSC 官方 2K0300 整盘镜像（不是我们拼的）：

```
https://repo.aosc.io/aosc-repacks/aosc-os_base_rawimg_loongson_2k0300_20261119_loongarch64.img.xz
  （386 MB 压缩 / 3 GiB 原始；p1 为 3 GiB ext4，/etc/os-release = AOSC OS 14.0.2）
```

AOSC 的 apt 源本身就是 nosimd 套件：

```
deb https://repo.aosc.io/anthon/debs stable bsp-loongarch64-nosimd
deb [arch=all] https://repo.aosc.io/anthon/debs stable main
```

### 2.1 我们改了什么（相对 AOSC rawimg）

| 项 | 原 AOSC rawimg | 我们做的 |
|---|---|---|
| 内核 | `/boot/uImage` = `Linux-6.12.117-aosc-2k0300`（单体内核，34 MB） | 换成我们的 **`Linux-6.12.0.lsgd+`**（BSP2.0 + 蜂鸟板外设全开，10.7 MB）；4G 版把原内核留作 `/boot/uImage.aosc-orig`，**裁剪版直接删掉**（要用可从官方 rawimg 取） |
| 设备树 | 打包在 AOSC 内核里 | `/boot/dtb.bin` 拷一份；启动时 u-boot 仍从 **SPI NOR** 读 dtb（`sf read ${fdt_addr} dtb`） |
| 内核模块 | AOSC 内核全内置（`/usr/lib/modules/6.12.117-aosc-2k0300` 只有 depmod 索引，0 个 .ko） | 加 `/usr/lib/modules/6.12.0.lsgd+/`（388 个 .ko + modules.*） |
| 串口登录 | 只有 `getty@tty1` | 追加 `serial-getty@ttyS0.service`（getty.target.wants 里加了软链） |
| root 密码 | `/etc/shadow` 里 `root:x:…`（模式 0000，无可用口令） | 写入 SHA-512 口令，**密码 `aosc`**，模式 0600 |
| 根分区大小 | 3 GiB | `resize2fs` 到 **4 GiB** |
| 分区表 | MBR label-id `0x3ed52cf5`，p1@2048，p1 填满整盘 | **完全沿用**（`/etc/fstab` 里 `PARTUUID="3ed52cf5-01" / ext4 defaults 0 1` 可直接对上） |

脚本：`scripts/46_build_aosc_image.sh`（ROOTPW / FS_SIZE 可用环境变量改）。

### 2.2 裁剪（原 1793 MiB → 586 MiB 文件；镜像 4 GiB → 701 MiB）

AOSC 官方 base 镜像 1.9 GB 里一半是桌面/开发/文档件。裁剪脚本 `scripts/58_trim_aosc_rootfs.sh`
（在 `unshare -r` + qemu binfmt 的 chroot 里跑 `apt-get purge`）+ `scripts/59_assemble_trim_image.sh`（fakeroot + `mke2fs -d` 打包）：

**apt purge 掉（27 个包）**：`networkmanager modemmanager libqmi libmbim libqrtr-glib mobile-broadband-provider-info ppp libndp libteam libgudev iwd wpa-supplicant nss nspr polkit duktape pcsclite newt oma amo cairo harfbuzz libglvnd pixman graphite linux-kernel-2k0300 linux+kernel+2k0300`

**手工删除**：
- `/usr/share/{man,doc,gtk-doc,info,gir-1.0,locale,i18n}`、`/usr/src`、`/usr/include`
- `/usr/lib/locale/locale-archive`（222 MB 全语言包），`/etc/locale.conf` 改 `LANG=C.UTF-8`
- `*.a` 静态库、`libgccjit/libgphobos/libgfortran/libgdruntime/libasan/libtsan/liblsan/libubsan`
- Python：`test/`（163 MB）、`idlelib`、`tkinter`、`ensurepip`、`pydoc_data`、`lib2to3`、`__pycache__`
- `/var/lib/apt/lists/*`、`/var/cache/apt/*`、`/var/log/journal/*`、`/etc/udev/hwdb.bin`、perl pod

**保留并替换**：我们的 `uImage`(10.2MB)/`dtb.bin`、`/usr/lib/modules/6.12.0.lsgd+`、`serial-getty@ttyS0`、root 密码、`/etc/hosts`/fstab 不动。

**网络**：NetworkManager 已移除，改由 `systemd-networkd` 接管 —— 已启用 `systemd-networkd.service/.socket` + `systemd-timesyncd`，
`/etc/systemd/network/20-wired.network` 里 `eth0` 走 DHCP，`/etc/resolv.conf → ../run/systemd/resolve/stub-resolv.conf`。
（要 Wi-Fi / nmcli 可 `apt update && apt install networkmanager` 装回来，仓库里就有。）

**为什么 python-3 没删**：AOSC 的 `unbound→python-3→...→gnutls→apt` 依赖链 + `usbutils/cracklib/libpwquality` 都依赖 python-3，`apt purge python-3` 会把 apt 自己拆了；只删了它的测试套件/IDLE 等（−190 MB）。`perl` 同理（`dpkg` 依赖它）。
**为什么 icu/glib/cryptsetup/lvm2 留着**：`libical→bluez→libpcap→iptables→iproute2/systemd`、`glib`/`cryptsetup` 都被 systemd 依赖，拆不动。

裁剪后：184 个 dpkg 包，根文件系统占 546 MiB / 700 MiB（剩 154 MiB 可写），`e2fsck -fn` 干净。

---

## 3. 兼容性审计（为什么它能在 LA264 上跑）

### 3.1 静态审计

AOSC 14.0.2 rootfs：**2354 个 ELF，仅 10 个还带向量指令**（Debian forky 是 829/1621）：

| 包 | ELF | 函数 | 向量指令数 |
|---|---|---|---|
| glibc | `/usr/lib/libc.so.6` | `__xpg_strerror_r`（实际是紧随其后的局部多版本函数） | 819 |
| glibc | `/usr/lib/ld-linux-loongarch-lp64d.so.1` | `__tunable_get_val` / `__tls_get_addr` | 108 |
| glibc | `/usr/bin/ldconfig`、`/usr/bin/sln` | `.text`（静态链入 libc 同段代码） | 812 / 783 |
| openssl | `/usr/lib/libcrypto.so.3` | `X509_keyid_set1` 邻近（OpenSSL loongarch 多版本 asm） | 604 |
| pixman | `/usr/lib/libpixman-1.so.0.46.4` | `_pixman_internal_only_get_implementation`（实现分派） | 2267 |
| libusb | `/usr/lib/libusb-1.0.so.0.6.0` | `libusb_get_ssplus_usb_device_capability_descriptor` | 118 |
| gcc-runtime-16 | `libgphobos/libatomic/libgdruntime` | `__atomic_*_16` | 60 |

这些都是 **ifunc / CPU 特性分派** 进去的多版本代码（`__memcpy_lsx` 之类局部符号被 objdump 归到前一个动态符号名下），
AT_HWCAP 无 LSX 时不会被执行 —— 但静态扫描不能证明这一点，所以做了动态验证。

### 3.2 动态验证

QEMU 8.2 的 `-cpu la464,lsx=off,lasx=off` 会把 HWCAP 里的 LSX/LASX 清零（glibc ifunc 只能选标量实现），
**任何真正执行的 LSX 指令都会 SIGILL**。在此模式下跑 AOSC rootfs 的程序：

```
ls -d /          [OK] -> /                  sln --help      [OK] -> Usage: sln src dest|file
sh -c echo       [OK] -> sh-ok              bash -c echo    [OK] -> bash-ok
ldconfig -p      [OK] -> 730 libs found     ldconfig -V     [OK] -> GNU libc 2.44
openssl version  [OK] -> OpenSSL 3.5.9      dpkg --version  [OK] -> dpkg 1.23.5 (loongarch64)
systemctl --ver  [OK] -> systemd 259        python3 --ver   [OK] -> Python 3.14.10
sort/tar/grep    [OK]                       gawk BEGIN      [OK] -> gawk-ok
strerror(22)     [OK] -> Invalid argument   load libcrypto  [OK] -> libcrypto loaded
lsusb            [OK]（无报错）
```

**全部无 SIGILL** → 这 10 个 ELF 里残留的向量指令在 LA264 上不会被执行。

> 注：QEMU 的 `la132` 模型在这套 rootfs 上直接崩（`QEMU internal SIGSEGV`，模型不完整），不可用；
> 用 `la464,lsx=off,lasx=off` 才是有效手段。另外 AOSC 仓库里**非 base 的个别包**（社区反馈：easytier）仍含 LSX 会 SIGILL，
> 装新软件后可用 `bash scripts/30_audit_rootfs_lsx.sh <rootfs>` 复核。

---

## 4. 烧录到 eMMC

### 4.1 准备 U 盘

FAT32 + MBR 单分区（DiskGenius：Quick Partition → MBR → FAT32；不要 GPT）。

```bash
# 在 WSL 里（Windows 里 U 盘是 E: → WSL 是 /mnt/e）
bash scripts/49_prepare_aosc_usb.sh /mnt/e
```

U 盘内容：

```bash
/update/  uImage   dtb.bin   u-boot-with-spl.bin     ← 官方 bootmenu [2] / [5] / [4] 用
/raw/     2k0300-emmc.img   flash-cmds.txt           ← 控制台分块 mmc write（主路径）
```

### 4.2 烧写步骤

1. 串口接 ttyS0（115200 8N1），U 盘插板子 USB 口，上电。
2. 上电按 `c` 进 u-boot 控制台（或 `m` → `[a] U-Boot console`）。
3. 按 `raw/flash-cmds.txt` 顺序贴命令：

```
usb start
usb reset
fatls usb 0:1 /raw
mmc dev 0
mmc info
fatload usb 0:1 ${loadaddr} /raw/2k0300-emmc.img 0x4000000 0x0
mmc write ${loadaddr} 0x0 0x20000
fatload usb 0:1 ${loadaddr} /raw/2k0300-emmc.img 0x4000000 0x4000000
mmc write ${loadaddr} 0x20000 0x20000
...                                   ← 脚本已按镜像大小生成全部 11 段（701 MiB）
reset
```

`fatload` 第 5/6 个参数 = 读多少字节 / 从文件哪个偏移读，所以 701 MiB 镜像可分 64 MiB 段经 DDR 写入 eMMC（11 段）；
不受官方菜单 `[3] Update rootfs` 的 152 MB 限制（那条路我们不用）。

### 4.3 只换内核 / dtb（不重写根分区）

进 bootmenu（上电按 `m`）：

| 菜单 | 用 U 盘里的 | 作用 |
|---|---|---|
| `[2] Update kernel` | `update/uImage` | 换 `/boot/uImage`（写 eMMC p1） |
| `[5] Update dtb` | `update/dtb.bin` | 写 SPI NOR 的 dtb 分区（**屏参在这里**） |
| `[4] Update u-boot` | `update/u-boot-with-spl.bin` | 写 SPI NOR（慎用） |

---

## 5. 首次启动

- 上电后 DDR 训练约 15 s 无声 → 然后 u-boot → `Linux-6.12.0.lsgd+` → AOSC 14.0.2 → systemd。

- 登录：**串口 ttyS0** 或屏幕 tty1（USB 键盘），用户 `root`，密码 **`aosc`**。
  登录后立刻 `passwd` 改掉。
  
  若登录 aosc 账户，默认密码 anthon
  
- 网络：**systemd-networkd**（NetworkManager 已在裁剪中移除）。`networkctl status`、`ip -br addr`；DNS 走 systemd-resolved（`resolvectl status`）。
  要 Wi-Fi/图形化网络管理：`apt update && apt install networkmanager`（仓库里有）。AOSC base 没装 `linux-firmware`，Wi-Fi 固件需另装。
  
- 包管理：`dpkg`/`apt`（AOSC 14 另有 `oma` 前端）。`apt update` 走上文 nosimd 源。
  装完新包建议复查：`bash scripts/30_audit_rootfs_lsx.sh /path/to/rootfs`。
  
- 时间：`timedatectl set-ntp true`（RTC 驱动为 `RTC_DRV_LOONGSON`，已编进内核）。


镜像文件：[龙芯蜂鸟2K0300安同AOSC系统镜像 | 百度网盘](https://pan.baidu.com/s/134mC2E2xiGTS_cbnAwRGvg?pwd=1234) . 


