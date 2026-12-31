#pragma once

#include <cstdint>

namespace brewflow {

class Hx711Driver {
 public:
  Hx711Driver(int dout_gpio, int sck_gpio);
  void init();
  bool is_ready() const;
  bool read_raw(int32_t& out_counts, uint32_t timeout_ms = 25);
  void power_down();
  void wake_up();

 private:
  int dout_gpio_;
  int sck_gpio_;
};

}  // namespace brewflow
