#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <iostream>
#include <queue>
#include <string>
#include <unordered_map>
#include <vector>

#include "epd_ui.hpp"
#include "kbd_matrix.hpp"
#include "lora_sx1262.hpp"
#include "mesh_crypto.hpp"
#include "mesh_protocol.hpp"
#include "mesh_router.hpp"
#include "power_mgr.hpp"

using namespace meshdeck;

namespace {

int g_passed = 0;

#define CHECK(cond)                                                               \
  do {                                                                            \
    if (!(cond)) {                                                                \
      std::cerr << "FAIL at " << __FILE__ << ":" << __LINE__ << ": " #cond "\n";  \
      return 1;                                                                   \
    }                                                                             \
  } while (0)

std::array<uint8_t, 32> make_test_psk(uint8_t seed) {
  // Non-production deterministic test vector key
  std::array<uint8_t, 32> psk{};
  for (std::size_t i = 0; i < 32; ++i) {
    psk[i] = static_cast<uint8_t>((seed * 31U + i * 17U + 5U) & 0xffU);
  }
  return psk;
}

int test_nist_crypto_vectors() {
  // 1. NIST FIPS-180-4 SHA-256("abc")
  const char* abc = "abc";
  auto sha = crypto::Sha256::hash(reinterpret_cast<const uint8_t*>(abc), 3);
  std::string sha_hex = protocol::bytes_to_hex(sha.data(), sha.size());
  CHECK(sha_hex == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad");

  // 2. RFC 4231 HMAC-SHA256 Test Case 1: key = 20x 0x0b, data = "Hi There"
  uint8_t k1[20];
  std::memset(k1, 0x0b, sizeof(k1));
  const char* d1 = "Hi There";
  auto mac1 = crypto::hmac_sha256(k1, sizeof(k1), reinterpret_cast<const uint8_t*>(d1), 8);
  CHECK(protocol::bytes_to_hex(mac1.data(), mac1.size()) ==
        "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7");

  // 3. RFC 4231 HMAC-SHA256 Test Case 2: key = "Jefe", data = "what do ya want for nothing?"
  const char* k2 = "Jefe";
  const char* d2 = "what do ya want for nothing?";
  auto mac2 = crypto::hmac_sha256(
      reinterpret_cast<const uint8_t*>(k2), 4,
      reinterpret_cast<const uint8_t*>(d2), std::strlen(d2));
  CHECK(protocol::bytes_to_hex(mac2.data(), mac2.size()) ==
        "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843");

  // 4. NIST FIPS-197 Appendix C.3 AES-256 test vector
  std::array<uint8_t, 32> aes_key{};
  for (uint8_t i = 0; i < 32; ++i) aes_key[i] = i;
  uint8_t pt[16] = {0x00,0x11,0x22,0x33,0x44,0x55,0x66,0x77,0x88,0x99,0xaa,0xbb,0xcc,0xdd,0xee,0xff};
  uint8_t ct[16] = {0};
  crypto::aes256_encrypt_block(aes_key, pt, ct);
  CHECK(protocol::bytes_to_hex(ct, 16) == "8ea2b7ca516745bfeafc49904b496089");

  // 5. AES-256-CTR arbitrary multi-block roundtrip
  std::array<uint8_t, 16> iv = {1,2,3,4,5,6,7,8,9,10,11,12,0,0,0,1};
  std::string msg = "MeshDeck off-grid encrypted payload spanning multiple 16-byte AES-CTR blocks!";
  std::vector<uint8_t> enc(msg.size()), dec(msg.size());
  crypto::aes256_ctr_xcrypt(aes_key, iv, reinterpret_cast<const uint8_t*>(msg.data()), enc.data(), msg.size());
  CHECK(std::memcmp(enc.data(), msg.data(), msg.size()) != 0);
  crypto::aes256_ctr_xcrypt(aes_key, iv, enc.data(), dec.data(), msg.size());
  CHECK(std::string(dec.begin(), dec.end()) == msg);

  // 6. Sliding replay window
  crypto::ReplayWindow rw;
  CHECK(rw.accept(1));
  CHECK(!rw.accept(1));   // duplicate
  CHECK(rw.accept(5));
  CHECK(rw.accept(3));    // out-of-order within window
  CHECK(!rw.accept(3));   // duplicate out-of-order
  CHECK(rw.accept(100));  // jump ahead
  CHECK(!rw.accept(20));  // older than 64-packet window

  ++g_passed;
  std::cout << "[PASS] test_nist_crypto_vectors\n";
  return 0;
}

int test_frame_auth_and_tamper() {
  auto keys_a = crypto::derive_channel_keys(make_test_psk(1), "TRAIL");
  auto keys_b = crypto::derive_channel_keys(make_test_psk(2), "TRAIL");

  protocol::FrameHeader hdr{};
  hdr.msg_type = protocol::MsgType::Chat;
  hdr.origin_id = 0x1001;
  hdr.dest_id = protocol::kBroadcastId;
  hdr.msg_id = 42;
  hdr.hop_limit = 3;
  hdr.hop_start = 3;

  std::string text = "Camp 2 reached, all clear";
  auto wire = protocol::encode_frame(
      hdr, reinterpret_cast<const uint8_t*>(text.data()), text.size(), keys_a);
  CHECK(wire.has_value());
  CHECK(wire->size() == protocol::kHeaderSize + text.size() + crypto::kMacTagSize);

  // Decrementing hop_limit on relay MUST preserve HMAC validity
  auto relayed = *wire;
  CHECK(protocol::decrement_wire_hop_limit(relayed));
  auto dec = protocol::decode_and_verify_frame(relayed.data(), relayed.size(), keys_a);
  CHECK(dec.has_value());
  CHECK(dec->header.hop_limit == 2);
  CHECK(std::string(dec->plaintext.begin(), dec->plaintext.end()) == text);

  // Wrong channel key MUST fail
  CHECK(!protocol::decode_and_verify_frame(relayed.data(), relayed.size(), keys_b).has_value());

  // 1-bit tamper in ciphertext MUST fail
  auto tampered_ct = relayed;
  tampered_ct[protocol::kHeaderSize + 3] ^= 0x01;
  CHECK(!protocol::decode_and_verify_frame(tampered_ct.data(), tampered_ct.size(), keys_a).has_value());

  // 1-bit tamper in origin_id header MUST fail
  auto tampered_hdr = relayed;
  tampered_hdr[2] ^= 0x80;
  CHECK(!protocol::decode_and_verify_frame(tampered_hdr.data(), tampered_hdr.size(), keys_a).has_value());

  // Beacon payload roundtrip
  protocol::NodeBeacon b{};
  b.lat_e7 = 312304160;
  b.lon_e7 = 1214737010;
  b.alt_m = 420;
  b.battery_pct = 84;
  b.callsign = "RIDGE-07";
  auto bbytes = protocol::encode_beacon(b);
  auto bdec = protocol::decode_beacon(bbytes.data(), bbytes.size());
  CHECK(bdec.has_value());
  CHECK(bdec->lat_e7 == b.lat_e7 && bdec->lon_e7 == b.lon_e7 && bdec->alt_m == 420);
  CHECK(bdec->battery_pct == 84 && bdec->callsign == "RIDGE-07");

  ++g_passed;
  std::cout << "[PASS] test_frame_auth_and_tamper\n";
  return 0;
}

// Multi-node discrete-event radio simulator for real routing validation
struct SimEvent {
  uint64_t time_ms;
  std::size_t sender_idx;
  std::vector<uint8_t> wire;
  bool operator>(const SimEvent& o) const { return time_ms > o.time_ms; }
};

struct MeshSim {
  std::vector<router::MeshRouter> nodes;
  std::vector<std::vector<std::size_t>> adj;
  std::vector<std::vector<protocol::DecodedFrame>> inbox;
  uint32_t total_air_tx = 0;

  void add_link(std::size_t a, std::size_t b) {
    adj[a].push_back(b);
    adj[b].push_back(a);
  }

  void run_tx(std::size_t origin_idx, const std::vector<uint8_t>& wire, uint64_t start_ms = 1000) {
    std::priority_queue<SimEvent, std::vector<SimEvent>, std::greater<SimEvent>> pq;
    pq.push(SimEvent{start_ms, origin_idx, wire});
    while (!pq.empty()) {
      auto ev = pq.top();
      pq.pop();
      ++total_air_tx;
      for (std::size_t nb : adj[ev.sender_idx]) {
        auto res = nodes[nb].on_receive(ev.wire, -98, 4, ev.time_ms + 5);
        if (res.delivered_locally && res.local_frame.has_value()) {
          inbox[nb].push_back(*res.local_frame);
        }
        for (const auto& act : res.tx_actions) {
          pq.push(SimEvent{ev.time_ms + 5 + act.delay_ms, nb, act.wire_frame});
        }
      }
    }
  }
};

int test_multinode_mesh_routing() {
  auto keys = crypto::derive_channel_keys(make_test_psk(9), "EXPEDITION");
  auto other_keys = crypto::derive_channel_keys(make_test_psk(77), "EXPEDITION");

  // Scenario A: 5-node linear chain 0 - 1 - 2 - 3 - 4 (4 hops end-to-end)
  {
    MeshSim sim;
    sim.adj.resize(5);
    sim.inbox.resize(5);
    for (uint32_t i = 0; i < 5; ++i) {
      sim.nodes.emplace_back(0x2000 + i, keys, 4);
    }
    sim.add_link(0, 1); sim.add_link(1, 2); sim.add_link(2, 3); sim.add_link(3, 4);

    // 4-hop chat reaches node 4
    auto f4 = sim.nodes[0].create_chat_frame(protocol::kBroadcastId, "Hello Ridge 4", false, false, 1000);
    CHECK(f4.has_value());
    sim.run_tx(0, *f4, 1000);
    CHECK(sim.inbox[4].size() == 1);
    CHECK(sim.inbox[4][0].header.hop_limit == 1);  // 4 -> 3 -> 2 -> 1 at node 4 (3 relays)
    CHECK(std::string(sim.inbox[4][0].plaintext.begin(), sim.inbox[4][0].plaintext.end()) == "Hello Ridge 4");

    // With TTL=1, message reaches node 1 and 2 (1 relay), NOT node 3 or 4
    sim.nodes[0].set_default_hops(1);
    auto f1 = sim.nodes[0].create_chat_frame(protocol::kBroadcastId, "Short hop", false, false, 2000);
    sim.run_tx(0, *f1, 2000);
    CHECK(sim.inbox[2].size() == 2);
    CHECK(sim.inbox[3].size() == 1);  // unchanged
    CHECK(sim.inbox[4].size() == 1);  // unchanged

    // Unicast with ACK_REQ from node 0 -> node 3 (hops=4): node 3 delivers and sends encrypted ACK back to node 0
    sim.nodes[0].set_default_hops(4);
    auto fu = sim.nodes[0].create_chat_frame(0x2003, "Need water", false, true, 3000);
    sim.run_tx(0, *fu, 3000);
    CHECK(sim.inbox[3].size() == 2);
    CHECK(sim.inbox[0].size() == 1);
    CHECK(sim.inbox[0][0].header.msg_type == protocol::MsgType::Ack);
  }

  // Scenario B: 8-node cyclic mesh + rogue channel node (anti-storm & key isolation & beacon)
  {
    MeshSim sim;
    sim.adj.resize(8);
    sim.inbox.resize(8);
    for (uint32_t i = 0; i < 7; ++i) {
      sim.nodes.emplace_back(0x3000 + i, keys, 4);
    }
    sim.nodes.emplace_back(0x3007, other_keys, 4);  // Node 7 on different PSK

    // Ring + cross chords (high redundancy, would storm infinitely without dedup)
    for (std::size_t i = 0; i < 7; ++i) sim.add_link(i, (i + 1) % 7);
    sim.add_link(0, 3); sim.add_link(1, 5); sim.add_link(2, 6); sim.add_link(3, 7);

    // SOS emergency broadcast from node 0
    auto sos = sim.nodes[0].create_chat_frame(protocol::kBroadcastId, "SOS INJURY TRAIL-4", true, false, 5000);
    CHECK(sos.has_value());
    sim.run_tx(0, *sos, 5000);

    // Every authorized peer (1..6) receives SOS exactly ONCE; rogue node 7 receives 0
    for (std::size_t i = 1; i <= 6; ++i) {
      CHECK(sim.inbox[i].size() == 1);
      CHECK(sim.inbox[i][0].header.is_sos);
    }
    CHECK(sim.inbox[7].empty());
    CHECK(sim.nodes[7].stats().rx_auth_failed > 0);
    CHECK(sim.total_air_tx <= 7);  // At most 1 origin + 6 relays, zero broadcast storm

    // Node 4 broadcasts location beacon -> Node 0 populates neighbor table & prunes after timeout
    protocol::NodeBeacon b{399042000, 1164074000, 620, 77, 0, "SUMMIT-4"};
    auto bf = sim.nodes[4].create_beacon_frame(b, 6000);
    sim.run_tx(4, *bf, 6000);
    auto nbs = sim.nodes[0].neighbors();
    CHECK(nbs.size() == 1);
    CHECK(nbs[0].callsign == "SUMMIT-4" && nbs[0].battery_pct == 77);
    CHECK(sim.nodes[0].neighbors_json().find("SUMMIT-4") != std::string::npos);
    sim.nodes[0].prune_neighbors(700000, 600000);
    CHECK(sim.nodes[0].neighbors().empty());
  }

  ++g_passed;
  std::cout << "[PASS] test_multinode_mesh_routing\n";
  return 0;
}

int test_webserial_keyboard_epd_power() {
  // 1. WebSerial JSON config command roundtrip
  protocol::DeviceConfig cfg{};
  cfg.psk = make_test_psk(42);
  auto pong = protocol::handle_serial_command("{\"cmd\":\"PING\"}", cfg, "[]");
  CHECK(pong.find("\"PONG\"") != std::string::npos);

  std::string new_psk_hex = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";
  auto set_res = protocol::handle_serial_command(
      "{\"cmd\":\"SET_CONFIG\",\"callsign\":\"ALPHA-9\",\"region\":\"US915\",\"freq_hz\":906875000,\"sf\":10,\"tx_power_dbm\":20,\"psk_hex\":\"" +
          new_psk_hex + "\"}",
      cfg, "[]");
  CHECK(set_res.find("\"ok\":true") != std::string::npos);
  CHECK(cfg.callsign == "ALPHA-9" && cfg.region == "US915" && cfg.sf == 10);

  auto bad_res = protocol::handle_serial_command(
      "{\"cmd\":\"SET_CONFIG\",\"sf\":15}", cfg, "[]");
  CHECK(bad_res.find("\"ok\":false") != std::string::npos);

  std::string tx_text;
  bool tx_sos = false;
  auto send_res = protocol::handle_serial_command(
      "{\"cmd\":\"SEND_MSG\",\"text\":\"Check in\",\"sos\":true}", cfg, "[]", &tx_text, &tx_sos);
  CHECK(send_res.find("\"ok\":true") != std::string::npos);
  CHECK(tx_text == "Check in" && tx_sos);

  // 2. 35-key matrix keyboard debounce & modifiers (Q=0,0; SH=2,0; 123=3,1; OK=3,6)
  kbd::MatrixKeyboard kb(3);
  kbd::MatrixBitmap empty{};
  kbd::MatrixBitmap press_q{};
  press_q[0] = 1U << 0;  // 'q'
  CHECK(kb.scan(press_q).empty());  // tick 1 glitch
  CHECK(kb.scan(empty).empty());    // released early -> filtered!
  CHECK(kb.scan(press_q).empty());  // tick 1
  CHECK(kb.scan(press_q).empty());  // tick 2
  auto evs = kb.scan(press_q);      // tick 3 -> accepted
  CHECK(evs.size() == 1 && evs[0].ch == 'q');
  for (int i = 0; i < 3; ++i) kb.scan(empty);

  // Shift + 'q' -> 'Q'
  kbd::MatrixBitmap press_sh{};
  press_sh[2] = 1U << 0;
  for (int i = 0; i < 3; ++i) evs = kb.scan(press_sh);
  CHECK(kb.shift_active());
  for (int i = 0; i < 3; ++i) kb.scan(empty);
  for (int i = 0; i < 3; ++i) evs = kb.scan(press_q);
  CHECK(evs.size() == 1 && evs[0].ch == 'Q' && !kb.shift_active());
  for (int i = 0; i < 3; ++i) kb.scan(empty);

  // 123 + 'q' -> '1'
  kbd::MatrixBitmap press_num{};
  press_num[3] = 1U << 1;
  for (int i = 0; i < 3; ++i) kb.scan(press_num);
  for (int i = 0; i < 3; ++i) kb.scan(empty);
  for (int i = 0; i < 3; ++i) evs = kb.scan(press_q);
  CHECK(evs.size() == 1 && evs[0].ch == '1');

  // 3. E-Ink 2.13" partial refresh & periodic full refresh anti-ghosting
  epd::EpdChatUi ui(4);
  epd::DirtyRect dirty{};
  CHECK(ui.flush(&dirty) == epd::RefreshMode::Full);
  CHECK(ui.flush(&dirty) == epd::RefreshMode::None);
  for (int i = 0; i < 4; ++i) {
    ui.set_draft("HI " + std::to_string(i));
    auto mode = ui.flush(&dirty);
    CHECK(mode == epd::RefreshMode::Partial);
    CHECK(dirty.y0 >= 102);  // Only input bar dirtied!
  }
  ui.push_message({"RIDGE-07", "SOS", 1, true});
  CHECK(ui.flush(&dirty) == epd::RefreshMode::Full);  // Auto full refresh after 4 partials
  CHECK(ui.get_pixel(3, 22));  // Inverted SOS banner is black background

  // 4. SX1262 & Power Manager validation
  lora::RadioParams rp{869525000U, 9, 125, 5, 14, 16, true};
  CHECK(lora::validate_radio_params(rp, "EU868"));
  CHECK(!lora::validate_radio_params(rp, "ISM433"));
  double toa = lora::compute_time_on_air_ms(rp, 64);
  CHECK(toa > 200.0 && toa < 700.0);
  double sens = lora::estimate_rx_sensitivity_dbm(9, 125);
  CHECK(sens < -128.0 && sens > -133.0);

  CHECK(power::battery_mv_to_soc(4200) == 100);
  CHECK(power::battery_mv_to_soc(3780) == 52);
  CHECK(power::battery_mv_to_soc(3200) == 0);
  auto d_deep = power::evaluate_power_state(65000, 60, 120, 3850, false);
  CHECK(d_deep.target_state == power::PowerState::DeepSleep && d_deep.keep_lora_rx_duty);
  auto d_crit = power::evaluate_power_state(1000, 60, 120, 3200, false);
  CHECK(d_crit.target_state == power::PowerState::CriticalShutdown);
  double hrs = power::estimate_runtime_hours(3200.0, 0.03, 0.005);
  CHECK(hrs > 800.0);  // > 33 days standby/light-use on 3200mAh 18650

  ++g_passed;
  std::cout << "[PASS] test_webserial_keyboard_epd_power\n";
  return 0;
}

}  // namespace

int main() {
  if (test_nist_crypto_vectors() != 0) return 1;
  if (test_frame_auth_and_tamper() != 0) return 1;
  if (test_multinode_mesh_routing() != 0) return 1;
  if (test_webserial_keyboard_epd_power() != 0) return 1;
  std::cout << "ALL " << g_passed << " FIRMWARE TEST SUITES PASSED (0 failures)\n";
  return 0;
}
