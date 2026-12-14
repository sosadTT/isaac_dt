"""Geometry checks for the exported assembly, without starting Kit."""

from pathlib import Path
from pxr import Usd, UsdGeom, UsdPhysics, UsdShade, UsdUtils

ROOT = Path(__file__).resolve().parents[1]
usd = str(ROOT / "rail.usda")
stage = Usd.Stage.Open(usd)
assert not UsdUtils.ComputeAllDependencies(usd)[2], "unresolved dependencies"
assert UsdGeom.GetStageMetersPerUnit(stage) == 1
assert UsdGeom.GetStageUpAxis(stage) == "Z"
meshes = [p for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)]
assert len(meshes) == 94
for p in meshes:
    mesh = UsdGeom.Mesh(p)
    assert mesh.ValidateTopology(
        mesh.GetFaceVertexIndicesAttr().Get(),
        mesh.GetFaceVertexCountsAttr().Get(),
        len(mesh.GetPointsAttr().Get()),
    )[0], p.GetPath()
    mat = UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
    assert (
        mat and mat.ComputeSurfaceSource()[0].GetIdAttr().Get() == "UsdPreviewSurface"
    )
assert not any(p.IsA(UsdGeom.Camera) for p in stage.Traverse())
axis = "/World/Axis/"
joint = UsdPhysics.PrismaticJoint.Get(stage, axis + "Slide")
body = stage.GetPrimAtPath(axis + "Carriage")
assert joint.GetAxisAttr().Get() == "X"
assert joint.GetBody1Rel().GetTargets() == [body.GetPath()]
assert sum(p.HasAPI(UsdPhysics.RigidBodyAPI) for p in stage.Traverse()) == 1
assert body.HasAPI(UsdPhysics.RigidBodyAPI)
lo, hi = joint.GetLowerLimitAttr().Get(), joint.GetUpperLimitAttr().Get()
assert lo < 0 < hi


def x_extent(path):
    return [v[0] for v in UsdGeom.Mesh.Get(stage, axis + path).GetExtentAttr().Get()]


rail = x_extent("Fixed/P10")
bracket = x_extent("Carriage/P50")
assert abs(rail[1] - rail[0] - 0.265) < 1e-6
gap = min(lo + bracket[0] - rail[0], rail[1] - hi - bracket[1])
assert gap > 0
assert sum(p.IsA(UsdPhysics.PrismaticJoint) for p in stage.Traverse()) == 1
assert UsdPhysics.DriveAPI.Get(joint.GetPrim(), "linear")
print(
    f"{len(meshes)} meshes, 1 X slide, {1000 * gap:.2f} mm axial margin at joint limits"
)
