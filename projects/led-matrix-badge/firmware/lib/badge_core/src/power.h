// 运动检测与静止降亮
#pragma once
#include <stdint.h>

namespace badge {

class IdleDimmer {
 public:
  static constexpr uint32_t TIMEOUT_MS = 30000;
  static constexpr float THRESHOLD_G = 0.06f;

  // 喂一次加速度（单位 g）；晃动超过阈值算活动
  void accel(float x, float y, float z, uint32_t ms);
  // 按键或蓝牙操作
  void activity(uint32_t ms) { last = ms; }
  bool dimmed(uint32_t ms) const { return ms - last >= TIMEOUT_MS; }

 private:
  bool primed = false;
  float bx = 0, by = 0, bz = 0;  // 慢速基线
  uint32_t last = 0;
};

// 消抖按键：松手时报短按；按住满 LONG_MS 立即报长按。开机时已按着的那一下（唤醒键）不算
class Button {
 public:
  enum Event { NONE, SHORT, LONG };
  static constexpr uint32_t DEBOUNCE_MS = 25, LONG_MS = 2000;
  Event update(bool pressed, uint32_t ms);

 private:
  bool primed = false, raw = false, stable = false, fired = false;
  uint32_t changed = 0, since = 0;
};

}  // namespace badge
