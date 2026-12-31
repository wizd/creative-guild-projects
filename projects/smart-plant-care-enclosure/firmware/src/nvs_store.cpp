#include "nvs_store.h"

#include <Preferences.h>

namespace sprout {

namespace {
constexpr const char* kNamespace = "sprout80";
constexpr const char* kKeyVer = "cfg_ver";
constexpr const char* kKeyLastWater = "last_water";

void loadString(Preferences& prefs, const char* key, char* dst, size_t dstSize,
                const char* fallback) {
  String val = prefs.getString(key, fallback ? fallback : "");
  copyStrSafe(dst, dstSize, val.c_str());
}
}  // namespace

bool NvsStore::load(DeviceConfig& cfg) {
  cfg = makeDefaultConfig();
  Preferences prefs;
  if (!prefs.begin(kNamespace, true)) {
    return false;
  }

  const uint32_t ver = prefs.getUInt(kKeyVer, 0);
  if (ver != kConfigSchemaVersion) {
    prefs.end();
    return false;
  }

  loadString(prefs, "w_ssid", cfg.wifiSsid, sizeof(cfg.wifiSsid), "");
  loadString(prefs, "w_pass", cfg.wifiPass, sizeof(cfg.wifiPass), "");
  loadString(prefs, "mdns", cfg.mdnsHost, sizeof(cfg.mdnsHost), "plant");
  loadString(prefs, "d_name", cfg.deviceName, sizeof(cfg.deviceName), "Sprout80");

  cfg.autoWaterEnabled = prefs.getBool("auto_en", cfg.autoWaterEnabled);
  cfg.useWaterLevelSwitch = prefs.getBool("lvl_sw", cfg.useWaterLevelSwitch);
  cfg.sampleIntervalSec = prefs.getUShort("smp_sec", cfg.sampleIntervalSec);
  cfg.moistureThresholdPct = prefs.getUChar("thr_pct", cfg.moistureThresholdPct);
  cfg.pumpDurationSec = prefs.getUChar("pmp_sec", cfg.pumpDurationSec);
  cfg.maxContinuousRunSec = prefs.getUChar("max_sec", cfg.maxContinuousRunSec);
  cfg.cooldownSec = prefs.getUShort("cd_sec", cfg.cooldownSec);
  cfg.dryRunMaxCycles = prefs.getUChar("dry_cyc", cfg.dryRunMaxCycles);
  cfg.adcDryMv = prefs.getUShort("adc_dry", cfg.adcDryMv);
  cfg.adcWetMv = prefs.getUShort("adc_wet", cfg.adcWetMv);

  cfg.mqttEnabled = prefs.getBool("mq_en", cfg.mqttEnabled);
  loadString(prefs, "mq_host", cfg.mqttHost, sizeof(cfg.mqttHost), "");
  cfg.mqttPort = prefs.getUShort("mq_port", cfg.mqttPort);
  loadString(prefs, "mq_user", cfg.mqttUser, sizeof(cfg.mqttUser), "");
  loadString(prefs, "mq_pass", cfg.mqttPass, sizeof(cfg.mqttPass), "");
  loadString(prefs, "mq_top", cfg.mqttBaseTopic, sizeof(cfg.mqttBaseTopic), "sprout80");
  cfg.haDiscoveryEnabled = prefs.getBool("ha_en", cfg.haDiscoveryEnabled);

  cfg.httpEnabled = prefs.getBool("ht_en", cfg.httpEnabled);
  cfg.httpMode = static_cast<HttpReportMode>(prefs.getUChar("ht_mod", 0));
  loadString(prefs, "ht_url", cfg.httpUrl, sizeof(cfg.httpUrl), "");
  loadString(prefs, "ht_tok", cfg.httpToken, sizeof(cfg.httpToken), "");
  loadString(prefs, "in_org", cfg.influxOrg, sizeof(cfg.influxOrg), "");
  loadString(prefs, "in_bkt", cfg.influxBucket, sizeof(cfg.influxBucket), "plant_care");
  cfg.reportIntervalSec = prefs.getUShort("rep_sec", cfg.reportIntervalSec);

  prefs.end();
  sanitizeConfig(cfg);
  return true;
}

bool NvsStore::save(const DeviceConfig& inputCfg) {
  DeviceConfig cfg = inputCfg;
  sanitizeConfig(cfg);

  Preferences prefs;
  if (!prefs.begin(kNamespace, false)) {
    return false;
  }

  prefs.putUInt(kKeyVer, kConfigSchemaVersion);
  prefs.putString("w_ssid", cfg.wifiSsid);
  prefs.putString("w_pass", cfg.wifiPass);
  prefs.putString("mdns", cfg.mdnsHost);
  prefs.putString("d_name", cfg.deviceName);

  prefs.putBool("auto_en", cfg.autoWaterEnabled);
  prefs.putBool("lvl_sw", cfg.useWaterLevelSwitch);
  prefs.putUShort("smp_sec", cfg.sampleIntervalSec);
  prefs.putUChar("thr_pct", cfg.moistureThresholdPct);
  prefs.putUChar("pmp_sec", cfg.pumpDurationSec);
  prefs.putUChar("max_sec", cfg.maxContinuousRunSec);
  prefs.putUShort("cd_sec", cfg.cooldownSec);
  prefs.putUChar("dry_cyc", cfg.dryRunMaxCycles);
  prefs.putUShort("adc_dry", cfg.adcDryMv);
  prefs.putUShort("adc_wet", cfg.adcWetMv);

  prefs.putBool("mq_en", cfg.mqttEnabled);
  prefs.putString("mq_host", cfg.mqttHost);
  prefs.putUShort("mq_port", cfg.mqttPort);
  prefs.putString("mq_user", cfg.mqttUser);
  prefs.putString("mq_pass", cfg.mqttPass);
  prefs.putString("mq_top", cfg.mqttBaseTopic);
  prefs.putBool("ha_en", cfg.haDiscoveryEnabled);

  prefs.putBool("ht_en", cfg.httpEnabled);
  prefs.putUChar("ht_mod", static_cast<uint8_t>(cfg.httpMode));
  prefs.putString("ht_url", cfg.httpUrl);
  prefs.putString("ht_tok", cfg.httpToken);
  prefs.putString("in_org", cfg.influxOrg);
  prefs.putString("in_bkt", cfg.influxBucket);
  prefs.putUShort("rep_sec", cfg.reportIntervalSec);

  prefs.end();
  return true;
}

uint64_t NvsStore::loadLastWateredEpoch() {
  Preferences prefs;
  if (!prefs.begin(kNamespace, true)) {
    return 0;
  }
  const uint64_t val = prefs.getULong64(kKeyLastWater, 0);
  prefs.end();
  return val;
}

bool NvsStore::saveLastWateredEpoch(uint64_t epochSec) {
  Preferences prefs;
  if (!prefs.begin(kNamespace, false)) {
    return false;
  }
  prefs.putULong64(kKeyLastWater, epochSec);
  prefs.end();
  return true;
}

bool NvsStore::factoryReset() {
  Preferences prefs;
  if (!prefs.begin(kNamespace, false)) {
    return false;
  }
  const bool ok = prefs.clear();
  prefs.end();
  return ok;
}

}  // namespace sprout
