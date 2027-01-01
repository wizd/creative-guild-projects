CC ?= gcc
CFLAGS ?= -std=c11 -O2 -Wall -Wextra -Werror -Iinclude
LDFLAGS ?= -lm

BUILD_DIR := build
OUT_WAV_DIR := tests/out_wav

.PHONY: all test clean

all: $(BUILD_DIR)/test_dsp_render

$(BUILD_DIR):
	mkdir -p $(BUILD_DIR)

$(BUILD_DIR)/test_dsp_render: src/soundcalm_dsp.c src/board_rp2040.c tests/test_dsp_render.c include/soundcalm_dsp.h | $(BUILD_DIR)
	$(CC) $(CFLAGS) src/soundcalm_dsp.c src/board_rp2040.c tests/test_dsp_render.c -o $@ $(LDFLAGS)

test: $(BUILD_DIR)/test_dsp_render
	mkdir -p $(OUT_WAV_DIR)
	./$(BUILD_DIR)/test_dsp_render $(OUT_WAV_DIR)
	python3 tests/verify_wav.py $(OUT_WAV_DIR)

clean:
	rm -rf $(BUILD_DIR) $(OUT_WAV_DIR)
