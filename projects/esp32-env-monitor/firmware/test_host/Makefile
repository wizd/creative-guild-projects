# Native unit tests with sanitizers; no ESP-IDF needed.
CORE := ../components/envcore
CFLAGS := -std=gnu11 -g -O1 -Wall -Wextra -Werror -fsanitize=address,undefined -fno-sanitize-recover=all -I$(CORE)/include

.PHONY: test pages clean
test: build/test_core build/test_drivers
	./build/test_drivers
	./build/test_core > build/test.log; r=$$?; grep -v '^HA ' build/test.log; exit $$r
	grep '^HA ' build/test.log | cut -c4- | python3 -c 'import json,sys; n=[json.loads(l) for l in sys.stdin]; print(len(n), "Home Assistant payloads parse as JSON")'
pages: build/render_ui
	./build/render_ui build
DRV := ../components/drivers
build/test_drivers: test_drivers.c $(DRV)/bme280.c $(DRV)/bh1750.c $(DRV)/sh1106.c $(wildcard $(CORE)/*.c $(CORE)/include/*.h)
	@mkdir -p build
	$(CC) $(CFLAGS) -Wno-unused-parameter -Istubs -I$(DRV)/include $(filter %.c,$^) -lm -o $@
build/%: %.c $(wildcard $(CORE)/*.c $(CORE)/include/*.h)
	@mkdir -p build
	$(CC) $(CFLAGS) $< $(wildcard $(CORE)/*.c) -lm -o $@
clean:
	rm -rf build
