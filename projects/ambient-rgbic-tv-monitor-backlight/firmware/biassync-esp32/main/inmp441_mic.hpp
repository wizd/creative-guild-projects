#pragma once

#include "biassync/audio_dsp.hpp"
#include "driver/i2s_std.h"
#include "esp_err.h"

namespace biassync {

class Inmp441Mic {
public:
    esp_err_t init(int pin_sck, int pin_ws, int pin_sd);
    AudioBands sample_once();

private:
    i2s_chan_handle_t rx_chan_ = nullptr;
    AudioDsp dsp_{16000};
};

}  // namespace biassync
