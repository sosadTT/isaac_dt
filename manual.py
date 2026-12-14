"""Manual mode uses USD's built-in Property editor. No custom Kit panel."""

import math


class ManualDrive:
    def __init__(self, joint, drive, limit, slowdown):
        from pxr import Sdf

        self.limit = limit
        self.target = drive.GetTargetPositionAttr()
        self.last = 0.0
        # The tuned 0.5 kg reference has k=2 N/m, c=2 Ns/m. Scale its
        # time response while preserving the damping ratio and the mass.
        self.stiffness = 2.0 / slowdown**2
        self.damping = 2.0 / slowdown
        drive.GetStiffnessAttr().Set(self.stiffness)
        drive.GetDampingAttr().Set(self.damping)
        drive.GetTargetVelocityAttr().Set(0.0)
        self.offset = joint.CreateAttribute(
            "moveByMm", Sdf.ValueTypeNames.Double, custom=True
        )
        self.offset.SetDisplayName("Move By (mm)")
        self.offset.SetDocumentation(
            "Signed travel from the measured position. Tick Apply Move to run once."
        )
        self.offset.Set(0.0)
        self.apply = joint.CreateAttribute(
            "applyMove", Sdf.ValueTypeNames.Bool, custom=True
        )
        self.apply.SetDisplayName("Apply Move")
        self.apply.SetDocumentation(
            "Apply the Move By distance once, then clear this checkbox."
        )
        self.apply.Set(False)

    def read(self, position_mm):
        # Read the widget value every tick. Only write it when handling
        # an explicit relative command or rejecting an invalid input.
        requested = self.target.Get() * 1000
        relative = self.apply.Get()
        if relative:
            self.apply.Set(False)
            requested = position_mm + self.offset.Get()
        # USD targetPosition is a float32. Permit endpoint representation noise.
        if not math.isfinite(requested) or abs(requested) > self.limit + 1e-4:
            import carb

            carb.log_warn(
                f"Rail: target outside +/-{self.limit} mm. Keeping {self.last:.3f} mm."
            )
            self.target.Set(self.last / 1000)
            return self.last
        requested = min(self.limit, max(-self.limit, requested))
        if relative:
            self.target.Set(requested / 1000)
        if abs(requested - self.last) > 1e-5 or relative:
            print(f"[Rail] X {position_mm:+.3f} mm -> {requested:+.3f} mm", flush=True)
        self.last = requested
        return requested


# Exercise the same USD attributes edited by Property. Each input stays in
# effect for a full second or more so overwrites and repeated moves are visible.
TEST_INPUTS = [
    ("hold", 0, 0),
    ("absolute", 50, 50),
    ("relative", -20, 30),
    ("relative", 100, 30),
    ("absolute", -120, 30),
    ("absolute", -40, -40),
    ("absolute", 0, 0),
    ("absolute", 60, 60),
    ("relative", -1, 59),
]


def enter_test_input(controller, index):
    kind, value, _ = TEST_INPUTS[index]
    if kind == "absolute":
        controller.target.Set(value / 1000)
    elif kind == "relative":
        controller.offset.Set(value)
        controller.apply.Set(True)


def check_manual(rows, interval, hz):
    checks = []
    for i, (kind, value, expected) in enumerate(TEST_INPUTS):
        batch = rows[i * interval : (i + 1) * interval]
        pos = batch[-1][2]
        start = rows[i * interval - 1][2] if i else 0.0
        distance = abs(batch[0][1] - start)
        t98 = None
        if distance > 0.05:
            t98 = next(
                (
                    j / hz
                    for j, r in enumerate(batch, 1)
                    if abs(r[1] - r[2]) <= 0.02 * distance
                ),
                None,
            )
        ok = abs(pos - expected) < 0.05 and all(
            abs(r[1] - expected) < 0.05
            and abs(r[2]) < 90.01
            and math.hypot(r[3], r[4]) < 0.05
            and r[5] < 0.1
            for r in batch
        )
        checks.append(
            dict(
                input=kind,
                value_mm=value,
                expected_mm=expected,
                settled_mm=pos,
                time_to_98pct_s=t98,
                peak_speed_mm_s=max(abs(r[7]) for r in batch),
                passed=ok,
            )
        )
    return {
        "passed": all(c["passed"] for c in checks),
        "mode": "manual",
        "samples": len(rows),
        "checks": checks,
    }
