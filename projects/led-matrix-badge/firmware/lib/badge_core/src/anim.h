// 预设动画。每个动画只依赖传入的时间与重力，不碰硬件，方便在电脑上测试。
#pragma once
#include "frame.h"

namespace badge {

enum Mode : uint8_t { HEART, RAINBOW, SNAKE, TEXT, FLUID, PICTURE, MODE_COUNT };

// xorshift32
class Rng {
 public:
  explicit Rng(uint32_t seed = 1) : s(seed ? seed : 1) {}
  uint32_t next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
  int below(int n) { return next() % n; }

 private:
  uint32_t s;
};

void drawHeart(Frame &f, uint32_t ms);
void drawRainbow(Frame &f, uint32_t ms);

// 自动寻路的贪吃蛇：有路就走最短路吃果子，没路就挑活路走，走死重开
class Snake {
 public:
  explicit Snake(uint32_t seed) : rng(seed) { reset(); }
  void reset();
  void step();
  void draw(Frame &f) const;
  int length() const { return len; }
  int cell(int i) const { return body[i]; }  // 0 = 蛇头
  int food() const { return apple; }

 private:
  bool occupied(int c, int upto) const;
  int pathStep() const;
  void placeApple();
  Rng rng;
  uint8_t body[PIXELS];
  int len = 0, apple = 0, dead = 0;
};

constexpr int TEXT_MAX = 64;
// 滚动文字：5×7 点阵，可打印 ASCII，自右向左
class TextScroller {
 public:
  void set(const char *s, size_t n, RGB c);
  const char *text() const { return buf; }
  RGB color() const { return col; }
  int width() const { return n * 6; }
  // offset 0 时文字刚好在右边缘外；到 width()+N 时完全滚出左边缘
  void draw(Frame &f, int offset) const;

 private:
  char buf[TEXT_MAX + 1] = "";
  int n = 0;
  RGB col{255, 80, 0};
};

// 重力流动：固定数量的像素颗粒，向重力方向下落、沿斜面滑动并堆积
class Fluid {
 public:
  static constexpr int GRAINS = 24;
  explicit Fluid(uint32_t seed);
  // gx 向右、gy 向下，单位 g
  void step(float gx, float gy);
  void draw(Frame &f) const;
  int count() const;
  bool filled(int x, int y) const { return cell[y * N + x] != 0; }

 private:
  Rng rng;
  uint8_t cell[PIXELS] = {};  // 0 = 空，其余为颜色编号
};

}  // namespace badge
