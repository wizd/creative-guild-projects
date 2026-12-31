// 协议联调用：从标准输入读十六进制数据包，喂给固件真实的解析代码，逐行输出 "结果 状态帧 图片 文字"
#include <cstdio>
#include <iostream>
#include <string>
#include <vector>

#include "protocol.h"

using namespace badge;

int main() {
  State s;
  std::string line;
  while (std::getline(std::cin, line)) {
    std::vector<uint8_t> d;
    for (size_t i = 0; i + 1 < line.size(); i += 2) d.push_back(std::stoi(line.substr(i, 2), nullptr, 16));
    printf("%d ", apply(s, d.data(), d.size()));
    uint8_t st[STATUS_LEN];
    encodeStatus(s, {80, 4000, false, true}, st);
    for (uint8_t b : st) printf("%02x", b);
    printf(" ");
    for (const RGB &p : s.picture.px) printf("%02x%02x%02x", p.r, p.g, p.b);
    printf(" %s\n", s.text.text());
    fflush(stdout);
  }
}
