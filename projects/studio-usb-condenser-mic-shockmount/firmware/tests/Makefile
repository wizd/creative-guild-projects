CC      := gcc
CFLAGS  := -std=c11 -Wall -Wextra -Werror -O2 -g \
           -I../components/quadmic_dsp/include \
           -I../components/quadmic_protocol/include
LDFLAGS := -lm

SRCS := test_quadmic_dsp.c \
        ../components/quadmic_dsp/src/quadmic_dsp.c \
        ../components/quadmic_protocol/src/quadmic_protocol.c

TARGET := test_quadmic_dsp

.PHONY: all test clean

all: $(TARGET)

$(TARGET): $(SRCS)
	$(CC) $(CFLAGS) -o $@ $(SRCS) $(LDFLAGS)

test: $(TARGET)
	mkdir -p out
	./$(TARGET)

clean:
	rm -f $(TARGET)
