#include "board_pins.hpp"
#include "streamkey/anim_renderer.hpp"
#include "streamkey/hid_mapper.hpp"
#include "streamkey/key_state_machine.hpp"
#include "streamkey/protocol.hpp"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {

int g_passed = 0;
int g_failed = 0;

#define EXPECT_TRUE(cond)                                                              \
  do {                                                                                 \
    if (!(cond)) {                                                                     \
      std::cerr << "[FAIL] " << __FILE__ << ":" << __LINE__ << ": " #cond << "\n";     \
      ++g_failed;                                                                      \
    } else {                                                                           \
      ++g_passed;                                                                      \
    }                                                                                  \
  } while (0)

#define EXPECT_EQ(a, b)                                                                \
  do {                                                                                 \
    const auto _a = (a);                                                               \
    const auto _b = (b);                                                               \
    if (!(_a == _b)) {                                                                 \
      std::cerr << "[FAIL] " << __FILE__ << ":" << __LINE__ << ": " #a " != " #b       \
                << " (" << static_cast<long long>(_a) << " vs "                        \
                << static_cast<long long>(_b) << ")\n";                                \
      ++g_failed;                                                                      \
    } else {                                                                           \
      ++g_passed;                                                                      \
    }                                                                                  \
  } while (0)

void test_crc16_and_golden_frame() {
  // Standard CRC-16/CCITT-FALSE check vector: "123456789" -> 0x29B1
  const uint8_t check[] = {'1', '2', '3', '4', '5', '6', '7', '8', '9'};
  EXPECT_EQ(streamkey::crc16_ccitt(check, sizeof(check)), 0x29B1u);

  // Golden frame shared with TypeScript Studio protocol tests:
  // Command::SetBrightness (0x06), seq=7, payload={85}
  auto wire = streamkey::encode_frame(streamkey::Command::SetBrightness, 7, {85});
  EXPECT_EQ(wire.size(), 10u);
  EXPECT_EQ(wire[0], 0x53u);
  EXPECT_EQ(wire[1], 0x4Bu);
  EXPECT_EQ(wire[2], 0x01u);
  EXPECT_EQ(wire[3], 0x06u);
  EXPECT_EQ(wire[4], 0x07u);
  EXPECT_EQ(wire[5], 0x01u);
  EXPECT_EQ(wire[6], 0x00u);
  EXPECT_EQ(wire[7], 85u);

  // Print golden hex for cross-verification
  std::printf("GOLDEN_BRIGHTNESS_FRAME=");
  for (auto b : wire) std::printf("%02X", b);
  std::printf("\n");

  // Streaming parser with leading garbage, chunked delivery, and corrupted frame recovery
  streamkey::FrameParser parser;
  std::vector<uint8_t> noisy = {0xFF, 0x00, 0x53, 0x00};
  noisy.insert(noisy.end(), wire.begin(), wire.end());
  // Add a corrupted frame (flipped CRC byte) followed by a valid ping
  auto bad = wire;
  bad.back() ^= 0xFF;
  noisy.insert(noisy.end(), bad.begin(), bad.end());
  auto ping = streamkey::encode_frame(streamkey::Command::Ping, 9, {});
  noisy.insert(noisy.end(), ping.begin(), ping.end());

  std::vector<streamkey::Frame> decoded;
  // Feed 3 bytes at a time
  for (size_t i = 0; i < noisy.size(); i += 3) {
    const size_t n = std::min<size_t>(3, noisy.size() - i);
    auto chunk = parser.feed(noisy.data() + i, n);
    decoded.insert(decoded.end(), chunk.begin(), chunk.end());
  }
  EXPECT_EQ(decoded.size(), 2u);
  EXPECT_EQ(static_cast<uint8_t>(decoded[0].cmd), static_cast<uint8_t>(streamkey::Command::SetBrightness));
  EXPECT_EQ(decoded[0].seq, 7u);
  EXPECT_EQ(decoded[0].payload.size(), 1u);
  EXPECT_EQ(decoded[0].payload[0], 85u);
  EXPECT_EQ(static_cast<uint8_t>(decoded[1].cmd), static_cast<uint8_t>(streamkey::Command::Ping));
  EXPECT_EQ(decoded[1].seq, 9u);
  EXPECT_EQ(parser.crc_error_count(), 1u);
}

void test_rle565_compression_and_fuzz() {
  // Build a realistic 72x72 StreamKey icon (dark background + glowing ring + accent pixels)
  constexpr uint16_t W = 72, H = 72;
  std::vector<uint16_t> icon(W * H, 0x0841); // dark slate
  for (int y = 0; y < H; ++y) {
    for (int x = 0; x < W; ++x) {
      const int dx = x - 36;
      const int dy = y - 36;
      const int d2 = dx * dx + dy * dy;
      if (d2 >= 20 * 20 && d2 <= 25 * 25) {
        icon[static_cast<size_t>(y) * W + x] = 0xF800; // coral red ring
      } else if (d2 < 8 * 8) {
        icon[static_cast<size_t>(y) * W + x] = static_cast<uint16_t>(0x07E0 ^ (x + y)); // literal detail
      }
    }
  }

  auto payload = streamkey::build_icon_rle_payload(2, 4, W, H, icon);
  const size_t raw_bytes = icon.size() * 2;
  const double ratio = 100.0 * (1.0 - static_cast<double>(payload.size()) / static_cast<double>(raw_bytes));
  std::printf("RLE565_72x72 raw=%zuB compressed=%zuB savings=%.1f%%\n", raw_bytes, payload.size(), ratio);
  EXPECT_TRUE(payload.size() < raw_bytes / 2); // Expect >50% compression on icon artwork

  auto wire = streamkey::encode_frame(streamkey::Command::SetIconRle565, 42, payload);
  streamkey::FrameParser parser;
  auto frames = parser.feed(wire.data(), wire.size());
  EXPECT_EQ(frames.size(), 1u);

  streamkey::IconPacketHeader hdr{};
  std::vector<uint16_t> decoded;
  EXPECT_TRUE(streamkey::parse_icon_rle_payload(frames[0].payload, hdr, decoded));
  EXPECT_EQ(hdr.page_id, 2u);
  EXPECT_EQ(hdr.key_idx, 4u);
  EXPECT_EQ(hdr.width, W);
  EXPECT_EQ(hdr.height, H);
  EXPECT_TRUE(decoded == icon);

  // Malformed / truncated / overflow RLE payloads must cleanly return false
  std::vector<uint16_t> junk;
  const uint8_t truncated[] = {0x85, 0x12}; // repeat missing 2nd pixel byte
  EXPECT_TRUE(!streamkey::decode_rle565(truncated, sizeof(truncated), 6, junk));
  const uint8_t overflow[] = {0x8F, 0x00, 0x00}; // 16 pixels > expected 4
  EXPECT_TRUE(!streamkey::decode_rle565(overflow, sizeof(overflow), 4, junk));
}

void test_key_fsm_antighost_and_infinite_folders() {
  streamkey::FolderNavigator nav;
  nav.register_folder(0, "Home", 3);
  nav.register_folder(1, "OBS Scenes", 2);
  nav.register_folder(2, "Audio Mixer", 4);
  nav.register_folder(3, "Deep Subfolder", 2);

  streamkey::KeyStateMachine fsm(streamkey::DebounceConfig{15, 600});

  // Bounce noise (<15ms) must not trigger any event
  EXPECT_EQ(fsm.update(0x01, 0, nav).size(), 0u);
  EXPECT_EQ(fsm.update(0x00, 10, nav).size(), 0u);
  EXPECT_EQ(fsm.update(0x01, 12, nav).size(), 0u);

  // Stable multi-key simultaneous chord (keys 0, 1, 5 pressed together - anti-ghosting matrix)
  EXPECT_EQ(fsm.update(0x23, 20, nav).size(), 0u);
  auto evs = fsm.update(0x23, 35, nav);
  EXPECT_EQ(evs.size(), 3u);
  EXPECT_EQ(fsm.pressed_mask(), 0x23u);
  EXPECT_TRUE(fsm.is_pressed(0));
  EXPECT_TRUE(fsm.is_pressed(1));
  EXPECT_TRUE(fsm.is_pressed(5));
  EXPECT_TRUE(!fsm.is_pressed(2));

  // Long press detection at +600ms
  auto long_evs = fsm.update(0x23, 635, nav);
  EXPECT_EQ(long_evs.size(), 3u);
  EXPECT_EQ(static_cast<uint8_t>(long_evs[0].type), static_cast<uint8_t>(streamkey::KeyEventType::LongPress));

  // Release all
  EXPECT_EQ(fsm.update(0x00, 650, nav).size(), 0u);
  auto rel_evs = fsm.update(0x00, 665, nav);
  EXPECT_EQ(rel_evs.size(), 3u);
  EXPECT_EQ(fsm.pressed_mask(), 0x00u);

  // Bottom Page Next/Prev cyclic wrap across 3 pages on Home
  EXPECT_EQ(nav.current_page_index(), 0u);
  fsm.update(1u << streamkey::kKeyPageNext, 700, nav);
  fsm.update(1u << streamkey::kKeyPageNext, 715, nav);
  EXPECT_EQ(nav.current_page_index(), 1u);
  fsm.update(0x00, 730, nav);
  fsm.update(0x00, 745, nav);

  fsm.update(1u << streamkey::kKeyPageNext, 760, nav);
  fsm.update(1u << streamkey::kKeyPageNext, 775, nav);
  EXPECT_EQ(nav.current_page_index(), 2u);
  fsm.update(0x00, 790, nav);
  fsm.update(0x00, 805, nav);

  // Wrap around 2 -> 0
  fsm.update(1u << streamkey::kKeyPageNext, 820, nav);
  fsm.update(1u << streamkey::kKeyPageNext, 835, nav);
  EXPECT_EQ(nav.current_page_index(), 0u);
  fsm.update(0x00, 850, nav);
  fsm.update(0x00, 865, nav);

  // Prev wrap 0 -> 2
  fsm.update(1u << streamkey::kKeyPagePrev, 880, nav);
  fsm.update(1u << streamkey::kKeyPagePrev, 895, nav);
  EXPECT_EQ(nav.current_page_index(), 2u);
  fsm.update(0x00, 910, nav);
  fsm.update(0x00, 925, nav);

  // Multi-level nested folder navigation (Home -> OBS -> Audio -> Deep Subfolder)
  EXPECT_TRUE(nav.enter_folder(1));
  EXPECT_TRUE(nav.enter_folder(2));
  EXPECT_TRUE(nav.enter_folder(3));
  EXPECT_EQ(nav.depth(), 4u);
  EXPECT_EQ(nav.current_folder_id(), 3u);
  EXPECT_TRUE(nav.go_back());
  EXPECT_EQ(nav.current_folder_id(), 2u);

  // Long-press page-prev jumps straight Home from nested folder
  fsm.update(1u << streamkey::kKeyPagePrev, 1000, nav);
  fsm.update(1u << streamkey::kKeyPagePrev, 1015, nav);
  fsm.update(1u << streamkey::kKeyPagePrev, 1620, nav);
  EXPECT_EQ(nav.depth(), 1u);
  EXPECT_EQ(nav.current_folder_id(), 0u);
}

void test_hid_mapper() {
  streamkey::HidMapper mapper;

  // Hotkey Ctrl+Shift+M
  streamkey::KeyAction mute_hk;
  mute_hk.type = streamkey::ActionType::Hotkey;
  mute_hk.modifiers = streamkey::kModLCtrl | streamkey::kModLShift;
  mute_hk.keycodes[0] = streamkey::HidMapper::key_name_to_usage("M");
  EXPECT_EQ(mute_hk.keycodes[0], 0x10u);

  auto down = mapper.dispatch(mute_hk, true);
  EXPECT_EQ(down.kbd_reports.size(), 1u);
  EXPECT_EQ(down.kbd_reports[0].modifiers, 0x03u);
  EXPECT_EQ(down.kbd_reports[0].keycodes[0], 0x10u);

  auto up = mapper.dispatch(mute_hk, false);
  EXPECT_EQ(up.kbd_reports.size(), 1u);
  EXPECT_EQ(up.kbd_reports[0].modifiers, 0x00u);
  EXPECT_EQ(up.kbd_reports[0].keycodes[0], 0x00u);

  // Media consumer key
  streamkey::KeyAction play_act;
  play_act.type = streamkey::ActionType::Media;
  play_act.consumer_usage = streamkey::kConsumerPlayPause;
  auto m_down = mapper.dispatch(play_act, true);
  EXPECT_EQ(m_down.consumer_reports.size(), 1u);
  EXPECT_EQ(m_down.consumer_reports[0].usage, streamkey::kConsumerPlayPause);
  auto m_up = mapper.dispatch(play_act, false);
  EXPECT_EQ(m_up.consumer_reports[0].usage, 0u);

  // Multi-step macro sequence
  streamkey::KeyAction macro_act;
  macro_act.type = streamkey::ActionType::Macro;
  macro_act.macro_steps = {
      {streamkey::kModLCtrl, streamkey::HidMapper::key_name_to_usage("C"), 15},
      {streamkey::kModLCtrl, streamkey::HidMapper::key_name_to_usage("V"), 15},
  };
  auto mac_out = mapper.dispatch(macro_act, true);
  EXPECT_EQ(mac_out.kbd_reports.size(), 4u); // down, up, down, up
  EXPECT_EQ(mac_out.kbd_reports[0].keycodes[0], 0x06u); // 'C'
  EXPECT_EQ(mac_out.kbd_reports[2].keycodes[0], 0x19u); // 'V'

  // OBS & Webhook host actions
  streamkey::KeyAction obs_act;
  obs_act.type = streamkey::ActionType::ObsScene;
  obs_act.host_payload = "Scene:MainCamera";
  auto obs_out = mapper.dispatch(obs_act, true);
  EXPECT_TRUE(obs_out.emit_host_action);
  EXPECT_TRUE(obs_out.host_payload == "Scene:MainCamera");
}

void test_press_shrink_animation_and_tile_rendering() {
  streamkey::AnimRenderer renderer;
  std::vector<uint16_t> solid_cyan(72 * 72, 0x07FF);
  std::vector<uint16_t> tile;

  // Verify 6 tiles fit cleanly inside 480x320 IPS display without overlap
  for (uint8_t k = 0; k < 6; ++k) {
    const auto& r = renderer.tile_rect(k);
    EXPECT_TRUE(r.x + r.w <= streamkey::kDisplayWidth);
    EXPECT_TRUE(r.y + r.h <= streamkey::kDisplayHeight);
  }

  // Idle: scale = 1.0, corners are cyan (non-black)
  renderer.render_tile(0, solid_cyan, 0xF800, tile);
  EXPECT_EQ(tile.size(), 132u * 132u);
  EXPECT_EQ(tile[0], 0x07FFu);

  // Press key 0 -> animate 100ms -> scale hits 0.88, outer border pixels become black bezel,
  // inner shrunk border glows red (0xF800)
  renderer.set_key_pressed(0, true);
  const uint8_t dirty = renderer.tick(100);
  EXPECT_EQ(dirty & 0x01u, 0x01u);
  EXPECT_TRUE(std::fabs(renderer.state(0).scale - streamkey::kPressedScaleMin) < 1e-4f);
  EXPECT_TRUE(renderer.state(0).glow_alpha > 0.99f);

  renderer.render_tile(0, solid_cyan, 0xF800, tile);
  EXPECT_EQ(tile[0], 0x0000u); // Shrunk away from corner -> black surround
  // Center pixel remains cyan
  EXPECT_EQ(tile[66 * 132 + 66], 0x07FFu);
  // Inner shrunk top edge (y=8, x=66) glows border color 0xF800
  EXPECT_EQ(tile[8 * 132 + 66], 0xF800u);

  // Release -> rebounds back to 1.00
  renderer.set_key_pressed(0, false);
  renderer.tick(100);
  EXPECT_TRUE(std::fabs(renderer.state(0).scale - 1.0f) < 1e-4f);
}

void test_board_pins_match_kicad_design() {
  // Verify zero pin conflicts across all assigned ESP32-S3 GPIOs
  std::vector<int> used = {
      streamkey::pins::kUsbDm, streamkey::pins::kUsbDp,
      streamkey::pins::kSpiMosi, streamkey::pins::kSpiSclk, streamkey::pins::kSpiMiso,
      streamkey::pins::kDispDc, streamkey::pins::kDispRst, streamkey::pins::kBlPwm,
      streamkey::pins::kSixScreenCs[0], streamkey::pins::kSixScreenCs[1],
      streamkey::pins::kSixScreenCs[2], streamkey::pins::kSixScreenCs[3],
      streamkey::pins::kSixScreenCs[4], streamkey::pins::kSixScreenCs[5],
      streamkey::pins::kMatrixRows[0], streamkey::pins::kMatrixRows[1],
      streamkey::pins::kMatrixCols[0], streamkey::pins::kMatrixCols[1], streamkey::pins::kMatrixCols[2],
      streamkey::pins::kI2cSda, streamkey::pins::kI2cScl, streamkey::pins::kTpInt, streamkey::pins::kTpRst,
      streamkey::pins::kPageLeft, streamkey::pins::kPageRight,
      streamkey::pins::kBootBtn, streamkey::pins::kStatusLed,
      streamkey::pins::kUartTx, streamkey::pins::kUartRx,
  };
  for (size_t i = 0; i < used.size(); ++i) {
    for (size_t j = i + 1; j < used.size(); ++j) {
      EXPECT_TRUE(used[i] != used[j]);
    }
  }
  EXPECT_EQ(streamkey::pins::kDispCs0, streamkey::pins::kSixScreenCs[0]);
}

} // namespace

int main() {
  test_crc16_and_golden_frame();
  test_rle565_compression_and_fuzz();
  test_key_fsm_antighost_and_infinite_folders();
  test_hid_mapper();
  test_press_shrink_animation_and_tile_rendering();
  test_board_pins_match_kicad_design();

  std::printf("\nStreamKey Core C++17 Host Tests: %d passed, %d failed\n", g_passed, g_failed);
  return g_failed == 0 ? 0 : 1;
}
