#include "weather_client.h"
#include "board_config.h"
#include "gzip_util.h"
#include "weather_parser.h"

#ifdef ARDUINO
#include <Arduino.h>
#include <HTTPClient.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <cstring>
#include <vector>

namespace {

std::string urlEncode(const char* src) {
  static const char* HEX_DIGITS = "0123456789ABCDEF";
  std::string out;
  if (!src) return out;
  for (const unsigned char* p = reinterpret_cast<const unsigned char*>(src); *p; ++p) {
    unsigned char c = *p;
    if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
        (c >= '0' && c <= '9') || c == '-' || c == '_' || c == '.' || c == ',' || c == '~') {
      out.push_back(static_cast<char>(c));
    } else {
      out.push_back('%');
      out.push_back(HEX_DIGITS[c >> 4]);
      out.push_back(HEX_DIGITS[c & 0x0F]);
    }
  }
  return out;
}

bool httpGetText(const std::string& url, const char* extraHeaderName, const char* extraHeaderVal, std::string& outBody, int& outHttpCode) {
  outBody.clear();
  outHttpCode = -1;

  WiFiClientSecure client;
  // Weather endpoints are public read-only APIs; skip root CA pinning so embedded devices do not brick on CA rotation.
  client.setInsecure();
  client.setTimeout(HTTP_REQUEST_TIMEOUT_MS / 1000);

  HTTPClient http;
  http.setTimeout(HTTP_REQUEST_TIMEOUT_MS);
  http.setFollowRedirects(HTTPC_STRICT_FOLLOW_REDIRECTS);

  if (!http.begin(client, url.c_str())) {
    return false;
  }

  http.addHeader("Accept", "application/json");
  http.addHeader("Accept-Encoding", "gzip, identity");
  if (extraHeaderName && extraHeaderVal && extraHeaderVal[0]) {
    http.addHeader(extraHeaderName, extraHeaderVal);
  }

  outHttpCode = http.GET();
  if (outHttpCode != HTTP_CODE_OK) {
    http.end();
    return false;
  }

  int contentLen = http.getSize();
  constexpr size_t MAX_RAW_BYTES = 49152;
  std::vector<uint8_t> raw;
  if (contentLen > 0 && static_cast<size_t>(contentLen) <= MAX_RAW_BYTES) {
    raw.reserve(static_cast<size_t>(contentLen));
  }

  WiFiClient* stream = http.getStreamPtr();
  uint32_t lastDataMs = millis();
  uint8_t chunk[512];
  while (http.connected() && (contentLen > 0 || contentLen == -1)) {
    size_t avail = stream->available();
    if (avail > 0) {
      size_t toRead = (avail > sizeof(chunk)) ? sizeof(chunk) : avail;
      int n = stream->readBytes(chunk, toRead);
      if (n > 0) {
        if (raw.size() + static_cast<size_t>(n) > MAX_RAW_BYTES) {
          http.end();
          return false;
        }
        raw.insert(raw.end(), chunk, chunk + n);
        if (contentLen > 0) contentLen -= n;
        lastDataMs = millis();
      }
    } else {
      if (millis() - lastDataMs > HTTP_REQUEST_TIMEOUT_MS) break;
      delay(10);
    }
  }
  http.end();

  if (raw.empty()) return false;
  return decompressIfGzip(raw.data(), raw.size(), outBody, 65536);
}

bool connectWifiQuick(const AppConfig& cfg) {
  if (cfg.wifiSsid[0] == '\0') return false;

  WiFi.persistent(false);
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(false);
  WiFi.begin(cfg.wifiSsid, cfg.wifiPass);

  uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED) {
    if (millis() - start >= WIFI_CONNECT_TIMEOUT_MS) {
      return false;
    }
    delay(150);
  }
  return true;
}

void disconnectWifiClean() {
  WiFi.disconnect(true, false);
  WiFi.mode(WIFI_OFF);
}

bool looksLikeLatLon(const char* loc, double& first, double& second) {
  if (!loc) return false;
  return std::sscanf(loc, "%lf,%lf", &first, &second) == 2;
}

} // namespace

FetchResult fetchWeatherOnline(const AppConfig& cfg, WeatherData& outData) {
  const bool isZh = (std::strncmp(cfg.lang, "en", 2) != 0);

  if (cfg.provider == PROVIDER_DEMO) {
    outData = buildDemoWeatherData(isZh, cfg.cityDisplay);
    return { true, "", "" };
  }

  if (cfg.apiKey[0] == '\0') {
    return { false, "未配置天气 API Key", "Missing Weather API Key" };
  }

  if (!connectWifiQuick(cfg)) {
    disconnectWifiClean();
    return { false, "WiFi 连接超时，请检查路由器", "WiFi connection timeout" };
  }

  // Prepare output structure with user's preferred city label
  WeatherData fresh{};
  if (cfg.cityDisplay[0]) {
    std::strncpy(fresh.city, cfg.cityDisplay, sizeof(fresh.city) - 1);
  }

  bool ok = false;
  std::string errZh = "天气 API 请求失败";
  std::string errEn = "Weather API request failed";

  if (cfg.provider == PROVIDER_QWEATHER) {
    const char* host = cfg.qweatherHost[0] ? cfg.qweatherHost : "devapi.qweather.com";
    const std::string locEnc = urlEncode(cfg.locationQuery[0] ? cfg.locationQuery : "101020100");
    const std::string langParam = isZh ? "zh" : "en";

    std::string nowUrl = std::string("https://") + host + "/v7/weather/now?location=" + locEnc +
                         "&lang=" + langParam + "&key=" + urlEncode(cfg.apiKey);
    std::string fcUrl  = std::string("https://") + host + "/v7/weather/3d?location=" + locEnc +
                         "&lang=" + langParam + "&key=" + urlEncode(cfg.apiKey);

    std::string nowJson, fcJson;
    int codeNow = 0, codeFc = 0;

    if (!httpGetText(nowUrl, "X-QW-Api-Key", cfg.apiKey, nowJson, codeNow)) {
      errZh = "和风实况请求失败 (HTTP " + std::to_string(codeNow) + ")";
      errEn = "QWeather now failed (HTTP " + std::to_string(codeNow) + ")";
    } else if (!parseQWeatherNowJson(nowJson.c_str(), nowJson.size(), fresh, isZh)) {
      errZh = "和风实况解析失败，请核对 Key 与 Host";
      errEn = "QWeather now parse error (check Key/Host)";
    } else {
      // 3-day forecast is best-effort; if it succeeds we show full 3 days
      if (httpGetText(fcUrl, "X-QW-Api-Key", cfg.apiKey, fcJson, codeFc)) {
        (void)parseQWeather3dJson(fcJson.c_str(), fcJson.size(), fresh, isZh);
      }
      ok = true;
    }
  } else if (cfg.provider == PROVIDER_OPENWEATHER) {
    const std::string langParam = isZh ? "zh_cn" : "en";
    const char* loc = cfg.locationQuery[0] ? cfg.locationQuery : (cfg.cityDisplay[0] ? cfg.cityDisplay : "Shanghai,CN");

    double lat = 0.0, lon = 0.0;
    std::string locQuery;
    if (looksLikeLatLon(loc, lat, lon)) {
      char buf[64];
      std::snprintf(buf, sizeof(buf), "lat=%.4f&lon=%.4f", lat, lon);
      locQuery = buf;
    } else {
      locQuery = "q=" + urlEncode(loc);
    }

    std::string curUrl = "https://api.openweathermap.org/data/2.5/weather?" + locQuery +
                         "&units=metric&lang=" + langParam + "&appid=" + urlEncode(cfg.apiKey);
    std::string fcUrl  = "https://api.openweathermap.org/data/2.5/forecast?" + locQuery +
                         "&units=metric&cnt=32&lang=" + langParam + "&appid=" + urlEncode(cfg.apiKey);

    std::string curJson, fcJson;
    int codeCur = 0, codeFc = 0;

    if (!httpGetText(curUrl, nullptr, nullptr, curJson, codeCur)) {
      errZh = "OWM 实况请求失败 (HTTP " + std::to_string(codeCur) + ")";
      errEn = "OWM weather failed (HTTP " + std::to_string(codeCur) + ")";
    } else if (!parseOpenWeatherCurrentJson(curJson.c_str(), curJson.size(), fresh, isZh, cfg.tzOffsetHours)) {
      errZh = "OWM 实况解析失败，请核对 Key 与城市";
      errEn = "OWM parse error (check Key/City)";
    } else {
      if (httpGetText(fcUrl, nullptr, nullptr, fcJson, codeFc)) {
        (void)parseOpenWeatherForecastJson(fcJson.c_str(), fcJson.size(), fresh, isZh, cfg.tzOffsetHours);
      }
      ok = true;
    }
  }

  disconnectWifiClean();

  if (ok) {
    outData = fresh;
    return { true, "", "" };
  }
  return { false, errZh, errEn };
}

#endif // ARDUINO
