#ifndef DAYBREAK_CONFIG_STORE_H
#define DAYBREAK_CONFIG_STORE_H

#include "weather_types.h"

void configSetDefaults(AppConfig& cfg);

#ifdef ARDUINO
bool configLoad(AppConfig& cfg);
bool configSave(const AppConfig& cfg);
void configFactoryReset();
#endif

#endif // DAYBREAK_CONFIG_STORE_H
