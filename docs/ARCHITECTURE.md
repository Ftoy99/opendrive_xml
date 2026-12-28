# How it fits together

Everything starts with text, becomes a `Document`, and goes on from there:

```text
.xodr -> parse -> Document -+-> Road.pose_at, borders_at          (points on and beside a road)
                            +-> Document.road_index -> RoadIndex.near  (roads at a point)
                            +-> Document.lane_map -> LaneMap -> LaneMap.route
                            +-> Document.write -> .xodr
```

| Folder | Holds | May use |
|---|---|---|
| `src/types.blood` | the data model, the limits of the reader, errors | nothing else |
| `src/format/` | XML to a flat list of elements that point into the text, that to a `Document`, and a `Document` to XML | the data model, `record_pose` to check that curves join up |
| `src/roads/` | curves and heights, positions along and beside a road, and roads at a point | the data model, `Xy` and `by_cell` of `src/map/` |
| `src/map/` | the lane map | all of the above |

The last column is the aim. Blood does not check it, as all files share the namespace `opendrive_xml`.

## From a document to a lane map

`Document.lane_map` in `src/map/lane_map.blood` runs these steps:

1. `lanes.blood` samples the lanes of every lane section and finds their neighbours. It eases steps, and also keeps the surface of each section as strips.
2. `lanes.blood` links the lanes, joins their ends and contracts very short ones.
3. `signals.blood` puts limits from signs on lanes that have none.
4. `lane_map.blood` keeps, if asked to, only the largest part in which every lane can be reached from every other.
5. `signals.blood` puts signs on the lanes and collects lights and crosswalks. `objects.blood` adds parking places and walls.
6. `edges.blood` draws the outline of all strips together, unless told not to.
7. `check_map` checks what the comments on `Lane` promise.

## Things to know

- **One surface.** `surface` in `curves.blood` adds up all that raises a road. Everything that needs a height asks it.
- **`Document` is plain data.** You may change it, but `lane_map` relies on what `parse` has checked.
- **Coordinates are `f64` in a `Document` and `f32` in a `LaneMap`.** That is why a map may reach only 50 km from the origin.
- **A mirrored file gives the mirrored map,** lane for lane. So lanes along `s` come first in right-hand traffic and last in left-hand traffic.
- **Two sorts of trouble.** A fault in the roads gives an `Error` with the road and lane. A signal or object that cannot be used is only counted in `skipped`.
- **Names.** Since all files share one namespace, private names must differ between files. Tests share it too.
