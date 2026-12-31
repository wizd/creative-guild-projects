# 硬件

60×45 mm 双层板，KiCad 7 工程 `envmon.kicad_pro`。除旋钮（SW3）和 OLED 排母（J3）外全部正面贴片。

| 功能 | 器件 | 说明 |
|---|---|---|
| 主控 | ESP32-S3-MINI-1-N8 | 天线在右上角板边，两层禁铜 |
| 电源 | USB-C → 1.1 A 自恢复保险 → AMS1117-3.3 | CC1/CC2 各 5.1 k 下拉；USBLC6 静电保护 |
| 传感器 | BME280 (0x76)、BH1750 (0x23) | BME280 在左下角，两侧铣槽、四周不铺铜，减少板子发热的影响 |
| PM2.5 | J2，1.25 mm 8P | 1 VCC 5V、2 GND、3 SET、4 RXD、5 TXD、6 RESET、7/8 空 |
| 显示 | J3，1×4 排母 (0x3C) | 默认 GND VCC SCL SDA；JP1/JP2 可对调前两脚 |

引脚表见 `../firmware/main/board.h`，原理图 PDF 在 `fab/`。

## 生产文件 `fab/`

| 文件 | 用途 |
|---|---|
| `envmon_gerber.zip` | Gerber 与钻孔（RS-274X、Excellon） |
| `bom_jlcpcb.csv` | 贴片 BOM，20 种、42 个元件，带 LCSC 编号 |
| `cpl_jlcpcb.csv` | 坐标文件 |
| `envmon_schematic.pdf` | 原理图 |

参数：2 层，1.6 mm，最小线宽/间距 0.2/0.15 mm，最小过孔 0.6/0.3 mm，外形含两条 1 mm 铣槽。

坐标文件里的旋转角和原点，是用 LCSC 官方封装的焊盘与本工程封装逐脚匹配算出来的，修正了 BME280（+90°）、AMS1117（+180°）、USBLC6（+270°）和 USB 座原点。

## 下单前检查

1. 在嘉立创贴片预览里核对：U1 天线朝板边、U2/U3/U4 的 1 脚、J1/J2 开口朝板外、D1/D2 阴极方向。
2. SW3、J3 不在贴片 BOM 里，自己焊；料号分别是 C202365 和 C2718488。
3. BME280 感应孔不能进助焊剂或洗板水，备注「不洗板」。
4. 首板先不接 PMS5003 和 OLED，通电测 3.3 V 正常再插。
5. AMS1117 的输出电容用的是 22 µF 陶瓷电容。该芯片手册按钽电容给出稳定性条件，陶瓷用法很常见，但首板请用示波器看一下 3.3 V 在 WiFi 发射时的纹波。

## 重新生成

原理图、布局和生产文件都由脚本生成，布线结果保存在 `tools/envmon.ses`：

```sh
KICAD9="<KiCad 8/9 的命令前缀>" tools/build.sh                       # 复用已有布线
REROUTE=1 FREEROUTING=freerouting.jar tools/build.sh                 # 改了布局后重新布线，约 5 分钟
```

需要 KiCad 7（生成），以及 KiCad 8 以上的 `kicad-cli`（KiCad 7 命令行没有 ERC/DRC）。直接在 KiCad 里手改也可以，但再次运行脚本会覆盖手改内容。

已知的 DRC 警告（不影响生产）：KiCad 9 与 7 自带封装库版本不同；U1、J1 丝印外框压到板边；少量丝印相互重叠。
