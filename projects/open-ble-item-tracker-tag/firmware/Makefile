CC      ?= gcc
CFLAGS  ?= -std=c11 -O2 -Wall -Wextra -Werror -Wpedantic -Iinclude
LDFLAGS ?= -lm

CORE_SRCS := \
	src/findtag_crypto.c \
	src/findtag_adv.c \
	src/findtag_gatt.c \
	src/findtag_rssi.c

.PHONY: all test asan sim clean

all: test

test_findtag_firmware: $(CORE_SRCS) tests/test_findtag_firmware.c
	$(CC) $(CFLAGS) $^ -o $@ $(LDFLAGS)

test_findtag_firmware_asan: $(CORE_SRCS) tests/test_findtag_firmware.c
	$(CC) $(CFLAGS) -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer $^ -o $@ $(LDFLAGS)

findtag_sim: $(CORE_SRCS) src/nrf52840_hal_stub.c src/main_nrf52840.c
	$(CC) $(CFLAGS) $^ -o $@ $(LDFLAGS)

test: test_findtag_firmware
	./test_findtag_firmware

asan: test_findtag_firmware_asan
	./test_findtag_firmware_asan

sim: findtag_sim
	./findtag_sim

clean:
	rm -f test_findtag_firmware test_findtag_firmware_asan findtag_sim
