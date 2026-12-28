# Changelog

What changed for people who use the package, newest first. How versions work: [README](README.md#versions).

## 0.1.0, not released yet

The first version, for Blood 0.0.24 and 0.0.25.

- **Files:** read `.xodr`, OpenDRIVE 1.4 to 1.7, as plain data: roads, plan view, lane sections, widths or borders, all kinds of heights, road marks, links, junctions and direct junctions, every signal and object, controllers, types of road, priorities and the `geoReference`. Write them again.
- **Roads:** the point, height and heading anywhere on or beside a road, where its lanes meet, and which roads and lanes are at a point.
- **Lane map:** driving and bike lanes as lines with links and neighbours, widths, speed limits and signs; road edges; traffic lights and crosswalks; parking places; walls of buildings; and a report of what was left out. All lanes, or only those of the largest connected part.
- **Routes:** the shortest way from lane to lane, with lane changes if wanted, where the paint allows them.
- **Checked** against esmini and libOpenDRIVE on 16 maps made by others: [README](README.md#same-results).
