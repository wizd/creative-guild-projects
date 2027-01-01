CXX := g++
CXXFLAGS := -std=c++17 -O2 -Wall -Wextra -Werror -I../main
SRCS := test_cellcheck.cpp ../main/cellcheck_algo.cpp ../main/cellcheck_protocol.cpp
TARGET := test_cellcheck

.PHONY: test clean

$(TARGET): $(SRCS) ../main/cellcheck_types.h ../main/cellcheck_algo.h ../main/cellcheck_protocol.h
	$(CXX) $(CXXFLAGS) $(SRCS) -o $(TARGET) -lm

test: $(TARGET)
	./$(TARGET)

clean:
	rm -f $(TARGET)
