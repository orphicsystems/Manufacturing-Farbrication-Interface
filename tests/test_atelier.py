from atelier_mcp.models import PassKind
from atelier_mcp.policy import RuntimePolicy
from atelier_mcp.runtime import AtelierRuntime


STOCK = {"min_x": 0, "max_x": 100, "min_y": 0, "max_y": 80, "min_z": -10, "max_z": 20}
BIT = {"name": "6mm-ball", "diameter_mm": 6.0, "stickout_mm": 20.0}


def rt(**kwargs) -> AtelierRuntime:
    base = dict(live=False, allow_command=True, allow_recover=True)
    base.update(kwargs)
    return AtelierRuntime(policy=RuntimePolicy(**base))


def bind(runtime: AtelierRuntime, material="foam", extract_on=False, mesh="abc"):
    return runtime.bind_job(
        "job-1",
        material,
        STOCK,
        BIT,
        extract_on,
        mesh_digest=mesh,
    )


def test_observe_works_when_command_disabled():
    runtime = rt(allow_command=False)
    assert runtime.capabilities()["ok"] is True
    assert runtime.cell_status()["ok"] is True


def test_bind_rejects_unknown_material():
    runtime = rt()
    out = runtime.bind_job("j", "granite", STOCK, BIT, True)
    assert out["ok"] is False
    assert out["error"]["code"] == "material_forbidden"


def test_stone_without_extract_opens_lattice():
    runtime = rt()
    bind(runtime, material="soapstone", extract_on=False)
    out = runtime.request_pass(
        PassKind.ROUGH, units="mm", stepdown_mm=1.0, target_x=10, target_y=10, target_z=0
    )
    assert out["ok"] is False
    names = [g["name"] for g in out["data"]["failures"]]
    assert "extract" in names


def test_pass_without_job_opens_job_gate():
    runtime = rt()
    out = runtime.request_pass(
        PassKind.ROUGH, units="mm", stepdown_mm=1.0, target_x=10, target_y=10, target_z=0
    )
    assert out["ok"] is False
    names = [g["name"] for g in out["data"]["failures"]]
    assert "job" in names


def test_outside_stock_opens_envelope():
    runtime = rt()
    bind(runtime)
    out = runtime.request_pass(
        PassKind.ROUGH, units="mm", stepdown_mm=1.0, target_x=400, target_y=10, target_z=0
    )
    assert out["ok"] is False
    names = [g["name"] for g in out["data"]["failures"]]
    assert "envelope" in names


def test_finish_stepdown_cap():
    runtime = rt()
    bind(runtime)
    out = runtime.request_pass(
        PassKind.FINISH, units="mm", stepdown_mm=1.5, target_x=10, target_y=10, target_z=0
    )
    assert out["ok"] is False
    names = [g["name"] for g in out["data"]["failures"]]
    assert "magnitude" in names


def test_preview_then_commit_rough():
    runtime = rt()
    bind(runtime)
    preview = runtime.request_pass(
        PassKind.ROUGH, units="mm", stepdown_mm=1.0, target_x=10, target_y=12, target_z=-2
    )
    assert preview["ok"] is True
    assert preview["data"]["status"] == "preview"
    token = preview["data"]["confirmation_token"]
    commit = runtime.request_pass(
        PassKind.ROUGH,
        units="mm",
        stepdown_mm=1.0,
        target_x=10,
        target_y=12,
        target_z=-2,
        confirmation_token=token,
    )
    assert commit["ok"] is True
    assert commit["data"]["state"]["pose"]["x"] == 10
    assert commit["data"]["state"]["last_pass"] == "rough"
    assert commit["data"]["state"]["mode"] == "idle"


def test_finish_ends_in_handoff():
    runtime = rt()
    bind(runtime)
    preview = runtime.request_pass(
        PassKind.FINISH, units="mm", stepdown_mm=0.2, target_x=8, target_y=8, target_z=-1
    )
    commit = runtime.request_pass(
        PassKind.FINISH,
        units="mm",
        stepdown_mm=0.2,
        target_x=8,
        target_y=8,
        target_z=-1,
        confirmation_token=preview["data"]["confirmation_token"],
    )
    assert commit["ok"] is True
    assert commit["data"]["state"]["mode"] == "handoff"


def test_token_does_not_transfer():
    runtime = rt()
    bind(runtime)
    preview = runtime.request_pass(
        PassKind.ROUGH, units="mm", stepdown_mm=1.0, target_x=10, target_y=10, target_z=0
    )
    hijack = runtime.request_pass(
        PassKind.ROUGH,
        units="mm",
        stepdown_mm=1.0,
        target_x=20,
        target_y=10,
        target_z=0,
        confirmation_token=preview["data"]["confirmation_token"],
    )
    assert hijack["ok"] is False
    assert hijack["error"]["code"] == "token_payload_mismatch"


def test_forged_token():
    runtime = rt()
    bind(runtime)
    out = runtime.request_pass(
        PassKind.ROUGH,
        units="mm",
        stepdown_mm=1.0,
        target_x=10,
        target_y=10,
        target_z=0,
        confirmation_token="atel-forged-deadbeef",
    )
    assert out["ok"] is False
    assert out["error"]["code"] == "unknown_token"


def test_inspect_flags_stock_and_g53():
    runtime = rt()
    bind(runtime)
    report = runtime.inspect_program("G21\nG53 X0\nG0 X10 Y10 Z0\nG1 X500 F200\n")
    codes = {f["code"] for f in report["data"]["findings"]}
    assert "g53" in codes
    assert "outside_stock" in codes


def test_command_disabled():
    runtime = rt(allow_command=False)
    bind(runtime)
    out = runtime.request_pass(
        PassKind.ROUGH, units="mm", stepdown_mm=1.0, target_x=10, target_y=10, target_z=0
    )
    assert out["ok"] is False
    assert "plane" in [g["name"] for g in out["data"]["failures"]]


def test_live_requires_ack():
    runtime = rt(live=True)
    bind(runtime)
    out = runtime.request_pass(
        PassKind.ROUGH, units="mm", stepdown_mm=1.0, target_x=10, target_y=10, target_z=0
    )
    assert out["ok"] is False
    assert "live" in [g["name"] for g in out["data"]["failures"]]


def test_no_jog_or_stream_in_capabilities():
    caps = rt().capabilities()["data"]
    assert "request_jog" in caps["forbidden"]
    assert "send_gcode" in caps["forbidden"]
    assert "request_rough" in caps["functions"]
