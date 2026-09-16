"""Static path inspection. Not a simulator. Not a safety proof."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from atelier_mcp.models import AABB, Job


WORD = re.compile(r"([A-Za-z])\s*([+-]?(?:\d+\.?\d*|\.\d+))")


@dataclass
class PathReport:
    lines: int = 0
    motion_lines: int = 0
    min_x: float | None = None
    max_x: float | None = None
    min_y: float | None = None
    max_y: float | None = None
    min_z: float | None = None
    max_z: float | None = None
    path_length: float = 0.0
    uses_g53: bool = False
    uses_g28: bool = False
    units_word: str | None = None
    findings: list[dict[str, str]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "lines": self.lines,
            "motion_lines": self.motion_lines,
            "extents": {
                "min_x": self.min_x,
                "max_x": self.max_x,
                "min_y": self.min_y,
                "max_y": self.max_y,
                "min_z": self.min_z,
                "max_z": self.max_z,
            },
            "path_length": round(self.path_length, 4),
            "uses_g53": self.uses_g53,
            "uses_g28": self.uses_g28,
            "units_word": self.units_word,
            "findings": self.findings,
            "disclaimer": "Static inspection only. Does not prove the path is safe to run.",
        }


def inspect_path(source: str, job: Job | None = None) -> PathReport:
    report = PathReport()
    x = y = z = 0.0
    for raw in source.splitlines():
        line = raw.split(";", 1)[0].split("(", 1)[0].strip()
        if not line:
            continue
        report.lines += 1
        words = {m.group(1).upper(): m.group(2) for m in WORD.finditer(line)}
        if "G" in words:
            g = int(float(words["G"]))
            if g == 20:
                report.units_word = "inch"
            if g == 21:
                report.units_word = "mm"
            if g == 53:
                report.uses_g53 = True
                report.findings.append({"severity": "warn", "code": "g53", "message": "G53 machine coords."})
            if g in {28, 30}:
                report.uses_g28 = True
                report.findings.append({"severity": "warn", "code": "homing", "message": "G28/G30 present."})
        moving = any(a in words for a in "XYZ")
        if moving:
            report.motion_lines += 1
            nx = float(words["X"]) if "X" in words else x
            ny = float(words["Y"]) if "Y" in words else y
            nz = float(words["Z"]) if "Z" in words else z
            report.path_length += math.sqrt((nx - x) ** 2 + (ny - y) ** 2 + (nz - z) ** 2)
            for attr, val in (("min_x", nx), ("max_x", nx), ("min_y", ny), ("max_y", ny), ("min_z", nz), ("max_z", nz)):
                cur = getattr(report, attr)
                if cur is None:
                    setattr(report, attr, val)
                elif "min" in attr:
                    setattr(report, attr, min(cur, val))
                else:
                    setattr(report, attr, max(cur, val))
            x, y, z = nx, ny, nz

    if report.lines == 0:
        report.findings.append({"severity": "error", "code": "empty", "message": "No G-code words."})
    if report.units_word is None:
        report.findings.append({"severity": "warn", "code": "units_unspecified", "message": "No G20/G21."})
    if job is not None:
        _against_stock(report, job.stock)
    return report


def _against_stock(report: PathReport, stock: AABB) -> None:
    pairs = (
        ("min_x", stock.min_x, True),
        ("max_x", stock.max_x, False),
        ("min_y", stock.min_y, True),
        ("max_y", stock.max_y, False),
        ("min_z", stock.min_z, True),
        ("max_z", stock.max_z, False),
    )
    for attr, limit, is_min in pairs:
        val = getattr(report, attr)
        if val is None:
            continue
        if is_min and val < limit - 1e-9:
            report.findings.append(
                {"severity": "error", "code": "outside_stock", "message": f"{attr}={val} < stock {limit}"}
            )
        if not is_min and val > limit + 1e-9:
            report.findings.append(
                {"severity": "error", "code": "outside_stock", "message": f"{attr}={val} > stock {limit}"}
            )
