from __future__ import annotations

from atelier_mcp.models import AABB, Bit, CellMode, CellState, Job, Material, PassKind, Units


class SimCell:
    """In-process atelier cell. Default backend. No serial."""

    def __init__(self) -> None:
        self._mode = CellMode.IDLE
        self._x = 0.0
        self._y = 0.0
        self._z = 20.0
        self._job: Job | None = None
        self._last_pass: str | None = None
        self._alarm: str | None = None
        self._spindle = False

    def status(self) -> CellState:
        return CellState(
            connected=True,
            live=False,
            mode=self._mode,
            x=self._x,
            y=self._y,
            z=self._z,
            units=Units.MM,
            spindle_on=self._spindle,
            job=self._job,
            last_pass=self._last_pass,
            alarm=self._alarm,
            notes=["simulator"],
        )

    def bind(
        self,
        job_id: str,
        material: Material,
        stock: AABB,
        bit: Bit,
        extract_on: bool,
        mesh_digest: str | None = None,
        element_id: str | None = None,
        world_digest: str | None = None,
    ) -> CellState:
        self._job = Job(
            job_id=job_id,
            material=material,
            stock=stock,
            bit=bit,
            extract_on=extract_on,
            mesh_digest=mesh_digest,
            element_id=element_id,
            world_digest=world_digest,
        )
        self._mode = CellMode.IDLE
        self._last_pass = None
        return self.status()

    def run_pass(self, kind: PassKind, x: float, y: float, z: float) -> CellState:
        self._x, self._y, self._z = x, y, z
        self._last_pass = kind.value
        self._spindle = False
        self._mode = CellMode.HANDOFF if kind is PassKind.FINISH else CellMode.IDLE
        return self.status()

    def hold(self) -> CellState:
        if self._mode is CellMode.RUN:
            self._mode = CellMode.HOLD
        return self.status()

    def stop(self) -> CellState:
        self._spindle = False
        self._mode = CellMode.ALARM
        self._alarm = "E-STOP"
        return self.status()

    def clear(self) -> CellState:
        self._alarm = None
        self._mode = CellMode.IDLE
        return self.status()

    def handoff(self) -> CellState:
        self._spindle = False
        self._mode = CellMode.HANDOFF
        return self.status()
