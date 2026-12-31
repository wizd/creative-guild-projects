#pragma once

#include <cstddef>
#include <cstdint>
#include <deque>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

#include "mesh_crypto.hpp"
#include "mesh_protocol.hpp"

namespace meshdeck::router {

struct NeighborInfo {
  uint32_t node_id = 0;
  std::string callsign;
  int32_t lat_e7 = 0;
  int32_t lon_e7 = 0;
  int16_t alt_m = 0;
  uint8_t battery_pct = 0;
  int16_t last_rssi = -120;
  int8_t last_snr = -20;
  uint8_t hops = 0;
  uint64_t last_seen_ms = 0;
};

struct TxAction {
  std::vector<uint8_t> wire_frame;
  uint32_t delay_ms = 0;
  bool high_priority = false;
};

struct RxOutcome {
  bool duplicate_dropped = false;
  bool auth_failed = false;
  bool replay_rejected = false;
  bool delivered_locally = false;
  std::optional<protocol::DecodedFrame> local_frame;
  std::vector<TxAction> tx_actions;  // relay and/or ACK frames
};

struct RouterStats {
  uint32_t rx_total = 0;
  uint32_t rx_delivered = 0;
  uint32_t rx_relayed = 0;
  uint32_t rx_dedup_dropped = 0;
  uint32_t rx_auth_failed = 0;
  uint32_t rx_replay_dropped = 0;
  uint32_t tx_originated = 0;
};

class DedupCache {
 public:
  explicit DedupCache(std::size_t capacity = 128, uint64_t ttl_ms = 120000);
  bool seen_or_insert(uint32_t origin_id, uint32_t msg_id, uint64_t now_ms);
  std::size_t size() const { return queue_.size(); }

 private:
  struct Entry {
    uint64_t key = 0;
    uint64_t expires_ms = 0;
  };
  static uint64_t make_key(uint32_t origin_id, uint32_t msg_id) {
    return (static_cast<uint64_t>(origin_id) << 32U) | msg_id;
  }
  void prune(uint64_t now_ms);

  std::size_t capacity_;
  uint64_t ttl_ms_;
  std::deque<Entry> queue_;
  std::unordered_map<uint64_t, uint64_t> map_;
};

class MeshRouter {
 public:
  MeshRouter(uint32_t self_id, const crypto::ChannelKeys& keys, uint8_t default_hops = 3);

  void update_keys(const crypto::ChannelKeys& keys);
  void set_default_hops(uint8_t hops) { default_hops_ = hops; }
  uint32_t self_id() const { return self_id_; }

  // Originate encrypted frames
  std::optional<std::vector<uint8_t>> create_chat_frame(
      uint32_t dest_id,
      const std::string& text,
      bool is_sos,
      bool ack_req,
      uint64_t now_ms);

  std::optional<std::vector<uint8_t>> create_beacon_frame(
      const protocol::NodeBeacon& beacon,
      uint64_t now_ms);

  // Process received raw LoRa frame
  RxOutcome on_receive(
      const std::vector<uint8_t>& wire,
      int16_t rssi_dbm,
      int8_t snr_db,
      uint64_t now_ms);

  // Prune stale neighbors and serialize neighbor list for WebSerial
  void prune_neighbors(uint64_t now_ms, uint64_t max_age_ms = 600000);
  std::vector<NeighborInfo> neighbors() const;
  std::string neighbors_json() const;
  const RouterStats& stats() const { return stats_; }

 private:
  uint32_t compute_relay_backoff_ms(int8_t snr_db, bool is_sos) const;

  uint32_t self_id_;
  crypto::ChannelKeys keys_;
  uint8_t default_hops_;
  uint32_t next_msg_id_ = 1;
  DedupCache dedup_;
  std::unordered_map<uint32_t, crypto::ReplayWindow> replay_windows_;
  std::unordered_map<uint32_t, NeighborInfo> neighbors_;
  RouterStats stats_{};
};

}  // namespace meshdeck::router
