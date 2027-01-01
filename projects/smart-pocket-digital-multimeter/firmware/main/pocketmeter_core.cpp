#include "pocketmeter_core.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <limits>
#include <sstream>

namespace pocketmeter {

bool CalibrationTable::is_valid_coeff(const CalCoeff& c) {
    return std::isfinite(c.gain) && std::isfinite(c.offset) &&
           c.gain >= 0.85 && c.gain <= 1.15 &&
           std::abs(c.offset) <= 2.0;
}

bool CalibrationTable::set_voltage_cal(VoltageRange r, const CalCoeff& c) {
    if (!is_valid_coeff(c)) return false;
    if (r == VoltageRange::V_3V3) {
        v_3v3 = c;
    } else {
        v_36v = c;
    }
    return true;
}

bool CalibrationTable::set_current_cal(CurrentRange r, const CalCoeff& c) {
    if (!is_valid_coeff(c)) return false;
    if (r == CurrentRange::I_200MA) {
        i_200ma = c;
    } else {
        i_2a = c;
    }
    return true;
}

bool CalibrationTable::set_resistance_cal(ResistanceRange r, const CalCoeff& c) {
    if (!is_valid_coeff(c)) return false;
    ohm[static_cast<size_t>(r)] = c;
    return true;
}

// --- TrueRmsAccumulator ---

TrueRmsAccumulator::TrueRmsAccumulator(size_t window_size)
    : window_size_(std::max<size_t>(1, window_size)), buf_(window_size_, 0.0) {}

void TrueRmsAccumulator::reset() {
    std::fill(buf_.begin(), buf_.end(), 0.0);
    write_idx_ = 0;
    count_ = 0;
}

void TrueRmsAccumulator::push(double sample) {
    buf_[write_idx_] = sample;
    write_idx_ = (write_idx_ + 1) % window_size_;
    if (count_ < window_size_) {
        ++count_;
    }
}

WaveformStats TrueRmsAccumulator::compute() const {
    WaveformStats s{};
    if (count_ == 0) return s;
    s.sample_count = count_;

    double sum = 0.0;
    double sum_sq = 0.0;
    double mn = buf_[0];
    double mx = buf_[0];
    for (size_t i = 0; i < count_; ++i) {
        const double v = buf_[i];
        sum += v;
        sum_sq += v * v;
        if (v < mn) mn = v;
        if (v > mx) mx = v;
    }
    s.dc_mean = sum / static_cast<double>(count_);
    s.true_rms = std::sqrt(sum_sq / static_cast<double>(count_));

    double ac_var = 0.0;
    for (size_t i = 0; i < count_; ++i) {
        const double d = buf_[i] - s.dc_mean;
        ac_var += d * d;
    }
    s.ac_rms = std::sqrt(ac_var / static_cast<double>(count_));
    s.min_val = mn;
    s.max_val = mx;
    s.vpp = mx - mn;
    const double peak = std::max(std::abs(mn), std::abs(mx));
    s.crest_factor = (s.true_rms > 1e-9) ? (peak / s.true_rms) : 1.0;
    return s;
}

// --- ContinuityDetector ---

void ContinuityDetector::reset() {
    active_ = false;
    pending_on_ = false;
    pending_start_ms_ = 0;
    last_latency_ms_ = 0;
}

ContinuityState ContinuityDetector::update(double measured_ohms, uint32_t now_ms) {
    ContinuityState st{};
    st.last_ohms = measured_ohms;

    if (!active_) {
        if (measured_ohms < kThresholdOnOhms) {
            if (!pending_on_) {
                pending_on_ = true;
                pending_start_ms_ = now_ms;
            }
            // Confirm within <= 10ms (2 fast ticks @ 5-10ms) to achieve <20ms acoustic response
            const uint32_t elapsed = now_ms - pending_start_ms_;
            if (elapsed >= 5 || measured_ohms < 15.0) {
                active_ = true;
                pending_on_ = false;
                last_latency_ms_ = elapsed;
            }
        } else {
            pending_on_ = false;
        }
    } else {
        if (measured_ohms > kThresholdOffOhms) {
            active_ = false;
            pending_on_ = false;
        }
    }

    st.active = active_;
    st.detect_latency_ms = last_latency_ms_;
    return st;
}

// --- PocketMeterEngine ---

PocketMeterEngine::PocketMeterEngine() = default;

void PocketMeterEngine::set_mode(MeterMode mode) {
    if (mode_ != mode) {
        mode_ = mode;
        rel_ = false;
        rel_offset_ = 0.0;
        hold_ = false;
        up_debounce_ = 0;
        down_debounce_ = 0;
        rms_acc_.reset();
        continuity_.reset();
        reset_stats();
        // Default safest starting ranges
        if (mode_ == MeterMode::DCV || mode_ == MeterMode::ACV) {
            v_range_ = VoltageRange::V_36V;
        } else if (mode_ == MeterMode::CONT) {
            r_range_ = ResistanceRange::R_200;
        } else if (mode_ == MeterMode::DCA) {
            i_range_ = CurrentRange::I_2A;
        }
    }
}

void PocketMeterEngine::set_auto_range(bool enabled) {
    auto_range_ = enabled;
    up_debounce_ = 0;
    down_debounce_ = 0;
}

void PocketMeterEngine::set_manual_range(uint8_t idx) {
    auto_range_ = false;
    if (mode_ == MeterMode::DCV || mode_ == MeterMode::ACV) {
        v_range_ = (idx == 0) ? VoltageRange::V_3V3 : VoltageRange::V_36V;
    } else if (mode_ == MeterMode::OHM) {
        idx = std::min<uint8_t>(idx, 4);
        r_range_ = static_cast<ResistanceRange>(idx);
    } else if (mode_ == MeterMode::DCA) {
        i_range_ = (idx == 0) ? CurrentRange::I_200MA : CurrentRange::I_2A;
    }
}

void PocketMeterEngine::toggle_hold() {
    set_hold(!hold_);
}

void PocketMeterEngine::set_hold(bool h) {
    if (h && !hold_) {
        held_value_ = rel_ ? (last_raw_ - rel_offset_) : last_raw_;
    }
    hold_ = h;
}

void PocketMeterEngine::toggle_rel() {
    if (!rel_) {
        rel_ = true;
        rel_offset_ = last_raw_;
    } else {
        rel_ = false;
        rel_offset_ = 0.0;
    }
}

void PocketMeterEngine::reset_stats() {
    stats_init_ = false;
    session_min_ = 0.0;
    session_max_ = 0.0;
    rms_acc_.reset();
}

double PocketMeterEngine::rref_for_range(ResistanceRange range) {
    switch (range) {
        case ResistanceRange::R_200:
        case ResistanceRange::R_2K:
            return 1000.0;
        case ResistanceRange::R_20K:
            return 10000.0;
        case ResistanceRange::R_200K:
            return 100000.0;
        case ResistanceRange::R_1M:
            return 1000000.0;
    }
    return 10000.0;
}

double PocketMeterEngine::compute_ratiometric_ohms(double v_adc, double v_ref, ResistanceRange range) {
    if (v_ref <= 0.1 || v_adc >= v_ref - 0.002) {
        return std::numeric_limits<double>::infinity();
    }
    if (v_adc <= 0.0) return 0.0;
    const double r_ref = rref_for_range(range);
    return r_ref * (v_adc / (v_ref - v_adc));
}

void PocketMeterEngine::update_voltage_autorange(double abs_volts) {
    if (!auto_range_) return;
    if (v_range_ == VoltageRange::V_3V3) {
        if (abs_volts >= 3.25) {
            // Immediate protective up-range near 3.3V rail
            v_range_ = VoltageRange::V_36V;
            up_debounce_ = 0;
            down_debounce_ = 0;
        } else if (abs_volts > 3.15) {
            if (++up_debounce_ >= 2) {
                v_range_ = VoltageRange::V_36V;
                up_debounce_ = 0;
            }
            down_debounce_ = 0;
        } else {
            up_debounce_ = 0;
        }
    } else {
        // Hysteresis lower threshold: 2.85V (0.30V deadband below 3.15V prevents chatter)
        if (abs_volts < 2.85) {
            if (++down_debounce_ >= 3) {
                v_range_ = VoltageRange::V_3V3;
                down_debounce_ = 0;
            }
            up_debounce_ = 0;
        } else {
            down_debounce_ = 0;
        }
    }
}

void PocketMeterEngine::update_resistance_autorange(double ohms) {
    if (!auto_range_) return;
    // Upper and lower hysteresis thresholds per range
    static constexpr double kUp[5] = {210.0, 2100.0, 21000.0, 210000.0, 1.2e6};
    static constexpr double kDown[5] = {0.0, 180.0, 1800.0, 18000.0, 180000.0};
    const int idx = static_cast<int>(r_range_);
    if (!std::isfinite(ohms) || ohms > kUp[idx]) {
        if (idx < 4) {
            if (++up_debounce_ >= 2) {
                r_range_ = static_cast<ResistanceRange>(idx + 1);
                up_debounce_ = 0;
            }
            down_debounce_ = 0;
        }
    } else if (idx > 0 && ohms < kDown[idx]) {
        if (++down_debounce_ >= 2) {
            r_range_ = static_cast<ResistanceRange>(idx - 1);
            down_debounce_ = 0;
        }
        up_debounce_ = 0;
    } else {
        up_debounce_ = 0;
        down_debounce_ = 0;
    }
}

void PocketMeterEngine::update_current_autorange(double abs_amps) {
    if (!auto_range_) return;
    if (i_range_ == CurrentRange::I_200MA) {
        if (abs_amps > 0.195) {
            if (++up_debounce_ >= 2) {
                i_range_ = CurrentRange::I_2A;
                up_debounce_ = 0;
            }
            down_debounce_ = 0;
        } else {
            up_debounce_ = 0;
        }
    } else {
        if (abs_amps < 0.170) {
            if (++down_debounce_ >= 3) {
                i_range_ = CurrentRange::I_200MA;
                down_debounce_ = 0;
            }
            up_debounce_ = 0;
        } else {
            down_debounce_ = 0;
        }
    }
}

uint8_t PocketMeterEngine::estimate_batt_pct(double vbat) {
    if (vbat <= 3.30) return 0;
    if (vbat >= 4.18) return 100;
    return static_cast<uint8_t>(std::round(((vbat - 3.30) / (4.18 - 3.30)) * 100.0));
}

TelemetryFrame PocketMeterEngine::step(const RawSampleInput& in) {
    TelemetryFrame f{};
    f.ts_ms = in.ts_ms;
    f.mode = mode_;
    f.auto_range = auto_range_;
    f.freq_hz = in.freq_hz;
    f.duty_pct = in.duty_pct;
    f.batt_pct = estimate_batt_pct(in.vbat_volts);

    double measured = 0.0;
    bool overload = false;
    bool selv_warn = false;

    switch (mode_) {
        case MeterMode::DCV:
        case MeterMode::ACV: {
            const double scale = (v_range_ == VoltageRange::V_36V) ? kDividerRatio36V : 1.0;
            const CalCoeff& cal = (v_range_ == VoltageRange::V_36V) ? cal_.v_36v : cal_.v_3v3;
            const double v_inst = (in.adc_volts * scale) * cal.gain + cal.offset;
            rms_acc_.push(v_inst);
            const WaveformStats ws = rms_acc_.compute();

            f.range_label = (v_range_ == VoltageRange::V_36V) ? "36V" : "3.3V";
            f.unit = "V";
            f.rms = ws.true_rms;

            if (mode_ == MeterMode::DCV) {
                measured = v_inst;
                if (std::abs(v_inst) > kSelvMaxDcVolts) {
                    overload = true;
                    selv_warn = true;
                }
            } else {
                measured = ws.ac_rms;
                if (ws.true_rms > kSelvMaxAcRmsVolts || std::abs(ws.max_val) > kSelvMaxDcVolts ||
                    std::abs(ws.min_val) > kSelvMaxDcVolts) {
                    overload = true;
                    selv_warn = true;
                }
            }
            update_voltage_autorange(std::abs(v_inst));
            break;
        }
        case MeterMode::OHM: {
            const double raw_ohms = compute_ratiometric_ohms(in.adc_volts, in.vref_volts, r_range_);
            const CalCoeff& cal = cal_.ohm[static_cast<size_t>(r_range_)];
            if (!std::isfinite(raw_ohms) || raw_ohms > 1.2e6) {
                overload = true;
                measured = 1.2e6;
            } else {
                measured = std::max(0.0, raw_ohms * cal.gain + cal.offset);
            }
            static const char* kRLabels[5] = {"200R", "2k", "20k", "200k", "1M"};
            f.range_label = kRLabels[static_cast<size_t>(r_range_)];
            f.unit = "Ohm";
            f.rms = measured;
            update_resistance_autorange(raw_ohms);
            break;
        }
        case MeterMode::CONT: {
            const double raw_ohms = compute_ratiometric_ohms(in.adc_volts, in.vref_volts, ResistanceRange::R_200);
            const CalCoeff& cal = cal_.ohm[0];
            if (!std::isfinite(raw_ohms) || raw_ohms > 2000.0) {
                overload = true;
                measured = 2000.0;
            } else {
                measured = std::max(0.0, raw_ohms * cal.gain + cal.offset);
            }
            const ContinuityState cs = continuity_.update(measured, in.ts_ms);
            f.continuity = cs.active;
            f.range_label = "CONT";
            f.unit = "Ohm";
            f.rms = measured;
            break;
        }
        case MeterMode::DIODE: {
            const double vf = in.adc_volts * cal_.diode.gain + cal_.diode.offset;
            if (vf >= in.vref_volts - 0.05) {
                overload = true;
                measured = in.vref_volts;
            } else {
                measured = std::max(0.0, vf);
            }
            f.range_label = "DIODE";
            f.unit = "V";
            f.rms = measured;
            break;
        }
        case MeterMode::DCA: {
            const double raw_amps = in.shunt_amp_volts / (kShuntOhms * kIna180Gain);
            const CalCoeff& cal = (i_range_ == CurrentRange::I_200MA) ? cal_.i_200ma : cal_.i_2a;
            measured = raw_amps * cal.gain + cal.offset;
            rms_acc_.push(measured);
            f.rms = rms_acc_.compute().true_rms;
            if (std::abs(measured) > kMaxCurrentAmps) {
                overload = true;
                selv_warn = true;
            }
            f.range_label = (i_range_ == CurrentRange::I_200MA) ? "200mA" : "2A";
            f.unit = "A";
            update_current_autorange(std::abs(measured));
            break;
        }
        case MeterMode::PWM: {
            measured = in.freq_hz;
            f.range_label = "100kHz";
            f.unit = "Hz";
            f.rms = in.duty_pct;
            break;
        }
    }

    last_raw_ = measured;
    const double rel_adjusted = rel_ ? (measured - rel_offset_) : measured;

    if (!overload) {
        if (!stats_init_) {
            session_min_ = rel_adjusted;
            session_max_ = rel_adjusted;
            stats_init_ = true;
        } else {
            if (rel_adjusted < session_min_) session_min_ = rel_adjusted;
            if (rel_adjusted > session_max_) session_max_ = rel_adjusted;
        }
    }

    f.raw = measured;
    f.value = hold_ ? held_value_ : rel_adjusted;
    f.min_val = session_min_;
    f.max_val = session_max_;
    f.hold = hold_;
    f.rel = rel_;
    f.rel_offset = rel_offset_;
    f.overload = overload;
    // SELV safety warning ALWAYS passes through even when HOLD is active!
    f.selv_warn = selv_warn;

    return f;
}

bool PocketMeterEngine::process_command(const std::string& json_line) {
    if (json_line.find("\"toggle_hold\"") != std::string::npos) {
        toggle_hold();
        return true;
    }
    if (json_line.find("\"toggle_rel\"") != std::string::npos) {
        toggle_rel();
        return true;
    }
    if (json_line.find("\"reset_stats\"") != std::string::npos) {
        reset_stats();
        return true;
    }
    if (json_line.find("\"set_mode\"") != std::string::npos) {
        if (json_line.find("\"DCV\"") != std::string::npos) { set_mode(MeterMode::DCV); return true; }
        if (json_line.find("\"ACV\"") != std::string::npos) { set_mode(MeterMode::ACV); return true; }
        if (json_line.find("\"OHM\"") != std::string::npos) { set_mode(MeterMode::OHM); return true; }
        if (json_line.find("\"CONT\"") != std::string::npos) { set_mode(MeterMode::CONT); return true; }
        if (json_line.find("\"DIODE\"") != std::string::npos) { set_mode(MeterMode::DIODE); return true; }
        if (json_line.find("\"DCA\"") != std::string::npos) { set_mode(MeterMode::DCA); return true; }
        if (json_line.find("\"PWM\"") != std::string::npos) { set_mode(MeterMode::PWM); return true; }
        return false;
    }
    if (json_line.find("\"set_range\"") != std::string::npos) {
        if (json_line.find("\"auto\":true") != std::string::npos ||
            json_line.find("\"auto\": true") != std::string::npos) {
            set_auto_range(true);
            return true;
        }
        const auto pos = json_line.find("\"range_idx\"");
        if (pos != std::string::npos) {
            const auto colon = json_line.find(':', pos);
            if (colon != std::string::npos) {
                int idx = std::atoi(json_line.c_str() + colon + 1);
                if (idx >= 0 && idx <= 4) {
                    set_manual_range(static_cast<uint8_t>(idx));
                    return true;
                }
            }
        }
        return false;
    }
    return false;
}

const char* PocketMeterEngine::mode_to_string(MeterMode m) {
    switch (m) {
        case MeterMode::DCV: return "DCV";
        case MeterMode::ACV: return "ACV";
        case MeterMode::OHM: return "OHM";
        case MeterMode::CONT: return "CONT";
        case MeterMode::DIODE: return "DIODE";
        case MeterMode::DCA: return "DCA";
        case MeterMode::PWM: return "PWM";
    }
    return "DCV";
}

std::string PocketMeterEngine::format_ndjson(const TelemetryFrame& f) {
    char buf[512];
    std::snprintf(
        buf,
        sizeof(buf),
        "{\"ts_ms\":%u,\"mode\":\"%s\",\"range\":\"%s\",\"auto_range\":%s,"
        "\"value\":%.4f,\"raw\":%.4f,\"unit\":\"%s\",\"rms\":%.4f,"
        "\"min\":%.4f,\"max\":%.4f,\"freq_hz\":%.2f,\"duty_pct\":%.2f,"
        "\"hold\":%s,\"rel\":%s,\"rel_offset\":%.4f,\"continuity\":%s,"
        "\"overload\":%s,\"selv_warn\":%s,\"batt_pct\":%u}",
        f.ts_ms,
        mode_to_string(f.mode),
        f.range_label.c_str(),
        f.auto_range ? "true" : "false",
        f.value,
        f.raw,
        f.unit.c_str(),
        f.rms,
        f.min_val,
        f.max_val,
        f.freq_hz,
        f.duty_pct,
        f.hold ? "true" : "false",
        f.rel ? "true" : "false",
        f.rel_offset,
        f.continuity ? "true" : "false",
        f.overload ? "true" : "false",
        f.selv_warn ? "true" : "false",
        static_cast<unsigned>(f.batt_pct));
    return std::string(buf);
}

}  // namespace pocketmeter
