CC ?= gcc
CFLAGS := -std=c11 -Wall -Wextra -Werror -pedantic -O1 -g -DAQUA_HOST_SIM=1 \
          -I../components/aquarium_hal/include \
          -I../components/ds18b20/include \
          -I../components/ph_sensor/include \
          -I../components/aquarium_ctrl/include \
          -I../components/web_server/include \
          -I../main

ASAN_FLAGS := -fsanitize=address,undefined
LDFLAGS := -lm

CORE_SRCS := \
	../components/aquarium_hal/src/hal_sim.c \
	../components/ds18b20/src/ds18b20.c \
	../components/ph_sensor/src/ph_sensor.c \
	../components/aquarium_ctrl/src/thermostat.c \
	../components/aquarium_ctrl/src/pump_ctrl.c \
	../components/aquarium_ctrl/src/light_ctrl.c \
	../components/aquarium_ctrl/src/feeder_ctrl.c \
	../components/aquarium_ctrl/src/alarm_mgr.c \
	../components/aquarium_ctrl/src/aquarium_engine.c \
	../components/web_server/src/api_router.c

IDF_CHECK_CFLAGS := -std=gnu11 -Wall -Wextra -Werror -O1 \
	-Iesp_idf_stubs \
	-I../components/aquarium_hal/include \
	-I../components/ds18b20/include \
	-I../components/ph_sensor/include \
	-I../components/aquarium_ctrl/include \
	-I../components/wifi_ntp/include \
	-I../components/web_server/include \
	-I../main

IDF_TARGET_SRCS := \
	../components/aquarium_hal/src/hal_esp32.c \
	../components/wifi_ntp/src/wifi_ntp.c \
	../components/web_server/src/web_server.c \
	../main/app_main.c

.PHONY: all test check_idf clean

all: unit_tests aqua_sim_server check_idf

unit_tests: $(CORE_SRCS) ../components/web_server/include/web_dashboard_html.h test_main.c
	$(CC) $(CFLAGS) $(ASAN_FLAGS) -o $@ $(CORE_SRCS) test_main.c $(LDFLAGS)

aqua_sim_server: $(CORE_SRCS) ../components/web_server/include/web_dashboard_html.h sim_server.c
	$(CC) $(CFLAGS) -D_POSIX_C_SOURCE=200809L -o $@ $(CORE_SRCS) sim_server.c $(LDFLAGS)

check_idf: $(IDF_TARGET_SRCS)
	@for src in $(IDF_TARGET_SRCS); do \
		echo "Compile-checking $$src against ESP-IDF 5.x API stubs..."; \
		$(CC) $(IDF_CHECK_CFLAGS) -fsyntax-only "$$src" || exit 1; \
	done
	@echo "All ESP-IDF 5.x target C sources passed strict -Wall -Wextra -Werror syntax/type check!"

test: unit_tests check_idf
	./unit_tests

clean:
	rm -f unit_tests aqua_sim_server
