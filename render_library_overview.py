"""Render one representative per family and build a labelled contact sheet."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path


from inventor_runtime import start_inventor
from PIL import Image, ImageDraw, ImageFont

def set_camera(app, eye, target, up, extents):
    view = app.ActiveView
    geometry = app.TransientGeometry
    camera = view.Camera
    camera.Eye = geometry.CreatePoint(*eye)
    camera.Target = geometry.CreatePoint(*target)
    camera.UpVector = geometry.CreateUnitVector(*up)
    camera.Perspective = False
    camera.SetExtents(*extents)
    camera.ApplyWithoutTransition()
    return view


OUT = Path(os.environ.get("STD_PARTS_OUTPUT", Path(__file__).resolve().parent / "output" / "library_r1")).resolve()

SAMPLES = (
    ("ISO4762_M4x12", "ISO 4762  M4x12"),
    ("ISO10642_M4x16", "ISO 10642  M4x16"),
    ("ISO4032_M4", "ISO 4032  M4"),
    ("ISO7089_M4", "ISO 7089  M4"),
    ("STANDOFF_M3x8", "STANDOFF  M3x8"),
)


def main() -> None:
    app = start_inventor()

    shots = []
    for part_number, label in SAMPLES:
        doc = app.Documents.Open(str(OUT / "parts" / f"{part_number}.ipt"), True)
        comp = doc.ComponentDefinition
        box = comp.RangeBox
        center = ((box.MinPoint.X + box.MaxPoint.X) / 2.0,
                  (box.MinPoint.Y + box.MaxPoint.Y) / 2.0,
                  (box.MinPoint.Z + box.MaxPoint.Z) / 2.0)
        size = max(box.MaxPoint.X - box.MinPoint.X,
                   box.MaxPoint.Y - box.MinPoint.Y,
                   box.MaxPoint.Z - box.MinPoint.Z)
        dist = size * 2.6
        eye = (center[0] - dist * 0.72, center[1] - dist * 0.72, center[2] + dist * 0.75)
        view = set_camera(app, eye, center, (0, 0, 1), (size * 1.9, size * 1.5))
        view.DisplayMode = 8710
        path = OUT / f"overview_{part_number}.png"
        view.SaveAsBitmap(str(path), 900, 700)
        shots.append((label, path))
        doc.Close(True)

    if app.Documents.Count == 0:
        try:
            app.Quit()
        except Exception:
            pass

    tile_w, tile_h, header = 520, 430, 46
    sheet = Image.new("RGB", (tile_w * len(shots), tile_h + header), "white")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 22)
    for i, (label, path) in enumerate(shots):
        image = Image.open(path).convert("RGB").resize((tile_w, tile_h))
        sheet.paste(image, (i * tile_w, header))
        draw.text((i * tile_w + 14, 12), label, fill="black", font=font)
    result = OUT / "library_overview.png"
    sheet.save(result)
    print(json.dumps({"status": "PASS", "sheet": str(result)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
