# ADF4371 频率合成器 · Python 自动化驱动 方案与计划书

> 设备：EV-ADF4371SD2Z 评估板 + SDP-S（EVAL-SDP-CS1Z）USB 桥 + ACE 1.30（Windows）
> **工作条件（已确认）**：目标周期 ~200 ps → **5 GHz**；主机 **Windows + macOS**；**运行时不要 ACE 常驻**。
> 现状：ACE 已安装、47 个插件已补齐；**评估板目前不在手边**。本方案分「现在就能做的离线准备」和「板子到货后的联机阶段」。
> 已验证的事实：ACE 插件里有完整寄存器模型 `ADF4371.space`（72 个 8 位寄存器、179 个位域，可直接解析）；ADI no-OS 驱动文档确认 **3 线 SPI**、**24-bit 帧（16 位地址 + 8 位数据）**；寄存器 0x7C 含 `LOCK_DETECT_READBACK`；ACE 自带 Remoting API（仅 Windows，开发期一次性用到）。

---

## 0. 结论先行

**已定的约束**：~5 GHz（200 ps 周期）；Windows + macOS 双主机；最终运行不依赖 ACE。
| 项目 | 结论 |
|---|---|
| 频率 | 200 ps 周期 = 1/(200×10⁻¹² s) = **5 GHz**，在 ADF4371 覆盖范围内（0.06–32 GHz），属 RF8 直出频段 |
| macOS | ACE 只有 Windows 版（.NET），所以最终方案**不能依赖 ACE**；只能走「Python 直接写 SPI」 |
| ACE 的角色 | 只作开发期一次性工具（在 Windows 上导「黄金寄存器快照」做对照），不进运行时 |

**由此确定的路线**
- 主线（终态）：**Python 直接写 SPI** —— 用 3.3 V 的 USB-SPI 适配器（FT232H + pyftdi，或 Pico/STM32 串口桥）驱动 ADF4371；频率字和寄存器由我们自己的 Python 模块计算。
- 备选主线：**MCU 串口桥**（Pico/STM32 固件实现 3-wire SPI，Python 端只依赖 pyserial，Windows/macOS 行为一致；多一份小固件）。
- 路线 A/B（ACE 宏、ACE Remoting）降级为开发期的可选辅助，不进入最终系统。
- **验收锚点**：在 Windows 的 ACE 里录下 5 GHz 及邻近频点的寄存器快照，Python 在 Win/macOS 上生成的寄存器值需逐字节一致。
- 工作量：**约 5–8 个工作日**（不含等板、采购、焊接）。P0 离线部分现在就能做（约 2 天）。

---

## 1. 背景与目标

**当前控制链路**

```
实验脚本/人 ──► ACE（Windows，算 N/FRAC/寄存器）
                 └─ USB ─► SDP-S（USB↔SPI 桥）──► SPI ──► ADF4371 ──► RF 输出（5 GHz / 200 ps）
```

**目标（v1）**：用 Python 完成日常操作（Windows 与 macOS 通用）
1. 设定输出频率（整数/小数模式，自动选 R/PFD/N/FRAC/输出分频/×2×4）；
2. 选择输出通道与功率档（RF8 / RF16 / RF32，AUX 关闭）；
3. 写入并读回校验；等待锁定并给出状态；
4. 记录日志与配置快照，可重复、可回溯；
5. 提供 CLI（`adf set 5.0GHz --channel RF8`）和可 import 的 API，方便后续接采集/扫描脚本。

**非目标（v1 不做，接口预留）**：多片相位同步、<20 µs 级跳频（需 VCO 校准旁路）、闭环自动调频、与 EOM/DAQ 的联合时序控制。

---

## 2. 技术路线对比

| 线路 | 做法 | 优点 | 缺点 | 结论 |
|---|---|---|---|---|
| **A. ACE 内 IronPython 脚本 / 宏** | 在 ACE 的 ScriptRunner/宏里跑脚本（`.acemacro` 有现成 API：`Evaluation.Control.WriteRegister(addr,val)`、`WriteRegisterMap`） | 官方路径，零硬件改动，复用 ACE 自动频率计算 | IronPython 2.7（Python 2 语法）、强依赖 ACE GUI、只 Windows | 仅开发期辅助 |
| **B. ACE Remoting API** | Python 连 ACE：.NET Remoting（`AnalogDevices.Csa.Remoting.Clients.dll`，pythonnet）或 `Remoting.ConsoleClient.exe`（TCP `OPEN <host:port>`） | Python 3 可用，ACE 算寄存器；不用改接线 | 需 ACE 常驻、只 Windows、接口锁 ACE 版本 | 仅开发期辅助 |
| **C. USB-SPI 直驱（FT232H + pyftdi）** | 3.3 V FT232H 模块接 CS/SCLK/SDIO（3-wire），Python 直接发 24-bit SPI 帧 | 脱离 ACE/SDP-S；**Win/macOS 通用**；可批量/扫频；与自研板一致 | 需新适配器与飞线；3-wire SDIO 要处理；libusb 驱动（Win 装驱动、macOS 处理 Apple FTDI kext） | **主线** |
| **D. 树莓派 spidev / Linux IIO** | 树莓派 `SPI_3WIRE`，或内核 `adf4371` IIO + pyadi-iio | 标准化、可远程 | 需 Linux 主机；你的主机是 Win+macOS | 不适用（可作网络 SPI 桥备选） |
| **E. MCU 串口桥（Pico/STM32）** | MCU 固件实现 3-wire SPI，Python 经 USB 串口（pyserial）发命令 | **Win/macOS 完全一致**；3-wire 原生处理；抗干扰 | 多一份小固件 | **备选主线** |

**推荐组合**：**C（FT232H + pyftdi）**为主线；若 macOS/Windows 的 USB 驱动或 3-wire 处理不顺，切到 **E（MCU 串口桥）**。两条主线共用同一套「频率规划 + 寄存器组装」模块，只换 transport。A/B 只在开发期拿 ACE 的黄金配置。

---

## 3. 总体架构（推荐终态）

```
┌─────────── adf4371 包（纯 Python，核心可测）──────────┐
│  cli.py     set / get / status / read / sweep     │
│  device.py  高层 API + 安全联锁 + 状态机           │
│  freqplan.py  输入 f_out → 校验 → VCO/R/N/分频     │
│  register_builder.py 寄存器字典 → 24-bit SPI 帧    │
│  registers.py  由 ADF4371.space 自动生成（含复位值）│
└──────────┬──────────────────┬──────────────────────┘
           │                  │
   transport/spi_ft232h.py   transport/serial_bridge.py
     pyftdi(FT232H)            pyserial(MCU 串口桥)
           │                  │
      USB-SPI 适配器 ──SPI──►  ADF4371  ◄── 6 V / 100 MHz XO
        （Win / macOS 通用；ACE 不参与运行）
```

**模块职责**

| 模块 | 输入 | 输出 | 关键点 |
|---|---|---|---|
| `freqplan.py` | f_out、参考 100 MHz、目标通道、功率档、整数/小数 | `FreqPlan`：PFD、R、INT/FRAC1/FRAC2/MOD2、VCO 频率、输出分频、x2/x4、filter/bias | 全部范围校验（见 §4.1） |
| `registers.py` | `ADF4371.space`（一次性解析生成） | 寄存器表：地址、复位值、位域、枚举 | 不手抄，生成后进版本库 |
| `register_builder.py` | `FreqPlan` + 基线配置 | 写寄存器序列（含初始化顺序） | 与 ACE 导出配置做逐字节 diff |
| `device.py` | 高层命令 | 写序列/读状态/等锁定/告警 | 范围联锁、急停/静音、超时重试 |
| `transport/*` | 字节帧 | 发送/接收 | 抽象接口：`write(addr,val)`、`read(addr)`、`write_all(dict)` |
| `cli.py` | 命令行 | 打印/日志/退出码 | 便于 shell 脚本调用 |

**Python API 草图**

```python
from adf4371 import Device, FreqPlan

dev = Device.open("ft232h")         # 或 "serial"(MCU 桥)、"dummy"(离线)
plan = FreqPlan.compute(5_000_000_000, channel="RF8", power_dbm=5)
dev.apply(plan)                     # 写入并校验
print(dev.lock_detect(timeout_ms=50))   # True/False
dev.set_frequency(5_000_000_000)    # 最常用的快捷方法
```

---

## 4. 关键技术点（实施时必须按此做）

### 4.1 频率规划与合法范围

- **200 ps 周期 = 5 GHz**：f = 1/T = 1/200 ps = 5 GHz。在 ADF4371 0.06–32 GHz 范围内，**走 RF8 直出**（VCO 4–8 GHz，直接 5 GHz，不用 ×2/×4）。
- **VCO 4–8 GHz**，PFD = f_REF/R，参考可到 600 MHz，**PFD ≤ 250 MHz**；
- 输出：
  - RF8/RFAUX8：0.06–8 GHz（分频 1/2/4/8/16/32/64）
  - RF16：8–16 GHz（×2，VCO 4–8）
  - RF32：16–32 GHz（×4，VCO 4–8）
- `f_out = f_VCO / D`（RF8）、`2·f_VCO`（RF16）、`4·f_VCO`（RF32）；
- **整数模式**：步进 = f_PFD（100 MHz 参考 → 100 MHz 步进）；**小数模式**：39 位分辨率（100 MHz PFD 下约 0.18 mHz 步进），有 Σ-Δ 杂散，需 RCPOUT=91 Ω（板上已有）；
- **硬规则**：×2 与 ×4 不能同时使能；×4 需按输出频段查 UG-1474 Table 1 设 Filter/Bias（<18:7/3，18–19:3/3，19–20.5:1/0，20.5–26:0/0，>26:0/1，Manual 模式）；
- 输出功率档只是“设定值”，实际受数据手册最大功率限制（如 RF32@32 GHz 最大约 −7 dBm）。

**本项目的目标点（5 GHz / 200 ps）**：RF8 直出，VCO=5 GHz、PFD=100 MHz、R=1、**N=50 整数模式**、D=1、×2/×4 关。无小数杂散、无倍频滤波配置（正好就是 ACE 截图里那个 5 GHz 配置）。若后续需要可调（非 100 MHz 整数倍），再切小数模式。

**板级默认**：参考 100 MHz XO、R=1、PFD 100 MHz、分数模式、I_CP 1.8 mA、环路 180 kHz。脚本里把这些作为默认值写入配置头，避免每次手填；5 GHz 用整数模式时 I_CP 保持 1.8 mA。

### 4.2 寄存器模型来源

已确认本机存在：

```
C:\ProgramData\Analog Devices\ACE\Plugins\Chip.ADF4371.1.2022.24400\content\ADF4371.space
```

它是 IP-XACT 风格 XML，包含 72 个 8 位寄存器、179 个位域、复位值、枚举（如 `FB_SEL`、`MUXOUT`、`PRE_SEL`、`RF_OUT_POWER`、`X2_EN/X4_EN`、`BAND_SEL_X4/BIAS_X4`、`SD_EN_FRAC0`…）。**脚本直接把这份 XML 转成 `registers.py`/`register_map.json`**（单元测试保证生成结果稳定），这样位域定义不会抄错，也方便以后换插件版本时一键重生成。

抽样（来自该文件）：

| 地址 | 名称 | 复位 | 关键位域 |
|---|---|---|---|
| 0x00 | REG0000 | 0x18 | SOFT_RESET、LSB_FIRST、SDO_ACTIVE… |
| 0x10–0x11 | INT 字 | 0x32/0x00 | BIT_INTEGER_WORD |
| 0x14–0x18 | FRAC1/FRAC2 | 0x00 | FRAC1WORD/FRAC2WORD |
| 0x19–0x1A | MOD2 | 0xE8/0x03 | MOD2WORD |
| 0x1B–0x1D | 相位字 | 0x00 | PHASE_WORD |
| 0x1E | — | 0x48 | CNTR_RESET、PD、PD_POL… |
| 0x1F | — | 0x01 | R_WORD |
| 0x20 | — | 0x14 | MUXOUT、MUXOUT_EN、LEV_SEL |
| 0x21–0x24 | 分频/参考 | — | RDIV2、REF_DOUB、REFIN_MODE、DIV_SEL、FB_SEL、PRESCALER |
| 0x25 | 输出 | 0x07 | RF_OUT_POWER、RF_EN、X2_EN、X4_EN |
| 0x2B | 小数模式 | 0x01 | SD_EN_FRAC0、SD_LOAD_ENB |
| 0x36 | — | 0x30 | ICP_ADJUST_OFFSET（电荷泵） |
| 0x70 | x2 | 0x03 | BIAS_SEL_X2、BAND_SEL_X2 |
| 0x71 | x4 | 0x60 | BIAS_X4、BAND_SEL_X4 |
| 0x7C | 状态 | — | **LOCK_DETECT_READBACK、FSM_BUSY_READBACK、ADC_BUSY_READBACK** |

> 0x7C 很关键：**不用示波器看 MUXOUT，直接读寄存器就能判锁定/忙状态**。这是做“读回确认”的基础。

### 4.3 SPI 帧格式与初始化顺序

- ADI no-OS 驱动文档明确：**3-wire SPI**（SDIO/SCLK/CS），**3 字节帧 = 16-bit 寄存器地址 + 8-bit 数据**；读操作通过地址最高位置位、随后读回 8 位（**细节以数据手册 Rev.A 的 SPI 时序图 + 上电抓包核对为准**）。
- 3 线 SPI 的 SDIO 是**双向**的：**FT232H 方案**把 MOSI 与 MISO 通过小电阻（如 1 kΩ）并接到 SDIO（或使用支持 3-wire 的适配器）；**MCU 桥方案**在固件里原生处理方向切换。写（单向）总能工作；**读回锁定/温度/寄存器必须双向**——如果只做单向，锁定状态可用 MUXOUT（DLD）引脚经适配器 GPIO 读回来代替。
- 写寄存器顺序参考 ACE 的初始化宏（本机已见 `ADF4371.ApplyAllSettings.acemacro`）：先写 0x00=0x18、0x01=0x00、0x20=0x14、读 0x06，再整表写入等。**我们脚本采用“整表回放 + 校验”模式**：先写入一份已验证的基线（来自 ACE 导出/复位默认值+板级配置），再按需改频率相关寄存器，最后写回触发更新（具体哪一位触发 Load 需对照数据手册/ACE 的 Apply 行为）。
- 上电后首次写入前等待电源稳定；每次改频后等 VCO 自动校准（标称 ~3 ms），再轮询 0x7C。
- **外部 SPI 时把 SDP-S 拔掉**（或至少不运行 ACE），避免两个主Controller 争用 SDIO。

### 4.4 输出通路、功率与端接（硬件侧约定）

- 5 GHz 用 **RF8P** 单端；未用的互补口（RF8N）拧 **50 Ω SMA 终端**；RF32N 板上已端接，别动；
- 默认 AUX 关闭（AUX RF Powerdown）；
- ×2/×4 互斥；5 GHz 时都不开；
- 功率档按 ACE 档位（如 +5 dBm）；实际功率上频谱仪实测后再标定到脚本的“实际输出功率”字段。

### 4.5 验证方法（每阶段都做）

1. **黄金配置比对**：在 Windows 的 ACE 里手动设 5 GHz（及 4/6 GHz）频点，从 Memory Map 导出/记录寄存器值；Python 用同样输入生成的寄存器值必须逐字节一致（只放宽“只读/易变”位）。这一步**只在开发期做一次**。
2. **仪器验证**：频谱仪看中心频率、功率、杂散、谐波；频率误差用参考精度解释（100 MHz XO 的 ppm × f_out）。
3. **锁定验证**：读 0x7C 的 LOCK_DETECT_READBACK + 示波器看 MUXOUT（DLD）= 高电平，双确认。
4. **重复性**：连续 100 次改频并回到同一频点，寄存器与读数一致；日志留存。

---

## 5. 实施计划

| 阶段 | 内容 | 产出 | 工期 | 依赖 |
|---|---|---|---|---|
| **P0 离线核心（现在做）** | ① 从 `ADF4371.space` 自动生成 `registers.py`；② 写 `freqplan.py`（含 5 GHz 整数/小数模式、范围校验）；③ 写 `DummyTransport` + 单测；④ 读 no-OS/数据手册，定 SPI 帧与初始化序列；⑤ 在 Windows 的 ACE 录 5 GHz / 4 GHz / 6 GHz 等黄金配置（一次性） | 可离线运行包 + 测试通过 + `docs/golden_configs.md` | 2–3 天 | 无（黄金配置需 Windows+ACE+板） |
| **P1 独立 SPI 直驱 bring-up** | 选型/采购适配器（FT232H 或 Pico 桥）；接线（拔掉 SDP-S，接 CS/SCLK/SDIO，3.3 V 电平）；实现 `SpiTransport`；写 5 GHz 配置 → 锁定；读回对比 | 脱离 ACE 的独立驱动跑通 5 GHz | 2–3 天 + 硬件 | 板子+适配器+接线 |
| **P2 跨平台与收尾** | Win/macOS 双端验证（libusb 驱动/kext 处理）；CLI、日志、快照、README；扫频示例可选 | 交付包 + 双端演示 | 1–2 天 | P1 |

**关键路径**：P0 不依赖硬件（除黄金配置）→ 板到 + 适配器后 P1 → P2。ACE 只在 P0 的 Windows 环节出现一次，**之后运行时不再需要**。

---

## 6. 验收标准

| 项 | 标准 |
|---|---|
| 目标频点 | 5.000 GHz（周期 200 ps）；整数模式 N=50、PFD 100 MHz；实测周期≈200 ps（误差由参考晶振决定） |
| 频率设置 | 整数模式：实测 = N×f_PFD（在仪器分辨率内）；小数模式：误差由 100 MHz XO 精度决定（脚本支持实测值回填） |
| 锁定 | 改频后 10 ms 内 0x7C 的 LOCK_DETECT_READBACK=1；MUXOUT DLD 高电平 |
| 寄存器一致性 | 与 ACE 黄金配置逐字节一致（忽略只读/易变位） |
| 读回校验 | 写后读回全部关键寄存器无差异 |
| 跨平台 | 同一份 Python 代码 + 同一根适配器，Windows 与 macOS 都能跑 `adf set 5.0GHz`；macOS 上不需要 ACE |
| 输出通路 | RF8/RF16/RF32 各自频率范围正确；×2/×4 互斥被脚本强制 |
| 可重复 | 100 次改频/回读无异常；日志完整 |
| 离线测试 | 无硬件情况下 pytest 全通过（频率规划边界、寄存器生成、帧格式） |

---

## 7. 风险与对策

| 风险 | 影响 | 对策 |
|---|---|---|
| ACE 只 Windows、且只有它自带芯片库 | macOS 端无法走 ACE | 已排除：运行时不用 ACE，走独立 SPI；ACE 只在 Windows 开发期导一次黄金配置 |
| FT232H 的 libusb 驱动（Win 需 Zadig 装驱动；macOS 需 libusb + 可能卸载苹果 FTDI kext） | 双端装机绊脚 | 先在一台主机上验证；装不順则切 MCU 串口桥（pyserial，Win/macOS 无驱动问题） |
| 3-wire SDIO 双向时序 | 读回失败/误码 | FT232H：MOSI/MISO 经电阻并到 SDIO；或 MCU 桥原生处理；逻辑分析仪抓第一帧；SCLK 先 1 MHz 验证再升速 |
| 适配器与 SDP-S/ACE 争用 SPI | 写不进去/状态乱 | 外部 SPI 时拔掉 SDP-S、不运行 ACE |
| 适配器 5 V 电平烧芯片 | 硬件损坏 | 只用 3.3 V I/O 的适配器；接线前万用表确认 |
| 寄存器位域抄错 | 配置错误/不锁 | 由 `ADF4371.space` 自动生成 + 与 ACE 黄金配置 diff |
| 板子不在手边 | 无法提前联机 | P0 离线开发 + DummyTransport；用 ACE 导出配置做测试向量 |
| 改频后不等校准就读 | 读到旧状态/乱写 | 统一在 `apply()` 里：写入 → 等 ≥5 ms → 轮询 0x7C 至超时 50 ms |
| 误改电荷泵/环路 | 环路失稳 | v1 不写 ICP/RCPOUT 等环路相关寄存器（保持 ACE 默认 1.8 mA 等）；确认后开放 |
| 外部参考切换（拆 R19/R20） | 硬件改动风险 | 不进 v1 脚本；单独列为人工 SOP |

---

## 8. 交付物与目录

```
adf4371-python/
  pyproject.toml
  README.md                 # 安装、用法、安全须知（含 Win/macOS 驱动步骤）
  docs/spi_protocol.md      # 帧格式、初始化序列、时序约束
  docs/golden_configs.md    # ACE 导出的 5/4/6 GHz 快照
  src/adf4371/
    freqplan.py  registers.py  register_builder.py  device.py  cli.py
    register_map.json       # 由 ADF4371.space 生成
    transport/{base,dummy,spi_ft232h,serial_bridge}.py
  tests/test_freqplan.py  test_registers.py  test_frames.py
  examples/set_freq.py  sweep.py  monitor_lock.py
```

---

## 9. 已明确 + 还需确认

**已明确**：目标 ~5 GHz（200 ps 周期）；主机 Windows + macOS；运行时不要 ACE 常驻。

**还需确认（决定 P1/P2 细节）**
1. 频率是**固定 5.000 GHz**，还是需要可调范围/步进（如 4–6 GHz 连续或 100 MHz 步进）？精度要求？
2. 输出口用 **RF8P 单端**（5 GHz 只有 RF8 能出）、功率档 +5 dBm 可以吗？是否需要 AUX 输出？
3. 适配器选型：**FT232H + pyftdi**（主线，需买模块 + 双端 libusb 处理）还是 **Pico/STM32 串口桥**（Win/macOS 一致，多写一份小固件）？
4. 是否需要**读回寄存器**（影响 SDIO 双向/接线）？还是只要“能写 + 能锁定”（锁定可用 MUXOUT 引脚读回）？
5. 板子和适配器大概什么时候能到？到货后先配合我导一次 ACE 黄金配置（几分钟点击）。

---

## 附录 A · 参考资料

- ADF4371 数据手册 [adf4371.pdf](https://www.analog.com/media/en/technical-documentation/data-sheets/adf4371.pdf)（Rev.A，Features/寄存器表/SPI 时序）
- UG-1474 评估板指南（本机 Zotero：`6MFNY43Q`）
- ACE User Guide（本机 Zotero：`42XACFV2`）
- ADI no-OS 驱动文档（含 3 线 SPI、24-bit 帧、`adf4371_set_freq`、`pll_fract_n_compute` 说明）：[developer.analog.com … /drivers/frequency/adf4371/](https://developer.analog.com/docs/no-os/drivers/frequency/adf4371/)
- 本机 ACE 插件寄存器模型：`C:\ProgramData\Analog Devices\ACE\Plugins\Chip.ADF4371.1.2022.24400\content\ADF4371.space`
- ACE Remoting API 帮助：`D:\ACE\ACE Remoting API.chm`；命令行客户端：`C:\Program Files\Analog Devices\ACE\Client\AnalogDevices.Csa.Remoting.ConsoleClient.exe`

## 附录 B · 从 ACE 宏看到的初始化序列（原文）

```
@Subsystem_1.ADF4371 Board.ADF4371: Evaluation.Control.WriteRegister(0x0, 0x18);
@Subsystem_1.ADF4371 Board.ADF4371: Evaluation.Control.WriteRegister(0x1, 0x0);
@Subsystem_1.ADF4371 Board.ADF4371: Evaluation.Control.WriteRegister(0x20, 0x14);
@Subsystem_1.ADF4371 Board.ADF4371: Evaluation.Control.ReadRegister(0x6);
... @RevisionNumber(); @HalfPFD(); Evaluation.Control.WriteRegisterMap(MapName=All, ForceWrite=True, ExcludedAddresses=(0x10)); ...
```

结论：**先写 0x00/0x01/0x20，读 0x06，再写全表**，中间还有 `HalfPFD` 之类的小技巧；我们的 Python 基线应照此顺序，并用 ACE 的导出做对照。

## 附录 C · 术语

| 术语 | 含义 |
|---|---|
| PFD | 鉴频鉴相器，比较参考与反馈相位 |
| VCO | 4–8 GHz 压控振荡器 |
| INT/FRAC1/FRAC2/MOD2 | 整数/小数分频字（39 位分辨率） |
| R | 参考分频比，f_PFD = 100 MHz / R |
| Transport | 底层通信层（FT232H / MCU 桥 / 离线 dummy），上层不关心 |
| Golden config | ACE 导出的可信寄存器快照，用作回归测试基准 |


## 实施进展（P0 已完成）

- 代码目录：`adf4371-python/`（离线核心 + dummy 传输 + CLI + 23 个单元测试全绿）。
- 5 GHz 整数模式：N=50、INT=50、FRAC1=FRAC2=0、MOD2=16383；寄存器 0x10=0x32、0x24=0x80、0x25=0x87、0x20=0x1C。
- 运行方式见 `adf4371-python/README.md`；下一步 P1 为硬件传输与 ACE 黄金配置对照。
