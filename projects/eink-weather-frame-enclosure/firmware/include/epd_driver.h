#ifndef DAYBREAK_EPD_DRIVER_H
#define DAYBREAK_EPD_DRIVER_H

#include "canvas.h"

#if !defined(EPD_PANEL_V2_SSD1680) && !defined(EPD_PANEL_V1_IL0373)
#define EPD_PANEL_V2_SSD1680 1
#endif

class EpdDriver296 {
public:
  // Initialize SPI bus and wake the 2.9" B/W/R Waveshare e-Paper display
  bool begin();

  // Push Canvas296x128 (black + red planes) to e-Paper and trigger full tri-color refresh.
  // rotate180=false -> landscape with FPC ribbon on the left (matches Phase 1 Daybreak-296 enclosure).
  bool display(const Canvas296x128& canvas, bool rotate180 = false);

  // Enter ultra-low-power deep sleep (<1 uA) and release SPI pins to minimize leakage
  void hibernate();

private:
  void resetHardware();
  void sendCommand(uint8_t cmd);
  void sendData(uint8_t data);
  bool waitBusy(uint32_t timeoutMs = 25000);
};

#endif // DAYBREAK_EPD_DRIVER_H
