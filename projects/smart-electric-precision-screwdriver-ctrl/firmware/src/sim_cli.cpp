// Host bench simulator CLI: runs a physical screw-fastening profile through the exact
// SpinDrive Mini C++ firmware state machine and prints USB-CDC NDJSON telemetry.
#include <cstdio>
#include <cstdlib>
#include <cstring>

#include "cdc_protocol.hpp"
#include "nvm_store.hpp"
#include "torque_fsm.hpp"

int main(int argc, char** argv) {
  using namespace spindrive;

  uint8_t tier = 1U;
  if (argc >= 2) {
    int parsed = std::atoi(argv[1]);
    if (parsed >= 1 && parsed <= 3) {
      tier = static_cast<uint8_t>(parsed);
    }
  }

  RamNvmBackend ram_nvm;
  NvmStore store(ram_nvm);
  TorqueController ctrl(store);
  CdcProtocol cdc(ctrl);
  ctrl.init();
  ctrl.setTorqueLevel(tier);

  char buf[256];
  cdc.handleCommand("GET_CONFIG", buf, sizeof(buf));
  std::printf("%s\n", buf);

  const uint16_t target_ma = ctrl.config().thresh_ma[tier - 1U];

  // Simulate a 420 ms screw tightening cycle:
  // 0..40ms: inrush transient
  // 40..160ms: free-spin rundown
  // 160..300ms: thread engagement & tightening up to stall
  // 300..420ms: trigger held through brake + relief + stall lock, then released at 390ms
  for (uint32_t t = 0U; t < 420U; ++t) {
    ControlInputs in{};
    in.sw_fwd = (t < 390U);
    in.vbat_mv = 3980U;

    const DriveState st = ctrl.state();
    if (st == DriveState::SOFT_START || st == DriveState::RUNNING) {
      if (t < 35U) {
        in.motor_current_ma = 420.0f - static_cast<float>(t) * 8.0f;  // startup inrush
      } else if (t < 150U) {
        in.motor_current_ma = 115.0f;  // free-spin rundown
      } else {
        float ramp = static_cast<float>(t - 150U) * (static_cast<float>(target_ma) / 90.0f);
        in.motor_current_ma = 115.0f + ramp;
      }
    } else if (st == DriveState::RELIEF_PULSE) {
      in.motor_current_ma = 160.0f;
    } else {
      in.motor_current_ma = 0.0f;
    }

    ctrl.tick1ms(in);
    if (t % 20U == 0U || ctrl.state() == DriveState::BRAKING ||
        ctrl.state() == DriveState::RELIEF_PULSE) {
      cdc.formatTelemetry(ctrl.telemetry(), buf, sizeof(buf));
      std::printf("%s\n", buf);
    }
  }

  cdc.handleCommand("GET_STATS", buf, sizeof(buf));
  std::printf("%s\n", buf);
  return 0;
}
