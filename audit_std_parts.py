"""Reopen every library part without saving changes and verify geometry against the spec."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path


from inventor_runtime import start_inventor

from inventor_api import InventorConnection
import std_parts_spec as S


PROJECT = Path(__file__).resolve().parent
OUT = Path(os.environ.get("STD_PARTS_OUTPUT", PROJECT / "output" / "library_r1")).resolve()
MANIFEST = OUT / "library_manifest.json"
REPORT = OUT / "audit_report.json"

MIN_FACES = {"ISO4762": 12, "ISO10642": 10, "ISO4032": 9, "ISO7089": 4, "STANDOFF": 8}
# The nut analytic volume is the un-chamfered hex blank; the two 30 deg
# revolve cuts remove 8-16 % depending on size, so it gets a wider band.
VOLUME_TOL = {"ISO4762": 0.06, "ISO10642": 0.06, "ISO4032": 0.18,
              "ISO7089": 0.06, "STANDOFF": 0.06}


def bbox_ok(actual, expected, tol=0.3):
    return all(abs(actual[a][i] - expected[a][i]) <= tol
               for a in ("x", "y", "z") for i in (0, 1))


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    records = {r["part_number"]: r for r in manifest["parts"]}
    parts = S.library()

    app = start_inventor()

    inv = InventorConnection()
    inv._app = app

    checks = []
    for part in parts:
        path = OUT / "parts" / f"{part.part_number}.ipt"
        name = part.part_number
        record = records.get(name)
        if not path.exists() or record is None:
            checks.append({"part": name, "status": "FAIL", "error": "missing file or manifest row"})
            continue
        try:
            # OpenVisible activates the document for inspect(); it is not a
            # read-only flag. Close(True) below discards any update changes.
            doc = app.Documents.Open(str(path), True)
            doc.Update()
            info = inv.inspect()
            bbox = info.get("bbox_mm") or {}
            expected = S.expected_bbox(part)
            vol = float(info.get("volume_mm3") or 0.0)
            analytic = part.volume_mm3
            faces = int(info.get("faces") or 0)
            bodies = int(doc.ComponentDefinition.SurfaceBodies.Count)
            entry = {
                "part": name,
                "status": "PASS",
                "bbox_ok": bbox_ok(bbox, expected),
                "volume_mm3": round(vol, 1),
                "analytic_volume_mm3": round(analytic, 1),
                "volume_error_pct": round((vol / analytic - 1.0) * 100.0, 1),
                "volume_ok": abs(vol / analytic - 1.0) <= VOLUME_TOL[part.family],
                "faces": faces,
                "faces_ok": faces >= MIN_FACES[part.family],
                "single_body": bodies == 1,
                "file": path.relative_to(OUT).as_posix(),
            }
            entry["status"] = "PASS" if all(entry[k] for k in
                                            ("bbox_ok", "volume_ok", "faces_ok",
                                             "single_body")) else "FAIL"
            checks.append(entry)
            doc.Close(True)
        except Exception as exc:
            checks.append({"part": name, "status": "FAIL", "error": repr(exc)})
            try:
                app.ActiveDocument.Close(True)
            except Exception:
                pass

    failed = [c for c in checks if c["status"] != "PASS"]
    report = {
        "status": "PASS" if not failed and len(checks) == len(parts) else "FAIL",
        "checked": len(checks),
        "expected": len(parts),
        "checks": checks,
        "failed": failed,
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "checked": report["checked"],
                      "failed": [f["part"] for f in failed]}, ensure_ascii=False))

    if app.Documents.Count == 0:
        try:
            app.Quit()
        except Exception:
            pass
    raise SystemExit(0 if report["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
