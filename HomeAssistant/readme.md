# Home Assistant Core 2026.12.3 for Loongson 2K0300

提供可直接安装的 Home Assistant Core (Python Core) `.deb` 。



目标环境为 

 - 2K0300 开发板
 - AOSC OS 14.0.3
 - Python 3.14.10
 - loongarch64
 - 无 LSX/LASX。

HA 使用独立的 Python 3.14 venv 。

## 文件

| 文件                                        | 说明                                                         |
| ------------------------------------------- | ------------------------------------------------------------ |
| `homeassistant_2026.12.3-1_loongarch64.deb` | 主包，约 151 MB；安装后约 835 MB                             |

安装包下载：[龙芯蜂鸟2K0300 软件安装包 | 百度网盘](https://pan.baidu.com/s/134mC2E2xiGTS_cbnAwRGvg?pwd=1234) .

主包内容：

- `/opt/homeassistant/venv`：Home Assistant 2026.12.3、frontend 20261125.7、
  默认集成所需 Python 包，以及为 2K0300 编译的 psutil、pymicro-vad、
  pyspeex-noise 等扩展。
- `/usr/bin/hass`：使用 `/var/lib/homeassistant` 的启动器。
- `/usr/lib/systemd/system/home-assistant.service`：systemd 服务。
- `/usr/share/homeassistant/configuration.yaml`：首次安装的配置模板。
- `/usr/share/doc/homeassistant/`：包内说明与版权信息。
- `postinst` 创建 `homeassistant` 系统用户/组、`/var/lib/homeassistant` 目录，
  将 venv 交给服务用户，写入初始配置，并在真实 systemd 环境中 enable + start 服务。
- `/var/lib/homeassistant` 的配置、`.storage`、日志和数据库不在包内；首次启动
  进入 onboarding。安装/升级不会覆盖已有配置。

## 安装

## 所需环境

终端执行如下指令，安装所需软件包

```bash
sudo apt install -y --no-install-recommends bcrypt cffi cryptography frozenlist greenlet idna ifaddr libjpeg-turbo libsodium libwebp markupsafe multidict numpy openjpeg orjson pillow pycares pycparser pynacl pyyaml regex six uv yaml zeroconf
```

环境所需软件包安装完成，确认存储空间预留 2GB . 



### 离线安装

将 `*.deb` 复制到目标板，以 root 执行

```bash
sudo dpkg -i homeassistant_2026.12.3_loongarch64.deb
```

脚本会：

1. 检查 `loongarch64` 架构；
2. 检查 `offline-deps/` 中哪些包尚未安装，只对缺失包执行 `dpkg -i`
3. 安装主 `.deb`；
4. 安装过程不访问网络。


等待 30 分钟安装完成。

### 启动与访问

真实 systemd 系统中，`postinst` 会执行 `systemctl enable` 和
`systemctl --no-block start home-assistant.service`。检查状态：

```bash
systemctl status home-assistant.service
systemctl restart home-assistant.service
journalctl -u home-assistant.service -f
```

Home Assistant 自己的日志位于：

```text
/var/lib/homeassistant/home-assistant.log
```

打开：

```text
http://<板卡地址>:8123/
```

首次访问进入 onboarding。

配置目录为 `/var/lib/homeassistant`。命令行：

```bash
hass --version
hass --script check_config -c /var/lib/homeassistant
```


## 说明

- **ffmpeg 未安装**：它是 `Recommends`，不是硬依赖。没有 ffmpeg 时 Core 和前端
  仍可启动，但日志会有 `FFmpeg fails`，依赖 ffmpeg 的 TTS/媒体功能不可用。
  安装 `ffmpeg` 会带入 118 个 AOSC 包，因此未放入离线依赖集合。需要时执行
  `sudo apt install ffmpeg`。
- **QEMU 网络限制**：QEMU user-mode 网络不支持
  `socket.IP_MULTICAST_IF`，`zeroconf` 在设置 IPv4 multicast 时报
  `OSError: [Errno 92] Protocol not available`，从而影响 Analytics 和 Marketplace
  的 setup。这是测试网络限制，不代表缺少 Python 模块；实体板上一般由正常内核
  网络栈提供 multicast，仍需在实体板上复核。
- **默认集成**：Home Assistant 2026.12.3 会加载一组默认集成，即使配置中没有
  `default_config`。主包已把这些默认集成的 Python 依赖放在 venv 中。需要
  cloud、Bluetooth、energy 等可选集成时，再启用 `default_config` 并安装额外依赖。
- **版本并非严格等于 HA pins**：AOSC 提供的部分本地包版本（例如
  `orjson 3.12.0`、`cryptography 50.0.1`、`uv 0.13.14`、`zeroconf 0.150.0`）
  与 HA 的 requirements 不同，但已通过启动和默认集成导入测试。纯 Python 包已在
  venv 中使用较新版本。
- **venv 可写**：为支持运行后由 HA 的 uv 安装提示词/集成依赖，venv 归
  `homeassistant` 用户所有。这是有意的取舍；若要求 venv 只读，可自行
  `chown -R root:root /opt/homeassistant/venv`，但运行时安装新集成会失败。
- **体积/内存**：安装后约 835 MB，主包约 151 MB。2K0300 512 MB 内存下 HA
  启动/运行余量可能紧张；未在实体板上测量内存占用。
- **删除**：`apt remove homeassistant` 停止/禁用服务但不删除
  `/var/lib/homeassistant` 或服务用户；本包不做自动 purge 数据清理。

