# Changelog

What changed for people who use the package, newest first. How versions work: [README](README.md#versions).

## Unreleased

- Works on Blood 0.0.26, 0.0.27 and 0.0.28 too. The package itself is unchanged: 0.2.0 installs there as it is.

## 0.2.0, 2026-12-28

For Blood 0.0.24 and 0.0.25. Code written for 0.1.0 works as it is.

- **New:** `MapOptions.flat`, for simulators in two dimensions: a bridge opens the road edges below it, as a junction does.
- CARLA 0.9.15's Town03 and Town07 are read. A link from a lane that is not for driving or bikes to a lane that does not exist is counted in `skipped` and no longer turns the file down. The `b`, `c` and `d` of a `width` may be large where the record is very short; the widths themselves are checked as before.
- A file whose widths made from borders could not be written again is turned down by `parse`. A `border` record past the end of its lane section no longer counts.

## 0.1.0, 2026-12-28

The first version, for Blood 0.0.24 and 0.0.25.

- **Files:** read `.xodr`, OpenDRIVE 1.4 to 1.7, as plain data: roads, plan view, lane sections, widths or borders, all kinds of heights, road marks, links, junctions and direct junctions, every signal and object, controllers, types of road, priorities and the `geoReference`. Write them again.
- **Roads:** the point, height and heading anywhere on or beside a road, where its lanes meet, and which roads and lanes are at a point.
- **Lane map:** driving and bike lanes as lines with links and neighbours, widths, speed limits and signs; road edges; traffic lights and crosswalks; parking places; walls of buildings; and a report of what was left out. All lanes, or only those of the largest connected part.
- **Routes:** the shortest way from lane to lane, with lane changes if wanted, where the paint allows them.
- **Checked** against esmini and libOpenDRIVE on 16 maps made by others: [README](README.md#same-results).
