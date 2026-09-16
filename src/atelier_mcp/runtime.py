from __future__ import annotations

import os
from typing import Any

from atelier_mcp.adapters.sim import SimCell
from atelier_mcp.envelope import err, ok
from atelier_mcp.gcode import inspect_path
from atelier_mcp.lattice import GuardLattice
from atelier_mcp.models import AABB, Bit, PassKind, Plane, Units
from atelier_mcp.policy import PolicyError, RuntimePolicy, require_material
from atelier_mcp.tokens import TokenError, TokenGate, payload_digest


def policy_from_env() -> RuntimePolicy:
    return RuntimePolicy(
        live=os.environ.get("ATELIER_MCP_LIVE", "0") == "1",
        allow_command=os.environ.get("ATELIER_MCP_ALLOW_COMMAND", "0") == "1",
        allow_recover=os.environ.get("ATELIER_MCP_ALLOW_RECOVER", "1") == "1",
        max_stepdown_mm=float(os.environ.get("ATELIER_MCP_MAX_STEPDOWN_MM", "2.0")),
        max_finish_stepdown_mm=float(os.environ.get("ATELIER_MCP_MAX_FINISH_MM", "0.4")),
    )


class AtelierRuntime:
    def __init__(self, policy: RuntimePolicy | None = None, cell: SimCell | None = None) -> None:
        self.policy = policy or policy_from_env()
        self.cell = cell or SimCell()
        self.lattice = GuardLattice(self.policy)
        self.tokens = TokenGate()

    def capabilities(self) -> dict[str, Any]:
        return ok(
            Plane.OBSERVE,
            {
                "planes": {
                    "observe": True,
                    "prepare": True,
                    "command": self.policy.allow_command,
                    "recover": self.policy.allow_recover,
                },
                "functions": ["request_rough", "request_finish_pass", "mark_handoff"],
                "forbidden": ["send_gcode", "request_jog", "stream_program", "follow_mesh"],
                "materials": ["foam", "plaster", "wood", "soapstone", "limestone"],
                "policy": {
                    "live": self.policy.live,
                    "allow_command": self.policy.allow_command,
                    "max_stepdown_mm": self.policy.max_stepdown_mm,
                    "max_finish_stepdown_mm": self.policy.max_finish_stepdown_mm,
                },
                "lattice": [
                    "plane",
                    "backend",
                    "link",
                    "mode",
                    "job",
                    "units",
                    "extract",
                    "envelope",
                    "magnitude",
                    "live",
                    "token_binding",
                    "forbid",
                ],
            },
        )

    def cell_status(self) -> dict[str, Any]:
        return ok(Plane.OBSERVE, self.cell.status().as_dict())

    def bind_job(
        self,
        job_id: str,
        material: str,
        stock: dict[str, float],
        bit: dict[str, Any],
        extract_on: bool,
        units: str = "mm",
        mesh_digest: str | None = None,
        element_id: str | None = None,
        world_digest: str | None = None,
    ) -> dict[str, Any]:
        try:
            mat = require_material(material)
            if units.strip().lower() not in {"mm", "millimeter"}:
                raise PolicyError("units_required", "bind_job stock must be declared in mm in v0.1.")
        except PolicyError as exc:
            return err(Plane.PREPARE, exc.code, exc.message)
        box = AABB(
            min_x=float(stock["min_x"]),
            max_x=float(stock["max_x"]),
            min_y=float(stock["min_y"]),
            max_y=float(stock["max_y"]),
            min_z=float(stock["min_z"]),
            max_z=float(stock["max_z"]),
            units=Units.MM,
        )
        cutter = Bit(
            name=str(bit.get("name", "bit")),
            diameter_mm=float(bit["diameter_mm"]),
            stickout_mm=float(bit["stickout_mm"]),
        )
        state = self.cell.bind(
            job_id,
            mat,
            box,
            cutter,
            bool(extract_on),
            mesh_digest=mesh_digest,
            element_id=element_id,
            world_digest=world_digest,
        )
        return ok(Plane.PREPARE, state.as_dict())

    def inspect_program(self, source: str) -> dict[str, Any]:
        report = inspect_path(source, self.cell.status().job)
        return ok(Plane.PREPARE, report.as_dict())

    def mark_handoff(self) -> dict[str, Any]:
        state = self.cell.handoff()
        return ok(
            Plane.PREPARE,
            {
                "state": state.as_dict(),
                "note": "Spindle considered stopped. Hand-finish is the human's job. This is not a motion permit.",
            },
        )

    def feed_hold(self) -> dict[str, Any]:
        if not self.policy.allow_recover:
            return err(Plane.RECOVER, "recover_disabled", "Recover plane disabled.")
        return ok(Plane.RECOVER, self.cell.hold().as_dict())

    def emergency_stop(self) -> dict[str, Any]:
        if not self.policy.allow_recover:
            return err(Plane.RECOVER, "recover_disabled", "Recover plane disabled.")
        return ok(Plane.RECOVER, self.cell.stop().as_dict())

    def request_pass(
        self,
        kind: PassKind,
        *,
        units: str,
        stepdown_mm: float,
        target_x: float,
        target_y: float,
        target_z: float,
        live_ack: bool = False,
        confirmation_token: str | None = None,
        mesh_digest: str | None = None,
    ) -> dict[str, Any]:
        action = "request_rough" if kind is PassKind.ROUGH else "request_finish_pass"
        state = self.cell.status()
        job = state.job
        payload = {
            "job_id": job.job_id if job else None,
            "kind": kind.value,
            "live_ack": bool(live_ack),
            "mesh_digest": mesh_digest if mesh_digest is not None else (job.mesh_digest if job else None),
            "stepdown_mm": float(stepdown_mm),
            "target": {"x": float(target_x), "y": float(target_y), "z": float(target_z)},
            "units": units,
        }
        digest = payload_digest(action, payload)
        decision = self.lattice.command_preview(
            state,
            action=action,
            kind=kind,
            units_raw=units,
            stepdown_mm=float(stepdown_mm),
            live_ack=live_ack,
            target_x=float(target_x),
            target_y=float(target_y),
            target_z=float(target_z),
        )
        if job and mesh_digest and job.mesh_digest and mesh_digest != job.mesh_digest:
            return err(
                Plane.COMMAND,
                "mesh_mismatch",
                "Call mesh_digest does not match the bound job.",
                data=decision.as_dict(),
            )
        if not decision.closed:
            return err(Plane.COMMAND, "lattice_open", "Guard lattice is open.", data=decision.as_dict())

        if not confirmation_token:
            pending = self.tokens.issue(action, digest, decision.preview or {})
            return ok(
                Plane.COMMAND,
                {
                    "status": "preview",
                    "confirmation_token": pending.token,
                    "payload_digest": digest,
                    "lattice": decision.as_dict(),
                    "instruction": (
                        "Show the preview to a human. Do not invent a token. "
                        "Repeat every argument with confirmation_token to commit. "
                        "A finish pass ends in hand-off, not a shipped sculpture."
                    ),
                },
                warnings=decision.warnings,
            )

        try:
            self.tokens.consume(confirmation_token, action, digest)
        except TokenError as exc:
            return err(Plane.COMMAND, exc.code, exc.message, data=decision.as_dict())

        try:
            self.lattice.rate.hit()
        except PolicyError as exc:
            return err(Plane.COMMAND, exc.code, exc.message)

        state = self.cell.run_pass(kind, float(target_x), float(target_y), float(target_z))
        return ok(
            Plane.COMMAND,
            {
                "status": "committed",
                "state": state.as_dict(),
                "lattice": decision.as_dict(),
            },
            warnings=decision.warnings,
        )
