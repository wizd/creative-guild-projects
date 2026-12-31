#ifndef DAYBREAK_WIFI_PORTAL_H
#define DAYBREAK_WIFI_PORTAL_H

#include "weather_types.h"

#ifdef ARDUINO
#include "canvas.h"
#include "epd_driver.h"

// Launches AP mode + Captive Portal DNS + Web configuration UI.
// Renders setup instructions to the e-ink screen immediately.
// Returns true if user saved new configuration (caller should reboot / refresh).
// Returns false on inactivity timeout (caller should enter deep sleep to protect battery).
bool runCaptivePortal(AppConfig& cfg, Canvas296x128& canvas, EpdDriver296& epd);
#endif

#endif // DAYBREAK_WIFI_PORTAL_H
