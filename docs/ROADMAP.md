# Roadmap

No dates. What is there today is in the [README](../README.md), and what a file may hold in [OPENDRIVE.md](OPENDRIVE.md). The names in brackets are tools that can do it already.

## Next

- **`singleSide` lane sections.** Today such a file is refused.
- **The `level` of a lane,** for pavements that stay flat on a leaning road.
- **OpenDRIVE 1.8,** tried on real files.
- **`crossfall` and `shape`** held against another tool on real maps. So far no map we have uses them.

## Later

**Files**
- What a written file still loses: materials, names of roads, `userData`.
- `objectReference`, virtual junctions and railways.

**Roads**
- The surface of the road, its marks and its objects as a 3D mesh (libOpenDRIVE).

**Lane map**
- Rows of parking spaces and buildings from `<repeat>`, not only the first.
- Speed limits that change in the middle of a lane section.
- Much less time for the road edges, which take up to half of it.

**Routes**
- By time instead of length.

## Not planned here

- **Reading files or downloading them.** It needs access that this package does without.
- **Drawing maps.**
- **Turning the `geoReference` into longitude and latitude.** That is a job for a projection library.
- **Driving:** traffic, signal timing and right of way belong in a simulator.
