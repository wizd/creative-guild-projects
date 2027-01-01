# RP2040 Firmware — KVM-Switch 2C (`firmware/`)

## 1. Safe Break-Before-Make Switching Timing

Switching USB peripherals while D+/D- and 5V VBUS remain energized frequently hangs host USB controllers or corrupts HID/audio device states. `kvm_fsm.c` enforces a deterministic 5-stage sequence:

1. `DISCONNECT_VBUS` (`80 ms`): Disable downstream `SY6280AAC` VBUS switches and assert `FE1.1s` `HUB_RST_N` low.
2. `ISOLATE_MUX` (`120 ms`): Tri-state `TS3USB30E` & `HD3SS3212` (`MUX_OE_N = 1`) so the previous host detects a clean electrical disconnect and discharges bus capacitance.
3. `SWITCH_SELECT` (`40 ms`): Flip `MUX_SEL` while completely isolated (zero hot-switch glitches).
4. `REENUMERATE` (`60 ms`): Release `HUB_RST_N`, enable `MUX_OE_N`, ramp downstream `VBUS_EN`.
5. `IDLE`: Update counters, dual-color LEDs, and 0.91" SSD1306 OLED status.

An active-low overcurrent hardware interrupt (`OC_FAULT_N`) immediately transitions the FSM to `FAULT`, cutting VBUS and mux outputs until cleared via `RESET` or a `1.5 s` long-press.

## 2. USB-CDC Serial Command Protocol (115200 8N1)

| Command | Response |
| :--- | :--- |
| `PING` | `OK PONG` |
| `STATUS` | `OK {"host":"A","state":"IDLE","aliasA":"...","aliasB":"...","switches":N,...}` |
| `SWITCH A \| B \| TOGGLE` | `OK SWITCHING <A\|B>` / `OK ALREADY <A\|B>` / `ERR BUSY` / `ERR FAULT` |
| `ALIAS <A\|B> <name>` | `OK ALIAS <A\|B> <sanitized_name>` (max 24 chars) |
| `TIMING <vbus> <disch> <settle> <reenum>` | `OK TIMING ...` (each `20–500 ms`) |
| `STATS` | `OK {"switches":N,"toA":Na,"toB":Nb,"faults":Nf}` |
| `RESET` | `OK RESET` (clears latched overcurrent fault if resolved) |
| `HELP` | Lists supported commands |

## 3. Running Host Unit Tests (No RP2040 Hardware Required)

```bash
cmake -S firmware -B /tmp/kvm-fw-build -DKVM_HOST_TEST=ON
cmake --build /tmp/kvm-fw-build
ctest --test-dir /tmp/kvm-fw-build --output-on-failure
```

## 4. Building RP2040 `.uf2` Locally (Pico SDK)

```bash
export PICO_SDK_PATH=/path/to/pico-sdk
cp "$PICO_SDK_PATH/external/pico_sdk_import.cmake" firmware/
cmake -S firmware -B build-pico -DPICO_BOARD=pico
cmake --build build-pico -j
# Hold SW2 (BOOTSEL), connect USB, copy build-pico/kvm_switch_2c.uf2 to RPI-RP2 drive
```

> **Transparency Note**: The cloud build sandbox does not include `arm-none-eabi-gcc` or Raspberry Pi Pico SDK, so a prebuilt `.uf2` binary is not bundled. All core C11 logic (`kvm_fsm.c`, `debounce.c`, `cdc_proto.c`, `oled_ui.c`) is compiled with `-Wall -Wextra -Werror -pedantic` and verified via CTest on host GCC.
