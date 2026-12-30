# ADF4371 SPI 协议（3 线，24 bit 帧）

## 帧格式

```
写: [ addr15..addr8 ] [ addr7..addr0 ] [ data7..data0 ]
读: [ 1 addr14..addr8 ] [ addr7..addr0 ] [ dummy 8 clocks ]   # 读位待手册确认
```

- MSB 先，CS 低电平有效，每帧 24 个 SCLK 上升沿。
- 写帧：`encode_write(addr, value)` → `bytes((addr>>8, addr&0xFF, value))`
- 读帧：`encode_read(addr)` → 地址 OR `0x8000`（`protocol.READ_BIT`）。
- 上电后寄存器内容为默认值（寄存器无 NVM），每次上电都要重新写入配置。

## 寄存器表

`src/adf4371/register_map.json` 由 `tools/gen_regmap.py` 从 ACE 插件
`ADF4371.space` 生成（地址、位域偏移/宽度、枚举、复位值）。
若 ACE 版本不同，可用环境变量 `ADF4371_SPACE` 指向新的 `.space` 后重新生成：

```bash
python tools/gen_regmap.py
```

## 写入顺序与初始化

ACE 的 ApplyAllSettings 宏序列：

1. `WriteRegister(0x00, 0x18)`（SDO 使能，不做软复位）
2. `WriteRegister(0x01, 0x00)`
3. `WriteRegister(0x20, 0x14)`
4. `ReadRegister(0x06)`（读器件 ID/版本）
5. 写全部寄存器（跳过 0x10 外的指定字段）

本驱动先写 `0x00/0x01`，然后按地址升序写其余寄存器（跳过只读地址 0x04/0x05/0x06/0x0C/0x0D/0x79/0x7A/0x7B/0x7C）。

## 状态寄存器 0x7C

| 位 | 名称 | 含义 |
|----|------|------|
| 0 | LOCK_DETECT_READBACK | 锁定检测（1=锁定） |
| 1 | FSM_BUSY | 状态机忙 |
| 2 | ADC_BUSY | ADC 忙 |

默认把 DLD 路由到 MUXOUT 引脚（0x20 = 0x1C，MUXOUT=DLD、MUXOUT_EN=1、LEV_SEL 保持 1），
方便示波器观察锁定。
