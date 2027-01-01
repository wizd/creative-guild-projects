CC      := gcc
CFLAGS  := -std=c11 -O2 -g -Wall -Wextra -Werror -Wpedantic -fsanitize=address,undefined
INC     := -I../components/airtally_core/include
SRCS    := test_airtally_core.c \
           ../components/airtally_core/src/sha256.c \
           ../components/airtally_core/src/obs_ws_v5.c \
           ../components/airtally_core/src/vmix_proto.c \
           ../components/airtally_core/src/tally_engine.c
TARGET  := test_airtally_core

.PHONY: all test clean

all: $(TARGET)

$(TARGET): $(SRCS)
	$(CC) $(CFLAGS) $(INC) $(SRCS) -o $(TARGET)

test: $(TARGET)
	./$(TARGET)

clean:
	rm -f $(TARGET)
