// BLE 指令解析与徽章状态。协议说明见 docs/PROTOCOL.md，网页端实现见 web/protocol.js。
#pragma once
#include "anim.h"

namespace badge {

constexpr uint8_t PROTOCOL_VERSION = 1;

enum Cmd : uint8_t {
  CMD_MODE = 0x01,        // [mode]
  CMD_BRIGHTNESS = 0x02,  // [1..5]
  CMD_PIXELS = 0x03,      // [起始像素][RGB × n]
  CMD_SHOW = 0x04,        // [0 只显示 / 1 显示并存入闪存]
  CMD_TEXT = 0x05,        // [r][g][b][ASCII × 1..64]
};

struct State {
  Mode mode = HEART;
  uint8_t brightness = 3;
  Frame staging;  // 正在接收、尚未提交的图
  Frame picture;
  TextScroller text;
};

enum Result : uint8_t {
  REJECTED = 0,
  OK = 1,
  CHANGED = 2,   // 显示内容或设置变了
  SAVE_PICTURE = 4,
};

// 解析一条指令；长度或取值不合法时返回 REJECTED 且不改动状态
uint8_t apply(State &s, const uint8_t *d, size_t n);

constexpr size_t STATUS_LEN = 7;
struct Telemetry {
  uint8_t batteryPct;
  uint16_t batteryMv;
  bool dimmed, imuOk;
};
void encodeStatus(const State &s, const Telemetry &t, uint8_t out[STATUS_LEN]);

// LiPo 静置电压 → 电量百分比（分段线性）
uint8_t lipoPercent(uint16_t mv);

}  // namespace badge
