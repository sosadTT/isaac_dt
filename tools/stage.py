"""Assemble an editable USD scene from the converted CAD geometry."""

import json
from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdPhysics, UsdShade
from build import OUT, PALETTE


def make_stage():
    meta = json.loads((OUT / "parts.json").read_text())
    height = round(meta["table_mm"][2] / 1000, 5)
    file = OUT / "rail.usda"
    stage = Usd.Stage.CreateNew(str(file))
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, "/World").GetPrim())
    UsdGeom.SetStageUpAxis(stage, "Z")
    UsdGeom.SetStageMetersPerUnit(stage, 1)
    stage.SetTimeCodesPerSecond(120)
    scene = UsdPhysics.Scene.Define(stage, "/World/Physics")
    scene.CreateGravityDirectionAttr((0, 0, -1))
    scene.CreateGravityMagnitudeAttr(9.81)
    scene.GetPrim().AddAppliedSchema("PhysxSceneAPI")
    scene.GetPrim().CreateAttribute(
        "physxScene:timeStepsPerSecond", Sdf.ValueTypeNames.UInt, False
    ).Set(120)
    looks = {}
    UsdGeom.Scope.Define(stage, "/World/Looks")
    for name, (color, metal, rough) in PALETTE.items():
        path = "/World/Looks/" + name
        mat = UsdShade.Material.Define(stage, path)
        shader = UsdShade.Shader.Define(stage, path + "/Surface")
        shader.CreateIdAttr("UsdPreviewSurface")
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(color)
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
        shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        looks[name] = mat

    def add_group(path, source):
        group = UsdGeom.Xform.Define(stage, path)
        group.GetPrim().GetReferences().AddReference("./cad.usdc", "/CAD/" + source)
        members = group.GetPrim().GetChildren()
        if not members:
            raise RuntimeError("Cannot resolve the CAD layer")
        for prim in members:
            UsdShade.MaterialBindingAPI.Apply(prim).Bind(
                looks[prim.GetCustomDataByKey("finish")]
            )
        return group

    def box(path, xyz, size, color=None):
        cube = UsdGeom.Cube.Define(stage, path)
        cube.CreateSizeAttr(1.0)
        cube.AddTranslateOp().Set(tuple(xyz))
        cube.AddScaleOp().Set(tuple(size))
        if color is None:
            UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
            cube.CreateVisibilityAttr("invisible")
        else:
            cube.CreateDisplayColorAttr([color])
        return cube

    add_group("/World/Desktop", "Desktop")
    floor = box("/World/Floor", (0, 0, -0.025), (12, 12, 0.05), (0.085, 0.115, 0.151))
    UsdPhysics.CollisionAPI.Apply(floor.GetPrim())
    box("/World/DeckProxy", (0, 0, height - 0.015), (1.2, 1.0, 0.03))
    base = UsdGeom.Xform.Define(stage, "/World/Axis")
    base.AddTranslateOp().Set((0, 0, height))
    add_group("/World/Axis/Fixed", "Fixed")
    cover = add_group("/World/Axis/Cover", "Cover")
    cover.CreateVisibilityAttr("invisible")
    screw = add_group("/World/Axis/Screw", "Screw")
    screw.AddTranslateOp().Set(tuple(v * 0.001 for v in meta["spindle_xyz_mm"]))
    screw.AddRotateXOp().Set(0.0)
    # The source shaft is a plain cylinder. The stripe makes rotation legible.
    box(
        "/World/Axis/Screw/IndexStripe",
        (0, 0, 0.00793),
        (0.260, 0.0014, 0.00018),
        (1.0, 0.31, 0.015),
    )
    box("/World/Axis/BaseProxy", (0.0225, 0, 0.00645), (0.31, 0.0418, 0.0129))
    box("/World/Axis/MotorProxy", (0.201, 0, 0.043), (0.05, 0.056, 0.056))
    block = add_group("/World/Axis/Carriage", "Carriage")
    block.AddTranslateOp().Set((-0.080, 0, 0))
    block.AddOrientOp().Set(Gf.Quatf(1))
    bod = UsdPhysics.RigidBodyAPI.Apply(block.GetPrim())
    bod.CreateRigidBodyEnabledAttr(True)
    UsdPhysics.MassAPI.Apply(block.GetPrim()).CreateMassAttr(0.5)
    box("/World/Axis/Carriage/Proxy", (0, 0, 0.0449), (0.060, 0.0718, 0.038))
    joint = UsdPhysics.PrismaticJoint.Define(stage, "/World/Axis/Slide")
    joint.CreateBody1Rel().SetTargets([block.GetPath()])
    joint.CreateAxisAttr("X")
    joint.CreateLocalPos0Attr((0, 0, height))
    joint.CreateLocalPos1Attr((0, 0, 0))
    joint.CreateLowerLimitAttr(-0.090)
    joint.CreateUpperLimitAttr(0.090)
    drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "linear")
    drive.CreateTypeAttr("force")
    drive.CreateStiffnessAttr(3000.0)
    drive.CreateDampingAttr(78.0)
    drive.CreateMaxForceAttr(60.0)
    drive.CreateTargetPositionAttr(0.08)
    drive.CreateTargetVelocityAttr(0.0)
    fill = UsdLux.DomeLight.Define(stage, "/World/Fill")
    fill.CreateIntensityAttr(540.0)
    sun = UsdLux.DistantLight.Define(stage, "/World/Key")
    sun.CreateIntensityAttr(2200)
    sun.CreateAngleAttr(12.0)
    sun.AddRotateXYZOp().Set((32, -28, 0))
    stage.GetRootLayer().Save()
    print(file)


if __name__ == "__main__":
    make_stage()
