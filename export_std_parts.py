"""Export AP214 STEP models, remove file-header identity, and reimport-check.

Translator setup follows Autodesk's Save as STEP Translator sample:
https://help.autodesk.com/cloudhelp/2024/ENU/Inventor-API/files/SaveAsSTEPTranslator_Sample.htm
"""

import getpass
import argparse
import json
import os
import re
from pathlib import Path

from inventor_api import InventorConnection
from inventor_runtime import start_inventor
import std_parts_spec as spec


OUT = Path(os.environ.get("STD_PARTS_OUTPUT", Path(__file__).resolve().parent / "output" / "library_r1")).resolve()


def clean_header(path):
    text = path.read_text(encoding="ascii")
    if not text.startswith("ISO-10303-21;") or "END-ISO-10303-21;" not in text:
        raise ValueError("Translator did not write a STEP file")
    schema = re.search(r"FILE_SCHEMA\s*\(.*?;", text, re.DOTALL)
    if schema is None:
        raise ValueError("STEP schema header is missing")
    data = text[text.index("DATA;"):]
    header = (
        "ISO-10303-21;\nHEADER;\n"
        "FILE_DESCRIPTION(('Metric fastener nominal geometry'),'2;1');\n"
        f"FILE_NAME('{path.name}','',(''),(''),'Autodesk Inventor','','');\n"
        + schema.group(0) + "\nENDSEC;\n"
    )
    text = header + data
    markers = [getpass.getuser(), os.environ.get("COMPUTERNAME", ""), str(OUT)]
    if any(len(marker) >= 3 and marker.lower() in text.lower() for marker in markers):
        raise ValueError("STEP body retains a local identity/path; review before sharing")
    if re.search(r"[A-Za-z]:[/\\]", text):
        raise ValueError("STEP body retains an absolute Windows path")
    path.write_text(text, encoding="ascii", newline="\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify-with", choices=("inventor", "gmsh"), default="inventor",
                        help="STEP reader; gmsh is an optional faster independent reader")
    args = parser.parse_args()
    if args.verify_with == "gmsh":
        import gmsh
    target = OUT / "step"
    target.mkdir(parents=True, exist_ok=True)
    app = start_inventor()
    inv = InventorConnection()
    inv._app = app
    records = []
    try:
        translator = None
        for index in range(1, app.ApplicationAddIns.Count + 1):
            candidate = app.ApplicationAddIns.Item(index)
            if "STEP" in candidate.DisplayName.upper():
                translator = candidate
                break
        if translator is None:
            raise RuntimeError("Autodesk STEP translator is not installed")
        for part in spec.library():
            doc = app.Documents.Open(str(OUT / "parts" / f"{part.part_number}.ipt"), True)
            before = inv.inspect()
            context = app.TransientObjects.CreateTranslationContext()
            context.Type = 13059
            options = app.TransientObjects.CreateNameValueMap()
            if not translator.HasSaveCopyAsOptions(doc, context, options):
                raise RuntimeError("STEP translator options unavailable")
            for name, value in {"ApplicationProtocolType": 3, "Author": "", "Organization": "", "Authorization": "", "Description": ""}.items():
                try:
                    options.Remove(name)
                except Exception:
                    pass
                options.Add(name, value)
            path = target / f"{part.part_number}.step"
            medium = app.TransientObjects.CreateDataMedium()
            medium.FileName = str(path)
            translator.SaveCopyAs(doc, context, options, medium)
            doc.Close(True)
            clean_header(path)
            if args.verify_with == "gmsh":
                gmsh.initialize()
                try:
                    gmsh.option.setNumber("General.Terminal", 0)
                    # Trimmed conical faces can yield conservative analytic
                    # bounds; use OCC's triangulated bounds for comparison.
                    gmsh.option.setNumber("Geometry.OCCBoundsUseStl", 1)
                    gmsh.model.occ.importShapes(str(path))
                    gmsh.model.occ.synchronize()
                    solids = gmsh.model.getEntities(3)
                    box = gmsh.model.getBoundingBox(-1, -1)
                    after = {"volume_mm3": sum(gmsh.model.occ.getMass(d, t) for d, t in solids),
                             "bbox_mm": {a: [box[i], box[i + 3]] for i, a in enumerate(("x", "y", "z"))}}
                    single_body = len(solids) == 1
                finally:
                    gmsh.finalize()
            else:
                imported = app.Documents.Open(str(path), True)
                after = inv.inspect()
                single_body = imported.ComponentDefinition.SurfaceBodies.Count == 1
                imported.Close(True)
            volume_ok = abs(after["volume_mm3"] - before["volume_mm3"]) <= 1
            bbox_ok = all(abs(after["bbox_mm"][a][i] - before["bbox_mm"][a][i]) <= 0.02
                          for a in ("x", "y", "z") for i in (0, 1))
            if not (volume_ok and bbox_ok and single_body):
                raise ValueError(f"STEP roundtrip changed geometry: {part.part_number}")
            records.append({"part": part.part_number, "file": f"models/{path.name}",
                            "bytes": path.stat().st_size, "volume_mm3": after["volume_mm3"],
                            "bbox_mm": after["bbox_mm"], "single_body": single_body, "status": "PASS"})
            print("STEP PASS", part.part_number, flush=True)
        (OUT / "step_report.json").write_text(json.dumps({"status": "PASS", "reader": args.verify_with, "checked": len(records), "checks": records}, indent=2) + "\n", encoding="utf-8")
    finally:
        app.SilentOperation = True
        app.Quit()


if __name__ == "__main__":
    main()
