// The answers of libOpenDRIVE to what compare.py asks, in the form of `points` in main.blood:
//     compare points map.xodr asked.txt    (what `points` in main.blood printed)
//     compare read map.xodr          (for timing)
//     compare map map.xodr           (also builds the lane graph)
//     compare near map.xodr | compare routes map.xodr    (as the jobs of main.blood)
#include "libodr/OpenDriveMap.h"

#include <cmath>
#include <cstdio>
#include <fstream>
#include <map>
#include <pugixml.hpp>
#include <sstream>
#include <string>
#include <vector>

using Type = odr::Lane::Type;

static bool is_driving(const odr::Lane& lane)
{
    return lane.type == Type::Driving || lane.type == Type::Entry || lane.type == Type::Exit || lane.type == Type::OnRamp || lane.type == Type::OffRamp;
}

int main(int argc, char** argv)
{
    pugi::xml_document file;
    if (argc < 3 || !file.load_file(argv[2]))
        return 1;
    odr::OpenDriveMap map;
    // With objects, the shape of the surface and the heights of single lanes.
    for (const auto& e : map.load(file, true, true, true).errors)
        std::fprintf(stderr, "%s\n", e.description.c_str());
    if (std::string(argv[1]) == "read")
        return 0;
    const auto graph = map.get_routing_graph();
    if (std::string(argv[1]) == "map")
    {
        std::printf("%zu roads, %zu links\n", map.id_to_road.size(), graph.edges.size());
        return 0;
    }
    if (std::string(argv[1]) == "near")
    {
        // The nearest road is only to be had by asking all of them.
        std::size_t found = 0;
        for (const auto& [_, road] : map.id_to_road)
        {
            const auto p = road.get_xyz(0.5 * road.length, 3.0, 0.0);
            for (const auto& [_, other] : map.id_to_road)
            {
                const auto q = other.ref_line.get_xyz(other.ref_line.match(p[0], p[1]));
                found += std::hypot(q[0] - p[0], q[1] - p[1]) <= 20.0;
            }
        }
        std::printf("%zu points, %zu places\n", map.id_to_road.size(), found);
        return 0;
    }
    std::vector<odr::LaneKey> driving;
    for (const auto& [_, road] : map.id_to_road)
        for (const auto& [_, section] : road.s_to_lane_section)
            for (const auto& [_, lane] : section.id_to_lane)
                if (is_driving(lane))
                    driving.push_back({road.id, section.s, lane.id});
    if (std::string(argv[1]) == "routes")
    {
        std::size_t found = 0;
        for (std::size_t k = 0; k < 300; ++k)
            found += !graph.shortest_path(driving[k * 7919 % driving.size()], driving[k * 104729 / 7 % driving.size()]).empty();
        std::printf("300 asked, %zu routes\n", found);
        return 0;
    }
    std::ifstream asked(argv[3]);
    std::string   line;
    while (std::getline(asked, line))
    {
        std::vector<std::string> f;
        std::istringstream       cells(line);
        for (std::string cell; std::getline(cells, cell, '\t');)
            f.push_back(cell);
        if (f[0] == "R")
        {
            // Their way there, if they have one, for compare.py to measure.
            std::printf("R");
            for (std::size_t k = 1; k < 7; ++k)
                std::printf("\t%s", f[k].c_str());
            for (const auto& key : graph.shortest_path({f[1], std::stod(f[2]), std::stoi(f[3])}, {f[4], std::stod(f[5]), std::stoi(f[6])}))
                std::printf("\t%s\t%.17g\t%d", key.road_id.c_str(), key.lane_section_s, key.lane_id);
            std::printf("\n");
            continue;
        }
        const double s = std::stod(f[2]);
        const auto&  road = map.id_to_road.at(f[1]);
        if (f[0] == "N")
        {
            // How far the reference line is from the point at our `s` and at theirs.
            const double x = std::stod(f[3]), y = std::stod(f[4]), theirs = road.ref_line.match(x, y);
            const auto   p = road.ref_line.get_xyz(s), q = road.ref_line.get_xyz(theirs);
            std::printf("N\t%s\t%s\t%s\t%s\t%.12g\t%.12g\t%.12g\n", f[1].c_str(), f[2].c_str(), f[3].c_str(), f[4].c_str(), theirs,
                        std::hypot(p[0] - x, p[1] - y), std::hypot(q[0] - x, q[1] - y));
            continue;
        }
        const auto p = road.ref_line.get_xyz(s);
        const auto d = road.ref_line.derivative(s);
        std::printf("P\t%s\t%s\t%.12g\t%.12g\t%.12g\t%.12g\n", f[1].c_str(), f[2].c_str(), p[0], p[1], std::atan2(d[1], d[0]), p[2]);
        const auto* section = road.get_lane_section(s);
        if (!section)
            continue;
        for (const auto& [lane_id, lane] : section->id_to_lane)
        {
            if (lane_id == 0)
                continue;
            const auto c = lane.get_centerline_pt(s);
            std::printf("C\t%s\t%s\t%d\t%.12g\t%.12g\t%.12g\n", f[1].c_str(), f[2].c_str(), lane_id, c[0], c[1], c[2]);
        }
    }
    using Mark = odr::RoadMark::Type;
    const std::map<Mark, const char*> kinds{{Mark::None, "none"}, {Mark::Solid, "solid"}, {Mark::Broken, "broken"}, {Mark::SolidSolid, "solid solid"},
        {Mark::SolidBroken, "solid broken"}, {Mark::BrokenSolid, "broken solid"}, {Mark::BrokenBroken, "broken broken"}, {Mark::BottsDots, "botts dots"},
        {Mark::Grass, "grass"}, {Mark::Curb, "curb"}, {Mark::Custom, "custom"}, {Mark::Edge, "edge"}};
    using Way = odr::RoadObject::Orientation;
    const auto along = [](const std::optional<Way>& way) { return way.value_or(Way::None) != Way::Negative ? "true" : "false"; };
    const auto against = [](const std::optional<Way>& way) { return way.value_or(Way::None) != Way::Positive ? "true" : "false"; };
    const auto text = [](const std::optional<std::string>& s) { return s.value_or(""); };
    for (const auto& [_, road] : map.id_to_road)
    {
        for (const auto& [_, g] : road.id_to_signal)
            std::printf("B\tsignal\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%zu\t0\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t0\t%.17g\t%.17g\t0\t%.17g\n", road.id.c_str(),
                        g.id.c_str(), text(g.type).c_str(), text(g.subtype).c_str(), text(g.name).c_str(), along(g.orientation), against(g.orientation),
                        g.validities.size(), g.s, g.t, g.z_offset, g.hOffset.value_or(0), g.pitch.value_or(0), g.roll.value_or(0), g.width.value_or(0),
                        g.height.value_or(0), g.value.value_or(0));
        for (const auto& [_, o] : road.id_to_object)
        {
            double sum = 0;
            for (const auto& outline : o.outlines)
                for (const auto& c : outline.outline)
                    sum += c.pt[0] + 2 * c.pt[1] + 3 * c.pt[2] + 4 * c.height;
            for (const auto& r : o.repeats)
                sum += r.s + 2 * r.length + 3 * r.distance + 4 * r.t_start.value_or(0) + 5 * r.t_end.value_or(0) + 6 * r.z_offset_start.value_or(0) + 7 * r.z_offset_end.value_or(0);
            std::printf("B\tobject\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%zu\t%zu\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\t%.17g\n", road.id.c_str(),
                        o.id.c_str(), text(o.type).c_str(), text(o.subtype).c_str(), text(o.name).c_str(), along(o.orientation), against(o.orientation),
                        o.repeats.size(), o.outlines.size(), o.s.value_or(0), o.t.value_or(0), o.z_offset.value_or(0), o.hdg.value_or(0), o.pitch.value_or(0),
                        o.roll.value_or(0), o.length.value_or(0), o.width.value_or(0), o.height.value_or(0), o.radius.value_or(0), sum);
        }
    }
    using Change = odr::RoadMark::LaneChange;
    const std::map<Change, const char*> changes{{Change::Both, "both"}, {Change::Increase, "increase"}, {Change::Decrease, "decrease"}, {Change::None, "none"}};
    for (const auto& [_, road] : map.id_to_road)
        for (const auto& [_, section] : road.s_to_lane_section)
            for (const auto& [_, lane] : section.id_to_lane)
                for (const auto& [offset, mark] : lane.s_to_road_mark)
                    std::printf("M\t%s\t%.17g\t%d\t%.17g\t%s\t%s\n", road.id.c_str(), section.s, lane.id, offset - section.s, mark.type ? kinds.at(*mark.type) : "?",
                                mark.lane_change ? changes.at(*mark.lane_change) : "?");
    const auto lane_of = [&map](const odr::LaneKey& key) -> const odr::Lane&
    { return map.id_to_road.at(key.road_id).s_to_lane_section.at(key.lane_section_s).id_to_lane.at(key.lane_id); };
    for (const auto& e : graph.edges)
    {
        if (!is_driving(lane_of(e.from.lane_key)) || !is_driving(lane_of(e.to.lane_key)))
            continue;
        std::printf("L\t%s\t%.17g\t%d\t%s\t%.17g\t%d\n", e.from.lane_key.road_id.c_str(), e.from.lane_key.lane_section_s, e.from.lane_key.lane_id,
                    e.to.lane_key.road_id.c_str(), e.to.lane_key.lane_section_s, e.to.lane_key.lane_id);
    }
}
