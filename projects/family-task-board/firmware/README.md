# 固件

ESP-IDF v5.5，目标 ESP32-S3（N16R8）。

## 编译和烧录

```sh
. $IDF_PATH/export.sh
idf.py build
idf.py -p /dev/ttyACM0 flash monitor     # Windows 上是 COM3 之类
```

## 第一次开机

1. 按屏幕提示，用笔尖依次点三个红色十字，校准触摸。
2. 手机扫屏幕上的二维码连热点，打开 `http://192.168.4.1`。
3. 填 WiFi（只支持 2.4 GHz）、服务器地址（如 `http://192.168.1.10:3000`）和 `.env` 里的 `DEVICE_TOKEN`。

以后要重新设置：开机状态下按住 BOOT 键 3 秒，会清除全部配置和校准。

## 使用

- 左右滑动或点底部标签翻页；点一条任务标记完成，再点一次取消。
- 5 分钟没有触摸就熄屏进入深睡，碰一下屏幕或按 BOOT 键唤醒，重新联网后显示最新内容。深睡期间收不到推送。时间可以在 menuconfig 里改。
- 屏幕字库是 GB2312 加少量人名用字。其他生僻字显示为方框，表情符号会被去掉。

## 不正常时

| 现象 | 处理（menuconfig →“家庭任务看板”） |
| :-- | :-- |
| 花屏、噪点 | SPI 时钟从 40 降到 20 MHz |
| 红蓝颠倒 | 打开“红蓝互换” |
| 像底片一样反色 | 打开“反色” |
| 画面上下颠倒 | 打开“画面旋转 180 度”，然后长按 BOOT 重新校准 |
| 一熄屏又立刻亮 | T_IRQ 没接好，看串口日志 |

## 代码

- `components/board_core`：模型、协议、文字和校准计算，纯 C。协议见根目录 `SPEC.md`。
- `components/board_ui`：LVGL 界面。字库和图标在 `assets/`，由 `tools/make_fonts.py` 和 `web` 里的 `pnpm icons` 生成。
- `main`：驱动、网络、配网页、省电和主循环。

## 测试

PC 上测逻辑和界面（带 ASan/UBSan）。要先编译过一次固件，好把 LVGL 下载下来：

```sh
cmake -S host_test -B host_test/build -G Ninja && ninja -C host_test/build
ctest --test-dir host_test/build --output-on-failure
python3 host_test/ppm_to_png.py host_test/build /tmp/screens     # 看每一屏，需要 Pillow
```

在 QEMU 里运行真实固件，连真实后端（先 `python $IDF_PATH/tools/idf_tools.py install qemu-xtensa`）：

```sh
idf.py -B build_qemu -D SDKCONFIG=build_qemu/sdkconfig \
  -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.qemu" build
(cd build_qemu && python -m esptool --chip esp32s3 merge_bin --fill-flash-size 16MB -o flash.bin @flash_args)
cd ../web && pnpm build && FLASH_IMAGE=$PWD/../firmware/build_qemu/flash.bin pnpm test:device
```

QEMU 没有 WiFi、ILI9488、XPT2046 和深睡唤醒，这几项只能在实物上验证。
