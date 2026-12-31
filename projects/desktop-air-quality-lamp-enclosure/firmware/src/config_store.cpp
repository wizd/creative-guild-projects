#include "config_store.h"

#include <Preferences.h>

namespace airlight {

namespace {
constexpr const char* kPrefsNamespace = "airlight";
}

void loadConfig(AppConfig& cfg) {
  Preferences prefs;
  if (!prefs.begin(kPrefsNamespace, true)) {
    return;
  }

  cfg.hostname = prefs.getString("hostname", AIRLIGHT_DEFAULT_HOSTNAME);
  if (cfg.hostname.isEmpty()) cfg.hostname = AIRLIGHT_DEFAULT_HOSTNAME;
  cfg.wifi_ssid = prefs.getString("wifi_ssid", "");
  cfg.wifi_password = prefs.getString("wifi_pass", "");
  cfg.standard = prefs.getUChar("standard", 0) == 1 ? AqiStandard::US_EPA : AqiStandard::CN_HJ633;
  cfg.led_enabled = prefs.getBool("led_en", true);
  cfg.brightness = prefs.getUChar("bright", LED_DEFAULT_BRIGHTNESS);

  cfg.mqtt_enabled = prefs.getBool("mqtt_en", false);
  cfg.mqtt_host = prefs.getString("mqtt_host", "");
  cfg.mqtt_port = prefs.getUShort("mqtt_port", MQTT_DEFAULT_PORT);
  cfg.mqtt_user = prefs.getString("mqtt_user", "");
  cfg.mqtt_password = prefs.getString("mqtt_pass", "");
  cfg.mqtt_topic = prefs.getString("mqtt_topic", MQTT_DEFAULT_TOPIC_PREFIX);
  if (cfg.mqtt_topic.isEmpty()) cfg.mqtt_topic = MQTT_DEFAULT_TOPIC_PREFIX;
  cfg.mqtt_interval = prefs.getUShort("mqtt_int", MQTT_DEFAULT_INTERVAL_SEC);
  if (cfg.mqtt_interval < 5) cfg.mqtt_interval = 5;
  cfg.ha_discovery = prefs.getBool("ha_disc", true);

  prefs.end();
}

void saveConfig(const AppConfig& cfg) {
  Preferences prefs;
  if (!prefs.begin(kPrefsNamespace, false)) {
    return;
  }

  prefs.putString("hostname", cfg.hostname);
  prefs.putString("wifi_ssid", cfg.wifi_ssid);
  prefs.putString("wifi_pass", cfg.wifi_password);
  prefs.putUChar("standard", cfg.standard == AqiStandard::US_EPA ? 1 : 0);
  prefs.putBool("led_en", cfg.led_enabled);
  prefs.putUChar("bright", cfg.brightness);

  prefs.putBool("mqtt_en", cfg.mqtt_enabled);
  prefs.putString("mqtt_host", cfg.mqtt_host);
  prefs.putUShort("mqtt_port", cfg.mqtt_port);
  prefs.putString("mqtt_user", cfg.mqtt_user);
  prefs.putString("mqtt_pass", cfg.mqtt_password);
  prefs.putString("mqtt_topic", cfg.mqtt_topic);
  prefs.putUShort("mqtt_int", cfg.mqtt_interval);
  prefs.putBool("ha_disc", cfg.ha_discovery);

  prefs.end();
}

void clearWifiConfig(AppConfig& cfg) {
  cfg.wifi_ssid = "";
  cfg.wifi_password = "";
  saveConfig(cfg);
}

}  // namespace airlight
