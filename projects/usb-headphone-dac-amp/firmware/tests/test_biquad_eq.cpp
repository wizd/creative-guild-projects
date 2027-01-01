#include <cmath>
#include <cstdint>
#include <iostream>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "biquad_eq.hpp"
#include "crossfeed.hpp"
#include "device_state.hpp"
#include "protocol.hpp"

namespace {

constexpr double kPi = 3.14159265358979323846;

void expect(bool cond, const std::string& msg) {
  if (!cond) {
    throw std::runtime_error("TEST FAILED: " + msg);
  }
}

// Measure steady-state magnitude (dB) of ParametricEq10 at freq_hz via Hann-windowed coherent sine DFT.
double measureSteadyStateDb(hifidesk::ParametricEq10& eq, double freq_hz, double amp = 0.05) {
  eq.clearState();
  const double fs = eq.sampleRate();
  const int settle = static_cast<int>(std::max(4000.0, fs * 0.25));
  const int cycles = std::max(12, static_cast<int>(std::round(freq_hz * 0.25)));
  const int measure = static_cast<int>(std::round(static_cast<double>(cycles) * fs / freq_hz));
  const double w = 2.0 * kPi * freq_hz / fs;

  for (int n = 0; n < settle; ++n) {
    float l = static_cast<float>(amp * std::sin(w * n));
    float r = l;
    eq.processStereo(l, r);
  }

  double re = 0.0;
  double im = 0.0;
  double win_sum = 0.0;
  for (int i = 0; i < measure; ++i) {
    const int n = settle + i;
    float l = static_cast<float>(amp * std::sin(w * n));
    float r = l;
    eq.processStereo(l, r);
    const double hann = 0.5 * (1.0 - std::cos(2.0 * kPi * static_cast<double>(i) / static_cast<double>(measure)));
    win_sum += hann;
    re += static_cast<double>(l) * hann * std::sin(w * n);
    im += static_cast<double>(l) * hann * std::cos(w * n);
  }
  const double measured_amp = 2.0 * std::hypot(re, im) / win_sum;
  return 20.0 * std::log10(std::max(measured_amp / amp, 1e-12));
}

void testAllFilterTopologiesAndSampleRates() {
  std::cout << "[1/6] Swept-sine frequency response accuracy across 5 topologies & 44.1k-384kHz...\n";
  const std::vector<double> rates = {44100.0, 48000.0, 96000.0, 192000.0, 384000.0};
  const std::vector<hifidesk::BandConfig> cases = {
      {true, hifidesk::FilterType::Peaking, 1000.0, 6.0, 1.414},
      {true, hifidesk::FilterType::Peaking, 3200.0, -5.5, 2.5},
      {true, hifidesk::FilterType::LowShelf, 120.0, 5.0, 0.707},
      {true, hifidesk::FilterType::HighShelf, 8000.0, -4.0, 0.707},
      {true, hifidesk::FilterType::LowPass, 4000.0, 0.0, 0.707},
      {true, hifidesk::FilterType::HighPass, 200.0, 0.0, 0.707},
  };
  const std::vector<double> probes = {60.0, 200.0, 1000.0, 3200.0, 8000.0, 14000.0};

  double max_err_db = 0.0;
  for (double fs : rates) {
    hifidesk::ParametricEq10 eq(fs);
    for (const auto& cfg : cases) {
      eq.resetFlat();
      eq.setBand(0, cfg);
      for (double f : probes) {
        const double expected = eq.compositeResponseAt(f).magnitude_db;
        const double measured = measureSteadyStateDb(eq, f);
        const double err = std::abs(measured - expected);
        max_err_db = std::max(max_err_db, err);
        if (err >= 0.05) {
          std::ostringstream oss;
          oss << "FR mismatch at fs=" << fs << " f=" << f << " expected=" << expected
              << " measured=" << measured << " err=" << err;
          expect(false, oss.str());
        }
      }
    }
  }
  std::cout << "      PASS (max swept-sine vs analytical error = " << max_err_db << " dB < 0.05 dB)\n";
}

void testTenBandHarmanCascadeAccuracy() {
  std::cout << "[2/6] 10-band Harman Over-Ear 2018 cascade swept-sine verification...\n";
  hifidesk::DeviceController dev(96000);
  dev.loadPreset(hifidesk::PresetSlot::HarmanOverEar);
  double max_err_db = 0.0;
  for (double f : {35.0, 105.0, 220.0, 1000.0, 3000.0, 6500.0, 12000.0}) {
    const double expected = dev.eq().compositeResponseAt(f).magnitude_db;
    const double measured = measureSteadyStateDb(dev.eq(), f, 0.02);
    const double err = std::abs(measured - expected);
    max_err_db = std::max(max_err_db, err);
    expect(err < 0.05, "10-band Harman cascade error >= 0.05 dB");
  }
  expect(dev.eq().preampDb() < -4.0, "Harman preset must set negative headroom preamp");
  std::cout << "      PASS (10-band cascade max error = " << max_err_db << " dB, preamp = "
            << dev.eq().preampDb() << " dB)\n";
}

void testAntiOverflowAndNanResilience() {
  std::cout << "[3/6] Anti-overflow soft limiter, Q1.31 saturation & NaN/Inf resilience...\n";
  hifidesk::ParametricEq10 eq(48000.0);
  eq.setPreampDb(6.0);
  // Stack +12dB boost across 4 overlapping bands at 1kHz (massive internal boost > +30dB!)
  for (std::size_t i = 0; i < 4; ++i) {
    eq.setBand(i, {true, hifidesk::FilterType::Peaking, 1000.0, 12.0, 1.0});
  }

  for (int n = 0; n < 4096; ++n) {
    float l = static_cast<float>(0.99 * std::sin(2.0 * kPi * 1000.0 * n / 48000.0));
    float r = -l;
    eq.processStereo(l, r);
    expect(std::isfinite(l) && std::isfinite(r), "Output became non-finite under extreme boost");
    expect(std::abs(l) <= 1.0f && std::abs(r) <= 1.0f, "Output exceeded full-scale [-1.0, 1.0]");
  }
  expect(eq.clipCount() > 100, "Clip counter should record limiter engagements");

  // Q1.31 integer path must saturate without wrap-around overflow
  int32_t ql = std::numeric_limits<int32_t>::max();
  int32_t qr = std::numeric_limits<int32_t>::min();
  eq.processStereoQ31(ql, qr);
  expect(ql > 0, "Q1.31 positive saturation wrapped around");

  // NaN / Inf inputs must not poison state or output
  float nan_l = std::numeric_limits<float>::quiet_NaN();
  float inf_r = std::numeric_limits<float>::infinity();
  eq.processStereo(nan_l, inf_r);
  expect(std::isfinite(nan_l) && std::isfinite(inf_r), "NaN/Inf input escaped sanitizer");
  for (int n = 0; n < 64; ++n) {
    float l = 0.0f, r = 0.0f;
    eq.processStereo(l, r);
    expect(std::isfinite(l) && std::isfinite(r), "Filter state poisoned after NaN/Inf");
  }
  std::cout << "      PASS (limiter events=" << eq.clipCount() << ", zero wrap-around/NaN)\n";
}

void testLongRunHighQStability() {
  std::cout << "[4/6] 1,000,000-sample extreme high-Q (Q=12, 20Hz @ 384kHz) numerical stability...\n";
  hifidesk::ParametricEq10 eq(384000.0);
  eq.setBand(0, {true, hifidesk::FilterType::Peaking, 20.0, 12.0, 12.0});
  eq.setBand(1, {true, hifidesk::FilterType::HighPass, 20.0, 0.0, 4.0});
  eq.setPreampDb(-12.0);

  double max_abs = 0.0;
  for (int n = 0; n < 1000000; ++n) {
    float l = (n == 0) ? 1.0f : 0.0f;  // Impulse response stability check
    float r = static_cast<float>(0.25 * std::sin(2.0 * kPi * 20.0 * n / 384000.0));
    eq.processStereo(l, r);
    expect(std::isfinite(l) && std::isfinite(r), "Non-finite value during 1M-sample stress");
    max_abs = std::max(max_abs, static_cast<double>(std::abs(l)));
  }
  expect(max_abs < 2.0, "High-Q impulse diverged");
  std::cout << "      PASS (1,000,000 frames @ 384kHz stable, impulse peak=" << max_abs << ")\n";
}

void testBs2bCrossfeedAndRelayStateMachine() {
  std::cout << "[5/6] BS2B crossfeed frequency-selective bleed & anti-pop relay sequencing...\n";
  hifidesk::CrossfeedFilter cf(48000.0);
  cf.setMode(hifidesk::CrossfeedMode::Default);

  // Feed 150 Hz pure left signal -> right ear should receive significant crossfeed (~ -4.5 dB rel to L)
  double rms_l_lo = 0.0, rms_r_lo = 0.0;
  for (int n = 0; n < 4800; ++n) {
    float l = static_cast<float>(0.5 * std::sin(2.0 * kPi * 150.0 * n / 48000.0));
    float r = 0.0f;
    cf.processStereo(l, r);
    if (n >= 2400) {
      rms_l_lo += l * l;
      rms_r_lo += r * r;
    }
  }
  const double bleed_lo_db = 10.0 * std::log10(rms_r_lo / rms_l_lo);

  // Feed 8000 Hz pure left signal -> right ear should receive much lower crossfeed (preserves stereo width)
  cf.reset();
  double rms_l_hi = 0.0, rms_r_hi = 0.0;
  for (int n = 0; n < 4800; ++n) {
    float l = static_cast<float>(0.5 * std::sin(2.0 * kPi * 8000.0 * n / 48000.0));
    float r = 0.0f;
    cf.processStereo(l, r);
    if (n >= 2400) {
      rms_l_hi += l * l;
      rms_r_hi += r * r;
    }
  }
  const double bleed_hi_db = 10.0 * std::log10(rms_r_hi / rms_l_hi);
  expect(bleed_lo_db > -8.0 && bleed_lo_db < -2.0, "Low-freq BS2B crossfeed outside expected range");
  expect(bleed_hi_db < bleed_lo_db - 12.0, "High-freq stereo separation not preserved by BS2B");

  // Anti-pop relay state machine + sample rate LEDs
  hifidesk::DeviceController dev(48000);
  expect(dev.status().relay == hifidesk::RelayState::PowerOnMute, "Must boot muted");
  float l = 0.5f, r = 0.5f;
  dev.processAudioBlock(&l, &r, 1);
  expect(l == 0.0f && r == 0.0f, "Audio must be muted before 2.5s relay delay");
  dev.tickMs(2500);
  expect(dev.status().relay == hifidesk::RelayState::Active, "Relay must engage after 2500ms");
  dev.setPowerGood(false);
  expect(dev.status().relay == hifidesk::RelayState::FaultMute, "Power loss must drop relay immediately");

  expect(hifidesk::DeviceController::mapSampleRateLed(44100) == hifidesk::SampleRateLed::Rate48kBlue, "44.1k LED");
  expect(hifidesk::DeviceController::mapSampleRateLed(96000) == hifidesk::SampleRateLed::Rate96kCyan, "96k LED");
  expect(hifidesk::DeviceController::mapSampleRateLed(192000) == hifidesk::SampleRateLed::Rate192kAmber, "192k LED");
  expect(hifidesk::DeviceController::mapSampleRateLed(384000) == hifidesk::SampleRateLed::Rate384kMagenta, "384k LED");

  std::cout << "      PASS (BS2B 150Hz bleed=" << bleed_lo_db << " dB, 8kHz bleed=" << bleed_hi_db
            << " dB; relay & LEDs verified)\n";
}

void testWebHidWebSerialProtocol() {
  std::cout << "[6/6] WebHID/WebSerial binary CRC-16 protocol & corruption rejection...\n";
  hifidesk::DeviceController dev(192000);
  dev.tickMs(2500);

  // SET_BAND #2: Peaking 1000.0 Hz (10000), +4.50 dB (450), Q=1.500 (1500)
  std::vector<std::uint8_t> set_band_payload = {
      2, 1, 0,
      static_cast<std::uint8_t>(10000 & 0xFF), static_cast<std::uint8_t>(10000 >> 8),
      static_cast<std::uint8_t>(450 & 0xFF), static_cast<std::uint8_t>(450 >> 8),
      static_cast<std::uint8_t>(1500 & 0xFF), static_cast<std::uint8_t>(1500 >> 8),
  };
  auto tx = hifidesk::encodeFrame(hifidesk::CommandId::SetBand, set_band_payload);
  auto rx = hifidesk::handleProtocolFrame(tx, dev);
  hifidesk::ProtocolFrame resp{};
  expect(hifidesk::decodeFrame(rx, resp) && resp.cmd == hifidesk::CommandId::AckOk, "SET_BAND AckOk failed");
  expect(std::abs(dev.eq().band(2).freq_hz - 1000.0) < 0.01, "Band freq not applied");
  expect(std::abs(dev.eq().band(2).gain_db - 4.5) < 0.01, "Band gain not applied");

  // Flip 1 bit in frame -> must reject with AckError
  auto corrupted = tx;
  corrupted[6] ^= 0x04;
  auto err_rx = hifidesk::handleProtocolFrame(corrupted, dev);
  expect(hifidesk::decodeFrame(err_rx, resp) && resp.cmd == hifidesk::CommandId::AckError,
         "Corrupted CRC frame was not rejected");

  // SET_CROSSFEED + GET_STATUS round-trip
  auto cf_tx = hifidesk::encodeFrame(hifidesk::CommandId::SetCrossfeed, {2});
  auto cf_rx = hifidesk::handleProtocolFrame(cf_tx, dev);
  expect(hifidesk::decodeFrame(cf_rx, resp) && resp.cmd == hifidesk::CommandId::AckOk, "SET_CROSSFEED failed");

  auto st_tx = hifidesk::encodeFrame(hifidesk::CommandId::GetStatus, {});
  auto st_rx = hifidesk::handleProtocolFrame(st_tx, dev);
  expect(hifidesk::decodeFrame(st_rx, resp) && resp.cmd == hifidesk::CommandId::AckStatus, "GET_STATUS failed");
  expect(resp.payload.size() == 15, "GET_STATUS payload length mismatch");
  expect(resp.payload[7] == 2, "GET_STATUS crossfeed mode mismatch");

  std::cout << "      PASS (CRC-16/CCITT framing, bit-flip rejection, round-trip sync verified)\n";
}

}  // namespace

int main() {
  try {
    testAllFilterTopologiesAndSampleRates();
    testTenBandHarmanCascadeAccuracy();
    testAntiOverflowAndNanResilience();
    testLongRunHighQStability();
    testBs2bCrossfeedAndRelayStateMachine();
    testWebHidWebSerialProtocol();
    std::cout << "\nALL 6 FIRMWARE DSP & PROTOCOL TEST SUITES PASSED.\n";
    return 0;
  } catch (const std::exception& ex) {
    std::cerr << ex.what() << "\n";
    return 1;
  }
}
