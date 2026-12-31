# 固件

ESP-IDF v5.5.7（兼容 5.4 及以上的 5.x），目标 ESP32-S3，8 MB Flash，双 OTA 分区各 3 MB。

```sh
. $IDF_PATH/export.sh
idf.py set-target esp32s3
idf.py build flash monitor
```

`idf.py menuconfig` → EnvMon 只有一个常用项：每格脉冲数。默认 2 对应 Alps EC11E18244AU；多数通用 EC11 是 4。表现为转一格翻两页就调大，转两格才翻一页就调小。

## 结构

- `components/envcore/`：纯 C 逻辑，不依赖硬件（AQI、BME280 补偿、PMS 解帧、24 h 历史、JSON/Influx/HA 报文、OLED 画面）
- `components/drivers/`：BME280、BH1750、SH1106（I2C 400 kHz）、PMS5003（UART1）、旋钮（PCNT）
- `main/`：任务与服务。`board.h` 是引脚表，`settings.c` 是全部配置项

改了 `ui.c` 里的汉字后，运行 `python3 tools/gen_font.py` 重新生成字库（需要 Pillow 和 Noto Sans CJK）。

## 测试

```sh
make -C test_host            # 单元测试 + 驱动对芯片模型，带 ASan/UBSan，只需 gcc
make -C test_host pages      # 把每个 OLED 页面渲染成 PBM
```

QEMU 端到端测试运行真实的网络、网页、MQTT 和 OTA 代码，传感器数值是合成的，用 QEMU 的以太网代替 WiFi：

```sh
idf.py -B build_sim -D SDKCONFIG=build_sim/sdkconfig -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.sim" build
pip install pytest playwright        # 在 ESP-IDF 的 Python 环境里
cd test_qemu
SIM_BUILD=../build_sim CHROMIUM=/usr/bin/chromium python -m pytest
```

需要 `qemu-system-xtensa`（`idf_tools.py install qemu-xtensa`）和 mosquitto；路径不在 PATH 时用 `QEMU_BIN`、`MOSQUITTO`、`MOSQUITTO_SUB` 指定。全套约 10 分钟。

测试覆盖不到、必须上板确认的：WiFi 与配网热点、mDNS、真实传感器的精度、旋钮手感、OLED 实物显示。
