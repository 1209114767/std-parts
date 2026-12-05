# Metric Fastener Library

A table-driven Autodesk Inventor example covering 42 metric fasteners in five
families. Geometry, audit logic and the required COM wrapper live in this
repository; no private workspace or MCP server is required.

The `models/` directory includes all **42 AP214 STEP models**. Native Inventor
files can be regenerated locally from the included code.

![One representative from each family](preview/library_overview.png)

| Family | Sizes | Lengths (mm) | Count |
| --- | --- | --- | --- |
| ISO 4762 socket head screw | M3–M6 | 8–25 | 17 |
| ISO 10642 countersunk screw | M3–M5 | 8–20 | 9 |
| ISO 4032 hex nut | M3–M6 | — | 4 |
| ISO 7089 washer | M3–M6 | — | 4 |
| Project hex standoff | M3–M4 | 6, 8, 10, 12 | 8 |

## Run

The dimension table and its 116 consistency checks need only Python 3.10+:

```console
python -X utf8 std_parts_spec.py
```

To independently validate the bundled STEP models without Inventor:

```console
python -m pip install -r requirements-audit.txt
python -X utf8 audit_step_models.py
```

Generating native parts additionally requires Windows, a working Autodesk
Inventor 2026 installation with metric templates and the ISO Metric thread
database, and Python dependencies:

```console
python -m pip install -r requirements.txt
python -X utf8 build_std_parts.py
python -X utf8 audit_std_parts.py
python -X utf8 render_library_overview.py
python -X utf8 export_std_parts.py
```

Generated files go to `output/library_r1/`; set `STD_PARTS_OUTPUT` to another
directory if desired. Build a subset with
`python -X utf8 build_std_parts.py --only ISO7089_M4`.
For faster independent STEP readback, install `gmsh` and run
`python -X utf8 export_std_parts.py --verify-with gmsh` (validated with Gmsh 4.15.2).
The exporter removes file-header identity fields, checks local identity/path
markers, and compares one-body geometry, volume and envelope after reading
the STEP file again. Review output metadata before sharing custom models.
The full-library manifest is only PASS when all 42 records exist. The native audit
opens each part, measures it, and closes without saving changes. Run Inventor
build, audit, export and rendering commands sequentially: simultaneous Inventor
instances opening the same model set can contend for document resources.

## Files and evidence

- `std_parts_spec.py`: dimensions, expected envelopes and analytic volume.
- `build_std_parts.py`: native part generation from those tables.
- `inventor_api.py`, `inventor_runtime.py`: included COM helpers; dimensions
  are converted from millimetres to Inventor's internal centimetres.
- `audit_std_parts.py`: body count, face count, volume and bounding-box checks.
- `render_library_overview.py`: regenerate the five-family preview.
- `export_std_parts.py`: AP214 STEP export with metadata cleanup and readback.
- `audit_step_models.py`: independent Gmsh/OpenCASCADE audit of all 42 models.
- `models/`: complete STEP exchange collection.
- `evidence/`: build and audit records with relative paths only.

The original 42 `.ipt` binaries are deliberately excluded: each contained
local account and workspace metadata. The STEP files have cleared identity
headers and were independently read back. The preview and historical native
audit are included for review; native paths in historical records describe
generated outputs, not bundled files. Rebuild native files locally.
Generated Inventor files may acquire metadata from your installation/template;
review their iProperties and embedded metadata before redistributing them.

## Scope and limits

This is a nominal geometry example, not a certified standards catalogue or
manufacturing drawing. Dimension tables are retained from the source project;
standards conformity, tolerances, grade and coating are not independently
certified. External screw threads are plain shanks, internal tapped holes use
cosmetic threads, and standoffs are tapped through. Mass is an estimate from
analytic volume and a fixed density. Sketches are generated from table values;
full constraint coverage is not claimed.

The historical audit reports 42 passing parts with 0.3 mm envelope tolerance,
6% volume tolerance (18% for chamfered nuts), family-specific face floors and
one solid body per part. This checks gross geometry, not complete production
fitness. The preview is a shaded render, not a material certification.

The publication rebuild and independent STEP audit passed for all 42 parts.
See [validation details](VALIDATION.md) for the exact checks and limits.

## License

The adapted `inventor_api.py` subset retains the upstream MIT notice in
`LICENSES/inventor-mcp-MIT.txt`. No new license grant for the remaining project
files is added in this publication snapshot.
