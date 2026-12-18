#!/usr/bin/env python3
"""Lay several printable parts out on one plate, as one STL.

Usage: plate.py <plate.stl> <part.stl> [<part.stl> ...] [--width MM] [--gap MM]

Each part keeps the way up it was exported, which is the way it prints. The parts are set
in rows, deepest first, with a gap between them, and the plate's corner is at 0, 0, 0. The
slicer then centres the whole plate on the bed. Standard library only; binary STL in and
out.

One plate is one job: nothing has to be taken off the bed between parts. The price is
that a part that comes loose can spoil the rest, and the nozzle travels between parts on
every layer.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

RECORD = struct.Struct("<12fH")


def read(path: Path) -> list[tuple]:
    data = path.read_bytes()
    (count,) = struct.unpack_from("<I", data, 80)
    if len(data) != 84 + 50 * count:
        raise SystemExit(f"{path}: not a binary STL")
    return [RECORD.unpack_from(data, 84 + 50 * i) for i in range(count)]


def bounds(triangles: list[tuple]) -> tuple[list[float], list[float]]:
    low, high = [float("inf")] * 3, [float("-inf")] * 3
    for t in triangles:
        for corner in range(3):
            for axis in range(3):
                value = t[3 + 3 * corner + axis]
                low[axis] = min(low[axis], value)
                high[axis] = max(high[axis], value)
    return low, high


def moved(triangles: list[tuple], by: tuple[float, float, float]) -> list[tuple]:
    out = []
    for t in triangles:
        corners = [t[3 + i] + by[i % 3] for i in range(9)]
        out.append((*t[:3], *corners, 0))
    return out


def lay_out(sizes: list[tuple[float, float]], width: float, gap: float) -> list[tuple[float, float]]:
    """A place for each part: rows filled left to right, the deepest parts first."""
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0]))
    places = [(0.0, 0.0)] * len(sizes)
    x = y = row_depth = 0.0
    for i in order:
        w, d = sizes[i]
        if w > width:
            raise SystemExit(f"a part is {w:.1f} mm wide and the plate is {width:.1f}")
        if x > 0 and x + w > width:
            x, y, row_depth = 0.0, y + row_depth + gap, 0.0
        places[i] = (x, y)
        x += w + gap
        row_depth = max(row_depth, d)
    return places


def main(argv) -> int:
    width, gap, names = 200.0, 8.0, []
    arguments = iter(argv[1:])
    for argument in arguments:
        if argument == "--width":
            width = float(next(arguments))
        elif argument == "--gap":
            gap = float(next(arguments))
        else:
            names.append(argument)
    if len(names) < 2:
        print(__doc__.strip().splitlines()[2])
        return 2
    target, parts = Path(names[0]), [Path(n) for n in names[1:]]
    meshes = [read(p) for p in parts]
    boxes = [bounds(m) for m in meshes]
    sizes = [(high[0] - low[0], high[1] - low[1]) for low, high in boxes]
    places = lay_out(sizes, width, gap)
    plate = []
    for part, mesh, (low, high), (x, y) in zip(parts, meshes, boxes, places):
        plate += moved(mesh, (x - low[0], y - low[1], -low[2]))
        print(f"{part.name:32s} {high[0] - low[0]:6.1f} x {high[1] - low[1]:5.1f} x {high[2] - low[2]:5.1f}  at {x:6.1f}, {y:6.1f}")
    low, high = bounds(plate)
    header = b"plate of %d parts" % len(parts)
    with target.open("wb") as handle:
        handle.write(header.ljust(80, b" ") + struct.pack("<I", len(plate)))
        for t in plate:
            handle.write(RECORD.pack(*t))
    print(f"{target.name}: {high[0] - low[0]:.1f} x {high[1] - low[1]:.1f} x {high[2] - low[2]:.1f} mm, {len(plate)} triangles")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
