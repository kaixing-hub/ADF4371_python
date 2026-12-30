# ADF4371 Python 驱动

用 Python 直接通过 3 线 SPI 控制 ADF4371 锁相环/频率合成器（EV-ADF4371SD2Z 评估板），
不依赖 ACE 常驻。默认目标：**5.000 GHz（200 ps 周期）**，主机 Windows + macOS。

## 当前状态（P0，离线核心已完成）

- 寄存器表从 ACE 插件 `ADF4371.space` 自动生成：72 个寄存器、枚举齐全。
- 频率规划、寄存器值计算、写入顺序、SPI 帧编码均已实现并有单元测试（23 个测试全绿）。
- `dummy` 传输可无硬件跑通 `plan / set / status` 全流程。
- 真实硬件传输（FT232H、MCU 串口桥）是 P1 工作，接口已预留（当前调用会抛 `NotImplementedError`）。

## 目录结构

```
adf4371-python/
  src/adf4371/
    registers.py           寄存器表加载/读写位域
    register_map.json      由 ACE 插件生成的寄存器表（勿手改）
    freqplan.py            频率规划（RF8/RF16/RF32、VCO、N/FRAC、x2/x4）
    register_builder.py    由 FreqPlan 生成 72 个寄存器值
    protocol.py            24-bit SPI 帧编码（写/读）
    device.py              高层设备 API（apply / lock_detect / set_frequency）
    cli.py                 命令行：plan / set / status
    transport/             base / dummy / ft232h / serial_bridge
  tests/                   unittest 套件（无第三方依赖）
  tools/gen_regmap.py      重新生成 register_map.json
  docs/                    协议与硬件接线说明
  examples/                最小示例
```

## 快速开始

```bash
# 进入项目目录，设置 src 到 PYTHONPATH（或 pip install -e .）
# Windows (PowerShell)
$env:PYTHONPATH = "$PWD\src"
# macOS/Linux
export PYTHONPATH="$PWD/src"

python -m unittest discover -s tests -v      # 跑测试
python -m adf4371.cli plan 5GHz              # 只算不写：打印规划 + 全部寄存器
python -m adf4371.cli set 5GHz --transport dummy   # 用 dummy 传输模拟写入 + 锁定
python -m adf4371.cli status --transport dummy      # 读 0x7C 状态位
```

（把 `PYTHONPATH` 写对即可；也可 `pip install -e .` 安装后直接使用 `adf` 命令。）

## Python API

```python
from adf4371 import Device, FreqPlan

plan = FreqPlan.compute(5_000_000_000, channel="RF8", power_dbm=5)
print(plan.summary())

with Device.open("dummy") as dev:      # 换 "ft232h" / "serial" 即真实硬件
    locked = dev.apply(plan, settle_ms=5, lock_timeout_ms=50)
    print("locked:", locked)
```

`Device.apply()` 内部：写初始化字（0x00=0x18, 0x01=0x00）、按地址升序写寄存器、
可选读回 0x10/0x24/0x25 校验、再轮询 0x7C bit0（LOCK_DETECT_READBACK）。

## 硬件接线（P1，到货后确认）

- 3 线 SPI：SCLK、SDIO（双向数据）、CS；帧 24 bit = 16-bit 地址 + 8-bit 数据，MSB 先。
- 适配器必须 3.3 V 逻辑；评估板需正常供电（USB 或外部电源）。
- 用外部适配器时**拔掉 SDP-S 板、不要同时运行 ACE**；ACE 只在 Windows 上做一次黄金配置采集。
- FT232H（pyftdi，libusb）：Windows 需 Zadig 换 WinUSB 驱动；macOS 若占用需卸载系统 FTDI kext。
- 备选 MCU（Pico/STM32）串口桥：`pyserial`，固件侧负责 3 线半双工时序。
- 详见 `docs/spi_protocol.md` 与 `docs/hardware_wiring.md`。

## 已知假设 / 待验证（重要）

1. **读帧地址最高位**：当前约定 0x8000（`protocol.READ_BIT`），需要数据手册/逻辑分析仪确认。
2. **MOD2 位宽**：寄存器只有 14 位，因此实现取 `16383`；ACE 界面可能显示 `16384`，需黄金配置确认。
3. **小数模式公式**：`N = INT + (FRAC1 + FRAC2/MOD2)/2^25` 需要在 ACE 黄金配置上核对。
4. x4 滤波器/偏置表、输出功率编码、锁相环带宽等均来自寄存器表与 UG-1474，仍应以实测为准。
5. 5 GHz 整数模式是唯一当前重点验证目标。

## 路线图

- **P0（已完成）**：离线核心 + dummy + CLI + 测试。
- **P1（待硬件）**：FT232H 或串口桥真实传输、板级 bring-up、5 GHz 锁定与频谱验证。
- **P2（可选）**：小数频率、频率扫描、AUX 输出、锁相环带宽整定。
