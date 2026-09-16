from __future__ import annotations

from dataclasses import dataclass

from atelier_mcp.models import (
    ALLOWED_MATERIALS,
    STONE,
    CellState,
    Job,
    Material,
    PassKind,
    Plane,
    Units,
)


class PolicyError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class RuntimePolicy:
    live: bool
    allow_command: bool
    allow_recover: bool = True
    max_stepdown_mm: float = 2.0
    max_finish_stepdown_mm: float = 0.4
    require_extract_on_stone: bool = True


def require_plane(policy: RuntimePolicy, plane: Plane) -> None:
    if plane is Plane.COMMAND and not policy.allow_command:
        raise PolicyError(
            "command_disabled",
            "Command plane disabled. Set ATELIER_MCP_ALLOW_COMMAND=1 after SAFETY.md.",
        )
    if plane is Plane.RECOVER and not policy.allow_recover:
        raise PolicyError("recover_disabled", "Recover plane disabled.")


def require_connected(state: CellState) -> None:
    if not state.connected:
        raise PolicyError("not_connected", "Cell is not connected.")


def require_idle(state: CellState) -> None:
    if state.mode.value not in {"idle", "handoff"}:
        raise PolicyError("not_idle", f"Mode is '{state.mode.value}', expected idle.")
    if state.alarm:
        raise PolicyError("alarm_active", f"Alarm: {state.alarm}")


def require_live_ack(policy: RuntimePolicy, live_ack: bool) -> None:
    if policy.live and not live_ack:
        raise PolicyError("live_ack_required", "Live hardware requires live_ack=true.")


def require_units(raw: str) -> Units:
    v = raw.strip().lower()
    if v in {"mm", "millimeter", "millimetre"}:
        return Units.MM
    if v in {"inch", "in"}:
        return Units.INCH
    raise PolicyError("units_required", "Units must be explicit: 'mm' or 'inch'.")


def require_job(state: CellState) -> Job:
    if state.job is None:
        raise PolicyError("no_job", "Bind a job before a pass (stock, bit, material).")
    return state.job


def require_material(name: str) -> Material:
    key = name.strip().lower()
    if key not in ALLOWED_MATERIALS:
        raise PolicyError(
            "material_forbidden",
            f"'{name}' is not on the atelier allow-list: {sorted(ALLOWED_MATERIALS)}.",
        )
    return Material(key)


def require_extract(job: Job, policy: RuntimePolicy) -> None:
    if policy.require_extract_on_stone and job.material in STONE and not job.extract_on:
        raise PolicyError(
            "extract_required",
            f"{job.material.value} requires extract_on=true (silica / dust gate).",
        )


def require_stepdown(kind: PassKind, stepdown_mm: float, policy: RuntimePolicy) -> None:
    if stepdown_mm <= 0:
        raise PolicyError("stepdown_invalid", "Stepdown must be positive.")
    cap = policy.max_finish_stepdown_mm if kind is PassKind.FINISH else policy.max_stepdown_mm
    if stepdown_mm > cap:
        raise PolicyError("stepdown_too_large", f"{stepdown_mm} mm exceeds {cap} mm for {kind.value}.")


def require_point_in_stock(job: Job, x: float, y: float, z: float) -> None:
    if not job.stock.contains(x, y, z):
        raise PolicyError("outside_stock", f"({x}, {y}, {z}) is outside the declared stock box.")
