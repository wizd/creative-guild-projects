CC      := gcc
CFLAGS  := -std=c11 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Werror -O2 -I../main -I./mocks
BUILD   := build

FW_SRCS := \
	../main/nvs_store.c \
	../main/servo_gate.c \
	../main/ir_sensor.c \
	../main/button_led.c \
	../main/dns_server.c \
	../main/wifi_ntp.c \
	../main/scheduler.c \
	../main/feed_log.c \
	../main/feed_engine.c \
	../main/web_api.c

ALL_FW_SRCS := $(FW_SRCS) ../main/web_server.c ../main/app_main.c

MOCK_SRCS := mocks/esp_mocks.c mocks/cJSON.c

.PHONY: test compile-check clean

test: $(BUILD)/test_runner
	./$(BUILD)/test_runner

$(BUILD)/test_runner: test_runner.c $(FW_SRCS) $(MOCK_SRCS)
	@mkdir -p $(BUILD)
	$(CC) $(CFLAGS) -o $@ test_runner.c $(FW_SRCS) $(MOCK_SRCS) -lm

# Strictly compile ALL 12 ESP-IDF firmware translation units with -Wall -Wextra -Werror
compile-check:
	@mkdir -p $(BUILD)/obj
	@for src in $(ALL_FW_SRCS); do \
		base=$$(basename $$src .c); \
		echo "  [CC -Werror] $$src"; \
		$(CC) $(CFLAGS) -c $$src -o $(BUILD)/obj/$$base.o || exit 1; \
	done
	@echo "ALL 12 ESP-IDF C SOURCE FILES COMPILED CLEANLY WITH -Wall -Wextra -Werror!"

clean:
	rm -rf $(BUILD)
