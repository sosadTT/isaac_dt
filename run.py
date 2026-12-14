"""Drive one ball-screw carriage in Isaac Sim 4.5, with no hardware interface."""

import argparse
import csv
import json
import math
import os
import sys
import time
from pathlib import Path

from telemetry import COLUMNS, RECORD
from manual import ManualDrive, TEST_INPUTS, check_manual, enter_test_input

ROOT = Path(__file__).resolve().parent
HZ = 120
LIMIT_MM = 90
HOLD = 48


def command(i, duration, travel):
    """One rest-to-rest cycle with a dwell at each end."""
    u = max(
        0.0, min(1.0, (i - HOLD) / duration, (2 * duration + 2 * HOLD - i) / duration)
    )
    return travel * (u**3 * (10 + u * (-15 + 6 * u)) - 0.5)


def simulate(app, args):
    import asyncio
    import hashlib
    from isaacsim.core.api import World
    from isaacsim.core.prims import SingleRigidPrim
    from isaacsim.core.utils.stage import get_current_stage
    from isaacsim.core.utils.viewports import set_camera_view
    from pxr import UsdPhysics
    from omni.kit.viewport.utility import (
        capture_viewport_to_file,
        get_active_viewport,
        next_viewport_frame_async,
    )
    from pxr import Gf

    out = Path(args.output)
    out.mkdir(exist_ok=True, parents=True)
    stage = get_current_stage()
    axis = "/World/Axis/"

    def at(name):
        p = stage.GetPrimAtPath(axis + name)
        if not p:
            raise RuntimeError("Missing prim: " + name)
        return p

    if not at("Carriage/P50") or not at("Fixed/P10"):
        raise RuntimeError("CAD missing")
    stroke = args.travel_mm
    duration = round(args.seconds * HZ)
    lead = args.lead_mm
    height = (
        stage.GetPrimAtPath("/World/Axis").GetAttribute("xformOp:translate").Get()[2]
    )
    at("Cover").GetAttribute("visibility").Set(
        "inherited" if args.cover else "invisible"
    )
    start_mm = 0.0 if args.manual else -stroke / 2
    at("Carriage").GetAttribute("xformOp:translate").Set(
        Gf.Vec3d(start_mm / 1000, 0, 0)
    )
    drive = UsdPhysics.DriveAPI.Get(at("Slide"), "linear")
    target = drive.GetTargetPositionAttr()
    target.Set(start_mm / 1000)
    manual = None
    if args.manual:
        from pxr import PhysxSchema

        # Low speeds are intentional. A sleeping body can otherwise stop
        # updating while there is still a measurable positioning error.
        body_api = PhysxSchema.PhysxRigidBodyAPI.Apply(at("Carriage"))
        body_api.CreateSleepThresholdAttr().Set(0.0)
        body_api.CreateStabilizationThresholdAttr().Set(0.0)
        body_api.CreateLinearDampingAttr().Set(0.0)
        manual = ManualDrive(at("Slide"), drive, LIMIT_MM, args.manual_slowdown)
        print(
            f"[Rail] manual response time factor={args.manual_slowdown:g}, "
            f"stiffness={manual.stiffness:g}, damping={manual.damping:g}, target velocity=0",
            flush=True,
        )
    spin = at("Screw").GetAttribute("xformOp:rotateX")
    world = World(
        stage_units_in_meters=1.0,
        physics_prim_path="/World/Physics",
        physics_dt=1 / HZ,
        rendering_dt=1 / HZ,
        device="cpu",
    )
    carriage = world.scene.add(SingleRigidPrim(axis + "Carriage", name="carriage"))
    world.reset()
    # Kit can override the requested time step when it starts the timeline.
    # Retain the existing screen cadence but measure in physics seconds.
    dt = world.get_physics_dt()
    physics_hz = 1.0 / dt
    print(
        f"[Rail] physics={physics_hz:g} Hz, GUI pacing up to {HZ} steps/s", flush=True
    )
    viewport = get_active_viewport()

    def view(wide):
        if viewport is None:
            return
        if wide:
            set_camera_view([1.49, -2.09, 1.93], [0, 0, 0.50])
        else:
            set_camera_view([0.182, -0.34, height + 0.302], [0.041, 0, height + 0.035])

    def wait_render(coroutine, announce=False):
        task = asyncio.ensure_future(coroutine)
        started = time.monotonic()
        deadline = started + 480
        next_message = started + 10
        while not task.done():
            if not app.is_running() or time.monotonic() > deadline:
                task.cancel()
                raise RuntimeError("Timed out waiting for RTX viewport")
            world.render()
            if announce and time.monotonic() > next_message:
                print(
                    f"[Rail] RTX 화면을 준비하고 있습니다. {time.monotonic() - started:.0f}초 경과",
                    flush=True,
                )
                next_message = time.monotonic() + 10
            time.sleep(0.001)
        return task.result()

    def shot(filename, frames=24):
        if not args.test or args.no_preview:
            return
        if viewport is None:
            raise RuntimeError("No viewport. Use --no-preview for physics only.")
        if frames:
            wait_render(next_viewport_frame_async(viewport, frames))
        job = capture_viewport_to_file(viewport, str(out / filename))
        wait_render(job.wait_for_result())
        # AOV readback completes before Kit finishes writing the PNG on disk.
        path = out / filename
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if path.is_file() and path.stat().st_size > 12:
                with path.open("rb") as f:
                    f.seek(-8, 2)
                    if f.read(4) == b"IEND":
                        return
            world.render()
            time.sleep(0.002)
        raise RuntimeError("Missing viewport capture " + filename)

    if not args.test and viewport is None:
        raise RuntimeError("Isaac Sim 뷰포트가 초기화되지 않았습니다.")
    if args.test and not args.no_preview:
        view(True)
        shot("desk.png")
    view(args.wide)
    if not args.test:
        print("[Rail] 장면 로드 완료. RTX 뷰포트의 첫 프레임을 기다립니다.", flush=True)
        wait_render(next_viewport_frame_async(viewport, 3), announce=True)
        if manual:
            import omni.usd
            from omni.kit.window.property import managed_frame

            for name in ("Prismatic Joint", "Joint", "Physics Prismatic Joint"):
                managed_frame.set_collapsed_state(f"Property/{name}", True)
            for name in ("Drive", "Linear", "Raw USD Properties"):
                managed_frame.set_collapsed_state(f"Property/{name}", False)
            omni.usd.get_context().get_selection().set_selected_prim_paths(
                [axis + "Slide"], True
            )
            print(
                "[Rail] 수동 제어 준비 완료. Slide > Drive > Linear > Target Position (m), -0.09 ~ 0.09",
                flush=True,
            )
        else:
            print("[Rail] 화면 렌더링 완료. 왕복 운동을 시작합니다.", flush=True)
    shot("origin.png" if manual else "left.png")
    if args.record:
        (out / "frames").mkdir(exist_ok=True)
    mode = "manual" if manual else f"auto {stroke:g} mm"
    print(f"RAIL ready: {mode}, assumed lead {lead:g} mm/rev", flush=True)
    # Six seconds at the reference response allows the slowest test step
    # to settle before the next relative command is measured.
    interval = round(6 * args.manual_slowdown * physics_hz) if manual else 0
    steps = len(TEST_INPUTS) * interval if manual else 2 * duration + 3 * HOLD + 1
    count = 0
    previous_v = 0.0
    pipe = None
    if args.ros or args.plot:
        pipe = os.open(out / "rail.fifo", os.O_WRONLY | os.O_NONBLOCK)
    while app.is_running():
        rows = []
        tick = time.monotonic()
        for i in range(steps):
            if not app.is_running():
                return True
            if not world.is_playing():
                if args.test:
                    raise RuntimeError("Timeline stopped")
                while app.is_running() and not world.is_playing():
                    app.update()
                tick = time.monotonic()
                if not app.is_running():
                    return True
            if manual:
                if args.test and i % interval == 0:
                    enter_test_input(manual, i // interval)
                goal = manual.read(float(carriage.get_world_pose()[0][0]) * 1000)
            else:
                goal = command(i, duration, stroke)
                target.Set(goal / 1000)
            world.step(render=False)
            xyz, quat = carriage.get_world_pose()
            x, y, z = (1000 * float(c) for c in xyz)
            angle = (x - start_mm) * 360 / lead
            spin.Set(float(angle % 360.0))
            tilt = math.degrees(2 * math.asin(min(1.0, math.hypot(*quat[1:]))))
            v = float(carriage.get_linear_velocity()[0]) * 1000
            accel = (v - previous_v) / dt
            previous_v = v
            row = (
                count * dt,
                goal,
                x,
                y,
                z - height * 1000,
                tilt,
                angle,
                v,
                accel,
                goal - x,
                60 * v / lead,
            )
            count += 1
            if pipe is not None:
                try:
                    os.write(pipe, RECORD.pack(*row))
                except BlockingIOError:
                    pass  # Never block the physics loop on a slow monitor.
                except BrokenPipeError:
                    print("[Rail] ROS 2 연결이 종료되었습니다.", flush=True)
                    os.close(pipe)
                    pipe = None
                if args.test:
                    tick = max(tick + dt, time.monotonic())
                    time.sleep(max(0, tick - time.monotonic()))
            if args.test:
                rows.append(row)
            if not args.test and i % 2 == 0:
                world.render()
                tick = max(tick + 2 / HZ, time.monotonic())
                time.sleep(max(0, tick - time.monotonic()))
            if manual and i == 2 * interval - 1:
                shot("plus50.png")
            elif manual and i == 6 * interval - 1:
                shot("minus40.png")
            elif not manual and i == duration + 2 * HOLD:
                shot("right.png")
            if args.record and i % 2 == 0:
                shot(f"frames/{i // 2:04d}.png", 1)
                if i % HZ == 0:
                    print(f"Recording {i / HZ:g} s", flush=True)
        if not args.test:
            continue
        with (out / "trajectory.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(COLUMNS)
            w.writerows(rows)
        if manual:
            report = check_manual(rows, interval, physics_hz)
            report["physics_hz"] = physics_hz
            report["manual_slowdown"] = args.manual_slowdown
            report["stiffness_n_m"] = manual.stiffness
            report["damping_ns_m"] = manual.damping
            text = json.dumps(report, indent=2, allow_nan=False)
            (out / "result.json").write_text(text + "\n")
            print("RAIL RESULT", text, flush=True)
            return report["passed"]
        xs = [v[2] for v in rows]
        mid = duration + 2 * HOLD
        ends = [xs[HOLD], xs[mid], xs[-1]]
        residual = max(
            abs(x - goal)
            for x, goal in zip(ends, (-stroke / 2, stroke / 2, -stroke / 2))
        )
        lateral = max(math.hypot(row[3], row[4]) for row in rows)
        rotation = max(r[5] for r in rows)
        peak = max(abs(r[1] - r[2]) for r in rows)
        preview_ok = None
        if not args.no_preview:
            previews = ["desk.png", "left.png", "right.png"]
            preview_ok = (
                len({hashlib.sha256((out / p).read_bytes()).digest() for p in previews})
                == 3
            )
        ok = (
            all(math.isfinite(v) for row in rows for v in row)
            and residual < min(0.5, stroke * 0.05)
            and max(map(abs, xs)) <= LIMIT_MM + 0.02
            and lateral < 0.05
            and rotation < 0.1
            and preview_ok is not False
        )
        report = {
            "passed": ok,
            "distinct_previews": preview_ok,
            "samples": len(xs),
            "physics_hz": physics_hz,
            "commanded_travel_mm": stroke,
            "assumed_lead_mm_per_rev": lead,
            "start_mid_return_mm": ends,
            "max_settled_error_mm": residual,
            "peak_tracking_error_mm": peak,
            "max_yz_deviation_mm": lateral,
            "max_rotation_deg": rotation,
            "measured_outward_travel_mm": ends[1] - ends[0],
        }
        text = json.dumps(report, indent=2, allow_nan=False)
        (out / "result.json").write_text(text + "\n")
        print("RAIL RESULT", text, flush=True)
        return ok
    return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--manual",
        action="store_true",
        help="Control Slide in the built-in Property panel (GUI default)",
    )
    modes.add_argument(
        "--auto", action="store_true", help="Repeat the programmed cycle"
    )
    parser.add_argument(
        "--manual-slowdown",
        type=float,
        help="Manual response time multiplier (default 5, reference 1)",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Run one headless cycle and save measured positions",
    )
    parser.add_argument(
        "--travel-mm",
        type=float,
        default=None,
        help="Total travel, centred on the guide",
    )
    parser.add_argument(
        "--lead-mm",
        type=float,
        default=5,
        help="Illustrative mm/rev for visual screw rotation",
    )
    parser.add_argument(
        "--seconds",
        type=float,
        default=None,
        help="One-way movement time, excluding dwell",
    )
    parser.add_argument(
        "--cover", action="store_true", help="Show top cover and fasteners"
    )
    parser.add_argument("--wide", action="store_true", help="Show the entire desktop")
    parser.add_argument(
        "--ros",
        action="store_true",
        help="Stream measurements through the host ROS 2 relay",
    )
    parser.add_argument(
        "--plot",
        action="store_true",
        help="Enable --ros and open the PlotJuggler layout",
    )
    parser.add_argument(
        "--record", action="store_true", help="Save viewport frames during --test"
    )
    parser.add_argument(
        "--no-preview", action="store_true", help="Skip viewport snapshots"
    )
    parser.add_argument("--output", default=str(ROOT / "results"))
    args = parser.parse_args()
    auto_settings = args.travel_mm is not None or args.seconds is not None
    if args.manual_slowdown is not None:
        if args.auto or auto_settings or not 0.2 <= args.manual_slowdown <= 10:
            parser.error(
                "--manual-slowdown requires manual mode and a factor from 0.2 to 10."
            )
        args.manual = True
    else:
        args.manual_slowdown = 5.0
    if args.manual and (args.record or auto_settings):
        parser.error(
            "Use the Slide properties in manual mode. Travel, seconds and recording are for auto mode."
        )
    args.manual = args.manual or not (args.auto or args.test or auto_settings)
    if args.travel_mm is None:
        args.travel_mm = 160.0
    if args.seconds is None:
        args.seconds = 3.0
    if args.record and (not args.test or args.no_preview or args.seconds > 10):
        parser.error(
            "--record requires --test with previews and at most 10 seconds per move"
        )
    if not (
        1 <= args.travel_mm <= 2 * LIMIT_MM
        and 0.5 <= args.seconds <= 120
        and 0.01 <= args.lead_mm <= 1000
    ):
        parser.error("Use 1–180 mm travel, 0.5–120 seconds and 0.01–1000 mm/rev.")
    sys.argv = sys.argv[:1]
    from isaacsim import SimulationApp

    print("[Rail] Isaac Sim 4.5와 rail.usda를 불러옵니다.", flush=True)
    app = SimulationApp(
        {
            "headless": args.test,
            "multi_gpu": False,
            "create_new_stage": False,
            "open_usd": str(ROOT / "rail.usda"),
            "width": 1280,
            "height": 720,
            "display_options": 0,
            "extra_args": [
                "--/app/enableTelemetry=false",
                "--/app/extensions/registryEnabled=false",
                "--/rtx/ecoMode/enabled=false",
                "--/app/asyncRendering=false",
                "--/app/asyncRenderingLowLatency=false",
            ],
        }
    )
    try:
        passed = simulate(app, args)
    except Exception:
        import traceback

        traceback.print_exc()
        sys.stderr.flush()
        passed = False
    finally:
        app.close()
    raise SystemExit(0 if passed else 1)
