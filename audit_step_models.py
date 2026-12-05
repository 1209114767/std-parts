"""Independently check published STEP geometry with Gmsh/OpenCASCADE."""

import argparse
import json
from pathlib import Path

import gmsh
import std_parts_spec as spec


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", type=Path, default=Path(__file__).resolve().parent / "models")
    parser.add_argument("--report", type=Path, default=Path(__file__).resolve().parent / "evidence" / "step_audit.json")
    args = parser.parse_args()
    minimum_faces = {"ISO4762": 12, "ISO10642": 10, "ISO4032": 9, "ISO7089": 4, "STANDOFF": 8}
    volume_tolerance = {"ISO4762": 0.06, "ISO10642": 0.06, "ISO4032": 0.18, "ISO7089": 0.06, "STANDOFF": 0.06}
    checks = []
    for part in spec.library():
        path = args.models / f"{part.part_number}.step"
        record = {"part": part.part_number, "file": f"models/{path.name}", "status": "FAIL"}
        gmsh.initialize()
        try:
            gmsh.option.setNumber("General.Terminal", 0)
            gmsh.option.setNumber("Geometry.OCCBoundsUseStl", 1)
            if not path.is_file():
                raise FileNotFoundError("STEP model is missing")
            gmsh.model.occ.importShapes(str(path))
            gmsh.model.occ.synchronize()
            solids = gmsh.model.getEntities(3)
            volume = sum(gmsh.model.occ.getMass(d, t) for d, t in solids)
            raw_box = gmsh.model.getBoundingBox(-1, -1)
            box = {a: [raw_box[i], raw_box[i + 3]] for i, a in enumerate(("x", "y", "z"))}
            expected = spec.expected_bbox(part)
            bbox_ok = all(abs(box[a][i] - expected[a][i]) <= 0.3 for a in box for i in (0, 1))
            volume_ok = abs(volume / part.volume_mm3 - 1) <= volume_tolerance[part.family]
            face_count = len(gmsh.model.getEntities(2))
            faces_ok = face_count >= minimum_faces[part.family]
            single_body = len(solids) == 1
            record.update(volume_mm3=volume, analytic_volume_mm3=part.volume_mm3,
                          bbox_mm=box, bbox_ok=bbox_ok, volume_ok=volume_ok,
                          faces=face_count, faces_ok=faces_ok, single_body=single_body)
            if bbox_ok and volume_ok and faces_ok and single_body:
                record["status"] = "PASS"
        except Exception as error:
            record["error"] = type(error).__name__
        finally:
            gmsh.finalize()
        checks.append(record)
    failed = [record["part"] for record in checks if record["status"] != "PASS"]
    report = {"status": "FAIL" if failed else "PASS", "reader": f"Gmsh {gmsh.__version__} / OpenCASCADE",
              "expected": len(spec.library()), "checked": len(checks), "failed": failed, "checks": checks}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("status", "checked", "failed")}))
    raise SystemExit(bool(failed))


if __name__ == "__main__":
    main()
