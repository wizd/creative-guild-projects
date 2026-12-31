# Host-side unit tests for components/core. Usage: make -C test/host
CC      ?= gcc
BUILD   ?= build
CORE    := ../../components/core
CFLAGS  += -std=gnu11 -Wall -Wextra -Werror -g -fsanitize=address,undefined -fno-sanitize-recover=all -I$(CORE)/include
SRCS    := $(wildcard $(CORE)/*.c)

.PHONY: test preview clean
test: $(BUILD)/test_core
	$(BUILD)/test_core ../../assets/font.bin

preview: $(BUILD)/preview
	$(BUILD)/preview ../../assets/font.bin $(BUILD)

$(BUILD)/%: %.c $(SRCS) $(wildcard $(CORE)/include/*.h)
	@mkdir -p $(BUILD)
	$(CC) $(CFLAGS) $< $(SRCS) -lm -o $@

clean:
	rm -rf $(BUILD)
