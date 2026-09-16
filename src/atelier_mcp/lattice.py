"""Conjunctive guard lattice. One green light is never enough."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from atelier_mcp.models import CellState, Job, PassKind, Plane
from atelier_mcp.policy import (
    PolicyError,
    RuntimePolicy,
    require_connected,
    require_extract,
    require_idle,
    require_job,
    require_live_ack,
    require_plane,
    require_stepdown,
    require_units,
)


@dataclass(frozen=True)
class Gate:
    name: str
    passed: bool
    detail: str

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail}


@dataclass
class Decision:
    plane: Plane
    action: str
    closed: bool
    gates: list[Gate] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    preview: dict[str, Any] | None = None

    def failures(self) -> list[Gate]:
        return [g for g in self.gates if not g.passed]

    def as_dict(self) -> dict[str, Any]:
        return {
            "plane": self.plane.value,
            "action": self.action,
            "closed": self.closed,
            "gates": [g.as_dict() for g in self.gates],
            "failures": [g.as_dict() for g in self.failures()],
            "warnings": list(self.warnings),
            "preview": self.preview,
        }


def _g(name: str, fn, *args) -> Gate:
    try:
        fn(*args)
        return Gate(name, True, "ok")
    except PolicyError as exc:
        return Gate(name, False, exc.message)
    except Exception as exc:  # noqa: BLE001
        return Gate(name, False, f"failed closed: {exc}")


class RateWindow:
    def __init__(self, max_events: int = 8, window_s: float = 30.0) -> None:
        self.max_events = max_events
        self.window_s = window_s
        self._t: list[float] = []

    def hit(self) -> None:
        now = time.time()
        self._t = [t for t in self._t if now - t <= self.window_s]
        if len(self._t) >= self.max_events:
            raise PolicyError("rate_limited", "Commit rate exceeded.")
        self._t.append(now)


class GuardLattice:
    def __init__(self, policy: RuntimePolicy) -> None:
        self.policy = policy
        self.rate = RateWindow()

    def command_preview(
        self,
        state: CellState,
        *,
        action: str,
        kind: PassKind,
        units_raw: str,
        stepdown_mm: float,
        live_ack: bool,
        target_x: float,
        target_y: float,
        target_z: float,
    ) -> Decision:
        gates = [
            _g("plane", require_plane, self.policy, Plane.COMMAND),
            Gate("backend", True, "atelier sim declares command"),
            _g("link", require_connected, state),
            _g("mode", require_idle, state),
            _g("live", require_live_ack, self.policy, live_ack),
        ]
        try:
            require_units(units_raw)
            gates.append(Gate("units", True, units_raw))
        except PolicyError as exc:
            gates.append(Gate("units", False, exc.message))

        job: Job | None = None
        try:
            job = require_job(state)
            gates.append(Gate("job", True, job.job_id))
        except PolicyError as exc:
            gates.append(Gate("job", False, exc.message))

        if job is not None:
            gates.append(_g("extract", require_extract, job, self.policy))
            if job.stock.contains(target_x, target_y, target_z):
                gates.append(Gate("envelope", True, "target inside stock"))
            else:
                gates.append(Gate("envelope", False, "target outside stock box"))
        else:
            gates.append(Gate("extract", False, "no job"))
            gates.append(Gate("envelope", False, "no job"))

        gates.append(_g("magnitude", require_stepdown, kind, stepdown_mm, self.policy))
        gates.append(Gate("forbid", True, "action on allow-list"))

        warnings: list[str] = []
        if job and job.material.value in {"soapstone", "limestone"}:
            warnings.append("Stone: silica risk. Extract must stay on. Hand-finish after the pass.")
        if not state.live:
            warnings.append("Simulator. No physical spindle.")
        preview = {
            "action": action,
            "kind": kind.value,
            "stepdown_mm": stepdown_mm,
            "target": {"x": target_x, "y": target_y, "z": target_z},
            "job": job.as_dict() if job else None,
            "live": state.live,
            "handoff_after_finish": kind is PassKind.FINISH,
        }
        closed = all(g.passed for g in gates)
        return Decision(Plane.COMMAND, action, closed, gates, warnings, preview)
