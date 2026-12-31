// LED 矩阵徽章固件：硬件驱动与主循环。动画、协议、降亮等逻辑在 lib/badge_core，可在电脑上测试。
#include <Arduino.h>
#include <NimBLEDevice.h>
#include <Preferences.h>
#include <Wire.h>
#include <driver/spi_master.h>
#include <soc/spi_struct.h>

#include "anim.h"
#include "power.h"
#include "protocol.h"

using namespace badge;

// 引脚与 hardware/scripts/parts.py 的 U1 一致，由 tests/test_consistency.py 核对
// BTN_MODE 必须在 GPIO0–5（只有它们能唤醒深睡）；BTN_BRT 用 GPIO9，按住它上电可进下载模式
constexpr int PIN_BAT = 0, PIN_LED = 3, PIN_BTN_MODE = 5, PIN_SCL = 6, PIN_SDA = 7, PIN_BTN_BRT = 9, PIN_LED_EN = 20;

constexpr int LED_LIMIT_MA = 300;        // 400 mAh 电池不超过 1C，并给 MCU 留余量
constexpr uint32_t FRAME_MS = 33, FRAME_DIM_MS = 100;
constexpr uint16_t BATTERY_CUTOFF_MV = 3300;
constexpr uint16_t BATTERY_ABSENT_MV = 2500;  // 低于此值视为没接电池（USB 供电调试）

#define SERVICE_UUID "7b1e0001-5a3c-4c8e-9d2f-1e6de9f71500"
#define COMMAND_UUID "7b1e0002-5a3c-4c8e-9d2f-1e6de9f71500"
#define STATUS_UUID "7b1e0003-5a3c-4c8e-9d2f-1e6de9f71500"

static State state;
static Telemetry telemetry{};
static IdleDimmer idle;
static Button btnMode, btnBrt;
static Preferences prefs;
static NimBLECharacteristic *statusChar;
static QueueHandle_t rxQueue;

// ---------- 灯 ----------

static spi_device_handle_t ledSpi;

static void showFrame(const Frame &f, uint8_t scale) {
  // 前导零字节保证首位前是低电平；尾部 128 字节 ≥ 280 µs 复位时间（3.2 MHz 下 320 µs）。
  // 必须 DMA 一次发完：Arduino 的 SPI.writeBytes 每 64 字节断一次，断点处的电平会被灯珠当成数据。
  static DMA_ATTR uint8_t buf[4 + WS_BYTES + 128];
  encodeWs2812(f, limitScale(f, scale, LED_LIMIT_MA), buf + 4);
  spi_transaction_t t{};
  t.length = sizeof buf * 8;
  t.tx_buffer = buf;
  ESP_ERROR_CHECK(spi_device_transmit(ledSpi, &t));
}

static void ledsBegin() {
  spi_bus_config_t bus{};
  bus.mosi_io_num = PIN_LED;
  bus.miso_io_num = bus.sclk_io_num = bus.quadwp_io_num = bus.quadhd_io_num = -1;
  bus.max_transfer_sz = 4 + WS_BYTES + 128;
  ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));
  spi_device_interface_config_t dev{};
  dev.clock_speed_hz = 3200000;
  dev.spics_io_num = -1;
  dev.queue_size = 1;
  ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &ledSpi));
  GPSPI2.ctrl.d_pol = 0;  // MOSI 空闲时输出低（复位默认是高），随下一次传输生效
  showFrame(Frame{}, 0);  // 先把数据线拉低再上电
  pinMode(PIN_LED_EN, OUTPUT);
  digitalWrite(PIN_LED_EN, HIGH);
  delay(20);  // Q2 缓启动
  showFrame(Frame{}, 0);
}

// ---------- MPU6050 ----------

constexpr uint8_t MPU = 0x68;

static bool mpuWrite(uint8_t reg, uint8_t v) {
  Wire.beginTransmission(MPU);
  Wire.write(reg);
  Wire.write(v);
  return Wire.endTransmission() == 0;
}

static bool mpuBegin() {
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  return mpuWrite(0x6B, 0x00)     // 唤醒
         && mpuWrite(0x6C, 0x07)  // 关陀螺仪，只用加速度计（省约 3 mA）
         && mpuWrite(0x1A, 0x04)  // 低通 21 Hz
         && mpuWrite(0x1C, 0x00); // ±2 g
}

static bool mpuRead(float &x, float &y, float &z) {
  Wire.beginTransmission(MPU);
  Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom(MPU, (uint8_t)6) != 6) return false;
  int16_t v[3];
  for (int16_t &a : v) {
    a = Wire.read() << 8;
    a |= Wire.read();
  }
  x = v[0] / 16384.0f, y = v[1] / 16384.0f, z = v[2] / 16384.0f;
  return true;
}

// ---------- 电源 ----------

static uint16_t readBatteryMv() {
  uint32_t sum = 0;
  for (int i = 0; i < 16; i++) sum += analogReadMilliVolts(PIN_BAT);
  return sum / 16 * 2;  // R15/R16 二分压
}

static void saveSettings() {
  prefs.putUChar("mode", state.mode);
  prefs.putUChar("bright", state.brightness);
  RGB c = state.text.color();
  prefs.putString("text", state.text.text());
  prefs.putUInt("color", c.r << 16 | c.g << 8 | c.b);
}

// 关机：断灯板电源、IMU 休眠、深睡；按 MODE 键开机
static void powerOff() {
  saveSettings();
  showFrame(Frame{}, 0);
  digitalWrite(PIN_LED_EN, LOW);
  mpuWrite(0x6B, 0x40);
  while (digitalRead(PIN_BTN_MODE) == LOW) delay(10);  // 等松手，否则立刻被唤醒
  delay(50);
  esp_deep_sleep_enable_gpio_wakeup(1ULL << PIN_BTN_MODE, ESP_GPIO_WAKEUP_GPIO_LOW);
  esp_deep_sleep_start();
}

// ---------- 蓝牙 ----------

struct Packet {
  uint8_t len;
  uint8_t data[4 + TEXT_MAX];
};

// 回调在 NimBLE 任务里跑，只入队；状态只由主循环改动
class CommandCallbacks : public NimBLECharacteristicCallbacks {
  void onWrite(NimBLECharacteristic *c, NimBLEConnInfo &) override {
    NimBLEAttValue v = c->getValue();
    Packet p;
    if (v.size() == 0 || v.size() > sizeof p.data) return;
    p.len = v.size();
    memcpy(p.data, v.data(), v.size());
    xQueueSend(rxQueue, &p, pdMS_TO_TICKS(200));
  }
};

static void publishStatus() {
  uint8_t s[STATUS_LEN];
  encodeStatus(state, telemetry, s);
  statusChar->setValue(s, sizeof s);
  statusChar->notify();
}

static void bleBegin() {
  char name[16];
  snprintf(name, sizeof name, "LED-Badge-%04X", (unsigned)(ESP.getEfuseMac() >> 32 & 0xFFFF));
  NimBLEDevice::init(name);
  NimBLEServer *server = NimBLEDevice::createServer();
  server->advertiseOnDisconnect(true);
  NimBLEService *svc = server->createService(SERVICE_UUID);
  static CommandCallbacks callbacks;
  svc->createCharacteristic(COMMAND_UUID, NIMBLE_PROPERTY::WRITE, sizeof(Packet::data))->setCallbacks(&callbacks);
  statusChar = svc->createCharacteristic(STATUS_UUID, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY, STATUS_LEN);
  publishStatus();
  server->start();
  NimBLEAdvertising *adv = NimBLEDevice::getAdvertising();
  adv->addServiceUUID(SERVICE_UUID);
  adv->enableScanResponse(true);  // 128 位 UUID 占满广播包，名字放扫描响应
  adv->setName(name);
  adv->setMinInterval(800);       // 0.5 s，省电
  adv->setMaxInterval(1600);
  adv->start();
}

// ---------- 主流程 ----------

static void loadSettings() {
  prefs.begin("badge");
  uint8_t m = prefs.getUChar("mode", HEART);
  state.mode = m < MODE_COUNT ? (Mode)m : HEART;
  state.brightness = constrain(prefs.getUChar("bright", 3), 1, BRIGHTNESS_LEVELS);
  String t = prefs.getString("text", "HELLO MAKER!");
  uint32_t c = prefs.getUInt("color", 0xFF5000);
  state.text.set(t.c_str(), t.length(), {(uint8_t)(c >> 16), (uint8_t)(c >> 8), (uint8_t)c});
  static_assert(sizeof(Frame) == PIXELS * 3, "Frame 直接按 RGB 字节存取");
  if (prefs.getBytesLength("picture") == sizeof(Frame)) prefs.getBytes("picture", &state.picture, sizeof(Frame));
  state.staging = state.picture;
}

void setup() {
  Serial.begin(115200);
  esp_deep_sleep_disable_rom_logging();
  pinMode(PIN_BTN_MODE, INPUT);  // 板上有 10k 上拉
  pinMode(PIN_BTN_BRT, INPUT);
  analogSetPinAttenuation(PIN_BAT, ADC_11db);
  loadSettings();
  telemetry.batteryMv = readBatteryMv();
  telemetry.batteryPct = lipoPercent(telemetry.batteryMv);
  telemetry.imuOk = mpuBegin();
  if (!telemetry.imuOk) Serial.println("MPU6050 无应答：重力动画与静止检测停用");
  ledsBegin();
  rxQueue = xQueueCreate(8, sizeof(Packet));
  bleBegin();
  idle.activity(millis());
}

static void render(Frame &f, uint32_t now, float gx, float gy) {
  static Snake snake(esp_random());
  static Fluid fluid(esp_random());
  static uint32_t lastStep = 0, scroll = 0;
  auto every = [&](uint32_t ms) {
    if (now - lastStep < ms) return false;
    lastStep = now;
    return true;
  };
  switch (state.mode) {
    case HEART: drawHeart(f, now); break;
    case RAINBOW: drawRainbow(f, now); break;
    case SNAKE:
      if (every(180)) snake.step();
      snake.draw(f);
      break;
    case TEXT:
      if (every(90)) scroll++;
      state.text.draw(f, scroll % (state.text.width() + N));
      break;
    case FLUID:
      if (every(50)) fluid.step(gx, gy);
      fluid.draw(f);
      break;
    default: f = state.picture;
  }
}

void loop() {
  static uint32_t lastFrame = 0, lastBattery = 0, dirtyAt = 0, lowSince = 0;
  static bool dirty = false;
  static float gx = 0, gy = 1;
  uint32_t now = millis();
  bool changed = false;

  // 按键
  switch (btnMode.update(digitalRead(PIN_BTN_MODE) == LOW, now)) {
    case Button::SHORT:
      state.mode = (Mode)((state.mode + 1) % MODE_COUNT);
      changed = true;
      break;
    case Button::LONG: powerOff(); break;
    default: break;
  }
  if (btnBrt.update(digitalRead(PIN_BTN_BRT) == LOW, now) == Button::SHORT) {
    state.brightness = state.brightness % BRIGHTNESS_LEVELS + 1;
    changed = true;
  }

  // 蓝牙指令
  Packet p;
  while (xQueueReceive(rxQueue, &p, 0) == pdTRUE) {
    uint8_t r = apply(state, p.data, p.len);
    if (r == REJECTED) Serial.printf("忽略非法指令 0x%02X，长度 %u\n", p.data[0], p.len);
    if (r & CHANGED) changed = true;
    if (r & SAVE_PICTURE) prefs.putBytes("picture", &state.picture, sizeof(Frame));
    if (r != REJECTED) idle.activity(now);
  }
  if (changed) {
    idle.activity(now);
    dirty = true;
    dirtyAt = now;
  }
  if (dirty && now - dirtyAt > 3000) {  // 停手 3 s 再写闪存，减少擦写
    saveSettings();
    dirty = false;
  }

  // 电量
  if (now - lastBattery > 5000) {
    lastBattery = now;
    telemetry.batteryMv = readBatteryMv();
    telemetry.batteryPct = lipoPercent(telemetry.batteryMv);
    bool low = telemetry.batteryMv < BATTERY_CUTOFF_MV && telemetry.batteryMv > BATTERY_ABSENT_MV;
    if (!low) lowSince = 0;
    else if (!lowSince) lowSince = now;
    else if (now - lowSince > 15000) powerOff();  // 持续欠压才关机，避免瞬时压降误判
    publishStatus();
  }

  // 画面
  if (now - lastFrame >= (telemetry.dimmed ? FRAME_DIM_MS : FRAME_MS)) {
    lastFrame = now;
    float ax, ay, az;
    if (telemetry.imuOk && mpuRead(ax, ay, az)) {
      idle.accel(ax, ay, az, now);
      // IMU 贴在背面：正面看 +X 朝左、+Y 朝上；静止时读数指向「上」，取反得重力
      gx = ax, gy = ay;
    }
    bool dim = telemetry.imuOk && idle.dimmed(now);  // 没有 IMU 就无从判断静止，不降亮
    if (dim != telemetry.dimmed) {
      telemetry.dimmed = dim;
      changed = true;
    }
    Frame f;
    render(f, now, gx, gy);
    showFrame(f, dim ? brightnessScale(1) / 2 : brightnessScale(state.brightness));
  }
  if (changed) publishStatus();
  delay(5);
}
