// 8×8 画布与灯链映射。坐标：正面看，(0,0) 在左上角，x 向右，y 向下。
#pragma once
#include <initializer_list>
#include <stdint.h>
#include <string.h>

namespace badge {

constexpr int N = 8;
constexpr int PIXELS = N * N;

struct RGB {
  uint8_t r = 0, g = 0, b = 0;
  bool lit() const { return r | g | b; }
  bool operator==(const RGB &o) const { return r == o.r && g == o.g && b == o.b; }
};

struct Frame {
  RGB px[PIXELS];
  RGB &at(int x, int y) { return px[y * N + x]; }
  const RGB &at(int x, int y) const { return px[y * N + x]; }
  void clear() { *this = Frame{}; }
};

// 灯链第 i 颗（D1 = 0）对应的画布下标。D1 在左下角，自下而上蛇形，与 hardware/scripts/parts.py 的 led_chain() 一致。
inline int chainToPixel(int i) {
  int k = i / N, c = i % N;
  return (N - 1 - k) * N + (k % 2 == 0 ? c : N - 1 - c);
}

// 色环：h 0..255，满饱和度
RGB hue(uint8_t h, uint8_t v = 255);

constexpr int BRIGHTNESS_LEVELS = 5;
// 亮度档 1..5 → 0..255 的缩放系数（按人眼感受近似等比）
uint8_t brightnessScale(int level);

// 灯珠每通道 12 mA、静态 0.6 mA（WS2812B-2020 规格书）。
// 返回不超过 limitMa 的缩放系数：先按亮度档算，超出电流预算再整体压低。
uint8_t limitScale(const Frame &f, uint8_t scale, int limitMa);
int estimateMa(const Frame &f, uint8_t scale);

// 编码成 WS2812 的 SPI 波形：3.2 MHz，每个数据位 4 个 SPI 位（0→1000，1→1100），GRB，高位在前。
// 高电平 312/625 ns、低电平 938/625 ns，都落在规格书 T0H/T1H/T0L/T1L 范围内。
constexpr int WS_BYTES = PIXELS * 24 * 4 / 8;
void encodeWs2812(const Frame &f, uint8_t scale, uint8_t *out);

}  // namespace badge
