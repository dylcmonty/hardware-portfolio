#!/usr/bin/env python3
"""Draw a picture of each chassis: the tray with a stand-in for its board, the lid lifted.

Usage: render.py [output_dir] [name ...]     (default: out/ beside this file, every chassis)

Run it with a Python that has CadQuery 2.7, like build.py. It draws off screen and writes
`<name>-case.png`.
"""
from __future__ import annotations

import sys
from pathlib import Path

import cadquery as cq
from cadquery.vis import show

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build  # noqa: E402
from lego import ROOM  # noqa: E402

LIFT = 14.0


def picture(design, path: Path, *, roll=-62, elevation=-58, lid=True) -> None:
    assembly = cq.Assembly(name=design.name)
    assembly.add(design.tray, name="tray", color=cq.Color(0.80, 0.82, 0.84))
    if lid:
        assembly.add(design.lid.translate((0, 0, LIFT)), name="lid", color=cq.Color(0.83, 0.16, 0.14))
    for number, (name, solid, colour) in enumerate(design.board):
        if name.startswith(ROOM):
            continue
        assembly.add(solid, name=f"board{number}", color=cq.Color(*colour))
    for number, bar in enumerate(design.bars):
        assembly.add(bar.placed(), name=f"bar{number}", color=cq.Color(0.95, 0.62, 0.10))
    show(assembly, screenshot=str(path), interact=False, width=1400, height=1000,
         zoom=0.8, roll=roll, elevation=elevation, bgcolor=(1.0, 1.0, 1.0))


def main(argv) -> int:
    out = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent / "out"
    out.mkdir(parents=True, exist_ok=True)
    for design in build.designs(set(argv[2:])):
        path = out / f"{design.name}-case.png"
        picture(design, path)
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
