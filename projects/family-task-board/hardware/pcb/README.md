# 接线

原理图：`family_board.kicad_sch`（KiCad 9），不装 KiCad 可以看 `family_board.pdf`。这是模块之间的接线图，没有 PCB。

| 屏幕模块（14 针） | 接到 | 开发板排针 |
| :-- | :-- | :-- |
| 1 VCC | 5V | J1-21 |
| 2 GND | GND | J1-22 |
| 3 CS | GPIO10 | J1-16 |
| 4 RESET | GPIO8 | J1-12 |
| 5 DC/RS | GPIO9 | J1-15 |
| 6 SDI(MOSI) | GPIO11 | J1-17 |
| 7 SCK | GPIO12 | J1-18 |
| 8 LED | Q1 的漏极 D | – |
| 9 SDO(MISO) | **不接** | – |
| 10 T_CLK | GPIO12（与 SCK 并联） | J1-18 |
| 11 T_CS | GPIO14 | J1-20 |
| 12 T_DIN | GPIO11（与 SDI 并联） | J1-17 |
| 13 T_DO | GPIO13 | J1-19 |
| 14 T_IRQ | GPIO4，另经 R2 (10k) 上拉到 3V3 | J1-4 |

其余：Q1 源极 S 接 3V3，栅极 G 接 GPIO7，R1 (10k) 跨在 G 与 S 之间；C1 跨在屏幕的 VCC 与 GND 上，注意正负极。

- **SDO 不接**：不少 ILI9488 模块在 CS 无效时不释放 SDO，和触摸共用总线会让触摸读数全错。固件从不读屏幕。
- **GPIO35、36、37 不能用**：N16R8 的八线 PSRAM 占用了它们。
- **想省掉 Q1**：把 LED 直接接 GPIO7，并在 `idf.py menuconfig` 里关掉“背光低电平点亮”。先用万用表量一下 LED 脚的电流，超过 20 mA 就不要这样接。

## 改引脚

固件的引脚在 `idf.py menuconfig` →“家庭任务看板”。改默认值后用脚本核对原理图：

```sh
python3 check_pins.py     # 需要 kicad-cli
```

## 费用

见 `BOM.csv`，合计约 ¥78。单价是凭经验估的，没有逐一询价；不含 USB 线、电源和壳体。
