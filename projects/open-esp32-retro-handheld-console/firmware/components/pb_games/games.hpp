#pragma once

#include <array>
#include <cstdint>
#include <vector>

#include "../pb_core/framebuffer.hpp"
#include "../pb_core/input.hpp"

namespace pb {

struct SoundEvent {
    uint16_t freq_hz = 0;
    uint16_t duration_ms = 0;
    uint8_t waveform = 0;  // 0=square, 1=triangle, 2=noise
};

class ChiptuneSynth {
  public:
    void trigger(uint16_t freq_hz, uint16_t duration_ms, uint8_t waveform = 0);
    // Render mono/stereo-interleaved 16-bit PCM samples at 22050 Hz
    void renderSamples(int16_t* out_pcm, size_t count, uint8_t volume_0_100 = 80);
    bool active() const { return remaining_samples_ > 0; }

  private:
    uint16_t freq_hz_ = 0;
    uint8_t waveform_ = 0;
    uint32_t remaining_samples_ = 0;
    uint32_t phase_acc_ = 0;
    uint32_t lfsr_ = 0xACE1u;
};

// ============================================================================
// Game 1: Starline Barrage (星际弹幕) — 100% Original MIT Space Bullet-Hell
// ============================================================================
class StarlineBarrage {
  public:
    struct Entity {
        float x = 0, y = 0, vx = 0, vy = 0;
        int hp = 0;
        uint8_t kind = 0;
        uint16_t timer = 0;
        bool active = false;
    };

    StarlineBarrage();
    void reset(uint32_t seed = 0x1337u);
    void setPlayerSprite(const std::array<uint8_t, 8>& sprite) { player_sprite_ = sprite; }
    void update(const InputState& in, ChiptuneSynth* synth = nullptr);
    void render(Framebuffer& fb) const;

    uint32_t score() const { return score_; }
    int lives() const { return lives_; }
    int wave() const { return wave_; }
    int combo() const { return combo_; }
    bool gameOver() const { return lives_ <= 0; }
    float playerX() const { return px_; }
    float playerY() const { return py_; }
    int activeEnemyCount() const;

  private:
    void spawnWave();
    uint32_t rngNext();

    float px_ = 160.0f, py_ = 200.0f;
    int lives_ = 3;
    uint32_t score_ = 0;
    int wave_ = 1;
    int combo_ = 0;
    uint16_t fire_cd_ = 0;
    uint16_t dash_cd_ = 0;
    uint16_t invuln_frames_ = 0;
    uint32_t tick_ = 0;
    uint32_t rng_ = 0x1337u;
    std::array<uint8_t, 8> player_sprite_{};
    std::array<Entity, 24> p_bullets_{};
    std::array<Entity, 48> e_bullets_{};
    std::array<Entity, 12> enemies_{};
};

// ============================================================================
// Game 2: Crypt of 8-Bit (像素地牢迷宫) — 100% Original MIT Roguelite Maze
// ============================================================================
class CryptOf8Bit {
  public:
    static constexpr int MAP_W = 16;
    static constexpr int MAP_H = 12;

    enum Tile : uint8_t {
        TILE_FLOOR = 0,
        TILE_WALL = 1,
        TILE_KEY = 2,
        TILE_DOOR = 3,
        TILE_STAIRS = 4,
        TILE_CHEST = 5,
    };

    struct Mob {
        int x = 0, y = 0, hp = 2;
        uint8_t kind = 0;  // 0=slime, 1=skeleton
        bool alive = false;
    };

    CryptOf8Bit();
    void reset(uint32_t seed = 0x8B17u);
    void setHeroSprite(const std::array<uint8_t, 8>& sprite) { hero_sprite_ = sprite; }
    void update(const InputState& in, ChiptuneSynth* synth = nullptr);
    void render(Framebuffer& fb) const;

    int floor() const { return floor_; }
    int hp() const { return hp_; }
    int gold() const { return gold_; }
    bool hasKey() const { return has_key_; }
    int playerX() const { return px_; }
    int playerY() const { return py_; }
    Tile tileAt(int x, int y) const;
    bool isReachable(int tx, int ty) const;

  private:
    void generateFloor(int floor_num);
    void stepMobs(ChiptuneSynth* synth);
    uint32_t rngNext();

    uint8_t map_[MAP_H][MAP_W]{};
    bool seen_[MAP_H][MAP_W]{};
    std::array<Mob, 6> mobs_{};
    int px_ = 1, py_ = 1;
    int dir_x_ = 1, dir_y_ = 0;
    int floor_ = 1;
    int hp_ = 6;
    int gold_ = 0;
    bool has_key_ = false;
    uint16_t slash_timer_ = 0;
    uint16_t move_cd_ = 0;
    uint32_t turn_count_ = 0;
    uint32_t rng_ = 0x8B17u;
    std::array<uint8_t, 8> hero_sprite_{};
};

// ============================================================================
// Game 3: Neon Pulse (霓虹脉冲节奏) — 100% Original MIT 4-Lane Rhythm Game
// ============================================================================
class NeonPulse {
  public:
    enum Grade : uint8_t { NONE = 0, PERFECT = 1, GREAT = 2, GOOD = 3, MISS = 4 };

    struct Note {
        uint32_t target_ms = 0;
        uint8_t lane = 0;  // 0..3
        uint16_t freq_hz = 440;
        bool judged = false;
    };

    NeonPulse();
    void reset();
    void setNoteSprite(const std::array<uint8_t, 8>& sprite) { note_sprite_ = sprite; }
    void update(const InputState& in, uint32_t dt_ms = 16, ChiptuneSynth* synth = nullptr);
    void render(Framebuffer& fb) const;

    uint32_t score() const { return score_; }
    int combo() const { return combo_; }
    int maxCombo() const { return max_combo_; }
    int fever() const { return fever_; }
    Grade lastGrade() const { return last_grade_; }
    uint32_t songTimeMs() const { return song_ms_; }
    const std::vector<Note>& chart() const { return notes_; }

  private:
    void buildChart();

    std::vector<Note> notes_;
    uint32_t song_ms_ = 0;
    uint32_t score_ = 0;
    int combo_ = 0;
    int max_combo_ = 0;
    int fever_ = 0;
    Grade last_grade_ = NONE;
    uint16_t grade_flash_ = 0;
    std::array<uint8_t, 4> lane_flash_{};
    std::array<uint8_t, 8> note_sprite_{};
};

}  // namespace pb
