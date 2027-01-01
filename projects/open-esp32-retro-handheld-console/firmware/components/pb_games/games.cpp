#include "games.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <queue>

namespace pb {

namespace {
constexpr std::array<uint8_t, 8> kDefaultShip = {
    0x18, 0x3C, 0x3C, 0x7E, 0xFF, 0xDB, 0x81, 0x24};
constexpr std::array<uint8_t, 8> kDefaultEnemy = {
    0x42, 0x24, 0x7E, 0xDB, 0xFF, 0x7E, 0x24, 0x42};
constexpr std::array<uint8_t, 8> kDefaultHero = {
    0x3C, 0x42, 0x5A, 0x42, 0x3C, 0x7E, 0x3C, 0x24};
constexpr std::array<uint8_t, 8> kDefaultSlime = {
    0x00, 0x3C, 0x7E, 0xDB, 0xFF, 0xFF, 0x7E, 0x00};
constexpr std::array<uint8_t, 8> kDefaultNote = {
    0x18, 0x3C, 0x7E, 0xFF, 0xFF, 0x7E, 0x3C, 0x18};
}  // namespace

// ============================================================================
// Chiptune Synthesizer (22050 Hz PCM16)
// ============================================================================
void ChiptuneSynth::trigger(uint16_t freq_hz, uint16_t duration_ms, uint8_t waveform) {
    freq_hz_ = freq_hz;
    waveform_ = waveform;
    remaining_samples_ = (static_cast<uint32_t>(duration_ms) * 22050u) / 1000u;
    phase_acc_ = 0;
}

void ChiptuneSynth::renderSamples(int16_t* out_pcm, size_t count, uint8_t volume_0_100) {
    if (!out_pcm || count == 0) return;
    const int32_t amp = (static_cast<int32_t>(std::min<uint8_t>(volume_0_100, 100)) * 12000) / 100;
    const uint32_t phase_step =
        freq_hz_ ? static_cast<uint32_t>((static_cast<uint64_t>(freq_hz_) << 32) / 22050u) : 0u;

    for (size_t i = 0; i < count; ++i) {
        if (remaining_samples_ == 0 || freq_hz_ == 0) {
            out_pcm[i] = 0;
            continue;
        }
        int32_t sample = 0;
        if (waveform_ == 0) {
            sample = (phase_acc_ & 0x80000000u) ? amp : -amp;
        } else if (waveform_ == 1) {
            int32_t tri = static_cast<int32_t>((phase_acc_ >> 17) & 0x7FFFu);
            if (phase_acc_ & 0x80000000u) tri = 32767 - tri;
            sample = ((tri - 16384) * amp) / 16384;
        } else {
            uint32_t bit = ((lfsr_ >> 0) ^ (lfsr_ >> 2) ^ (lfsr_ >> 3) ^ (lfsr_ >> 5)) & 1u;
            lfsr_ = (lfsr_ >> 1) | (bit << 15);
            sample = (lfsr_ & 1u) ? (amp / 2) : -(amp / 2);
        }
        phase_acc_ += phase_step;
        --remaining_samples_;
        out_pcm[i] = static_cast<int16_t>(std::clamp<int32_t>(sample, -32767, 32767));
    }
}

// ============================================================================
// Game 1: Starline Barrage
// ============================================================================
StarlineBarrage::StarlineBarrage() : player_sprite_(kDefaultShip) {
    reset();
}

uint32_t StarlineBarrage::rngNext() {
    uint32_t x = rng_;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    rng_ = x;
    return x;
}

void StarlineBarrage::reset(uint32_t seed) {
    rng_ = seed ? seed : 0x1337u;
    px_ = 160.0f;
    py_ = 200.0f;
    lives_ = 3;
    score_ = 0;
    wave_ = 1;
    combo_ = 0;
    fire_cd_ = 0;
    dash_cd_ = 0;
    invuln_frames_ = 30;
    tick_ = 0;
    for (auto& e : p_bullets_) e.active = false;
    for (auto& e : e_bullets_) e.active = false;
    for (auto& e : enemies_) e.active = false;
    spawnWave();
}

void StarlineBarrage::spawnWave() {
    const int count = std::min(10, 4 + wave_);
    for (int i = 0; i < count; ++i) {
        auto& e = enemies_[static_cast<size_t>(i)];
        e.active = true;
        e.x = 40.0f + static_cast<float>(i % 5) * 60.0f;
        e.y = 32.0f + static_cast<float>(i / 5) * 32.0f;
        e.vx = ((i % 2 == 0) ? 1.1f : -1.1f) * (1.0f + 0.1f * wave_);
        e.vy = 0.0f;
        e.hp = (wave_ % 3 == 0 && i == 0) ? (8 + wave_ * 2) : (2 + wave_ / 2);
        e.kind = (wave_ % 3 == 0 && i == 0) ? 1u : 0u;
        e.timer = static_cast<uint16_t>(20 + (i * 11) % 45);
    }
}

int StarlineBarrage::activeEnemyCount() const {
    int c = 0;
    for (const auto& e : enemies_) {
        if (e.active) ++c;
    }
    return c;
}

void StarlineBarrage::update(const InputState& in, ChiptuneSynth* synth) {
    if (lives_ <= 0) {
        if (in.isJustPressed(BTN_START) || in.isJustPressed(BTN_A)) reset(rng_ ^ 0x5A5Au);
        return;
    }
    ++tick_;
    if (fire_cd_ > 0) --fire_cd_;
    if (dash_cd_ > 0) --dash_cd_;
    if (invuln_frames_ > 0) --invuln_frames_;

    const float speed = (in.isJustPressed(BTN_B) && dash_cd_ == 0) ? 14.0f : 3.2f;
    if (speed > 10.0f) {
        dash_cd_ = 45;
        invuln_frames_ = 14;
        if (synth) synth->trigger(740, 60, 1);
    }
    if (in.isHeld(BTN_LEFT)) px_ -= speed;
    if (in.isHeld(BTN_RIGHT)) px_ += speed;
    if (in.isHeld(BTN_UP)) py_ -= speed;
    if (in.isHeld(BTN_DOWN)) py_ += speed;
    px_ = std::clamp(px_, 12.0f, static_cast<float>(LCD_WIDTH - 28));
    py_ = std::clamp(py_, 40.0f, static_cast<float>(LCD_HEIGHT - 24));

    if ((in.isHeld(BTN_A) || in.isHeld(BTN_X)) && fire_cd_ == 0) {
        for (auto& b : p_bullets_) {
            if (!b.active) {
                b.active = true;
                b.x = px_ + 7.0f;
                b.y = py_ - 4.0f;
                b.vx = 0.0f;
                b.vy = -7.5f;
                fire_cd_ = 7;
                if (synth) synth->trigger(880, 30, 0);
                break;
            }
        }
    }

    for (auto& b : p_bullets_) {
        if (!b.active) continue;
        b.x += b.vx;
        b.y += b.vy;
        if (b.y < -8.0f) b.active = false;
    }

    int alive_enemies = 0;
    for (auto& e : enemies_) {
        if (!e.active) continue;
        ++alive_enemies;
        e.x += e.vx;
        if (e.x < 16.0f || e.x > LCD_WIDTH - 32.0f) e.vx = -e.vx;
        if (e.timer > 0) {
            --e.timer;
        } else {
            e.timer = static_cast<uint16_t>(e.kind ? 32 : 55);
            int shots = e.kind ? 3 : 1;
            for (int s = 0; s < shots; ++s) {
                for (auto& eb : e_bullets_) {
                    if (!eb.active) {
                        eb.active = true;
                        eb.x = e.x + 8.0f;
                        eb.y = e.y + 14.0f;
                        float dx = (px_ + 8.0f) - eb.x;
                        float dy = (py_ + 8.0f) - eb.y;
                        float mag = std::max(1.0f, std::sqrt(dx * dx + dy * dy));
                        float spread = static_cast<float>(s - shots / 2) * 0.45f;
                        eb.vx = (dx / mag) * 2.2f + spread;
                        eb.vy = std::max(1.4f, (dy / mag) * 2.2f);
                        break;
                    }
                }
            }
        }
        // Check hit by player bullets
        for (auto& b : p_bullets_) {
            if (!b.active) continue;
            if (std::fabs(b.x - (e.x + 8.0f)) < 11.0f && std::fabs(b.y - (e.y + 8.0f)) < 11.0f) {
                b.active = false;
                --e.hp;
                if (e.hp <= 0) {
                    e.active = false;
                    ++combo_;
                    score_ += static_cast<uint32_t>((e.kind ? 500 : 100) + combo_ * 15);
                    if (synth) synth->trigger(220, 80, 2);
                    break;
                }
            }
        }
    }

    for (auto& eb : e_bullets_) {
        if (!eb.active) continue;
        eb.x += eb.vx;
        eb.y += eb.vy;
        if (eb.x < -8 || eb.x > LCD_WIDTH + 8 || eb.y < -8 || eb.y > LCD_HEIGHT + 8) {
            eb.active = false;
            continue;
        }
        const float dist = std::hypot(eb.x - (px_ + 8.0f), eb.y - (py_ + 8.0f));
        if (dist < 7.0f && invuln_frames_ == 0) {
            eb.active = false;
            --lives_;
            combo_ = 0;
            invuln_frames_ = 60;
            if (synth) synth->trigger(110, 140, 2);
        } else if (dist < 16.0f && dist >= 7.0f) {
            score_ += 5;  // graze bonus
        }
    }

    if (alive_enemies == 0) {
        ++wave_;
        spawnWave();
    }
}

void StarlineBarrage::render(Framebuffer& fb) const {
    fb.clear(colors::BG_DARK);
    // Parallax starfield
    for (int i = 0; i < 28; ++i) {
        int sx = (i * 53 + 17) % LCD_WIDTH;
        int sy = static_cast<int>((i * 29 + tick_ * (1 + (i & 1))) % LCD_HEIGHT);
        fb.putPixel(sx, sy, (i & 1) ? colors::LAVENDER : colors::SLATE);
    }
    for (const auto& e : enemies_) {
        if (!e.active) continue;
        fb.blitSprite8x8(static_cast<int>(e.x), static_cast<int>(e.y), kDefaultEnemy.data(),
                         e.kind ? colors::GOLD : colors::MAGENTA, 2);
    }
    for (const auto& b : p_bullets_) {
        if (b.active) fb.fillRect(static_cast<int>(b.x), static_cast<int>(b.y), 3, 7, colors::MINT);
    }
    for (const auto& eb : e_bullets_) {
        if (eb.active) fb.fillRect(static_cast<int>(eb.x) - 2, static_cast<int>(eb.y) - 2, 5, 5, colors::PERSIMMON);
    }
    if (invuln_frames_ == 0 || ((invuln_frames_ / 4) & 1)) {
        fb.blitSprite8x8(static_cast<int>(px_), static_cast<int>(py_), player_sprite_.data(), colors::CYAN, 2);
    }
    char hud[48];
    std::snprintf(hud, sizeof(hud), "SCR:%u W:%d HP:%d", score_, wave_, lives_);
    fb.drawText(6, 6, hud, colors::CREAM, 1);
    if (lives_ <= 0) {
        fb.drawText(90, 110, "GAME OVER", colors::PERSIMMON, 2);
    }
}

// ============================================================================
// Game 2: Crypt of 8-Bit
// ============================================================================
CryptOf8Bit::CryptOf8Bit() : hero_sprite_(kDefaultHero) {
    reset();
}

uint32_t CryptOf8Bit::rngNext() {
    uint32_t x = rng_;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    rng_ = x;
    return x;
}

void CryptOf8Bit::reset(uint32_t seed) {
    rng_ = seed ? seed : 0x8B17u;
    floor_ = 1;
    hp_ = 6;
    gold_ = 0;
    has_key_ = false;
    turn_count_ = 0;
    slash_timer_ = 0;
    move_cd_ = 0;
    generateFloor(1);
}

CryptOf8Bit::Tile CryptOf8Bit::tileAt(int x, int y) const {
    if (x < 0 || x >= MAP_W || y < 0 || y >= MAP_H) return TILE_WALL;
    return static_cast<Tile>(map_[y][x]);
}

bool CryptOf8Bit::isReachable(int tx, int ty) const {
    if (tx < 0 || tx >= MAP_W || ty < 0 || ty >= MAP_H) return false;
    bool vis[MAP_H][MAP_W]{};
    std::queue<std::pair<int, int>> q;
    q.push({px_, py_});
    vis[py_][px_] = true;
    constexpr int dx[4] = {1, -1, 0, 0};
    constexpr int dy[4] = {0, 0, 1, -1};
    while (!q.empty()) {
        auto [cx, cy] = q.front();
        q.pop();
        if (cx == tx && cy == ty) return true;
        for (int d = 0; d < 4; ++d) {
            int nx = cx + dx[d], ny = cy + dy[d];
            if (nx < 0 || nx >= MAP_W || ny < 0 || ny >= MAP_H || vis[ny][nx]) continue;
            if (map_[ny][nx] != TILE_WALL) {
                vis[ny][nx] = true;
                q.push({nx, ny});
            }
        }
    }
    return false;
}

void CryptOf8Bit::generateFloor(int floor_num) {
    floor_ = floor_num;
    has_key_ = false;
    std::memset(seen_, 0, sizeof(seen_));
    for (int y = 0; y < MAP_H; ++y) {
        for (int x = 0; x < MAP_W; ++x) {
            bool border = (x == 0 || y == 0 || x == MAP_W - 1 || y == MAP_H - 1);
            map_[y][x] = border ? TILE_WALL : TILE_FLOOR;
        }
    }
    // Carve deterministic interior pillars while keeping corridors connected
    for (int y = 2; y < MAP_H - 2; y += 2) {
        for (int x = 2; x < MAP_W - 2; x += 2) {
            if ((rngNext() & 3u) != 0) map_[y][x] = TILE_WALL;
        }
    }
    px_ = 1;
    py_ = 1;
    map_[1][1] = TILE_FLOOR;
    map_[MAP_H - 2][2] = TILE_KEY;
    map_[2][MAP_W - 3] = TILE_DOOR;
    map_[2][MAP_W - 2] = TILE_STAIRS;
    map_[1][MAP_W - 2] = TILE_WALL;
    map_[3][MAP_W - 2] = TILE_WALL;
    map_[MAP_H - 3][MAP_W - 3] = TILE_CHEST;

    for (size_t i = 0; i < mobs_.size(); ++i) {
        mobs_[i].alive = (i < static_cast<size_t>(std::min(5, 2 + floor_num)));
        mobs_[i].x = 4 + static_cast<int>(i * 2) % (MAP_W - 6);
        mobs_[i].y = 3 + static_cast<int>(i * 3) % (MAP_H - 5);
        map_[mobs_[i].y][mobs_[i].x] = TILE_FLOOR;
        mobs_[i].hp = 2 + floor_num / 2;
        mobs_[i].kind = static_cast<uint8_t>(i & 1u);
    }
}

void CryptOf8Bit::stepMobs(ChiptuneSynth* synth) {
    for (auto& m : mobs_) {
        if (!m.alive) continue;
        int ddx = (px_ > m.x) ? 1 : ((px_ < m.x) ? -1 : 0);
        int ddy = (py_ > m.y) ? 1 : ((py_ < m.y) ? -1 : 0);
        if (std::abs(px_ - m.x) + std::abs(py_ - m.y) == 1) {
            --hp_;
            if (synth) synth->trigger(140, 80, 2);
            continue;
        }
        int nx = m.x + ((turn_count_ & 1u) ? ddx : 0);
        int ny = m.y + ((turn_count_ & 1u) ? 0 : ddy);
        if (map_[ny][nx] == TILE_FLOOR && !(nx == px_ && ny == py_)) {
            m.x = nx;
            m.y = ny;
        }
    }
}

void CryptOf8Bit::update(const InputState& in, ChiptuneSynth* synth) {
    if (hp_ <= 0) {
        if (in.isJustPressed(BTN_START) || in.isJustPressed(BTN_A)) reset(rng_ ^ 0x1234u);
        return;
    }
    if (slash_timer_ > 0) --slash_timer_;
    if (move_cd_ > 0) --move_cd_;

    // Sword slash attack in facing direction
    if (in.isJustPressed(BTN_A)) {
        slash_timer_ = 10;
        const int tx = px_ + dir_x_;
        const int ty = py_ + dir_y_;
        if (synth) synth->trigger(520, 40, 0);
        for (auto& m : mobs_) {
            if (m.alive && m.x == tx && m.y == ty) {
                --m.hp;
                if (m.hp <= 0) {
                    m.alive = false;
                    gold_ += 25;
                    if (synth) synth->trigger(660, 70, 1);
                }
            }
        }
    }

    int dx = 0, dy = 0;
    if (move_cd_ == 0) {
        if (in.isRepeated(BTN_UP)) dy = -1;
        else if (in.isRepeated(BTN_DOWN)) dy = 1;
        else if (in.isRepeated(BTN_LEFT)) dx = -1;
        else if (in.isRepeated(BTN_RIGHT)) dx = 1;
    }

    if (dx != 0 || dy != 0) {
        dir_x_ = dx;
        dir_y_ = dy;
        const int nx = px_ + dx;
        const int ny = py_ + dy;
        bool blocked = (tileAt(nx, ny) == TILE_WALL);
        if (tileAt(nx, ny) == TILE_DOOR) {
            if (has_key_) {
                map_[ny][nx] = TILE_FLOOR;
                if (synth) synth->trigger(880, 90, 1);
            } else {
                blocked = true;
            }
        }
        for (const auto& m : mobs_) {
            if (m.alive && m.x == nx && m.y == ny) blocked = true;
        }
        if (!blocked) {
            px_ = nx;
            py_ = ny;
            move_cd_ = 6;
            ++turn_count_;
            if (map_[py_][px_] == TILE_KEY) {
                has_key_ = true;
                map_[py_][px_] = TILE_FLOOR;
                if (synth) synth->trigger(1046, 100, 1);
            } else if (map_[py_][px_] == TILE_CHEST) {
                gold_ += 50;
                map_[py_][px_] = TILE_FLOOR;
                if (synth) synth->trigger(988, 90, 0);
            } else if (map_[py_][px_] == TILE_STAIRS) {
                gold_ += 100;
                generateFloor(floor_ + 1);
                if (synth) synth->trigger(1318, 120, 1);
                return;
            }
            stepMobs(synth);
        }
    }

    // Update torchlight fog-of-war (radius 4)
    for (int y = 0; y < MAP_H; ++y) {
        for (int x = 0; x < MAP_W; ++x) {
            if (std::abs(x - px_) + std::abs(y - py_) <= 4) seen_[y][x] = true;
        }
    }
}

void CryptOf8Bit::render(Framebuffer& fb) const {
    fb.clear(colors::BG_DARK);
    constexpr int T = 16;
    constexpr int OX = (LCD_WIDTH - MAP_W * T) / 2;
    constexpr int OY = 28;
    for (int y = 0; y < MAP_H; ++y) {
        for (int x = 0; x < MAP_W; ++x) {
            if (!seen_[y][x]) continue;
            uint16_t c = colors::BG_DARK;
            switch (map_[y][x]) {
                case TILE_WALL: c = colors::INDIGO; break;
                case TILE_FLOOR: c = colors::SLATE; break;
                case TILE_KEY: c = colors::GOLD; break;
                case TILE_DOOR: c = colors::PERSIMMON; break;
                case TILE_STAIRS: c = colors::MINT; break;
                case TILE_CHEST: c = colors::CYAN; break;
                default: break;
            }
            fb.fillRect(OX + x * T, OY + y * T, T - 1, T - 1, c);
        }
    }
    for (const auto& m : mobs_) {
        if (m.alive && seen_[m.y][m.x]) {
            fb.blitSprite8x8(OX + m.x * T, OY + m.y * T, kDefaultSlime.data(),
                             m.kind ? colors::CREAM : colors::GREEN, 2);
        }
    }
    fb.blitSprite8x8(OX + px_ * T, OY + py_ * T, hero_sprite_.data(), colors::PERSIMMON, 2);
    if (slash_timer_ > 0) {
        fb.fillRect(OX + (px_ + dir_x_) * T + 3, OY + (py_ + dir_y_) * T + 3, 10, 10, colors::GOLD);
    }
    char hud[48];
    std::snprintf(hud, sizeof(hud), "F:%d HP:%d G:%d %s", floor_, hp_, gold_, has_key_ ? "KEY" : "---");
    fb.drawText(6, 6, hud, colors::CREAM, 1);
}

// ============================================================================
// Game 3: Neon Pulse
// ============================================================================
NeonPulse::NeonPulse() : note_sprite_(kDefaultNote) {
    reset();
}

void NeonPulse::reset() {
    song_ms_ = 0;
    score_ = 0;
    combo_ = 0;
    max_combo_ = 0;
    fever_ = 0;
    last_grade_ = NONE;
    grade_flash_ = 0;
    lane_flash_.fill(0);
    buildChart();
}

void NeonPulse::buildChart() {
    notes_.clear();
    // 100% original 128 BPM (468.75 ms/beat) 4-lane synthwave pattern (32 notes)
    constexpr uint16_t kScale[8] = {262, 294, 330, 392, 440, 523, 587, 659};
    constexpr uint8_t kLanes[16] = {0, 1, 2, 3, 2, 1, 0, 3, 1, 2, 3, 0, 0, 2, 1, 3};
    for (int i = 0; i < 32; ++i) {
        Note n;
        n.target_ms = static_cast<uint32_t>(1000 + i * 450);
        n.lane = kLanes[i % 16];
        n.freq_hz = kScale[(i * 3 + n.lane) % 8];
        n.judged = false;
        notes_.push_back(n);
    }
}

void NeonPulse::update(const InputState& in, uint32_t dt_ms, ChiptuneSynth* synth) {
    song_ms_ += dt_ms;
    if (grade_flash_ > 0) --grade_flash_;
    for (auto& f : lane_flash_) {
        if (f > 0) --f;
    }

    const bool lane_hit[4] = {
        in.isJustPressed(BTN_LEFT) || in.isJustPressed(BTN_Y),
        in.isJustPressed(BTN_DOWN) || in.isJustPressed(BTN_B),
        in.isJustPressed(BTN_UP) || in.isJustPressed(BTN_X),
        in.isJustPressed(BTN_RIGHT) || in.isJustPressed(BTN_A),
    };

    for (uint8_t lane = 0; lane < 4; ++lane) {
        if (!lane_hit[lane]) continue;
        lane_flash_[lane] = 8;
        // Find closest unjudged note in this lane within 130 ms window
        Note* best = nullptr;
        uint32_t best_err = 9999;
        for (auto& n : notes_) {
            if (n.judged || n.lane != lane) continue;
            uint32_t err = (song_ms_ > n.target_ms) ? (song_ms_ - n.target_ms) : (n.target_ms - song_ms_);
            if (err <= 130 && err < best_err) {
                best_err = err;
                best = &n;
            }
        }
        if (best) {
            best->judged = true;
            const int mult = (fever_ >= 100) ? 2 : 1;
            if (best_err <= 35) {
                last_grade_ = PERFECT;
                score_ += static_cast<uint32_t>(300 * mult);
                fever_ = std::min(100, fever_ + 15);
            } else if (best_err <= 75) {
                last_grade_ = GREAT;
                score_ += static_cast<uint32_t>(150 * mult);
                fever_ = std::min(100, fever_ + 8);
            } else {
                last_grade_ = GOOD;
                score_ += static_cast<uint32_t>(75 * mult);
            }
            ++combo_;
            max_combo_ = std::max(max_combo_, combo_);
            grade_flash_ = 20;
            if (synth) synth->trigger(best->freq_hz, 90, 0);
        }
    }

    // Auto-miss notes that passed beyond +135 ms
    for (auto& n : notes_) {
        if (!n.judged && song_ms_ > n.target_ms + 135) {
            n.judged = true;
            combo_ = 0;
            fever_ = std::max(0, fever_ - 15);
            last_grade_ = MISS;
            grade_flash_ = 20;
        }
    }
}

void NeonPulse::render(Framebuffer& fb) const {
    fb.clear(colors::BG_DARK);
    constexpr int LANE_W = 54;
    constexpr int START_X = (LCD_WIDTH - LANE_W * 4) / 2;
    constexpr int HIT_Y = 196;
    const uint16_t lane_col[4] = {colors::CYAN, colors::LAVENDER, colors::MINT, colors::PERSIMMON};

    for (int l = 0; l < 4; ++l) {
        int lx = START_X + l * LANE_W;
        fb.drawRect(lx, 24, LANE_W - 4, HIT_Y - 12, colors::INDIGO);
        fb.fillRect(lx + 2, HIT_Y, LANE_W - 8, 8, lane_flash_[l] ? colors::CREAM : lane_col[l]);
    }
    for (const auto& n : notes_) {
        if (n.judged) continue;
        int32_t dt = static_cast<int32_t>(n.target_ms) - static_cast<int32_t>(song_ms_);
        if (dt < -140 || dt > 1200) continue;
        int ny = HIT_Y - (dt * 165) / 1200;
        int nx = START_X + n.lane * LANE_W + 17;
        fb.blitSprite8x8(nx, ny - 8, note_sprite_.data(), lane_col[n.lane], 2);
    }
    char hud[48];
    std::snprintf(hud, sizeof(hud), "SCR:%u CMB:%d FVR:%d", score_, combo_, fever_);
    fb.drawText(6, 6, hud, colors::CREAM, 1);
    if (grade_flash_ > 0) {
        const char* txt = (last_grade_ == PERFECT) ? "PERFECT!" :
                          (last_grade_ == GREAT) ? "GREAT" :
                          (last_grade_ == GOOD) ? "GOOD" : "MISS";
        fb.drawText(118, 110, txt, (last_grade_ == MISS) ? colors::RED : colors::GOLD, 2);
    }
}

}  // namespace pb
