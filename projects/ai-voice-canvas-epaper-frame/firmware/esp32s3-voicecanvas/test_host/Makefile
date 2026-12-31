CC ?= gcc
CFLAGS := -std=c11 -Wall -Wextra -Werror -O2 -I../main

all: test

test_protocol: test_protocol.c ../main/voicecanvas_protocol.c ../main/voicecanvas_protocol.h
	$(CC) $(CFLAGS) -o $@ test_protocol.c ../main/voicecanvas_protocol.c

test: test_protocol
	./test_protocol $(SAMPLE_EPD6)

clean:
	rm -f test_protocol

.PHONY: all test clean
