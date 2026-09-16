from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class Plane(str, Enum):
    OBSERVE = "observe"
    PREPARE = "prepare"
    COMMAND = "command"
    RECOVER = "recover"


class Units(str, Enum):
    MM = "mm"
    INCH = "inch"


class Material(str, Enum):
    FOAM = "foam"
    PLASTER = "plaster"
    WOOD = "wood"
    SOAPSTONE = "soapstone"
    LIMESTONE = "limestone"


STONE = frozenset({Material.SOAPSTONE, Material.LIMESTONE})
ALLOWED_MATERIALS = {m.value for m in Material}


class CellMode(str, Enum):
    DISCONNECTED = "disconnected"
    IDLE = "idle"
    HOLD = "hold"
    RUN = "run"
    ALARM = "alarm"
    HANDOFF = "handoff"


class PassKind(str, Enum):
    ROUGH = "rough"
    FINISH = "finish"


@dataclass(frozen=True)
class AABB:
    min_x: float
    max_x: float
    min_y: float
    max_y: float
    min_z: float
    max_z: float
    units: Units = Units.MM

    def contains(self, x: float, y: float, z: float) -> bool:
        return (
            self.min_x <= x <= self.max_x
            and self.min_y <= y <= self.max_y
            and self.min_z <= z <= self.max_z
        )

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["units"] = self.units.value
        return data


@dataclass(frozen=True)
class Bit:
    name: str
    diameter_mm: float
    stickout_mm: float

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Job:
    job_id: str
    material: Material
    stock: AABB
    bit: Bit
    extract_on: bool
    mesh_digest: str | None = None
    element_id: str | None = None
    world_digest: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "material": self.material.value,
            "stock": self.stock.as_dict(),
            "bit": self.bit.as_dict(),
            "extract_on": self.extract_on,
            "mesh_digest": self.mesh_digest,
            "element_id": self.element_id,
            "world_digest": self.world_digest,
        }


@dataclass
class CellState:
    connected: bool
    live: bool
    mode: CellMode
    x: float
    y: float
    z: float
    units: Units
    spindle_on: bool = False
    job: Job | None = None
    last_pass: str | None = None
    alarm: str | None = None
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "live": self.live,
            "mode": self.mode.value,
            "pose": {"x": self.x, "y": self.y, "z": self.z, "units": self.units.value},
            "spindle_on": self.spindle_on,
            "job": self.job.as_dict() if self.job else None,
            "last_pass": self.last_pass,
            "alarm": self.alarm,
            "notes": list(self.notes),
        }
