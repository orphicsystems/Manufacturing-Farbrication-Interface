# Atelier MCP

## Organization

**Notation Systems Inc** is a scientific computing and systems engineering company developing computational instruments, software, and interactive environments for understanding and building physical and virtual systems.

Its development direction connects measurement, state estimation and sensor fusion, scientific modelling, simulation, and execution, from materials and machines to interactive worlds.

As the parent organization, it operates through three divisions:

| Division | Focus |
| --- | --- |
| **Notations Gaming** | Games, graphics, world building, interactive environments, and gameplay simulation |
| **Notations Manufacturing** | Design, machinery integration, process development, fabrication, and production systems |
| **Notations Laboratories** | Research and experimental validation in scientific computing, measurement, physics and chemistry modelling, materials, and simulation |

**Repository role:** **Notations Manufacturing**. Atelier MCP provides an observe-first machine interface with an in-process simulator and bounded, token-gated rough and finish passes. It is a machine-interface workload for future measurement, modelling, and execution integration. Live operation remains subject to its existing human pass tokens, operating gates, and application qualification.

Observe-first Model Context Protocol server for **small-format atelier mills**. Token-gated rough and finish passes. Works with Claude, Grok, and Codex.

This is not a factory. It is the control plane a sculptor or maker can put in front of a machine they already own — foam, plaster, wood, soapstone, limestone — so an assistant can **see** the job and **cannot** fire the spindle unless a human returns a server-minted token bound to that exact pass.

```
Claude / Grok / Codex
        |  MCP stdio
        v
   atelier-mcp
        |  GuardLattice
        |  plane AND job AND units AND extract AND envelope
        |  AND magnitude AND live AND token_binding AND forbid
        v
   sim cell  (GRBL live path is opt-in, later)
```

There is no `send_gcode`. There is no `request_jog`. A finish pass ends in **hand-off**. The human finishes the work.

## Instrument role

**Notation Systems develops evidence-backed industrial intelligence and computational instrumentation, connecting expert knowledge and observations to bounded, inspectable work.** Its domains remain **PAYLOAD** (physical operations, facilities, materials and logistics, including Caravan), **LANDSHARK** (land/site and spatial constraints), and **TRADEWIND** (contracts, prices and exposure). PayloadOS/ESM govern industrial evidence/state; Dossier Services packages scoped service outputs.

Atelier is a **machine-facing, observe-first command gateway**, not a second general workbench. [Notations Systems Terminal (NET)](https://github.com/atomtrapping/Notations-Systems-Terminal) coordinates typed work with existing NET / `net` / `ciw` identities; it must not bypass Atelier's job, pass, token or operator boundaries. Evidence, specification, operation, execution, verification, release and dispatch/reconciliation remain distinct. A generated plan, MCP connection or simulation result does not authorize machine motion.

The broader expertise-amplification target is **expert intent → reviewed specification → bounded work → candidate artifact → observation/checks → separately authorized integration or execution**. Manufacturing, robotics, materials, GIS/remote sensing, DSP and analytics are workload families, not completed integrations. Notations Gaming is the firm's games/graphics/physics/simulation label; 1792 is a reference production workload, not hardware qualification. General capture/rebuild/agent-container capabilities remain development targets. Logical containers are not OS isolation or safety certification. Existing APIs, settings, licences and the implementation limits below are unchanged; no new hardware tests are claimed.

Observe-first Model Context Protocol server for **small-format atelier mills**. Token-gated rough and finish passes. Works with Claude, Grok, and Codex.

This is not a factory. It is a machine-facing gateway a sculptor or maker can put in front of a machine they already own — foam, plaster, wood, soapstone, limestone — so an assistant can **see** the job and **cannot** fire the spindle unless a human returns a server-minted token bound to that exact pass. This describes the declared command gate, not a substitute for independently qualified physical interlocks and machine safety.

```
Claude / Grok / Codex
        |  MCP stdio
        v
   atelier-mcp
        |  GuardLattice
        |  plane AND job AND units AND extract AND envelope
        |  AND magnitude AND live AND token_binding AND forbid
        v
   sim cell  (GRBL live path is opt-in, later)
```

There is no `send_gcode`. There is no `request_jog`. A finish pass ends in **hand-off**. The human finishes the work.

## Status (0.1.0)

| Plane | Tools |
|---|---|
| Observe | `capabilities`, `cell_status` |
| Prepare | `bind_job`, `inspect_program`, `mark_handoff` |
| Command | `request_rough`, `request_finish_pass` |
| Recover | `feed_hold`, `emergency_stop` |

Default backend is an in-process simulator. Command is off until `ATELIER_MCP_ALLOW_COMMAND=1`.

## Install

```bash
pip install git+https://github.com/atomtrapping/Atelier-MCP.git
atelier-mcp
```

From a clone:

```bash
pip install -e ".[dev]"
python -m pytest
```

## Clients

Same binary. Configs in [`examples/`](examples/).

Leave command and live off until you have read [SAFETY.md](SAFETY.md).

**Claude Desktop** — `examples/claude_desktop_config.json`

**Grok Build**

```bash
grok mcp add atelier atelier-mcp
```

**Codex** — `examples/codex_config.toml`

## A pass

```
1. bind_job(stock, bit, material=foam, extract_on=false)
2. inspect_program(gcode)          # static, not a proof
3. request_rough(...)              # preview + token
4. human reads the preview
5. request_rough(..., token=...)   # commit
6. request_finish_pass(...)        # same two-step
7. mark_handoff()                  # chisel is yours
```

Swap the target between step 3 and step 5 → `token_payload_mismatch`.
Soapstone without `extract_on=true` → `extract` gate stays open.
Finish stepdown 1.5 mm → `magnitude` stays open.

## Environment

| Variable | Default |
|---|---|
| `ATELIER_MCP_ALLOW_COMMAND` | `0` |
| `ATELIER_MCP_LIVE` | `0` |
| `ATELIER_MCP_ALLOW_RECOVER` | `1` |
| `ATELIER_MCP_MAX_STEPDOWN_MM` | `2.0` |
| `ATELIER_MCP_MAX_FINISH_MM` | `0.4` |

## What this is not

Not Monumental Labs. Not a 7-axis stone cell. Not pour-cell telemetry. Not a digital twin. Not a finished sculpture.

Optional CSE fields (`element_id`, `world_digest`) may be stored on a job; v0.1 does not yet refuse on disposition. See [docs/ROADMAP.md](docs/ROADMAP.md).

## Related project titles

[Notations Systems Terminal (NET / CIW)](https://github.com/atomtrapping/Notations-Systems-Terminal)
is the existing scientific workbench and shared coordination plane;
[Evidence and State Ledger (ESM)](https://github.com/atomtrapping/Notations-State-Ledger)
governs retained industrial evidence and releases;
[Geospatial Systems Compiler (GSC)](https://github.com/atomtrapping/Notations-FrameMapper-RunTime),
formerly Payload Terminal V0, is the representation and browser-inspection project.
These links do not establish a live adapter or transfer Atelier's command authority.
The `atelier-mcp` command, `ATELIER_MCP_*` settings, job bindings and original
license remain unchanged by project-title updates. Specialist tools remain independently
scoped; useful throughput includes human review, rework, cost and physical validation.

## License

Apache-2.0. No warranty. [SAFETY.md](SAFETY.md).
