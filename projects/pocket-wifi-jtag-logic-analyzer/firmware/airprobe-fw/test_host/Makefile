CC := gcc
CFLAGS := -std=c11 -O2 -g -Wall -Wextra -Werror -pedantic -fsanitize=address,undefined
INCLUDES := -I../components/airprobe_core/include
CORE_SRCS := \
	../components/airprobe_core/src/ap_trigger.c \
	../components/airprobe_core/src/ap_remote_bitbang.c \
	../components/airprobe_core/src/ap_cmsis_dap.c \
	../components/airprobe_core/src/ap_uart_bridge.c \
	../components/airprobe_core/src/ap_vref_monitor.c

TARGET := test_airprobe_core

.PHONY: all test clean

all: $(TARGET)

$(TARGET): test_airprobe_core.c $(CORE_SRCS)
	$(CC) $(CFLAGS) $(INCLUDES) -o $@ $^

test: $(TARGET)
	./$(TARGET)

clean:
	rm -f $(TARGET)
