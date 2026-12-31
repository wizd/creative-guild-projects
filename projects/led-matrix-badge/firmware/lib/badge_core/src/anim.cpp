#include "anim.h"

#include <math.h>

#include "font5x7.h"

namespace badge {

static const int DX[8] = {1, 1, 0, -1, -1, -1, 0, 1};
static const int DY[8] = {0, 1, 1, 1, 0, -1, -1, -1};  // 每 45° 一个方向，y 向下

void drawHeart(Frame &f, uint32_t ms) {
  static const uint8_t big[N] = {0x00, 0x66, 0xFF, 0xFF, 0xFF, 0x7E, 0x3C, 0x18};
  static const uint8_t small[N] = {0x00, 0x00, 0x24, 0x7E, 0x7E, 0x3C, 0x18, 0x00};
  // 一次心跳 1 s：两下搏动（咚-哒）加停顿
  uint32_t t = ms % 1000;
  auto pulse = [t](uint32_t at, uint32_t len) -> int {
    return t >= at && t < at + len ? 255 - 255 * (t - at) / len : 0;
  };
  int p = pulse(0, 220), q = pulse(280, 420) * 4 / 5;
  int v = p > q ? p : q;
  const uint8_t *shape = v > 90 ? big : small;
  RGB c{(uint8_t)(90 + v * 165 / 255), 0, (uint8_t)(10 + v * 20 / 255)};
  f.clear();
  for (int y = 0; y < N; y++)
    for (int x = 0; x < N; x++)
      if (shape[y] >> (N - 1 - x) & 1) f.at(x, y) = c;
}

void drawRainbow(Frame &f, uint32_t ms) {
  for (int y = 0; y < N; y++)
    for (int x = 0; x < N; x++) f.at(x, y) = hue(ms / 12 + (x + y) * 14);
}

// ---------- 贪吃蛇 ----------

void Snake::reset() {
  len = 3;
  dead = 0;
  for (int i = 0; i < len; i++) body[i] = 4 * N + 3 - i;
  placeApple();
}

bool Snake::occupied(int c, int upto) const {
  for (int i = 0; i < upto; i++)
    if (body[i] == c) return true;
  return false;
}

void Snake::placeApple() {
  int free = PIXELS - len, k = rng.below(free);
  for (int c = 0; c < PIXELS; c++)
    if (!occupied(c, len) && k-- == 0) { apple = c; return; }
}

static int neighbour(int c, int dir) {
  int x = c % N + DX[dir], y = c / N + DY[dir];
  return x < 0 || y < 0 || x >= N || y >= N ? -1 : y * N + x;
}

// 从果子反向广搜，返回蛇头下一格；不可达时随便挑一个安全格；没有则 -1
int Snake::pathStep() const {
  int8_t dist[PIXELS];
  memset(dist, -1, sizeof dist);
  uint8_t queue[PIXELS];
  int h = 0, t = 0;
  dist[apple] = 0;
  queue[t++] = apple;
  while (h < t) {
    int c = queue[h++];
    for (int d = 0; d < 8; d += 2) {
      int n = neighbour(c, d);
      if (n >= 0 && dist[n] < 0 && !occupied(n, len - 1)) {
        dist[n] = dist[c] + 1;
        queue[t++] = n;
      }
    }
  }
  int best = -1, bestDist = 127;
  for (int d = 0; d < 8; d += 2) {
    int n = neighbour(body[0], d);
    if (n < 0 || occupied(n, len - 1)) continue;
    int v = dist[n] < 0 ? 100 : dist[n];
    if (v < bestDist) { best = n; bestDist = v; }
  }
  return best;
}

void Snake::step() {
  if (dead) {  // 闪烁几帧后重开
    if (--dead == 0) reset();
    return;
  }
  int n = pathStep();
  if (n < 0 || len >= PIXELS - 1) { dead = 8; return; }
  bool ate = n == apple;
  if (ate) len++;
  memmove(body + 1, body, len - 1);
  body[0] = n;
  if (ate) placeApple();
}

void Snake::draw(Frame &f) const {
  f.clear();
  if (dead % 2) return;
  f.px[apple] = {255, 0, 0};
  for (int i = len - 1; i > 0; i--) f.px[body[i]] = {0, (uint8_t)(200 - 140 * i / len), 20};
  f.px[body[0]] = {180, 255, 60};
}

// ---------- 滚动文字 ----------

void TextScroller::set(const char *s, size_t len, RGB c) {
  n = 0;
  for (size_t i = 0; i < len && n < TEXT_MAX; i++) buf[n++] = s[i] >= 0x20 && s[i] < 0x7F ? s[i] : '?';
  buf[n] = 0;
  col = c;
}

void TextScroller::draw(Frame &f, int offset) const {
  f.clear();
  for (int x = 0; x < N; x++) {
    int c = offset - N + x;  // 文字内的列号
    if (c < 0 || c >= width() || c % 6 == 5) continue;
    uint8_t bits = FONT5X7[buf[c / 6] - 0x20][c % 6];
    for (int y = 0; y < 7; y++)
      if (bits >> y & 1) f.at(x, y) = col;
  }
}

// ---------- 重力流动 ----------

Fluid::Fluid(uint32_t seed) : rng(seed) {
  for (int i = 0; i < GRAINS; i++) cell[i] = 1 + i % 3;
}

int Fluid::count() const {
  int n = 0;
  for (uint8_t c : cell) n += c != 0;
  return n;
}

void Fluid::step(float gx, float gy) {
  if (gx * gx + gy * gy < 0.15f * 0.15f) return;  // 平放时不流动
  int dir = (int)lroundf(atan2f(gy, gx) / (float)M_PI * 4) & 7;
  // 先处理最靠「下」的颗粒，下层让位后上层才能跟上
  uint8_t order[PIXELS];
  float depth[PIXELS];
  for (int i = 0; i < PIXELS; i++) {
    float d = (i % N) * gx + (i / N) * gy;
    int j = i;
    for (; j > 0 && depth[j - 1] < d; j--) { depth[j] = depth[j - 1]; order[j] = order[j - 1]; }
    depth[j] = d;
    order[j] = i;
  }
  for (int c : order) {
    if (!cell[c]) continue;
    int side = rng.below(2) ? 1 : -1;
    auto open = [&](int d) {
      int n = neighbour(c, d & 7);
      return n >= 0 && !cell[n] && DX[d & 7] * gx + DY[d & 7] * gy >= -1e-4f ? n : -1;
    };
    int to = open(dir);
    if (to < 0) to = open(dir + side);
    if (to < 0) to = open(dir - side);
    // 都堵住时像液体一样找平：沿水平方向看过去，路上有坑才挪一格，没坑就不动（避免来回抖）
    for (int s : {side * 2, -side * 2}) {
      int d = (dir + s) & 7, first = open(d);
      if (to >= 0 || first < 0) continue;
      for (int n = first; n >= 0 && !cell[n]; n = neighbour(n, d)) {
        int under = neighbour(n, dir);
        if (under >= 0 && !cell[under]) {
          to = first;
          break;
        }
      }
    }
    if (to < 0) continue;
    cell[to] = cell[c];
    cell[c] = 0;
  }
}

void Fluid::draw(Frame &f) const {
  static const RGB c[4] = {{0, 0, 0}, {0, 90, 255}, {0, 190, 220}, {60, 40, 255}};
  for (int i = 0; i < PIXELS; i++) f.px[i] = c[cell[i]];
}

}  // namespace badge
