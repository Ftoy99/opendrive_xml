# What is read from OpenDRIVE

ASAM OpenDRIVE 1.4 to 1.7. Tried on CARLA's Town01 to Town07 and nine maps of esmini: see [Same results?](../README.md#same-results). The files in `tests/data` were written for these tests.

## Read

- Plan view: `line`, `arc`, `spiral`, `poly3`, `paramPoly3` (`normalized`, the default, or `arcLength`). Both are walked by the length of the curve, for `paramPoly3` stretched to the `length` of the record.
- `laneOffset`, lane sections, cubic `width` records, or `border` records where a lane has no `width`. Borders are measured from the reference line, so `laneOffset` does not move them; `parse` turns them into widths.
- `elevation` and `superelevation`. The road leans about its reference line, at a right angle to the way uphill.
- `roadMark` on lanes and on the centre lane: `sOffset`, `type`, `color`, `width` (else 0.12 m, or 0.25 m for `weight="bold"`), and the lines of a `<type>`. The junction that a road is part of.
- Lane types `driving`, `entry`, `exit`, `onRamp`, `offRamp`, `connectingRamp`, `mwyEntry`, `mwyExit`, `slipLane` become lanes: one per lane section.
- Road links, lane links, junction connections with connecting roads, and those of direct junctions, whose links hold in both directions.
- `speed` on lanes and road types, in `m/s`, `km/h` or `mph`. A lane takes the lowest limit in force in its section; with none, 13.9 m/s, counted in `default_limit_lanes`.
- `rule` `RHT` (default) or `LHT`, the same on every road.
- `signal`, `signalReference`, `controller` and crosswalk objects: see Signals.
- `biking` lanes become lanes for bikes only.
- `parking` lanes at least 2 m wide have a parking place every 6 m, not within 5 m of the ends of the road nor in junctions.
- `object`s of type `parkingSpace` with `length` and `width`, at least 4.5 by 1.8 m and clear of the lanes, are parking places; the car stands along the longer side. A road that has any gets none from its parking lanes.
- `object`s of type `building` are walls: the first `outline` (`cornerLocal` or `cornerRoad`), else the box of `length` and `width`.

## How the map is built

- Centre lines run in driving direction, within `MAX_DEVIATION` (2 cm) of the curve.
- Neighbours are adjacent driving lanes on the same side of the centre lane.
- A lane's width is the mean over its samples, at least 0.1 m.
- Linked lane ends become the same point if at most `MAX_JOIN` (0.5 m) apart. Further apart, the link is dropped and counted. A lane less than 0.1 m wide at such an end opens or closes there: it may be half the other lane's width further away, and it alone moves. The shift is spread over the last 10 m of each lane (`JOIN_BLEND`), so lanes meet without a kink; there a lane may be off its curve by up to the shift.
- A step in width, lane offset or plan view in the middle of a lane section is eased in the same way, 10 m on either side. The edges keep the step.
- Records that start within 2 mm of a lane section's end belong to the next section, so a step there does not bend the end of the lanes before it.
- Lanes shorter than `MIN_LANE` (1 m) are replaced by links from what comes before to what follows.
- With `MapOptions.connected_only`, only the strongly connected part with the most lane length is kept, and `biking` lanes on a closed loop. The rest is in `cut_lanes` and `cut_metres`. Lane changes do not count as connections.
- Drivable surface is driving lanes plus `shoulder`, `stop`, `parking`, `bidirectional`, and `biking` beside one of these. Road edges are the outline of all of it together: an edge with surface 0.1 m beyond it is removed, which opens junctions and the seams between roads or lanes side by side. Edges run with the surface on their right. Surface more than 2 m higher or lower does not count: a bridge.
- Where surface ends it is closed off (a road end with no link, a lane that stops), unless more surface starts within `MAX_JOIN` + 0.1 m ahead.

## Signals

| `type` | Becomes |
|---|---|
| 1000001, 1000009 to 1000012, unless `dynamic="no"` | Traffic light |
| 206, `R1-1`; 205, `R1-2`; 301, 306 | `Lane.sign` `Stop`; `Yield`; `Priority`. Where two stand, the stricter one holds |
| 274, `R2-1` | Speed limit of lanes without a `speed` in the file, from the sign to the next one or the end of the road. A lane (one per lane section) has the limit at its middle. `value`, else `subtype`, in `unit`, else km/h, or mph for `R2-1` |

- The numbers are OpenDRIVE's own and the German catalogue's, whatever `country` says, as CARLA uses them.
- A signal is for the lanes in `validity`. `orientation` decides where there is none, or where it names lanes of both directions.
- It belongs to the junction at most 50 m ahead of it. On a connecting road, a light is for that way through the junction and a sign for the lanes that lead there. A `signalReference` counts as the signal it names, at its own place.
- A light with no junction ahead is a crossing with lights.
- `LaneMap.marks` holds the lights and crosswalks.
- Lights of one controller share a `group`. Groups are numbered in the order of `sequence` (the junction's, else the controller's own), then of the file. Files hold no durations.
- A signal that cannot be read is counted and does not turn the file down. So are signals and crosswalks more than `MAX_JOIN` (0.5 m) off the ends of their road, and signals with an `orientation` other than `+`, `-` and `none`.

## Not read

Counted by kind in `skipped`: lateral `shape` and `crossfall`, lane `height`, borders of lanes that have widths too, other signals (`signal:TYPE`) and those with no junction close ahead or no lane, controllers without a light on the map, other objects and those that miss what is needed (`object:TYPE`), parking lanes where nobody can stand (`lane:parking`), the repeats of an object that is used (`object:repeat`), `explicit` and `sway` in road marks, other lane types (`lane:sidewalk` and so on), `biking` lanes that `connected_only` leaves out (`lane:biking`), junction priorities and any other element.

`sidewalk` lanes are not used because they make no network: each is one lane per road, hardly ever linked through junctions or to a crosswalk.

Refused: `singleSide` lane sections, roads with different `rule`s.

## Errors and limits

`Error` has a `kind`, the road id, the lane id and a text. No input should trap. The limits are the `MAX_*` constants in `src/types.blood` and `src/map/lane_map.blood`:

| Limit | Value |
|---|---|
| File size, elements, nesting | 256 MiB, 10,000,000, 64 |
| Attributes per element | 64 |
| Roads, lanes per section, driving lanes | 1,000,000, 32, 2,000,000 |
| Road length, coordinate, any number | 100 km, 50 km from the origin, 1e7 |
| Lane width and lane offset | 50 m |
| Superelevation | 1 rad |
| Road marks per lane, lines per mark | 1,000, 16; the rest are counted |
| Turn of one arc or spiral | 100 rad |
| Gap between plan view records | 1 m |
| Sampled boundary points, total road edge | 40,000,000, 100,000 km |
| Grid entries and tests while opening edges | 40,000,000, 1,000,000,000 |
| Links followed through lanes shorter than 1 m | 10,000,000 |
| Signals, crosswalks, and parking spaces with buildings, read per road | 1,000 each; the rest are counted |
| Walls of buildings | 20,000; further buildings are counted |

The limits leave room for large maps, so a small file made to do harm can still cost something: the worst one that we made, 0.9 MB of roads on top of each other, takes 6 seconds and 0.4 GB before it is refused.

## Finding a place

- `Document.road_index` keeps the reference lines as chords in a grid. `RoadIndex.near` looks at those within `reach` of the point and then finds the nearest `s` on the curve itself.
- Each road is given once, with its nearest place, even if it passes the point twice.
- `s` and `t` are those with which `Road.pose_at` gives the point back. On a road that leans and climbs, that is not quite the nearest point of the reference line in the plane.
- Past the end of a road, `s` is the end and `distance` counts from there.

## Routes

- `LaneMap.route` gives the shortest way by length of the lane lines, from the start of one lane to the end of the other. Speed limits, signs and marks do not matter to it.
- With `change_metres` it may go over to `left` or `right`, at the start of a lane. It does not look at whether the road mark allows that.

## Writing

`Document.write` gives OpenDRIVE 1.7. `parse` reads the same document back. Lost is all that a `Document` does not hold:

- everything that `skipped` counts, the header but for the version, and names;
- the `type` of roads (`town`, `motorway`), written as `unknown`;
- of road marks: `laneChange`, `material`, `height`, and `weight`, which becomes a width;
- of signals: `country`, `subtype`, `name`, size and height; the sign codes stay;
- of crosswalks: all but `s`. Of other objects: names, ids and heights.

Lanes that had borders have widths, and limits are in m/s, one per lane.

## Known weak spots

- Where a file gives no heights, a bridge over a road removes edges where they overlap, as at a junction.
- A median or gap narrower than 0.1 m between two driving lanes gets no edges. Where outlines meet at a shallow angle, an edge may lie up to about 0.1 m inside the surface.
- A lane that opens from no width without a link in the file gets none: it can only be reached by changing lanes.
- With `connected_only`, a motorway loop with no junctions keeps only one of its lanes, since lanes are joined by lane changes there.
- Coordinates are kept as they are (no re-centring), so maps far from the origin lose precision in `f32` and beyond 50 km are refused.
