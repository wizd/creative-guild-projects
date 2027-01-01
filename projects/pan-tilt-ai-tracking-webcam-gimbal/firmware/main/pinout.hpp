#pragma once
// Matches hardware/kicad/trackcam_ai.kicad_sch 1:1 (ESP32-S3-MINI-1-N8)

namespace trackcam::pins {

constexpr int kPanStep = 4;
constexpr int kPanDir = 5;
constexpr int kPanEn = 6;
constexpr int kPanDiag = 7;

constexpr int kTiltStep = 8;
constexpr int kTiltDir = 9;
constexpr int kTiltEn = 10;
constexpr int kTiltDiag = 11;

constexpr int kServoPanPwm = 12;
constexpr int kServoTiltPwm = 13;

constexpr int kHallPan = 14;
constexpr int kHallTilt = 15;

constexpr int kRgbLedData = 16;
constexpr int kPrivacyButton = 17;

constexpr int kTmcUartRx = 21;
constexpr int kTmcUartTx = 47;

constexpr int kI2cSda = 38;
constexpr int kI2cScl = 39;

constexpr int kRgbLedCount = 6;

} // namespace trackcam::pins
