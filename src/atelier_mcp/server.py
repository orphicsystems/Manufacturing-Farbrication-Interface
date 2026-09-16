from __future__ import annotations

from typing import Any

from atelier_mcp.models import PassKind
from atelier_mcp.runtime import AtelierRuntime

_RT: AtelierRuntime | None = None


def get_runtime() -> AtelierRuntime:
    global _RT
    if _RT is None:
        _RT = AtelierRuntime()
    return _RT


def create_server():
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP(
        "atelier-mcp",
        instructions=(
            "Atelier MCP is observe-first. Bind a job (stock, bit, material) before any pass. "
            "request_rough / request_finish_pass return a preview and a server-minted token. "
            "Never invent a token. Never send raw G-code. A finish pass ends in hand-off; "
            "the human finishes the work. Read SAFETY.md before ATELIER_MCP_ALLOW_COMMAND=1."
        ),
    )

    @mcp.tool()
    def capabilities() -> dict[str, Any]:
        """Declare planes, allow-listed materials, forbidden tools, lattice gates."""
        return get_runtime().capabilities()

    @mcp.tool()
    def cell_status() -> dict[str, Any]:
        """Observe pose, mode, bound job, last pass."""
        return get_runtime().cell_status()

    @mcp.tool()
    def bind_job(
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
        """Prepare: declare stock box, bit, material. Stone requires extract_on=true."""
        return get_runtime().bind_job(
            job_id,
            material,
            stock,
            bit,
            extract_on,
            units=units,
            mesh_digest=mesh_digest,
            element_id=element_id,
            world_digest=world_digest,
        )

    @mcp.tool()
    def inspect_program(source: str) -> dict[str, Any]:
        """Static G-code inspection against the bound stock. Not a safety proof."""
        return get_runtime().inspect_program(source)

    @mcp.tool()
    def request_rough(
        units: str,
        stepdown_mm: float,
        target_x: float,
        target_y: float,
        target_z: float,
        live_ack: bool = False,
        confirmation_token: str | None = None,
        mesh_digest: str | None = None,
    ) -> dict[str, Any]:
        """Command: preview or commit a roughing pass. Token-bound."""
        return get_runtime().request_pass(
            PassKind.ROUGH,
            units=units,
            stepdown_mm=stepdown_mm,
            target_x=target_x,
            target_y=target_y,
            target_z=target_z,
            live_ack=live_ack,
            confirmation_token=confirmation_token,
            mesh_digest=mesh_digest,
        )

    @mcp.tool()
    def request_finish_pass(
        units: str,
        stepdown_mm: float,
        target_x: float,
        target_y: float,
        target_z: float,
        live_ack: bool = False,
        confirmation_token: str | None = None,
        mesh_digest: str | None = None,
    ) -> dict[str, Any]:
        """Command: preview or commit a finish pass. Ends in hand-off, not a shipped piece."""
        return get_runtime().request_pass(
            PassKind.FINISH,
            units=units,
            stepdown_mm=stepdown_mm,
            target_x=target_x,
            target_y=target_y,
            target_z=target_z,
            live_ack=live_ack,
            confirmation_token=confirmation_token,
            mesh_digest=mesh_digest,
        )

    @mcp.tool()
    def mark_handoff() -> dict[str, Any]:
        """Declare hand-finish. Does not move the machine."""
        return get_runtime().mark_handoff()

    @mcp.tool()
    def feed_hold() -> dict[str, Any]:
        """Recover: controlled stop."""
        return get_runtime().feed_hold()

    @mcp.tool()
    def emergency_stop() -> dict[str, Any]:
        """Recover: immediate halt."""
        return get_runtime().emergency_stop()

    return mcp


def run() -> None:
    create_server().run()
