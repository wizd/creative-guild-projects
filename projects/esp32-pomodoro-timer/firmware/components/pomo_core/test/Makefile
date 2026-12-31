CFLAGS = -std=gnu17 -g -Wall -Wextra -Werror -fsanitize=address,undefined -fno-sanitize-recover=all -I../include

test: build/test_core
	./build/test_core

build/test_core: test_core.c $(wildcard ../*.c ../include/*.h)
	mkdir -p build
	$(CC) $(CFLAGS) -o $@ test_core.c $(wildcard ../*.c)

clean:
	rm -rf build
.PHONY: test clean
