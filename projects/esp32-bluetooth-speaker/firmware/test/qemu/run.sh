#!/bin/sh
# Build the emulator variant, run it in Espressif's QEMU and check the log.
# Needs an exported ESP-IDF environment and `idf_tools.py install qemu-xtensa`.
set -eu
cd "$(dirname "$0")/../.."
BUILD="${BUILD:-build-qemu}"
SECONDS_TO_RUN="${SECONDS_TO_RUN:-90}"
idf.py -B "$BUILD" -D SDKCONFIG="$BUILD/sdkconfig" -D SPEAKER_QEMU=1 \
    -D "SDKCONFIG_DEFAULTS=sdkconfig.defaults;test/qemu/sdkconfig.qemu" build
(cd "$BUILD" && python -m esptool --chip esp32 merge_bin --fill-flash-size 4MB -o flash.bin @flash_args)

run() { # seconds, log name
    rm -f "$BUILD/$2"
    timeout "$1" "${QEMU:-qemu-system-xtensa}" -nographic -machine esp32 \
        -drive "file=$BUILD/flash.bin,if=mtd,format=raw" \
        -global driver=timer.esp32.timg,property=wdt_disable,value=true \
        -serial "file:$BUILD/$2" -monitor none || true
}

run "$SECONDS_TO_RUN" qemu.log
run 20 qemu-reboot.log # same flash image: settings must have survived
python3 test/qemu/check_log.py "$BUILD/qemu.log"
grep -E "init name=.* volume=119" "$BUILD/qemu-reboot.log"
grep -E "link state 0 -> 2" "$BUILD/qemu-reboot.log"
echo "ok    phone and volume restored after power cycle"
