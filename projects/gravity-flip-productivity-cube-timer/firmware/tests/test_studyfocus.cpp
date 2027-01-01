#include "core/orientation.hpp"
#include "core/protocol.hpp"
#include "core/session_store.hpp"
#include "core/timer_fsm.hpp"

#include <cmath>
#include <iostream>
#include <string>
#include <vector>

using namespace studyfocus;

namespace {

int g_passed = 0;
int g_failed = 0;

void check(bool cond, const char* expr, int line) {
    if (cond) {
        ++g_passed;
    } else {
        ++g_failed;
        std::cerr << "[FAIL] line " << line << ": " << expr << "\n";
    }
}

#define EXPECT_TRUE(x) check(static_cast<bool>(x), #x, __LINE__)
#define EXPECT_EQ(a, b) check((a) == (b), #a " == " #b, __LINE__)

void testGravityClassificationAndRotation() {
    OrientationConfig cfg{};
    bool shock = false;

    // 1. Canonical 6 faces
    EXPECT_EQ(classifyGravityVector({0.0f, 1.0f, 0.0f}, cfg, &shock), CubeFace::PosY);
    EXPECT_TRUE(!shock);
    EXPECT_EQ(classifyGravityVector({1.0f, 0.0f, 0.0f}, cfg, &shock), CubeFace::PosX);
    EXPECT_EQ(classifyGravityVector({0.0f, -1.0f, 0.0f}, cfg, &shock), CubeFace::NegY);
    EXPECT_EQ(classifyGravityVector({-1.0f, 0.0f, 0.0f}, cfg, &shock), CubeFace::NegX);
    EXPECT_EQ(classifyGravityVector({0.0f, 0.0f, 1.0f}, cfg, &shock), CubeFace::PosZ);
    EXPECT_EQ(classifyGravityVector({0.0f, 0.0f, -1.0f}, cfg, &shock), CubeFace::NegZ);

    // 2. Slightly tilted (~15 deg) noisy sensor vectors still classify accurately
    const float c15 = std::cos(15.0f * 3.14159265f / 180.0f);
    const float s15 = std::sin(15.0f * 3.14159265f / 180.0f);
    EXPECT_EQ(classifyGravityVector({s15, c15, 0.05f}, cfg, &shock), CubeFace::PosY);
    EXPECT_EQ(classifyGravityVector({-c15, 0.05f, s15}, cfg, &shock), CubeFace::NegX);

    // 3. Ambiguous 45-degree edge tilt must be rejected (deadzone anti-jitter)
    EXPECT_EQ(classifyGravityVector({0.707f, 0.707f, 0.0f}, cfg, &shock), CubeFace::Unknown);
    EXPECT_TRUE(!shock);

    // 4. Free-fall (<0.75g) and desk impact shock (>1.25g) rejected
    EXPECT_EQ(classifyGravityVector({0.0f, 0.2f, 0.0f}, cfg, &shock), CubeFace::Unknown);
    EXPECT_TRUE(shock);
    EXPECT_EQ(classifyGravityVector({0.0f, 1.8f, 0.0f}, cfg, &shock), CubeFace::Unknown);
    EXPECT_TRUE(shock);

    // 5. Automatic 0/90/180/270-degree screen rotation mapping
    EXPECT_EQ(displayRotationForFace(CubeFace::PosY), 0);
    EXPECT_EQ(displayRotationForFace(CubeFace::PosX), 270);
    EXPECT_EQ(displayRotationForFace(CubeFace::NegY), 180);
    EXPECT_EQ(displayRotationForFace(CubeFace::NegX), 90);
    EXPECT_EQ(displayRotationForFace(CubeFace::PosZ), 0);
    EXPECT_EQ(displayRotationForFace(CubeFace::NegZ), 0);
}

void test400msStabilityLock() {
    OrientationTracker tracker{};

    // Hold +Y for 399ms -> MUST NOT lock yet
    auto u0 = tracker.update({0.0f, 1.0f, 0.0f}, 1000);
    EXPECT_TRUE(!u0.face_changed);
    EXPECT_EQ(u0.locked_face, CubeFace::Unknown);

    auto u1 = tracker.update({0.0f, 0.98f, 0.1f}, 1399);
    EXPECT_TRUE(!u1.face_changed);
    EXPECT_TRUE(u1.lock_progress > 0.95f && u1.lock_progress < 1.0f);

    // At 1400ms (400ms elapsed) -> LOCKS!
    auto u2 = tracker.update({0.0f, 1.0f, 0.0f}, 1400);
    EXPECT_TRUE(u2.face_changed);
    EXPECT_EQ(u2.locked_face, CubeFace::PosY);
    EXPECT_EQ(u2.display_rotation_deg, 0);

    // Brief bump/tilt to -X for 250ms then impact shock resets debounce timer
    auto u3 = tracker.update({-1.0f, 0.0f, 0.0f}, 2000);
    EXPECT_TRUE(!u3.face_changed);
    auto u4 = tracker.update({-1.0f, 0.0f, 0.0f}, 2250);
    EXPECT_TRUE(!u4.face_changed);
    auto u_shock = tracker.update({-2.4f, 0.0f, 0.0f}, 2300);
    EXPECT_TRUE(u_shock.shock_rejected);
    EXPECT_EQ(u_shock.locked_face, CubeFace::PosY);  // Still PosY!

    // Fresh 400ms stability on -X locks and rotates screen to 90 degrees
    tracker.update({-1.0f, 0.0f, 0.0f}, 2400);
    auto u5 = tracker.update({-1.0f, 0.0f, 0.0f}, 2799);
    EXPECT_TRUE(!u5.face_changed);
    auto u6 = tracker.update({-1.0f, 0.0f, 0.0f}, 2800);
    EXPECT_TRUE(u6.face_changed);
    EXPECT_EQ(u6.locked_face, CubeFace::NegX);
    EXPECT_EQ(u6.display_rotation_deg, 90);
}

void testTimerFsmAndFaceDownPause() {
    TimerConfig cfg{};
    cfg.face_minutes = {5, 10, 15, 25, 45, 60};
    cfg.alert_mode = AlertMode::SilentHaptic;
    cfg.face_down_pause_enabled = true;
    cfg.alert_duration_ms = 5000;
    cfg.idle_sleep_timeout_ms = 60000;

    FocusTimerFsm fsm(cfg);
    std::vector<CompletedSessionEvent> logged;
    fsm.setSessionCallback([&](const CompletedSessionEvent& ev) { logged.push_back(ev); });

    // Flip to -X (25 min)
    auto a1 = fsm.onFaceLocked(CubeFace::NegX, 1000, 1700000000);
    EXPECT_EQ(fsm.state(), TimerState::Running);
    EXPECT_EQ(fsm.plannedMinutes(), 25);
    EXPECT_EQ(fsm.remainingMs(), 25u * 60u * 1000u);
    EXPECT_TRUE(a1.haptic_pulse);
    EXPECT_TRUE(a1.display_on);

    // Tick 10 seconds
    fsm.tick(11000, 1700000010);
    EXPECT_EQ(fsm.remainingMs(), 25u * 60u * 1000u - 10000u);

    // Flip face-down (-Z) -> PAUSED, screen off, remaining preserved
    auto a_pause = fsm.onFaceLocked(CubeFace::NegZ, 12000, 1700000011);
    EXPECT_EQ(fsm.state(), TimerState::Paused);
    EXPECT_TRUE(!a_pause.display_on);
    EXPECT_EQ(a_pause.haptic_effect_id, 10);

    // While paused, ticking does NOT consume remaining time
    const uint32_t rem_before = fsm.remainingMs();
    fsm.tick(32000, 1700000031);
    EXPECT_EQ(fsm.remainingMs(), rem_before);

    // Flip back to -X -> RESUMES from exact remaining time
    auto a_resume = fsm.onFaceLocked(CubeFace::NegX, 33000, 1700000032);
    EXPECT_EQ(fsm.state(), TimerState::Running);
    EXPECT_TRUE(a_resume.display_on);
    EXPECT_EQ(fsm.remainingMs(), rem_before);

    // Run until completion
    auto a_done = fsm.tick(33000 + rem_before, 1700001532);
    EXPECT_EQ(fsm.state(), TimerState::Alerting);
    EXPECT_EQ(fsm.remainingMs(), 0u);
    EXPECT_TRUE(a_done.haptic_pulse);
    EXPECT_TRUE(!a_done.buzzer_active);  // SilentHaptic mode -> library-safe!
    EXPECT_EQ(logged.size(), 1u);
    EXPECT_TRUE(logged[0].completed);
    EXPECT_EQ(logged[0].planned_minutes, 25);

    // After alert_duration_ms (5000ms), returns to Idle
    fsm.tick(33000 + rem_before + 5000, 1700001537);
    EXPECT_EQ(fsm.state(), TimerState::Idle);

    // Test SoftBuzzer mode + hardware mute override
    fsm.setAlertMode(AlertMode::SoftBuzzer);
    fsm.setHardwareMuteSwitch(false);
    fsm.setFaceMinutes({1, 2, 3, 5, 10, 15});
    fsm.onFaceLocked(CubeFace::PosY, 2000000, 1700002000);
    auto a_buzz = fsm.tick(2060000, 1700002060);
    EXPECT_TRUE(a_buzz.buzzer_active);
    EXPECT_EQ(a_buzz.buzzer_freq_hz, 4000);

    // Hardware mute switch suppresses buzzer even in SoftBuzzer mode
    fsm.setHardwareMuteSwitch(true);
    auto a_muted = fsm.tick(2061000, 1700002061);
    EXPECT_TRUE(!a_muted.buzzer_active);
    EXPECT_TRUE(a_muted.haptic_pulse);

    // LED Flash mode emits emerald RGB alert
    fsm.setAlertMode(AlertMode::LedFlash);
    auto a_led = fsm.tick(2062000, 1700002062);
    EXPECT_TRUE(a_led.led_flash);
    EXPECT_EQ(a_led.led_rgb, 0x10B981u);

    // Idle sleep timeout
    fsm.onButtonPress(2063000);
    EXPECT_EQ(fsm.state(), TimerState::Idle);
    fsm.tick(2063000 + 60000, 1700002123);
    EXPECT_EQ(fsm.state(), TimerState::Sleep);
    // Flip wakes from sleep and starts face 60 (now 15m) from idle
    fsm.onFaceLocked(CubeFace::NegZ, 2130000, 1700002130);
    EXPECT_EQ(fsm.state(), TimerState::Running);
    EXPECT_EQ(fsm.plannedMinutes(), 15);
}

void testSessionStore200RingBufferAndFlashCrc() {
    SessionStore store;
    EXPECT_EQ(store.count(), 0u);

    // Write 235 sessions to test wrap-around beyond 200 capacity
    for (uint32_t i = 0; i < 235; ++i) {
        SessionRecord r{};
        r.end_epoch_sec = 1730000000ull + i * 3600ull;
        r.elapsed_seconds = 1500;
        r.planned_minutes = 25;
        r.face_index = static_cast<uint8_t>(i % 6);
        r.completed = 1;
        store.append(r);
    }

    EXPECT_EQ(store.count(), kMaxStoredSessions);
    EXPECT_EQ(store.totalWritten(), 235u);

    const auto list = store.listChronological();
    EXPECT_EQ(list.size(), 200u);
    // Oldest retained entry should be index 35 (235 - 200)
    EXPECT_EQ(list.front().end_epoch_sec, 1730000000ull + 35ull * 3600ull);
    EXPECT_EQ(list.back().end_epoch_sec, 1730000000ull + 234ull * 3600ull);

    // Serialize to 4KB Flash sector and reload cleanly
    auto flash_img = store.serializeToFlash();
    SessionStore restored;
    EXPECT_TRUE(restored.loadFromFlash(flash_img.data(), flash_img.size()));
    EXPECT_EQ(restored.count(), 200u);
    EXPECT_EQ(restored.totalWritten(), 235u);
    EXPECT_EQ(restored.listChronological().front().end_epoch_sec, list.front().end_epoch_sec);

    // Bit-flip corruption must be caught by CRC32
    flash_img[100] ^= 0x01u;
    SessionStore corrupted;
    EXPECT_TRUE(!corrupted.loadFromFlash(flash_img.data(), flash_img.size()));

    // JSON export includes capacity=200 and count=200
    const std::string json = restored.toJson();
    EXPECT_TRUE(json.find("\"capacity\":200") != std::string::npos);
    EXPECT_TRUE(json.find("\"count\":200") != std::string::npos);
}

void testUsbProtocolCommands() {
    FocusTimerFsm fsm;
    SessionStore store;

    EXPECT_TRUE(handleProtocolCommand("PING", fsm, store).find("\"device\":\"StudyFocus-Flip\"") != std::string::npos);

    const auto set_resp = handleProtocolCommand("SET_FACES 1,2,3,5,10,15", fsm, store);
    EXPECT_TRUE(set_resp.find("[1,2,3,5,10,15]") != std::string::npos);
    EXPECT_EQ(fsm.config().face_minutes[0], 1);
    EXPECT_EQ(fsm.config().face_minutes[5], 15);

    const auto bad_resp = handleProtocolCommand("SET_FACES 1,2,999,5,10,15", fsm, store);
    EXPECT_TRUE(bad_resp.find("\"ok\":false") != std::string::npos);

    const auto mode_resp = handleProtocolCommand("SET_MODE 2", fsm, store);
    EXPECT_TRUE(mode_resp.find("\"alertMode\":2") != std::string::npos);

    const auto pause_resp = handleProtocolCommand("SET_FACEDOWN_PAUSE 0", fsm, store);
    EXPECT_TRUE(pause_resp.find("\"faceDownPause\":false") != std::string::npos);

    const auto status_resp = handleProtocolCommand("GET_STATUS", fsm, store);
    EXPECT_TRUE(status_resp.find("\"state\":\"IDLE\"") != std::string::npos);
}

}  // namespace

int main() {
    testGravityClassificationAndRotation();
    test400msStabilityLock();
    testTimerFsmAndFaceDownPause();
    testSessionStore200RingBufferAndFlashCrc();
    testUsbProtocolCommands();

    std::cout << "StudyFocus Firmware Unit Tests: " << g_passed << " passed, " << g_failed << " failed.\n";
    return (g_failed == 0) ? 0 : 1;
}
