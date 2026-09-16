from __future__ import annotations

from typing import Any

from atelier_mcp.models import Plane


def ok(plane: Plane, data: Any, *, warnings: list[str] | None = None) -> dict[str, Any]:
    return {"ok": True, "plane": plane.value, "data": data, "error": None, "warnings": warnings or []}


def err(plane: Plane, code: str, message: str, *, data: Any = None) -> dict[str, Any]:
    return {
        "ok": False,
        "plane": plane.value,
        "data": data,
        "error": {"code": code, "message": message},
        "warnings": [],
    }
