"""Build the metric fastener library in Inventor from std_parts_spec."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path


from inventor_runtime import start_inventor

from inventor_api import InventorConnection
import std_parts_spec as S


PROJECT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("STD_PARTS_OUTPUT", PROJECT / "output" / "library_r1")).resolve()
PARTS = OUT / "parts"
MANIFEST = OUT / "library_manifest.json"


def build_socket(inv, part):
    p = part.params
    d, dk, k = p["d"], p["dk"], p["k"]
    L = part.length
    inv.create_part(name=part.part_number, template="metric")
    inv.create_sketch("XZ")
    inv.draw_closed_profile([
        [0.0, -L],
        [d / 2.0 - 0.5, -L],
        [d / 2.0, -L + 0.5],
        [d / 2.0, 0.0],
        [dk / 2.0, 0.0],
        [dk / 2.0, k - 0.3],
        [dk / 2.0 - 0.3, k],
        [0.0, k],
    ])
    inv.revolve(axis="Z", operation="join")
    inv.create_sketch("XY", offset=k - p["t"])
    inv.draw_polygon(0.0, 0.0, radius=p["s"] / math.sqrt(3.0), sides=6)
    inv.extrude(p["t"], "positive", "cut")


def build_csk(inv, part):
    p = part.params
    d, dk = p["d"], p["dk"]
    L = part.length
    k = (dk - d) / 2.0
    inv.create_part(name=part.part_number, template="metric")
    inv.create_sketch("XZ")
    inv.draw_closed_profile([
        [0.0, -L],
        [d / 2.0 - 0.5, -L],
        [d / 2.0, -L + 0.5],
        [d / 2.0, -k],
        [dk / 2.0, 0.0],
        [0.0, 0.0],
    ])
    inv.revolve(axis="Z", operation="join")
    t = 0.6 * k
    inv.create_sketch("XY", offset=-t)
    inv.draw_polygon(0.0, 0.0, radius=p["s"] / math.sqrt(3.0), sides=6)
    inv.extrude(t, "positive", "cut")


def build_nut(inv, part):
    p = part.params
    s, m, d = p["s"], p["m"], p["d"]
    inv.create_part(name=part.part_number, template="metric")
    inv.create_sketch("XY")
    inv.draw_polygon(0.0, 0.0, radius=s / math.sqrt(3.0), sides=6)
    inv.extrude(m, "positive", "join")
    inv.hole(x=0.0, y=0.0, diameter=d, depth=0.0, tapped=True, pitch=p["pitch"])

    r_in = s / 2.0 - 0.8
    r_out = s / 2.0 + 1.5
    drop = (r_out - r_in) * math.tan(math.radians(30.0))
    inv.create_sketch("XZ")
    inv.draw_closed_profile([[r_in, m], [r_out, m], [r_out, m - drop]])
    inv.revolve(axis="Z", operation="cut")
    inv.create_sketch("XZ")
    inv.draw_closed_profile([[r_in, 0.0], [r_out, 0.0], [r_out, drop]])
    inv.revolve(axis="Z", operation="cut")


def build_washer(inv, part):
    p = part.params
    inv.create_part(name=part.part_number, template="metric")
    inv.create_sketch("XY")
    inv.draw_circle(0.0, 0.0, p["d2"])
    inv.extrude(p["t"], "positive", "join")
    inv.create_sketch("XY")
    inv.draw_circle(0.0, 0.0, p["d1"])
    inv.extrude(extent_type="all", operation="cut")


def build_standoff(inv, part):
    p = part.params
    inv.create_part(name=part.part_number, template="metric")
    inv.create_sketch("XY")
    inv.draw_polygon(0.0, 0.0, radius=p["s"] / math.sqrt(3.0), sides=6)
    inv.extrude(part.length, "positive", "join")
    inv.hole(x=0.0, y=0.0, diameter=p["d"], depth=0.0, tapped=True, pitch=p["pitch"])


BUILDERS = {
    "ISO4762": build_socket,
    "ISO10642": build_csk,
    "ISO4032": build_nut,
    "ISO7089": build_washer,
    "STANDOFF": build_standoff,
}


def bbox_ok(actual, expected, tol=0.25):
    for axis in ("x", "y", "z"):
        for i in (0, 1):
            if abs(actual[axis][i] - expected[axis][i]) > tol:
                return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", action="append")
    args = parser.parse_args()

    parts = S.library()
    if args.only:
        wanted = set(args.only)
        unknown = wanted - {p.part_number for p in parts}
        if unknown:
            parser.error("Unknown part numbers: " + ", ".join(sorted(unknown)))
        parts = [p for p in parts if p.part_number in wanted]

    PARTS.mkdir(parents=True, exist_ok=True)

    app = start_inventor()

    inv = InventorConnection()
    inv._app = app

    records = []
    failures = []
    for part in parts:
        print("BUILD", part.part_number, flush=True)
        path = PARTS / f"{part.part_number}.ipt"
        try:
            if path.exists():
                path.unlink()
            BUILDERS[part.family](inv, part)
            doc = app.ActiveDocument
            doc.Update()
            info = inv.inspect()
            bbox = info.get("bbox_mm")
            expected = S.expected_bbox(part)
            ok = bool(bbox) and bbox_ok(bbox, expected)
            inv.save_document(str(path))
            records.append({
                "part_number": part.part_number,
                "family": part.family,
                "standard": part.standard,
                "size": part.size,
                "length": part.length,
                "file": path.relative_to(OUT).as_posix(),
                "bbox_mm": bbox,
                "expected_bbox_mm": expected,
                "bbox_ok": ok,
                "volume_mm3": info.get("volume_mm3"),
                "analytic_volume_mm3": round(part.volume_mm3, 1),
                "mass_g": round(part.mass_g, 2),
                "faces": info.get("faces"),
                "features": info.get("features"),
                "thread": "cosmetic (tapped hole)" if part.family in ("ISO4032", "STANDOFF")
                          else "plain shank",
            })
            if not ok:
                failures.append({"part": part.part_number, "bbox": bbox, "expected": expected})
            doc.Close(True)
        except Exception as exc:
            failures.append({"part": part.part_number, "error": repr(exc)})
            print("FAIL", part.part_number, repr(exc), flush=True)
            try:
                app.ActiveDocument.Close(True)
            except Exception:
                pass

    previous = {}
    if args.only and MANIFEST.exists():
        try:
            old = json.loads(MANIFEST.read_text(encoding="utf-8"))
            previous = {r["part_number"]: r for r in old.get("parts", [])}
        except Exception:
            previous = {}
    merged = dict(previous)
    for record in records:
        merged[record["part_number"]] = record

    all_parts = S.library()
    ordered = [merged[p.part_number] for p in all_parts if p.part_number in merged]
    result = {
        "status": "PASS" if not failures and len(ordered) == len(all_parts) else "FAIL",
        "standard": "ISO 4762 / ISO 10642 / ISO 4032 / ISO 7089 / project standoff",
        "units": "mm",
        "part_count": len(ordered),
        "expected_part_count": len(all_parts),
        "parts": ordered,
        "failures": failures,
    }
    MANIFEST.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": result["status"], "parts": len(ordered),
                      "failures": failures}, ensure_ascii=False, indent=2))

    if app.Documents.Count == 0:
        try:
            app.Quit()
        except Exception:
            pass
    raise SystemExit(0 if not failures else 1)


if __name__ == "__main__":
    main()
