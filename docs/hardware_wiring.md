# 硬件接线与适配器（P1 待确认）

本文件是到货后 bring-up 的检查清单，接线以 EV-ADF4371SD2Z 原理图和适配器手册为准。

## 信号

- **SCLK**：3 线 SPI 时钟（空闲低）。
- **SDIO**：双向数据（写时输入到 ADF4371，读时 ADF4371 驱动）。
- **CS**：片选，低有效。
- **GND**：必须与适配器共地。

电平：ADF4371 数字接口为 3.3 V 逻辑，适配器必须 3.3 V；不可用 5 V IO 直连。

## FT232H / FT232H 模块方案（pyserial、pyftdi）

- FT232H 模块设为 3.3 V IO；`pyftdi` 使用 libusb。
- Windows：用 Zadig 把 FT232H 接口驱动替换为 WinUSB。
- macOS：系统 FTDI kext 可能占用设备，必要时卸载；注意不要和其他 FTDI 驱动冲突。
- 3 线 SDIO 需要把 MOSI 与 MISO 合并为一条双向数据线（串 1 kΩ 电阻或由模块三态控制）。

参考引脚（FT232H 数据脚）：ADBUS0=SCLK，ADBUS1=MOSI，ADBUS2=MISO，ADBUS3=CS；
实际以 `pyftdi` 的 `SpiController` 配置为准，读写时序需用逻辑分析仪核对。

## MCU 串口桥方案（Pico / STM32）

- Python 侧 `pyserial` 与固件约定简单命令帧（如：`W addr value\n` / `R addr\n`）。
- 固件负责 3 线半双工时序：写 24 位后如有读，释放并切换为输入，再打 8 个时钟读数据。
- 此方案跨 Windows/macOS 最简单（只依赖 USB CDC 串口）。

## 禁止事项

- 使用外部适配器时不要插着 SDP-S 并同时运行 ACE（会争抢 SPI）。
- 上电前确认 3.3 V 与共地，避免带电插拔。

## 待硬件到货后确认

1. 5 GHz 配置下 0x7C bit0 是否锁定、频谱仪确认 5.000 GHz 与功率。
2. 读回帧格式（`protocol.READ_BIT` 是否正确）。
3. 与 ACE 黄金配置逐寄存器比对（5/4/6 GHz 快照）。
