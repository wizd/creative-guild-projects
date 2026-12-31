CC := gcc
CFLAGS := -std=c11 -O2 -Wall -Wextra -Werror -I../main
LDFLAGS := -lm

CORE_SRCS := ../main/dsp_engine.c ../main/sequencer.c ../main/sysex_patch.c ../main/oled_ui.c ../main/hw_drivers.c

.PHONY: all test clean

all: test_dsp render_demo

test_dsp: test_dsp.c $(CORE_SRCS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

render_demo: render_demo.c $(CORE_SRCS)
	$(CC) $(CFLAGS) -o $@ $^ $(LDFLAGS)

test: test_dsp render_demo
	./render_demo pocketsynth_demo.wav reference_demo.syx
	./test_dsp pocketsynth_demo.wav test_report.json

clean:
	rm -f test_dsp render_demo pocketsynth_demo.wav reference_demo.syx test_report.json
