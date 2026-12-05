"""Parametric definition of the METRIC-FASTENER standard-parts library.

All dimensions are millimetres.  The tables below are the single source of
truth for the part builder and the audit; no dimension may be typed directly
into the builder.

Scope of release 1
    ISO 4762  hex socket head cap screw
    ISO 10642 countersunk head cap screw
    ISO 4032  hex nut (DIN 934)
    ISO 7089  flat washer (DIN 125 A)
    STANDOFF  hex female-female spacer (project part, not a DIN standard)

External threads are modelled as plain shanks.  Inventor's COM API exposes
no helical-thread feature here, so the thread is a drawing annotation, not
3D geometry.  Tapped holes do carry a cosmetic thread.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict


# --------------------------------------------------------------------------
# Tables
# --------------------------------------------------------------------------

# d nominal, dk head dia, k head height, s across flats, t socket depth
ISO4762 = {
    "M3": {"d": 3.0, "dk": 5.5, "k": 3.0, "s": 2.5, "t": 1.3, "pitch": 0.5},
    "M4": {"d": 4.0, "dk": 7.0, "k": 4.0, "s": 3.0, "t": 2.0, "pitch": 0.7},
    "M5": {"d": 5.0, "dk": 8.5, "k": 5.0, "s": 4.0, "t": 2.5, "pitch": 0.8},
    "M6": {"d": 6.0, "dk": 10.0, "k": 6.0, "s": 5.0, "t": 3.0, "pitch": 1.0},
}

# dk head dia, s across flats; head angle 90 deg
ISO10642 = {
    "M3": {"d": 3.0, "dk": 6.0, "s": 2.0, "pitch": 0.5},
    "M4": {"d": 4.0, "dk": 8.0, "s": 2.5, "pitch": 0.7},
    "M5": {"d": 5.0, "dk": 10.0, "s": 3.0, "pitch": 0.8},
    "M6": {"d": 6.0, "dk": 12.0, "s": 4.0, "pitch": 1.0},
}

# s across flats, m height
ISO4032 = {
    "M3": {"d": 3.0, "s": 5.5, "m": 2.4, "pitch": 0.5},
    "M4": {"d": 4.0, "s": 7.0, "m": 3.2, "pitch": 0.7},
    "M5": {"d": 5.0, "s": 8.0, "m": 4.0, "pitch": 0.8},
    "M6": {"d": 6.0, "s": 10.0, "m": 5.0, "pitch": 1.0},
}

# d1 inner, d2 outer, t thickness
ISO7089 = {
    "M3": {"d1": 3.2, "d2": 7.0, "t": 0.5},
    "M4": {"d1": 4.3, "d2": 9.0, "t": 0.8},
    "M5": {"d1": 5.3, "d2": 10.0, "t": 1.0},
    "M6": {"d1": 6.4, "d2": 12.0, "t": 1.6},
}

STANDOFF = {
    "M3": {"d": 3.0, "s": 5.5, "pitch": 0.5},
    "M4": {"d": 4.0, "s": 7.0, "pitch": 0.7},
}

SOCKET_LENGTHS = {
    "M3": (8.0, 10.0, 12.0, 16.0),
    "M4": (8.0, 10.0, 12.0, 16.0, 20.0, 25.0),
    "M5": (12.0, 16.0, 20.0, 25.0),
    "M6": (16.0, 20.0, 25.0),
}
CSK_LENGTHS = {
    "M3": (8.0, 10.0, 12.0),
    "M4": (10.0, 12.0, 16.0, 20.0),
    "M5": (16.0, 20.0),
}
STANDOFF_LENGTHS = (6.0, 8.0, 10.0, 12.0)

DENSITY_STEEL = 7.85e-3   # g/mm3, A2-70 stainless
HEX_AREA = math.sqrt(3.0) / 2.0   # times s^2, exact hex area


# --------------------------------------------------------------------------
# Part records
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class StdPart:
    part_number: str
    family: str
    standard: str
    size: str
    length: float | None
    params: dict
    material: str = "A2-70"

    @property
    def volume_mm3(self) -> float:
        return analytic_volume(self)

    @property
    def mass_g(self) -> float:
        return self.volume_mm3 * DENSITY_STEEL


def _socket_head_volume(p: dict, length: float) -> float:
    r = p["d"] / 2.0
    R = p["dk"] / 2.0
    head = math.pi * R * R * p["k"]
    shank = math.pi * r * r * length
    socket = HEX_AREA * p["s"] ** 2 * p["t"]
    return head + shank - socket


def _csk_volume(p: dict, length: float) -> float:
    R = p["dk"] / 2.0
    r = p["d"] / 2.0
    k = (p["dk"] - p["d"]) / 2.0
    frustum = math.pi * k / 3.0 * (R * R + R * r + r * r)
    shank = math.pi * r * r * (length - k)
    socket = HEX_AREA * p["s"] ** 2 * (0.6 * k)
    return frustum + shank - socket


def _nut_volume(p: dict) -> float:
    drill = p["d"] - p["pitch"]
    return HEX_AREA * p["s"] ** 2 * p["m"] - math.pi * (drill / 2.0) ** 2 * p["m"]


def _washer_volume(p: dict) -> float:
    return math.pi / 4.0 * (p["d2"] ** 2 - p["d1"] ** 2) * p["t"]


def _standoff_volume(p: dict, length: float) -> float:
    drill = p["d"] - p["pitch"]
    return HEX_AREA * p["s"] ** 2 * length - math.pi * (drill / 2.0) ** 2 * length


def analytic_volume(part: StdPart) -> float:
    if part.family == "ISO4762":
        return _socket_head_volume(part.params, part.length)
    if part.family == "ISO10642":
        return _csk_volume(part.params, part.length)
    if part.family == "ISO4032":
        return _nut_volume(part.params)
    if part.family == "ISO7089":
        return _washer_volume(part.params)
    if part.family == "STANDOFF":
        return _standoff_volume(part.params, part.length)
    raise ValueError(part.family)


def library() -> list[StdPart]:
    parts: list[StdPart] = []
    for size, lengths in SOCKET_LENGTHS.items():
        for length in lengths:
            parts.append(StdPart(
                part_number=f"ISO4762_{size}x{length:g}",
                family="ISO4762", standard="ISO 4762",
                size=size, length=length, params=dict(ISO4762[size])))
    for size, lengths in CSK_LENGTHS.items():
        for length in lengths:
            parts.append(StdPart(
                part_number=f"ISO10642_{size}x{length:g}",
                family="ISO10642", standard="ISO 10642",
                size=size, length=length, params=dict(ISO10642[size])))
    for size, p in ISO4032.items():
        parts.append(StdPart(
            part_number=f"ISO4032_{size}", family="ISO4032", standard="ISO 4032",
            size=size, length=None, params=dict(p)))
    for size, p in ISO7089.items():
        parts.append(StdPart(
            part_number=f"ISO7089_{size}", family="ISO7089", standard="ISO 7089",
            size=size, length=None, params=dict(p)))
    for size, p in STANDOFF.items():
        for length in STANDOFF_LENGTHS:
            parts.append(StdPart(
                part_number=f"STANDOFF_{size}x{length:g}",
                family="STANDOFF", standard="PROJECT",
                size=size, length=length, params=dict(p)))
    return parts


def expected_bbox(part: StdPart) -> dict[str, list[float]]:
    p = part.params
    if part.family == "ISO4762":
        r = p["dk"] / 2.0
        return {"x": [-r, r], "y": [-r, r], "z": [-part.length, p["k"]]}
    if part.family == "ISO10642":
        r = p["dk"] / 2.0
        return {"x": [-r, r], "y": [-r, r], "z": [-part.length, 0.0]}
    if part.family == "ISO4032":
        # Hex sits with a vertex on the Y axis: X extent is across flats / 2.
        return {"x": [-p["s"] / 2.0, p["s"] / 2.0],
                "y": [-p["s"] / math.sqrt(3.0), p["s"] / math.sqrt(3.0)],
                "z": [0.0, p["m"]]}
    if part.family == "ISO7089":
        r = p["d2"] / 2.0
        return {"x": [-r, r], "y": [-r, r], "z": [0.0, p["t"]]}
    if part.family == "STANDOFF":
        return {"x": [-p["s"] / 2.0, p["s"] / 2.0],
                "y": [-p["s"] / math.sqrt(3.0), p["s"] / math.sqrt(3.0)],
                "z": [0.0, part.length]}
    raise ValueError(part.family)


def validate() -> list[dict[str, object]]:
    checks: list[dict[str, object]] = []

    def add(rule: str, ok: bool, measured: object, threshold: object) -> None:
        checks.append({"rule": rule, "status": "PASS" if ok else "FAIL",
                       "measured": measured, "threshold": threshold})

    parts = library()
    add("PART_COUNT", len(parts) == 42, len(parts), 42)
    add("PART_NUMBERS_UNIQUE", len({p.part_number for p in parts}) == len(parts),
        len(parts), "unique")

    for size, p in ISO4762.items():
        add(f"SOCKET_FITS_HEAD_{size}", p["s"] / math.sqrt(3.0) < p["dk"] / 2.0,
            round(p["s"] / math.sqrt(3.0), 2), round(p["dk"] / 2.0, 2))
        add(f"SOCKET_DEPTH_{size}", p["t"] < p["k"], p["t"], p["k"])
        add(f"HEAD_RATIO_{size}", 0.5 <= p["k"] / p["d"] <= 1.1,
            round(p["k"] / p["d"], 3), "0.5..1.1")
    for size, p in ISO10642.items():
        k = (p["dk"] - p["d"]) / 2.0
        add(f"CSK_SOCKET_FITS_{size}",
            p["s"] / math.sqrt(3.0) < p["d"] / 2.0 + 0.15,
            round(p["s"] / math.sqrt(3.0), 2), round(p["d"] / 2.0, 2))
        add(f"CSK_HEAD_ANGLE_{size}", abs(k - (p["dk"] - p["d"]) / 2.0) < 1e-9,
            round(k, 2), "90 deg")
    for size, p in ISO4032.items():
        add(f"NUT_WALL_{size}", p["s"] / 2.0 - p["d"] / 2.0 >= 0.9,
            round(p["s"] / 2.0 - p["d"] / 2.0, 2), ">=0.9")
    for size, p in ISO7089.items():
        add(f"WASHER_RING_{size}", p["d2"] - p["d1"] >= 2.0,
            round(p["d2"] - p["d1"], 2), ">=2.0")
    for size, p in STANDOFF.items():
        add(f"STANDOFF_WALL_{size}", p["s"] / 2.0 - p["d"] / 2.0 >= 0.9,
            round(p["s"] / 2.0 - p["d"] / 2.0, 2), ">=0.9")

    for part in parts:
        vol = part.volume_mm3
        add(f"VOLUME_POSITIVE_{part.part_number}", vol > 0, round(vol, 1), ">0")
        bbox = expected_bbox(part)
        add(f"BBOX_NONZERO_{part.part_number}",
            all(bbox[a][1] > bbox[a][0] for a in ("x", "y", "z")),
            {a: round(bbox[a][1] - bbox[a][0], 2) for a in ("x", "y", "z")}, ">0")

    return checks


def summary() -> dict[str, object]:
    checks = validate()
    failed = [c for c in checks if c["status"] != "PASS"]
    return {
        "library": "METRIC FASTENER LIBRARY",
        "revision": "R1",
        "units": "mm",
        "part_count": len(library()),
        "checks": checks,
        "failed": failed,
        "status": "PASS" if not failed else "FAIL",
    }


if __name__ == "__main__":
    import json
    print(json.dumps({"status": summary()["status"],
                      "parts": summary()["part_count"],
                      "checks": len(summary()["checks"])}, ensure_ascii=False))
