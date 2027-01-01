#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace pocketmeter {

// Safety Extra-Low Voltage (SELV) hard firmware limits
constexpr double kSelvMaxDcVolts = 36.0;
constexpr double kSelvMaxAcRmsVolts = 25.0;
constexpr double kMaxCurrentAmps = 2.05;
constexpr double kDividerRatio36V = 12.00110011;  // (1.00M + 90.9k) / 90.9k
constexpr double kShuntOhms = 0.100;              // 0.100 Ohm 1% 1W Kelvin shunt
constexpr double kIna180Gain = 20.0;              // INA180A1 20 V/V -> 2.0 V/A

enum class MeterMode : uint8_t {
    DCV = 0,
    ACV = 1,
    OHM = 2,
    CONT = 3,
    DIODE = 4,
    DCA = 5,
    PWM = 6,
};

enum class VoltageRange : uint8_t {
    V_3V3 = 0,   // Direct 0..3.3V (1:1 path)
    V_36V = 1,   // Divided 0..36V (12:1 path)
};

enum class ResistanceRange : uint8_t {
    R_200 = 0,   // R_ref = 1.00k
    R_2K = 1,    // R_ref = 1.00k
    R_20K = 2,   // R_ref = 10.0k
    R_200K = 3,  // R_ref = 100k
    R_1M = 4,    // R_ref = 1.00M
};

enum class CurrentRange : uint8_t {
    I_200MA = 0,
    I_2A = 1,
};

struct CalCoeff {
    double gain = 1.0;
    double offset = 0.0;
};

struct CalibrationTable {
    CalCoeff v_3v3{1.0, 0.0};
    CalCoeff v_36v{1.0, 0.0};
    CalCoeff ohm[5] = {};
    CalCoeff i_200ma{1.0, 0.0};
    CalCoeff i_2a{1.0, 0.0};
    CalCoeff diode{1.0, 0.0};

    static bool is_valid_coeff(const CalCoeff& c);
    bool set_voltage_cal(VoltageRange r, const CalCoeff& c);
    bool set_current_cal(CurrentRange r, const CalCoeff& c);
    bool set_resistance_cal(ResistanceRange r, const CalCoeff& c);
};

struct WaveformStats {
    double dc_mean = 0.0;
    double ac_rms = 0.0;
    double true_rms = 0.0;
    double min_val = 0.0;
    double max_val = 0.0;
    double vpp = 0.0;
    double crest_factor = 1.0;
    size_t sample_count = 0;
};

class TrueRmsAccumulator {
public:
    explicit TrueRmsAccumulator(size_t window_size = 64);
    void reset();
    void push(double sample);
    WaveformStats compute() const;

private:
    size_t window_size_;
    std::vector<double> buf_;
    size_t write_idx_ = 0;
    size_t count_ = 0;
};

struct ContinuityState {
    bool active = false;
    uint32_t detect_latency_ms = 0;
    double last_ohms = 1e9;
};

class ContinuityDetector {
public:
    static constexpr double kThresholdOnOhms = 50.0;
    static constexpr double kThresholdOffOhms = 55.0;

    void reset();
    // Returns updated continuity state; guarantees <20ms trigger on fast polling (<=10ms ticks)
    ContinuityState update(double measured_ohms, uint32_t now_ms);

private:
    bool active_ = false;
    bool pending_on_ = false;
    uint32_t pending_start_ms_ = 0;
    uint32_t last_latency_ms_ = 0;
};

struct TelemetryFrame {
    uint32_t ts_ms = 0;
    MeterMode mode = MeterMode::DCV;
    std::string range_label = "3.3V";
    bool auto_range = true;
    double value = 0.0;
    double raw = 0.0;
    std::string unit = "V";
    double rms = 0.0;
    double min_val = 0.0;
    double max_val = 0.0;
    double freq_hz = 0.0;
    double duty_pct = 0.0;
    bool hold = false;
    bool rel = false;
    double rel_offset = 0.0;
    bool continuity = false;
    bool overload = false;
    bool selv_warn = false;
    uint8_t batt_pct = 100;
};

struct RawSampleInput {
    uint32_t ts_ms = 0;
    double adc_volts = 0.0;       // ADS1115 AIN0-AIN1 calibrated ADC voltage
    double vref_volts = 3.000;    // REF3030 measured reference
    double shunt_amp_volts = 0.0; // ADS1115 AIN2 (INA180 output, 2.0 V/A)
    double freq_hz = 0.0;         // PCNT/MCPWM measured frequency
    double duty_pct = 0.0;        // MCPWM measured duty cycle (0..100%)
    double vbat_volts = 4.05;     // Battery voltage for SOC estimate
};

class PocketMeterEngine {
public:
    PocketMeterEngine();

    void set_mode(MeterMode mode);
    MeterMode mode() const { return mode_; }

    void set_auto_range(bool enabled);
    bool auto_range() const { return auto_range_; }
    void set_manual_range(uint8_t idx);

    VoltageRange voltage_range() const { return v_range_; }
    ResistanceRange resistance_range() const { return r_range_; }
    CurrentRange current_range() const { return i_range_; }

    void toggle_hold();
    void set_hold(bool h);
    bool hold() const { return hold_; }

    void toggle_rel();
    bool rel() const { return rel_; }
    double rel_offset() const { return rel_offset_; }

    void reset_stats();

    CalibrationTable& calibration() { return cal_; }
    const CalibrationTable& calibration() const { return cal_; }

    // Process one measurement tick and produce a full telemetry frame
    TelemetryFrame step(const RawSampleInput& in);

    // Compute resistance from ratiometric voltage divider (V_ref -> R_ref -> V_adc -> DUT -> GND)
    static double compute_ratiometric_ohms(double v_adc, double v_ref, ResistanceRange range);
    static double rref_for_range(ResistanceRange range);

    // Parse host NDJSON command ("set_mode", "set_range", "toggle_hold", "toggle_rel", "reset_stats")
    bool process_command(const std::string& json_line);

    // Serialize frame to single-line NDJSON for WebSerial / BLE GATT
    static std::string format_ndjson(const TelemetryFrame& f);
    static const char* mode_to_string(MeterMode m);

private:
    void update_voltage_autorange(double abs_volts);
    void update_resistance_autorange(double ohms);
    void update_current_autorange(double abs_amps);
    static uint8_t estimate_batt_pct(double vbat);

    MeterMode mode_ = MeterMode::DCV;
    bool auto_range_ = true;
    VoltageRange v_range_ = VoltageRange::V_36V;
    ResistanceRange r_range_ = ResistanceRange::R_20K;
    CurrentRange i_range_ = CurrentRange::I_2A;

    int up_debounce_ = 0;
    int down_debounce_ = 0;

    bool hold_ = false;
    double held_value_ = 0.0;
    std::string held_unit_ = "V";

    bool rel_ = false;
    double rel_offset_ = 0.0;
    double last_raw_ = 0.0;

    bool stats_init_ = false;
    double session_min_ = 0.0;
    double session_max_ = 0.0;

    CalibrationTable cal_;
    TrueRmsAccumulator rms_acc_{64};
    ContinuityDetector continuity_;
};

}  // namespace pocketmeter
