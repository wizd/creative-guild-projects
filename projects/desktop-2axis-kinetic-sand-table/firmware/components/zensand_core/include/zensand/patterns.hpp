#pragma once

#include <string>
#include <vector>

#include "zensand/config.hpp"

namespace zensand {

enum class PatternId {
    kArchimedesSpiral = 0,
    kGoldenMandala = 1,
    kLissajousWeave = 2,
    kZenRipples = 3,
    kLotusPetals = 4,
    kRoseRhodonea = 5,
    kFermatVortex = 6,
    kSpirographEpitrochoid = 7,
    kStarPolygonTwist = 8,
    kLabyrinthMeander = 9,
    kSunburstRays = 10,
    kClearWipe = 11,
};

struct PatternMeta {
    PatternId id;
    std::string slug;
    std::string name_en;
    std::string name_zh;
    std::string description_en;
    std::string description_zh;
};

struct PatternParams {
    double turns = 14.0;
    double lobes = 12.0;
    double amplitude = 0.14;
    double inner_rho = 0.04;
    double outer_rho = 0.96;
    double twist = 0.35;
    int samples = 1600;
};

/**
 * 12 built-in mathematical sand-table pattern generators outputting standard `.thr` trajectories.
 */
class PatternLibrary {
public:
    static const std::vector<PatternMeta>& list();
    static bool find_by_slug(const std::string& slug, PatternMeta& out);
    static PatternParams default_params(PatternId id);
    static std::vector<ThrPoint> generate(PatternId id, const PatternParams& params);
    static std::vector<ThrPoint> generate_default(PatternId id);
};

}  // namespace zensand
