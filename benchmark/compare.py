"""Holds opendrive_xml against esmini and libOpenDRIVE on the same maps: places, lanes, links and time.

    blood build --release bench.main -o build/bench
    python3 benchmark/compare.py --esmini libesminiRMLib.so --libopendrive build/odr_compare *.xodr

With `--write tests/data/parity` it also writes every 11th of their answers to files there, which
`tests/parity_tests.blood` holds the package against without either tool.

Either tool can be left out. `libesminiRMLib.so` is in the release archives of
https://github.com/esmini/esmini. For libOpenDRIVE, build https://github.com/pageldev/libOpenDRIVE
with cmake, and `benchmark/compare.cpp` against it.

At every second metre of every road it takes the reference line and the middle of every lane, and prints
the largest distance between the two answers, across and in height. Then it asks which `s` is nearest to
every 11th of those points, and for the shortest routes between 300 pairs of lanes. Links and routes are
those between driving lanes.
"""
import argparse
import collections
import ctypes
import math
import os
import subprocess
import tempfile
import time

RUNS = 10


class Position(ctypes.Structure):
    _fields_ = [(n, ctypes.c_double) for n in ("x", "y", "z", "h", "p", "r", "h_relative")] + [
        ("road", ctypes.c_uint32), ("junction", ctypes.c_uint32), ("lane", ctypes.c_int),
        ("offset", ctypes.c_double), ("s", ctypes.c_double)]


class Answers:
    def __init__(self, text=""):
        self.points, self.lanes, self.links, self.near, self.marks, self.metres, self.routes, self.things = {}, {}, set(), {}, set(), {}, {}, set()
        for line in text.splitlines():
            kind, *f = line.split("\t")
            if kind == "P":
                self.points[f[0], f[1]] = tuple(map(float, f[2:]))
            elif kind == "C":
                self.lanes[f[0], f[1], int(f[2])] = tuple(map(float, f[3:]))
            elif kind == "N":
                self.near[tuple(f[:4])] = tuple(map(float, f[4:]))
            elif kind == "M":
                self.marks.add((f[0], round(float(f[1]), 6), int(f[2]), round(float(f[3]), 6), *f[4:]))
            elif kind == "B":
                # libOpenDRIVE has no type and subtype for -1 and none.
                self.things.add((*("" if v in ("-1", "none") else v for v in f[:10]), *(round(float(v), 6) + 0.0 for v in f[10:])))
            elif kind == "L":
                self.links.add((*lane(f), *lane(f[3:])))
            elif kind == "W":
                self.metres[lane(f)] = float(f[3])
            elif kind == "R":
                self.routes[lane(f), lane(f[3:])] = f[6:]


def lane(f):
    return f[0], float(f[1]), int(f[2])


def esmini(library, path, ours):
    rm = ctypes.CDLL(library)
    rm.RM_GetRoadIdFromString.restype = ctypes.c_uint32
    rm.RM_SetRoadPosition.argtypes = [ctypes.c_int, ctypes.c_uint32, ctypes.c_double, ctypes.c_double, ctypes.c_bool]
    rm.RM_SetLanePosition.argtypes = [ctypes.c_int, ctypes.c_uint32, ctypes.c_int, ctypes.c_double, ctypes.c_double, ctypes.c_bool]
    rm.RM_SetLogFilePath(b"")
    if rm.RM_Init(path.encode()) != 0:
        raise SystemExit(f"esmini cannot read {path}")
    h, at = rm.RM_CreatePosition(), Position()
    out = Answers()
    ids = {road: rm.RM_GetRoadIdFromString(road.encode()) for road, _ in ours.points}
    for road, s in ours.points:
        rm.RM_SetRoadPosition(h, ids[road], float(s), 0.0, False)
        rm.RM_GetPositionData(h, ctypes.byref(at))
        out.points[road, s] = (at.x, at.y, at.h, at.z)
    for road, s, lane in ours.lanes:
        # From the road first: from a lane, it may stay in the lane section it was in.
        rm.RM_SetRoadPosition(h, ids[road], float(s), 0.0, False)
        rm.RM_SetLanePosition(h, ids[road], lane, 0.0, float(s), True)
        rm.RM_GetPositionData(h, ctypes.byref(at))
        out.lanes[road, s, lane] = (at.x, at.y, at.z)
    rm.RM_Close()
    return out


def libopendrive(program, path, ours, text):
    # Its search for the nearest `s` walks the whole road each time.
    near, asked = 0, []
    for line in text.splitlines():
        near += line[:1] == "N"
        if line[:1] in ("P", "R") or line[:1] == "N" and near % 11 == 0:
            asked.append(line + "\n")
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as file:
        file.write("".join(asked))
        file.flush()
        return Answers(subprocess.run([program, "points", path, file.name], check=True, capture_output=True, text=True).stdout)


def worst(ours, theirs):
    """The largest distance, where, the answers further apart than a centimetre, and the largest in height."""
    apart = sorted(((math.hypot(ours[k][0] - theirs[k][0], ours[k][1] - theirs[k][1]), k) for k in ours if k in theirs), reverse=True)
    height = max((abs(ours[k][-1] - theirs[k][-1]) for k in ours if k in theirs), default=0.0)
    return apart[0] if apart else (0.0, None), sum(d > 0.01 for d, _ in apart), len(apart), height


def routes(ours, theirs):
    """Both ways measured with our lanes: how many there are, only ours, only theirs, longest excess of ours."""
    both, mine, others, excess = 0, 0, 0, 0.0
    for (a, b), (metres,) in ours.routes.items():
        path = theirs.routes[a, b]
        way = [lane(path[k:]) for k in range(0, len(path), 3)]
        if (float(metres) < 0) != (not way):
            mine += not way
            others += bool(way)
        elif way:
            both += 1
            # A lane under a metre is not in our map; its length is not counted.
            excess = max(excess, float(metres) - sum(ours.metres.get(k, 0.0) for k in way[:-1]))
    return both, mine, others, excess


def turned(ours, theirs):
    return max((abs(math.remainder(ours[k][2] - theirs[k][2], math.tau)) for k in ours if k in theirs), default=0.0)


def through_short(ours, theirs):
    """Their links between lanes that ours has: opendrive_xml leaves out driving lanes under a metre."""
    known = {l[:3] for l in ours} | {l[3:] for l in ours}
    after = collections.defaultdict(set)
    for l in theirs:
        after[l[:3]].add(l[3:])
    out = set()
    for a in known:
        todo, seen = list(after[a]), set()
        while todo:
            b = todo.pop()
            if b in known:
                out.add(a + b)
            elif b not in seen:
                seen.add(b)
                todo += after[b]
    return out


def write(path, answers):
    lines = [("P", *k, *(f"{v:.9f}" for v in p)) for k, p in list(answers.points.items())[::11]]
    lines += [("C", *map(str, k), *(f"{v:.9f}" for v in p)) for k, p in list(answers.lanes.items())[::11]]
    lines += [("N", *k, *(f"{v:.9f}" for v in p)) for k, p in list(answers.near.items())[::3]]
    lines += [("M", *map(str, mark)) for mark in sorted(answers.marks)]
    lines += [("B", *map(str, thing)) for thing in sorted(answers.things)]
    lines += [("L", *map(str, link)) for link in sorted(answers.links)]
    with open(path, "w") as out:
        out.write("".join("\t".join(line) + "\n" for line in lines))


def fastest(command):
    times = []
    for _ in range(RUNS):
        start = time.perf_counter()
        subprocess.run(command, check=True, capture_output=True)
        times.append(time.perf_counter() - start)
    return min(times) * 1000


def main():
    args = argparse.ArgumentParser()
    args.add_argument("maps", nargs="+")
    args.add_argument("--ours", default="build/bench")
    args.add_argument("--esmini")
    args.add_argument("--libopendrive")
    args.add_argument("--write")
    args = args.parse_args()
    for path in args.maps:
        text = subprocess.run([args.ours, "points", path], check=True, capture_output=True, text=True).stdout
        ours = Answers(text)
        print(f"{os.path.basename(path)}: {len(ours.points)} places, {len(ours.lanes)} in lanes, {len(ours.links)} links")
        for name, tool in (("esmini", args.esmini), ("libOpenDRIVE", args.libopendrive)):
            if not tool:
                continue
            theirs = esmini(tool, path, ours) if name == "esmini" else libopendrive(tool, path, ours, text)
            if args.write:
                write(os.path.join(args.write, f"{os.path.basename(path)}.{name.lower()}.txt"), theirs)
            for what, a, b in (("line", ours.points, theirs.points), ("lanes", ours.lanes, theirs.lanes)):
                (far, where), over, n, height = worst(a, b)
                print(f"  {name:12} {what:5} {n:6} compared, largest {far * 1000:9.4f} mm at {where}, {over} over 1 cm, {len(a) - n} missing, height {height * 1000:.4f} mm")
            print(f"  {name:12} heading, largest {turned(ours.points, theirs.points):.2e} rad")
            if name == "esmini":
                continue
            links = through_short(ours.links, theirs.links)
            print(f"  {name:12} links {len(links)}: {len(ours.links - links)} only ours, {len(links - ours.links)} only theirs", *sorted(ours.links ^ links)[:3])
            # How much further from the point our nearest place on the road is than theirs.
            further = max(((v[1] - v[2], k) for k, v in theirs.near.items()), default=(0.0, None))
            print(f"  {name:12} nearest {len(theirs.near)}: ours further by at most {further[0] * 1000:.4f} mm at {further[1]}, theirs by {max((v[2] - v[1] for v in theirs.near.values()), default=0.0) * 1000:.4f} mm")
            print(f"  {name:12} marks {len(theirs.marks)}: {len(ours.marks - theirs.marks)} only ours, {len(theirs.marks - ours.marks)} only theirs", *sorted(ours.marks ^ theirs.marks)[:3])
            print(f"  {name:12} signals and objects {len(theirs.things)}: {len(ours.things - theirs.things)} only ours, {len(theirs.things - ours.things)} only theirs", *sorted(ours.things ^ theirs.things)[:2])
            both, mine, others, excess = routes(ours, theirs)
            print(f"  {name:12} routes {both}: {mine} only ours, {others} only theirs, ours longer by at most {excess * 1000:.4f} mm")
        line = "  time:"
        for job in ("read", "map", "routes"):
            line += f" {job}: ours {fastest([args.ours, job, path]):.1f} ms"
            if args.libopendrive:
                line += f", libOpenDRIVE {fastest([args.libopendrive, job, path]):.1f} ms"
        print(line)


if __name__ == "__main__":
    main()
