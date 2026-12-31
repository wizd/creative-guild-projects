#include <Adafruit_NeoPixel.h>
#include <Arduino.h>

#include "aqi_calculator.h"
#include "config.h"
#include "config_store.h"
#include "history_buffer.h"
#include "led_mapper.h"
#include "mqtt_client.h"
#include "pms5003_parser.h"
#include "web_server.h"
#include "wifi_mdns.h"

using namespace airlight;

namespace {

AppConfig g_config;
RuntimeState g_state;
Pms5003Parser g_parser;
HistoryBuffer g_history(HISTORY_BUCKET_SEC);
WifiMdnsManager g_wifi;
MqttTelemetryClient g_mqtt;
AirlightWebServer g_web(g_config, g_state, g_history, g_wifi, g_mqtt);

Adafruit_NeoPixel g_strip(LED_COUNT, PIN_LED_DATA, NEO_GRB + NEO_KHZ800);
HardwareSerial g_pms_serial(1);

PmsReading g_latest_raw;
bool g_has_fresh_frame = false;
uint32_t g_last_valid_frame_ms = 0;
uint32_t g_last_sample_ms = 0;
uint32_t g_last_led_ms = 0;
uint32_t g_boot_ms = 0;

// Onboard BOOT button debounce & short/long press tracking
bool g_btn_pressed = false;
uint32_t g_btn_down_ms = 0;
bool g_btn_long_handled = false;

void onNtpSynced(uint32_t uptime_s, uint32_t epoch_s) {
  g_history.rebaseTimestamps(uptime_s, epoch_s);
}

void drainPmsUart() {
  PmsReading frame;
  while (g_pms_serial.available() > 0) {
    const uint8_t b = static_cast<uint8_t>(g_pms_serial.read());
    if (g_parser.feed(b, frame)) {
      g_latest_raw = frame;
      g_has_fresh_frame = true;
      g_last_valid_frame_ms = millis();
      g_state.valid_frames = g_parser.validFrames();
      g_state.error_frames = g_parser.errorFrames();
    }
  }
}

void processSensorCycle(uint32_t now_ms) {
  if (now_ms - g_last_sample_ms < SENSOR_SAMPLE_INTERVAL_MS) {
    return;
  }
  g_last_sample_ms = now_ms;

  const bool stale = !g_has_fresh_frame || ((now_ms - g_last_valid_frame_ms) > SENSOR_STALE_TIMEOUT_MS);
  g_state.sensor_ok = !stale;
  g_state.valid_frames = g_parser.validFrames();
  g_state.error_frames = g_parser.errorFrames();

  if (stale) {
    Serial.println("[PMS5003] Warning: no valid sensor frame within timeout");
    return;
  }

  g_state.reading = g_latest_raw;
  g_state.aqi_cn = calculateAqi(
      static_cast<float>(g_state.reading.pm2_5_atm),
      static_cast<float>(g_state.reading.pm10_atm),
      AqiStandard::CN_HJ633);
  g_state.aqi_us = calculateAqi(
      static_cast<float>(g_state.reading.pm2_5_atm),
      static_cast<float>(g_state.reading.pm10_atm),
      AqiStandard::US_EPA);
  g_state.aqi_active = (g_config.standard == AqiStandard::CN_HJ633) ? g_state.aqi_cn : g_state.aqi_us;

  g_history.addSample(
      g_wifi.currentTimestampSec(),
      g_state.reading.pm1_0_atm,
      g_state.reading.pm2_5_atm,
      g_state.reading.pm10_atm);

  Serial.printf(
      "[PMS5003] PM1.0=%u PM2.5=%u PM10=%u ug/m3 | AQI(CN)=%u AQI(US)=%u [%s]\n",
      g_state.reading.pm1_0_atm,
      g_state.reading.pm2_5_atm,
      g_state.reading.pm10_atm,
      g_state.aqi_cn.aqi,
      g_state.aqi_us.aqi,
      bandCode(g_state.aqi_active.band));

  g_mqtt.publishTelemetry(
      g_state.reading,
      g_state.aqi_active,
      g_state.aqi_cn,
      g_state.aqi_us,
      g_wifi.rssi(),
      now_ms / 1000UL);
}

void renderLedRing(uint32_t now_ms) {
  if (now_ms - g_last_led_ms < LED_FRAME_INTERVAL_MS) {
    return;
  }
  g_last_led_ms = now_ms;

  LedSystemState sys_state = LedSystemState::NormalAqi;
  AqiBand band = g_state.aqi_active.band;

  if (!g_config.led_enabled || g_config.brightness == 0) {
    sys_state = LedSystemState::Off;
  } else if (g_state.led_test_band >= 0) {
    sys_state = LedSystemState::NormalAqi;
    band = static_cast<AqiBand>(g_state.led_test_band);
  } else if ((now_ms - g_boot_ms) < SENSOR_WARMUP_MS && !g_has_fresh_frame) {
    sys_state = LedSystemState::Warmup;
  } else if (g_wifi.isApActive() && !g_state.sensor_ok) {
    sys_state = LedSystemState::WifiPortal;
  } else if (!g_state.sensor_ok) {
    sys_state = LedSystemState::SensorError;
  }

  g_state.last_led_frame = renderLedFrame(
      sys_state, band, now_ms, g_config.brightness, LED_MAX_POWER_MA);

  for (size_t i = 0; i < LedFrame::kNumLeds; ++i) {
    const Rgb& px = g_state.last_led_frame.pixels[i];
    g_strip.setPixelColor(static_cast<uint16_t>(i), g_strip.Color(px.r, px.g, px.b));
  }
  g_strip.show();

  // Onboard blue status LED (active-low): blink only in AP setup mode, off in normal operation.
  if (g_wifi.isApActive()) {
    digitalWrite(PIN_STATUS_LED, ((now_ms / 400UL) % 2UL) == 0 ? LOW : HIGH);
  } else {
    digitalWrite(PIN_STATUS_LED, HIGH);
  }
}

void pollButton(uint32_t now_ms) {
  const bool down = (digitalRead(PIN_BUTTON) == LOW);
  if (down && !g_btn_pressed) {
    g_btn_pressed = true;
    g_btn_down_ms = now_ms;
    g_btn_long_handled = false;
  } else if (down && g_btn_pressed && !g_btn_long_handled) {
    if (now_ms - g_btn_down_ms >= BUTTON_LONG_PRESS_MS) {
      g_btn_long_handled = true;
      Serial.println("[BTN] 5s long press -> clearing WiFi and launching AP setup portal");
      clearWifiConfig(g_config);
      g_wifi.startPortal();
    }
  } else if (!down && g_btn_pressed) {
    g_btn_pressed = false;
    if (!g_btn_long_handled && (now_ms - g_btn_down_ms) >= 50UL) {
      // Short press toggles CN <-> US EPA standard
      g_config.standard = (g_config.standard == AqiStandard::CN_HJ633)
                              ? AqiStandard::US_EPA
                              : AqiStandard::CN_HJ633;
      g_state.aqi_active = (g_config.standard == AqiStandard::CN_HJ633)
                               ? g_state.aqi_cn
                               : g_state.aqi_us;
      saveConfig(g_config);
      Serial.printf("[BTN] Switched AQI standard to %s\n", standardCode(g_config.standard));
    }
  }
}

}  // namespace

void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.printf("\n=== Myco AirLight (%s) v%s ===\n", AIRLIGHT_MODEL, AIRLIGHT_VERSION);

  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_STATUS_LED, OUTPUT);
  digitalWrite(PIN_STATUS_LED, HIGH);

  loadConfig(g_config);

  g_strip.begin();
  g_strip.setBrightness(255);  // Brightness & gamma managed by led_mapper
  g_strip.clear();
  g_strip.show();

  g_pms_serial.begin(PMS_BAUD_RATE, SERIAL_8N1, PIN_PMS_RX, PIN_PMS_TX);
  // Ensure PMS5003 is in active streaming mode
  uint8_t active_cmd[7];
  Pms5003Parser::buildActiveModeCmd(active_cmd);
  g_pms_serial.write(active_cmd, sizeof(active_cmd));

  g_boot_ms = millis();
  g_wifi.begin(g_config, onNtpSynced);
  g_mqtt.begin(g_config);
  g_web.begin();
}

void loop() {
  const uint32_t now_ms = millis();

  drainPmsUart();
  processSensorCycle(now_ms);
  renderLedRing(now_ms);
  pollButton(now_ms);

  g_wifi.loop();
  g_web.handleClient();
  g_mqtt.loop(g_wifi.isStaConnected());

  if (g_state.reboot_requested && now_ms >= g_state.reboot_at_ms) {
    ESP.restart();
  }
}
