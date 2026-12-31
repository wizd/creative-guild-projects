#include <unity.h>

#include <math.h>
#include <string>

#include "anim.h"
#include "frame.h"
#include "power.h"
#include "protocol.h"

using namespace badge;

void setUp() {}
void tearDown() {}

static std::string show(const Frame &f) {
  std::string s;
  for (int y = 0; y < N; y++, s += '\n')
    for (int x = 0; x < N; x++) s += f.at(x, y).lit() ? '#' : '.';
  return s;
}

// ---- 画布与灯驱动 ----

void test_chain_mapping_matches_board() {
  TEST_ASSERT_EQUAL(56, chainToPixel(0));   // D1 左下
  TEST_ASSERT_EQUAL(63, chainToPixel(7));   // D8 右下
  TEST_ASSERT_EQUAL(55, chainToPixel(8));   // D9 在 D8 正上方
  TEST_ASSERT_EQUAL(0, chainToPixel(63));   // D64 左上
  bool seen[PIXELS] = {};
  for (int i = 0; i < PIXELS; i++) seen[chainToPixel(i)] = true;
  for (bool s : seen) TEST_ASSERT_TRUE(s);
}

void test_ws2812_encoding() {
  Frame f;
  f.px[chainToPixel(0)] = {0x00, 0xFF, 0x01};
  uint8_t out[WS_BYTES];
  encodeWs2812(f, 255, out);
  const uint8_t want[12] = {0xCC, 0xCC, 0xCC, 0xCC, 0x88, 0x88, 0x88, 0x88, 0x88, 0x88, 0x88, 0x8C};  // G R B
  TEST_ASSERT_EQUAL_HEX8_ARRAY(want, out, 12);
  for (int i = 12; i < WS_BYTES; i++) TEST_ASSERT_EQUAL_HEX8(0x88, out[i]);
}

void test_brightness_levels_increase() {
  for (int l = 2; l <= BRIGHTNESS_LEVELS; l++) TEST_ASSERT_TRUE(brightnessScale(l) > brightnessScale(l - 1));
  TEST_ASSERT_EQUAL(brightnessScale(1), brightnessScale(0));
  TEST_ASSERT_EQUAL(brightnessScale(5), brightnessScale(9));
}

void test_current_limit() {
  Frame white;
  for (RGB &p : white.px) p = {255, 255, 255};
  TEST_ASSERT_INT_WITHIN(2, 64 * 36 + 38, estimateMa(white, 255));
  uint8_t s = limitScale(white, brightnessScale(5), 300);
  TEST_ASSERT_TRUE(s < brightnessScale(5));
  TEST_ASSERT_TRUE(estimateMa(white, s) <= 300);
  TEST_ASSERT_TRUE(estimateMa(white, s) > 285);
  Frame dark;
  dark.px[0] = {255, 0, 0};
  TEST_ASSERT_EQUAL(160, limitScale(dark, 160, 300));
  TEST_ASSERT_EQUAL(160, limitScale(Frame{}, 160, 300));
}

// ---- 动画 ----

void test_heart_beats() {
  Frame a, b;
  drawHeart(a, 0);
  drawHeart(b, 900);
  TEST_ASSERT_TRUE(show(a) != show(b));
  TEST_ASSERT_TRUE(a.at(3, 3).r > b.at(3, 3).r);
  for (int y = 0; y < N; y++)
    for (int x = 0; x < N; x++) TEST_ASSERT_TRUE(a.at(x, y) == a.at(N - 1 - x, y));  // 左右对称
}

void test_rainbow_moves_and_is_full() {
  Frame a, b;
  drawRainbow(a, 0);
  drawRainbow(b, 600);
  int diff = 0;
  for (int i = 0; i < PIXELS; i++) {
    TEST_ASSERT_TRUE(a.px[i].lit());
    diff += !(a.px[i] == b.px[i]);
  }
  TEST_ASSERT_TRUE(diff > 60);
}

void test_snake_rules() {
  int longest = 0;
  for (uint32_t seed = 1; seed <= 20; seed++) {
    Snake s(seed);
    for (int t = 0; t < 3000; t++) {
      int head = s.cell(0), len = s.length();
      s.step();
      TEST_ASSERT_TRUE(s.length() == len || s.length() == len + 1 || s.length() == 3);
      if (s.length() >= len && s.cell(0) != head) {
        int dx = abs(s.cell(0) % N - head % N), dy = abs(s.cell(0) / N - head / N);
        if (s.length() != 3 || len == 3) TEST_ASSERT_TRUE(dx + dy == 1 || s.length() == 3);
      }
      bool used[PIXELS] = {};
      for (int i = 0; i < s.length(); i++) {
        TEST_ASSERT_TRUE(s.cell(i) < PIXELS);
        TEST_ASSERT_FALSE(used[s.cell(i)]);  // 不会撞到自己
        used[s.cell(i)] = true;
      }
      TEST_ASSERT_FALSE(used[s.food()]);
      if (s.length() > longest) longest = s.length();
    }
  }
  TEST_ASSERT_TRUE(longest >= 15);
}

void test_text_scroll() {
  TextScroller t;
  t.set("I", 1, {1, 2, 3});
  Frame f;
  t.draw(f, 0);
  TEST_ASSERT_EQUAL_STRING(show(Frame{}).c_str(), show(f).c_str());
  t.draw(f, 8);  // 首列贴左边
  TEST_ASSERT_EQUAL_STRING(
      ".###....\n..#.....\n..#.....\n..#.....\n..#.....\n..#.....\n.###....\n........\n", show(f).c_str());
  t.draw(f, t.width() + N);
  TEST_ASSERT_EQUAL_STRING(show(Frame{}).c_str(), show(f).c_str());
  t.set("a\x01\xFF", 3, {1, 1, 1});
  TEST_ASSERT_EQUAL_STRING("a??", t.text());
}

static float depth(const Fluid &w, float gx, float gy) {
  float s = 0;
  for (int y = 0; y < N; y++)
    for (int x = 0; x < N; x++)
      if (w.filled(x, y)) s += x * gx + y * gy;
  return s;
}

void test_fluid_settles_downhill_in_every_direction() {
  for (int a = 0; a < 16; a++) {
    float gx = cosf(a * (float)M_PI / 8), gy = sinf(a * (float)M_PI / 8);
    Fluid w(7 + a);
    float before = depth(w, gx, gy);
    for (int i = 0; i < 80; i++) {
      w.step(gx, gy);
      TEST_ASSERT_EQUAL(Fluid::GRAINS, w.count());  // 颗粒守恒
      float now = depth(w, gx, gy);
      TEST_ASSERT_TRUE(now >= before - 1e-3f);  // 只往低处走
      before = now;
    }
  }
  Fluid w(1);
  for (int i = 0; i < 80; i++) w.step(0, 1);
  for (int x = 0; x < N; x++)
    for (int y = 0; y < N; y++) TEST_ASSERT_EQUAL(y >= 5, w.filled(x, y));  // 24 粒 = 底部三行
  for (int i = 0; i < 80; i++) w.step(1, 0);
  for (int x = 0; x < N; x++)
    for (int y = 0; y < N; y++) TEST_ASSERT_EQUAL(x >= 5, w.filled(x, y));
}

void test_fluid_still_when_flat() {
  Fluid w(3);
  Frame a, b;
  w.draw(a);
  for (int i = 0; i < 20; i++) w.step(0.05f, -0.05f);
  w.draw(b);
  TEST_ASSERT_EQUAL_MEMORY(&a, &b, sizeof a);
}

// ---- 协议 ----

void test_picture_upload() {
  State s;
  uint8_t p[2 + 48];
  for (int c = 0; c < 4; c++) {
    p[0] = CMD_PIXELS, p[1] = c * 16;
    for (int i = 0; i < 48; i++) p[2 + i] = c * 48 + i;
    TEST_ASSERT_EQUAL(OK, apply(s, p, sizeof p));
    TEST_ASSERT_FALSE(s.picture.px[1].lit());  // 提交前不显示半张图
  }
  const uint8_t show1[] = {CMD_SHOW, 1};
  TEST_ASSERT_EQUAL(OK | CHANGED | SAVE_PICTURE, apply(s, show1, 2));
  TEST_ASSERT_EQUAL(PICTURE, s.mode);
  for (int i = 0; i < PIXELS; i++) {
    TEST_ASSERT_EQUAL(i * 3, s.picture.px[i].r);
    TEST_ASSERT_EQUAL(i * 3 + 2, s.picture.px[i].b);
  }
}

void test_bad_packets_rejected() {
  State s;
  std::string before((const char *)&s, sizeof s);
  auto bad = [&](std::initializer_list<uint8_t> d) { TEST_ASSERT_EQUAL(REJECTED, apply(s, d.begin(), d.size())); };
  bad({});
  bad({CMD_MODE});
  bad({CMD_MODE, MODE_COUNT});
  bad({CMD_MODE, 0, 0});
  bad({CMD_BRIGHTNESS, 0});
  bad({CMD_BRIGHTNESS, 6});
  bad({CMD_PIXELS, 0});
  bad({CMD_PIXELS, 0, 1, 2});
  bad({CMD_PIXELS, 63, 1, 2, 3, 4, 5, 6});
  bad({CMD_PIXELS, 255, 1, 2, 3});
  bad({CMD_SHOW, 2});
  bad({CMD_TEXT, 1, 2, 3});
  bad({0x7F, 0});
  uint8_t longText[1 + 3 + TEXT_MAX + 1] = {CMD_TEXT};
  TEST_ASSERT_EQUAL(REJECTED, apply(s, longText, sizeof longText));
  TEST_ASSERT_EQUAL_MEMORY(before.data(), &s, sizeof s);
  Rng r(99);  // 随机包不越界（由 ASan 把关）
  for (int i = 0; i < 200000; i++) {
    uint8_t d[80];
    size_t n = r.below(sizeof d + 1);
    for (size_t j = 0; j < n; j++) d[j] = r.next();
    if (n) d[0] = r.below(7);
    uint8_t *exact = new uint8_t[n ? n : 1];
    memcpy(exact, d, n);
    apply(s, exact, n);
    delete[] exact;
    TEST_ASSERT_TRUE(s.mode < MODE_COUNT && s.brightness >= 1 && s.brightness <= 5);
  }
}

void test_text_and_status() {
  State s;
  const uint8_t t[] = {CMD_TEXT, 9, 8, 7, 'H', 'i'};
  TEST_ASSERT_EQUAL(OK | CHANGED, apply(s, t, sizeof t));
  TEST_ASSERT_EQUAL_STRING("Hi", s.text.text());
  uint8_t out[STATUS_LEN];
  encodeStatus(s, {77, 0x0F12, true, true}, out);
  const uint8_t want[] = {1, TEXT, 3, 77, 0x12, 0x0F, 3};
  TEST_ASSERT_EQUAL_HEX8_ARRAY(want, out, STATUS_LEN);
}

void test_battery_curve() {
  TEST_ASSERT_EQUAL(0, lipoPercent(3000));
  TEST_ASSERT_EQUAL(100, lipoPercent(4200));
  for (int mv = 3000; mv < 4300; mv++) TEST_ASSERT_TRUE(lipoPercent(mv + 1) >= lipoPercent(mv));
}

// ---- 低功耗与按键 ----

void test_dims_after_30s_still_and_wakes() {
  IdleDimmer d;
  uint32_t t = 1000;
  Rng r(5);
  auto noise = [&] { return (r.below(21) - 10) * 0.001f; };  // ±10 mg 传感器噪声
  d.accel(0, 1, 0, t);
  for (; t < 30900; t += 50) {
    d.accel(noise(), 1 + noise(), noise(), t);
    TEST_ASSERT_FALSE(d.dimmed(t));
  }
  for (; t < 31100; t += 50) d.accel(noise(), 1 + noise(), noise(), t);
  TEST_ASSERT_TRUE(d.dimmed(t));
  d.accel(0.2f, 0.95f, 0, t);  // 轻轻一歪
  TEST_ASSERT_FALSE(d.dimmed(t));
  t += 30000;
  TEST_ASSERT_TRUE(d.dimmed(t));
  d.activity(t);
  TEST_ASSERT_FALSE(d.dimmed(t));
}

void test_button() {
  Button b;
  uint32_t t = 0;
  auto run = [&](bool p, int ms) {
    int s = 0, l = 0;
    for (int i = 0; i < ms; i++) {
      auto e = b.update(p, t++);
      s += e == Button::SHORT, l += e == Button::LONG;
    }
    return s * 10 + l;
  };
  run(false, 50);
  TEST_ASSERT_EQUAL(0, run(true, 10));    // 抖动
  TEST_ASSERT_EQUAL(0, run(false, 100));
  TEST_ASSERT_EQUAL(0, run(true, 100));
  TEST_ASSERT_EQUAL(10, run(false, 100));  // 短按
  TEST_ASSERT_EQUAL(1, run(true, 5000));   // 长按只报一次
  TEST_ASSERT_EQUAL(0, run(false, 100));   // 松手不再报短按
  b = Button();                            // 按着键被唤醒：这一下既不切模式也不再次关机
  TEST_ASSERT_EQUAL(0, run(true, 5000));
  TEST_ASSERT_EQUAL(0, run(false, 100));
  run(true, 100);
  TEST_ASSERT_EQUAL(10, run(false, 100));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_chain_mapping_matches_board);
  RUN_TEST(test_ws2812_encoding);
  RUN_TEST(test_brightness_levels_increase);
  RUN_TEST(test_current_limit);
  RUN_TEST(test_heart_beats);
  RUN_TEST(test_rainbow_moves_and_is_full);
  RUN_TEST(test_snake_rules);
  RUN_TEST(test_text_scroll);
  RUN_TEST(test_fluid_settles_downhill_in_every_direction);
  RUN_TEST(test_fluid_still_when_flat);
  RUN_TEST(test_picture_upload);
  RUN_TEST(test_bad_packets_rejected);
  RUN_TEST(test_text_and_status);
  RUN_TEST(test_battery_curve);
  RUN_TEST(test_dims_after_30s_still_and_wakes);
  RUN_TEST(test_button);
  return UNITY_END();
}
