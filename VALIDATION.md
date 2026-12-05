# Publication validation

The included code generated all 42 native parts in a temporary output
directory on Windows with Autodesk Inventor 2026. The build manifest reports
42 passing bounding-box checks and no failures.

All 42 public AP214 STEP files were exported using the Autodesk STEP
translator. File-header identity fields were removed; raw and decoded STEP
strings were reviewed for local account, workstation, absolute paths and
customer information. The remaining named content describes the parts,
generic material and STEP representation. Original IPT files are excluded.

`audit_step_models.py` independently opened every final STEP file with
Gmsh 4.15.2 / OpenCASCADE: **42 PASS, 0 FAIL**. It checks one solid body,
family-specific face floors, analytic volume (6%, or 18% for chamfered nuts),
and nominal bounding boxes within 0.3 mm. Trimmed-surface bounds use
`Geometry.OCCBoundsUseStl=1`. See `evidence/step_audit.json`; the public manifest
also supplies a SHA-256 for each model.

Additional checks: 116 dimension-table checks passed; all Python files parsed;
the five-family preview was visually inspected; no original IPT, private key,
absolute workstation path or generated cache is included in the publication.

`evidence/historical_native_audit.json` is the original project's earlier
42-part native audit, with paths sanitized. It is historical evidence. The
publication run's repeated native audit and preview-regeneration commands
were stopped after concurrent Inventor sessions contended for resources;
they are not claimed as complete in this run. Run native build, audit,
export and rendering commands sequentially. The shipped STEP collection
was fully verified through the separate independent audit described above.

These checks establish gross geometry and readable interchange files, not
standards certification, material properties, manufacturing tolerances or
full sketch-constraint coverage.
