#include "mesh_router.hpp"

#include <algorithm>
#include <sstream>

namespace meshdeck::router {

DedupCache::DedupCache(std::size_t capacity, uint64_t ttl_ms)
    : capacity_(capacity), ttl_ms_(ttl_ms) {}

void DedupCache::prune(uint64_t now_ms) {
  while (!queue_.empty() && queue_.front().expires_ms <= now_ms) {
    uint64_t k = queue_.front().key;
    queue_.pop_front();
    auto it = map_.find(k);
    if (it != map_.end() && it->second <= now_ms) {
      map_.erase(it);
    }
  }
}

bool DedupCache::seen_or_insert(uint32_t origin_id, uint32_t msg_id, uint64_t now_ms) {
  prune(now_ms);
  uint64_t key = make_key(origin_id, msg_id);
  auto it = map_.find(key);
  if (it != map_.end() && it->second > now_ms) {
    return true;
  }
  if (queue_.size() >= capacity_) {
    uint64_t oldest = queue_.front().key;
    queue_.pop_front();
    map_.erase(oldest);
  }
  uint64_t exp = now_ms + ttl_ms_;
  queue_.push_back(Entry{key, exp});
  map_[key] = exp;
  return false;
}

MeshRouter::MeshRouter(uint32_t self_id, const crypto::ChannelKeys& keys, uint8_t default_hops)
    : self_id_(self_id), keys_(keys), default_hops_(default_hops) {}

void MeshRouter::update_keys(const crypto::ChannelKeys& keys) {
  keys_ = keys;
  replay_windows_.clear();
}

std::optional<std::vector<uint8_t>> MeshRouter::create_chat_frame(
    uint32_t dest_id,
    const std::string& text,
    bool is_sos,
    bool ack_req,
    uint64_t now_ms) {
  protocol::FrameHeader hdr{};
  hdr.msg_type = is_sos ? protocol::MsgType::Sos : protocol::MsgType::Chat;
  hdr.is_sos = is_sos;
  hdr.ack_req = ack_req;
  hdr.origin_id = self_id_;
  hdr.dest_id = dest_id;
  hdr.msg_id = next_msg_id_++;
  hdr.hop_limit = is_sos ? std::max<uint8_t>(default_hops_, 5) : default_hops_;
  hdr.hop_start = hdr.hop_limit;

  auto wire = protocol::encode_frame(
      hdr,
      reinterpret_cast<const uint8_t*>(text.data()),
      text.size(),
      keys_);
  if (wire.has_value()) {
    dedup_.seen_or_insert(self_id_, hdr.msg_id, now_ms);
    ++stats_.tx_originated;
  }
  return wire;
}

std::optional<std::vector<uint8_t>> MeshRouter::create_beacon_frame(
    const protocol::NodeBeacon& beacon,
    uint64_t now_ms) {
  auto payload = protocol::encode_beacon(beacon);
  protocol::FrameHeader hdr{};
  hdr.msg_type = protocol::MsgType::Beacon;
  hdr.is_sos = false;
  hdr.ack_req = false;
  hdr.origin_id = self_id_;
  hdr.dest_id = protocol::kBroadcastId;
  hdr.msg_id = next_msg_id_++;
  hdr.hop_limit = default_hops_;
  hdr.hop_start = default_hops_;

  auto wire = protocol::encode_frame(hdr, payload.data(), payload.size(), keys_);
  if (wire.has_value()) {
    dedup_.seen_or_insert(self_id_, hdr.msg_id, now_ms);
    ++stats_.tx_originated;
  }
  return wire;
}

uint32_t MeshRouter::compute_relay_backoff_ms(int8_t snr_db, bool is_sos) const {
  if (is_sos) return 15;  // Immediate high-priority emergency relay
  // Edge nodes with weaker SNR get shorter backoff so farthest relays win channel contention
  int clamped = std::clamp<int>(snr_db, -15, 15);
  uint32_t base = static_cast<uint32_t>((clamped + 15) * 12);  // 0..360 ms
  uint32_t jitter = (self_id_ * 2654435761U) % 40U;
  return 40U + base + jitter;
}

RxOutcome MeshRouter::on_receive(
    const std::vector<uint8_t>& wire,
    int16_t rssi_dbm,
    int8_t snr_db,
    uint64_t now_ms) {
  RxOutcome out{};
  ++stats_.rx_total;

  auto hdr = protocol::parse_header(wire.data(), wire.size());
  if (!hdr.has_value()) {
    out.auth_failed = true;
    ++stats_.rx_auth_failed;
    return out;
  }

  // Drop own echoed packets or previously seen (origin, msg_id)
  if (hdr->origin_id == self_id_ || dedup_.seen_or_insert(hdr->origin_id, hdr->msg_id, now_ms)) {
    out.duplicate_dropped = true;
    ++stats_.rx_dedup_dropped;
    return out;
  }

  // Only decrypt/relay packets belonging to our channel hash + valid HMAC-SHA256
  auto decoded = protocol::decode_and_verify_frame(wire.data(), wire.size(), keys_);
  if (!decoded.has_value()) {
    out.auth_failed = true;
    ++stats_.rx_auth_failed;
    return out;
  }

  // Replay protection per origin node
  auto& rwin = replay_windows_[decoded->header.origin_id];
  if (!rwin.accept(decoded->header.msg_id)) {
    out.replay_rejected = true;
    ++stats_.rx_replay_dropped;
    return out;
  }

  // Deliver locally if broadcast or addressed to us
  bool for_us = (decoded->header.dest_id == protocol::kBroadcastId ||
                 decoded->header.dest_id == self_id_);
  if (for_us) {
    out.delivered_locally = true;
    out.local_frame = decoded;
    ++stats_.rx_delivered;

    if (decoded->header.msg_type == protocol::MsgType::Beacon) {
      auto b = protocol::decode_beacon(decoded->plaintext.data(), decoded->plaintext.size());
      if (b.has_value()) {
        NeighborInfo ni{};
        ni.node_id = decoded->header.origin_id;
        ni.callsign = b->callsign;
        ni.lat_e7 = b->lat_e7;
        ni.lon_e7 = b->lon_e7;
        ni.alt_m = b->alt_m;
        ni.battery_pct = b->battery_pct;
        ni.last_rssi = rssi_dbm;
        ni.last_snr = snr_db;
        ni.hops = static_cast<uint8_t>(
            decoded->header.hop_start >= decoded->header.hop_limit
                ? decoded->header.hop_start - decoded->header.hop_limit
                : 0);
        ni.last_seen_ms = now_ms;
        neighbors_[ni.node_id] = ni;
      }
    }

    // Generate encrypted ACK if requested for unicast frame
    if (decoded->header.ack_req && decoded->header.dest_id == self_id_ &&
        decoded->header.msg_type != protocol::MsgType::Ack) {
      protocol::FrameHeader ack_hdr{};
      ack_hdr.msg_type = protocol::MsgType::Ack;
      ack_hdr.origin_id = self_id_;
      ack_hdr.dest_id = decoded->header.origin_id;
      ack_hdr.msg_id = next_msg_id_++;
      ack_hdr.hop_limit = default_hops_;
      ack_hdr.hop_start = default_hops_;
      uint8_t ack_payload[4] = {
          static_cast<uint8_t>(decoded->header.msg_id & 0xffU),
          static_cast<uint8_t>((decoded->header.msg_id >> 8U) & 0xffU),
          static_cast<uint8_t>((decoded->header.msg_id >> 16U) & 0xffU),
          static_cast<uint8_t>((decoded->header.msg_id >> 24U) & 0xffU),
      };
      auto ack_wire = protocol::encode_frame(ack_hdr, ack_payload, 4, keys_);
      if (ack_wire.has_value()) {
        dedup_.seen_or_insert(self_id_, ack_hdr.msg_id, now_ms);
        out.tx_actions.push_back(TxAction{*ack_wire, 30, false});
      }
    }
  }

  // Managed flood relay: forward if hop_limit > 0 and not a unicast already terminated at us
  bool should_relay = (decoded->header.hop_limit > 0) &&
                      (decoded->header.dest_id != self_id_);
  if (should_relay) {
    std::vector<uint8_t> relay_wire = wire;
    if (protocol::decrement_wire_hop_limit(relay_wire)) {
      out.tx_actions.push_back(TxAction{
          std::move(relay_wire),
          compute_relay_backoff_ms(snr_db, decoded->header.is_sos),
          decoded->header.is_sos});
      ++stats_.rx_relayed;
    }
  }

  return out;
}

void MeshRouter::prune_neighbors(uint64_t now_ms, uint64_t max_age_ms) {
  for (auto it = neighbors_.begin(); it != neighbors_.end();) {
    if (now_ms > it->second.last_seen_ms && (now_ms - it->second.last_seen_ms) > max_age_ms) {
      it = neighbors_.erase(it);
    } else {
      ++it;
    }
  }
}

std::vector<NeighborInfo> MeshRouter::neighbors() const {
  std::vector<NeighborInfo> list;
  list.reserve(neighbors_.size());
  for (const auto& kv : neighbors_) list.push_back(kv.second);
  std::sort(list.begin(), list.end(), [](const NeighborInfo& a, const NeighborInfo& b) {
    return a.node_id < b.node_id;
  });
  return list;
}

std::string MeshRouter::neighbors_json() const {
  auto list = neighbors();
  std::ostringstream os;
  os << "[";
  for (std::size_t i = 0; i < list.size(); ++i) {
    const auto& n = list[i];
    if (i > 0) os << ",";
    os << "{\"node_id\":" << n.node_id
       << ",\"callsign\":\"" << n.callsign << "\""
       << ",\"lat\":" << (static_cast<double>(n.lat_e7) / 1e7)
       << ",\"lon\":" << (static_cast<double>(n.lon_e7) / 1e7)
       << ",\"alt_m\":" << n.alt_m
       << ",\"battery_pct\":" << static_cast<int>(n.battery_pct)
       << ",\"rssi\":" << n.last_rssi
       << ",\"snr\":" << static_cast<int>(n.last_snr)
       << ",\"hops\":" << static_cast<int>(n.hops)
       << "}";
  }
  os << "]";
  return os.str();
}

}  // namespace meshdeck::router
