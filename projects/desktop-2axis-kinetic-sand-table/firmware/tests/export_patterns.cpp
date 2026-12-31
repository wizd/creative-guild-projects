#include <filesystem>
#include <fstream>
#include <iostream>
#include <string>

#include "zensand/patterns.hpp"
#include "zensand/thr_parser.hpp"

int main(int argc, char** argv) {
    const std::string out_dir = (argc >= 2) ? argv[1] : "patterns";
    std::filesystem::create_directories(out_dir);

    for (const auto& meta : zensand::PatternLibrary::list()) {
        const auto pts = zensand::PatternLibrary::generate_default(meta.id);
        const auto stats = zensand::ThrParser::compute_stats(pts);
        const std::string content =
            zensand::ThrParser::serialize(pts, meta.name_en + " / " + meta.name_zh, meta.description_en);

        const std::filesystem::path out_path = std::filesystem::path(out_dir) / (meta.slug + ".thr");
        std::ofstream ofs(out_path, std::ios::binary);
        ofs << content;
        ofs.close();

        std::cout << "Exported " << out_path.string() << " (" << stats.point_count << " pts, "
                  << stats.total_cartesian_length_mm << " mm, ~" << stats.estimated_duration_s << " s)\n";
    }
    return 0;
}
