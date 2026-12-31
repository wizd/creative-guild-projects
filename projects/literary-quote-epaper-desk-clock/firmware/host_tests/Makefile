CC      := gcc
CFLAGS  := -std=c11 -Wall -Wextra -Werror -O2 \
           -I../components/quote_store/include \
           -I../components/epd_layout/include \
           -I../components/encoder_input/include \
           -I../components/power_mgr/include

SRCS    := test_firmware_core.c \
           ../components/quote_store/quote_store.c \
           ../components/epd_layout/epd_layout.c \
           ../components/encoder_input/encoder_input.c \
           ../components/power_mgr/power_mgr.c

TARGET  := test_firmware_core

.PHONY: all test clean

all: $(TARGET)

$(TARGET): $(SRCS)
	$(CC) $(CFLAGS) $(SRCS) -o $(TARGET)

test: $(TARGET)
	./$(TARGET) ../../data/built/quoteclock.qbin

clean:
	rm -f $(TARGET)
