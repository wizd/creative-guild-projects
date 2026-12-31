#include "zensand/patterns.hpp"

#include <algorithm>
#include <cmath>

namespace zensand {

namespace {

double clamp01(double v) {
    return std::clamp(v, 0.0, 1.0);
}

// Convert Cartesian curve (x, y) inside unit disk to continuous unwrapped polar .thr points
std::vector<ThrPoint> cartesian_to_unwrapped_thr(const std::vector<std::pair<double, double>>& pts) {
    std::vector<ThrPoint> out;
    out.reserve(pts.size());
    double prev_theta = 0.0;
    bool has_prev = false;

    for (const auto& xy : pts) {
        const double r = clamp01(std::hypot(xy.first, xy.second));
        double th = (r > 1e-6) ? std::atan2(xy.second, xy.first) : prev_theta;
        if (has_prev) {
            double d = th - std::fmod(prev_theta, kTwoPi);
            while (d > kPi) d -= kTwoPi;
            while (d < -kPi) d += kTwoPi;
            th = prev_theta + d;
        }
        out.push_back(ThrPoint{th, r});
        prev_theta = th;
        has_prev = true;
    }
    return out;
}

}  // namespace

const std::vector<PatternMeta>& PatternLibrary::list() {
    static const std::vector<PatternMeta> kCatalog = {
        {PatternId::kArchimedesSpiral, "archimedes_spiral", "Archimedes Spiral", "阿基米德等距螺旋",
         "Classic constant-pitch meditative spiral expanding smoothly from center to rim.",
         "经典等距禅意螺旋，自圆心平稳舒展至沙盘外缘。"},
        {PatternId::kGoldenMandala, "golden_mandala", "Golden-Angle Mandala", "黄金角曼陀罗",
         "Phyllotaxis-inspired multi-layer mandala modulated by golden-ratio angular spacing.",
         "汲取自然叶序黄金角灵感的多层曼陀罗莲纹。"},
        {PatternId::kLissajousWeave, "lissajous_weave", "Polar Lissajous Weave", "极坐标利萨如编织",
         "Harmonic Lissajous figures projected cleanly onto continuous polar trajectories.",
         "谐波利萨如曲线平滑映射为连续极坐标编织轨迹。"},
        {PatternId::kZenRipples, "zen_ripples", "Zen Ripples", "禅意涟漪波纹",
         "Soft sinusoidal water-drop ripples radiating across concentric sand rings.",
         "同心水滴涟漪波纹，在暖白侧光下呈现柔和明暗起伏。"},
        {PatternId::kLotusPetals, "lotus_petals", "12-Petal Lotus", "十二瓣莲花纹",
         "Signature 12-lobed ZenSand lotus echoing the Phase 1 decorative sand medallion.",
         "致敬 Phase 1 经典十二瓣沙盘造型的连续莲花轨迹。"},
        {PatternId::kRoseRhodonea, "rose_rhodonea", "Rhodonea Rose", "玫瑰曲线",
         "Multi-leaf mathematical rhodonea rose rotating gradually with phase twist.",
         "渐进旋扭的多叶数学玫瑰曲线。"},
        {PatternId::kFermatVortex, "fermat_vortex", "Fermat Vortex", "费马双臂漩涡",
         "Parabolic r = sqrt(theta) dual-arm vortex with dense outer spacing.",
         "外密内疏的费马抛物线双臂漩涡。"},
        {PatternId::kSpirographEpitrochoid, "spirograph_epitrochoid", "Epitrochoid Spirograph", "万花尺外摆线",
         "Precision gear-ratio epitrochoid rosette inspired by classic drafting toys.",
         "经典机械齿轮外摆线万花尺几何花环。"},
        {PatternId::kStarPolygonTwist, "star_polygon_twist", "Twisted Star Polygon", "旋扭星形多边形",
         "Nested regular polygons rotating progressively into a hypnotic geometric tunnel.",
         "层层嵌套并渐进旋转的星形多边形隧道。"},
        {PatternId::kLabyrinthMeander, "labyrinth_meander", "Polar Labyrinth", "极坐标回字迷宫",
         "Alternating clockwise and counter-clockwise concentric meander arcs.",
         "正反转交替推进的极坐标回字迷宫纹样。"},
        {PatternId::kSunburstRays, "sunburst_rays", "Sunburst Rays", "日出放射线",
         "Radial sunbeams sweeping cleanly between inner ring and outer sand rim.",
         "由中心圆环向外缘辐射的日出光芒线条。"},
        {PatternId::kClearWipe, "clear_wipe", "Sand Bed Clear Wipe", "全盘清沙抚平",
         "Tight overlapping spiral from rim to center that erases previous tracks cleanly.",
         "高密度由外向内收口螺旋，彻底抚平上一幅沙画准备下一幅。"},
    };
    return kCatalog;
}

bool PatternLibrary::find_by_slug(const std::string& slug, PatternMeta& out) {
    for (const auto& m : list()) {
        if (m.slug == slug) {
            out = m;
            return true;
        }
    }
    return false;
}

PatternParams PatternLibrary::default_params(PatternId id) {
    PatternParams p;
    switch (id) {
        case PatternId::kArchimedesSpiral:
            p = {14.0, 1.0, 0.0, 0.04, 0.96, 0.0, 1400};
            break;
        case PatternId::kGoldenMandala:
            p = {16.0, 13.0, 0.16, 0.08, 0.95, 0.6180339, 2200};
            break;
        case PatternId::kLissajousWeave:
            p = {10.0, 5.0, 0.42, 0.05, 0.94, 0.25, 2000};
            break;
        case PatternId::kZenRipples:
            p = {15.0, 6.0, 0.09, 0.05, 0.96, 0.20, 1800};
            break;
        case PatternId::kLotusPetals:
            p = {10.0, 12.0, 0.11, 0.32, 0.95, 0.0, 2000};
            break;
        case PatternId::kRoseRhodonea:
            p = {12.0, 7.0, 0.35, 0.08, 0.94, 0.30, 1800};
            break;
        case PatternId::kFermatVortex:
            p = {16.0, 2.0, 0.0, 0.03, 0.96, 0.0, 1600};
            break;
        case PatternId::kSpirographEpitrochoid:
            p = {11.0, 7.0, 0.28, 0.10, 0.95, 0.15, 2000};
            break;
        case PatternId::kStarPolygonTwist:
            p = {14.0, 6.0, 0.18, 0.10, 0.95, 0.45, 1600};
            break;
        case PatternId::kLabyrinthMeander:
            p = {10.0, 8.0, 0.08, 0.12, 0.94, 0.0, 1600};
            break;
        case PatternId::kSunburstRays:
            p = {1.0, 24.0, 0.0, 0.14, 0.95, 0.10, 1200};
            break;
        case PatternId::kClearWipe:
            p = {20.0, 1.0, 0.0, 0.0, 0.98, 0.0, 1800};
            break;
    }
    return p;
}

std::vector<ThrPoint> PatternLibrary::generate_default(PatternId id) {
    return generate(id, default_params(id));
}

std::vector<ThrPoint> PatternLibrary::generate(PatternId id, const PatternParams& raw) {
    const int n = std::clamp(raw.samples, 64, 12000);
    const double turns = std::clamp(raw.turns, 1.0, 48.0);
    const double lobes = std::clamp(raw.lobes, 1.0, 48.0);
    const double amp = std::clamp(raw.amplitude, 0.0, 0.48);
    const double r_in = clamp01(raw.inner_rho);
    const double r_out = std::max(r_in + 0.02, clamp01(raw.outer_rho));
    const double twist = raw.twist;

    std::vector<ThrPoint> pts;
    pts.reserve(static_cast<size_t>(n) + 1);

    switch (id) {
        case PatternId::kArchimedesSpiral: {
            for (int i = 0; i <= n; ++i) {
                const double u = static_cast<double>(i) / n;
                pts.push_back({u * turns * kTwoPi, clamp01(r_in + (r_out - r_in) * u)});
            }
            return pts;
        }

        case PatternId::kGoldenMandala: {
            const double golden_shift = 2.39996322972865332;  // 137.50776 deg in rad
            for (int i = 0; i <= n; ++i) {
                const double u = static_cast<double>(i) / n;
                const double th = u * turns * kTwoPi;
                const double base_r = r_in + (r_out - r_in) * u;
                const double mod = amp * std::sin(lobes * th + twist * golden_shift * u * turns) * std::sin(kPi * u);
                pts.push_back({th, clamp01(base_r + mod)});
            }
            return pts;
        }

        case PatternId::kLissajousWeave: {
            const double fx = std::max(2.0, std::round(lobes));
            const double fy = fx + 1.0;
            std::vector<std::pair<double, double>> xy;
            xy.reserve(static_cast<size_t>(n) + 1);
            for (int i = 0; i <= n; ++i) {
                const double u = static_cast<double>(i) / n;
                const double t = u * kTwoPi * std::max(2.0, turns * 0.4);
                const double env = r_in + (r_out - r_in) * (0.25 + 0.75 * u);
                const double phase = twist * kPi * u * 4.0;
                const double x = env * std::sin(fx * t * 0.25 + phase);
                const double y = env * std::sin(fy * t * 0.25);
                xy.push_back({x * 0.707, y * 0.707});
            }
            return cartesian_to_unwrapped_thr(xy);
        }

        case PatternId::kZenRipples: {
            for (int i = 0; i <= n; ++i) {
                const double u = static_cast<double>(i) / n;
                const double th = u * turns * kTwoPi;
                const double base_r = r_in + (r_out - r_in) * u;
                const double ripple = amp * std::sin(lobes * th) * std::cos(kTwoPi * u * 3.0 + twist);
                pts.push_back({th, clamp01(base_r + ripple)});
            }
            return pts;
        }

        case PatternId::kLotusPetals: {
            // Mirrors Phase 1 petals.csv 12-lobed undulating radial bands
            for (int i = 0; i <= n; ++i) {
                const double u = static_cast<double>(i) / n;
                const double th = u * turns * kTwoPi;
                const double base_r = r_in + (r_out - r_in) * u;
                const double petal_wave = amp * std::sin(lobes * th + twist * u * kTwoPi);
                pts.push_back({th, clamp01(base_r + petal_wave)});
            }
            return pts;
        }

        case PatternId::kRoseRhodonea: {
            const double k = std::max(2.0, std::round(lobes));
            for (int i = 0; i <= n; ++i) {
                const double u = static_cast<double>(i) / n;
                const double th = u * turns * kTwoPi;
                const double env = r_in + (r_out - r_in) * (0.35 + 0.65 * u);
                const double rose = 0.5 * (1.0 + std::cos(k * th + twist * u * kTwoPi));
                const double r = r_in + (env - r_in) * ((1.0 - amp) + amp * rose);
                pts.push_back({th, clamp01(r)});
            }
            return pts;
        }

        case PatternId::kFermatVortex: {
            // Outward arm then interleaved inward arm for balanced dual-arm Fermat spiral
            const int half = n / 2;
            for (int i = 0; i <= half; ++i) {
                const double u = static_cast<double>(i) / half;
                const double th = u * turns * kTwoPi;
                const double r = r_in + (r_out - r_in) * std::sqrt(u);
                pts.push_back({th, clamp01(r)});
            }
            const double th_end = turns * kTwoPi;
            for (int i = 1; i <= n - half; ++i) {
                const double u = static_cast<double>(i) / (n - half);
                const double th = th_end + kPi + u * turns * kTwoPi;
                const double r = r_in + (r_out - r_in) * std::sqrt(1.0 - u);
                pts.push_back({th, clamp01(r)});
            }
            return pts;
        }

        case PatternId::kSpirographEpitrochoid: {
            const double R = 0.58;
            const double r_small = R / std::max(3.0, std::round(lobes));
            const double d = std::max(0.08, amp);
            std::vector<std::pair<double, double>> xy;
            xy.reserve(static_cast<size_t>(n) + 1);
            for (int i = 0; i <= n; ++i) {
                const double u = static_cast<double>(i) / n;
                const double t = u * turns * kTwoPi;
                const double scale = (r_out / (R + r_small + d)) * (0.35 + 0.65 * u);
                const double rot = twist * u * kTwoPi;
                const double x0 = (R + r_small) * std::cos(t) - d * std::cos(((R + r_small) / r_small) * t);
                const double y0 = (R + r_small) * std::sin(t) - d * std::sin(((R + r_small) / r_small) * t);
                const double x = scale * (x0 * std::cos(rot) - y0 * std::sin(rot));
                const double y = scale * (x0 * std::sin(rot) + y0 * std::cos(rot));
                xy.push_back({x, y});
            }
            return cartesian_to_unwrapped_thr(xy);
        }

        case PatternId::kStarPolygonTwist: {
            const int sides = std::max(3, static_cast<int>(std::round(lobes)));
            const double sector = kTwoPi / sides;
            for (int i = 0; i <= n; ++i) {
                const double u = static_cast<double>(i) / n;
                const double th = u * turns * kTwoPi;
                const double local_ang = std::fmod(th + twist * u * kTwoPi, sector) - 0.5 * sector;
                const double poly_r = std::cos(0.5 * sector) / std::max(0.35, std::cos(local_ang));
                const double star_mod = 1.0 - amp + amp * poly_r;
                const double base_r = r_in + (r_out - r_in) * u;
                pts.push_back({th, clamp01(base_r * std::min(1.15, star_mod))});
            }
            return pts;
        }

        case PatternId::kLabyrinthMeander: {
            const int rings = std::max(4, static_cast<int>(std::round(turns)));
            const int pts_per_ring = std::max(24, n / rings);
            double cur_theta = 0.0;
            for (int ring = 0; ring < rings; ++ring) {
                const double r0 = r_in + (r_out - r_in) * (static_cast<double>(ring) / rings);
                const double r1 = r_in + (r_out - r_in) * (static_cast<double>(ring + 1) / rings);
                const double dir = (ring % 2 == 0) ? 1.0 : -1.0;
                const double sweep = (kTwoPi - 0.35) * dir;
                for (int j = 0; j < pts_per_ring; ++j) {
                    const double frac = static_cast<double>(j) / pts_per_ring;
                    pts.push_back({cur_theta + sweep * frac, clamp01(r0)});
                }
                cur_theta += sweep;
                // Radial step bridge to next concentric channel
                for (int j = 1; j <= 4; ++j) {
                    const double frac = static_cast<double>(j) / 4.0;
                    pts.push_back({cur_theta, clamp01(r0 + (r1 - r0) * frac)});
                }
            }
            return pts;
        }

        case PatternId::kSunburstRays: {
            const int rays = std::max(6, static_cast<int>(std::round(lobes)));
            const int pts_per_ray = std::max(12, n / (rays * 2));
            for (int ray = 0; ray < rays; ++ray) {
                const double th_a = (static_cast<double>(ray) / rays) * kTwoPi;
                const double th_b = (static_cast<double>(ray + 0.5) / rays) * kTwoPi;
                // Outward beam
                for (int j = 0; j <= pts_per_ray; ++j) {
                    const double u = static_cast<double>(j) / pts_per_ray;
                    pts.push_back({th_a + twist * 0.25 * u, clamp01(r_in + (r_out - r_in) * u)});
                }
                // Return beam
                for (int j = 1; j <= pts_per_ray; ++j) {
                    const double u = static_cast<double>(j) / pts_per_ray;
                    pts.push_back({th_b + twist * 0.25 * (1.0 - u), clamp01(r_out - (r_out - r_in) * u)});
                }
            }
            return pts;
        }

        case PatternId::kClearWipe: {
            // Tight outer-to-inner erasing spiral
            for (int i = 0; i <= n; ++i) {
                const double u = static_cast<double>(i) / n;
                pts.push_back({u * turns * kTwoPi, clamp01(r_out * (1.0 - u))});
            }
            return pts;
        }
    }
    return pts;
}

}  // namespace zensand
