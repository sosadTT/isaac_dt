"""Convert the specific CATIA assemblies to a static mesh layer and an editable joint stage."""

import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS
from pxr import Usd, UsdGeom, Vt
from step_reader import read

OUT = Path(__file__).resolve().parents[1]
DESK = (
    Path.home()
    / "Windows_Backup/Desktop/CAD file/CATPart/Profile Desktop/Resfac/260707/Resface_desktop.stp"
)
GANTRY = Path.home() / "Downloads/3-axis gantry.stp"
PALETTE = {
    "Aluminium": ((0.58, 0.63, 0.68), 0.55, 0.32),
    "Deck": ((0.48, 0.54, 0.61), 0.48, 0.39),
    "Anodized": ((0.036, 0.065, 0.095), 0.47, 0.32),
    "Steel": ((0.34, 0.40, 0.47), 0.70, 0.23),
    "Blue": ((0.012, 0.21, 0.63), 0.44, 0.22),
    "Green": ((0.012, 0.43, 0.22), 0.05, 0.39),
    "Red": ((0.84, 0.054, 0.015), 0.05, 0.39),
    "Motor": ((0.018, 0.024, 0.036), 0.15, 0.35),
}


def matrix(loc):
    t = loc.Transformation()
    return np.array([[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)])


def mesh(shape):
    # Keep seam vertices so that the machined edges remain sharp.
    BRepMesh_IncrementalMesh(shape, 0.075, False, 0.24, True)
    exp = TopExp_Explorer(shape, TopAbs_FACE)
    vertices, triangles = [], []
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        loc = TopLoc_Location()
        triangulation = BRep_Tool.Triangulation_s(face, loc)
        if triangulation is None:
            raise ValueError("Unmeshed face")
        offset = len(vertices) - 1
        t = loc.Transformation()
        for i in range(1, triangulation.NbNodes() + 1):
            vertices.append(triangulation.Node(i).Transformed(t).Coord())
        reverse = face.Orientation() == TopAbs_REVERSED
        for i in range(1, triangulation.NbTriangles() + 1):
            a, b, c = triangulation.Triangle(i).Get()
            if reverse:
                b, c = c, b
            triangles.append((a + offset, b + offset, c + offset))
        exp.Next()
    points = np.asarray(vertices)
    indices = np.asarray(triangles, dtype=np.int32)
    a, b, c = points[indices].transpose(1, 0, 2)
    nonzero = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-10
    return points, indices[nonzero]


def parts(source):
    # Use the embedded STEP solids. The optional .CATPart sidecars are not STEP files.
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / source.name
        shutil.copyfile(source, copy)
        for ids, name, shape in read(copy):
            if source == GANTRY and ids[:2] != (1, 1):
                continue
            pts, tris = mesh(shape)
            yield (
                ids[1:] if source == DESK else ids[2:],
                name,
                pts,
                tris,
                matrix(shape.Location()),
            )


def new_stage(root):
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(stage, "Z")
    UsdGeom.SetStageMetersPerUnit(stage, 1)
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage, root).GetPrim())
    return stage


def write_cad():
    desk, axis = list(parts(DESK)), list(parts(GANTRY))
    if len(desk) != 35 or len(axis) != 59:
        raise ValueError("Unexpected STEP structure. Check the part mapping.")
    by_id = {key: (name, pts, pose) for key, name, pts, _, pose in axis}
    assert by_id[10,][0].startswith("Rail") and "볼스크류" in by_id[53,][0]
    assert "브라켓2" in by_id[50,][0] and by_id[1,][0] == "Main Block"
    table = np.vstack([p for _, _, p, _, _ in desk])
    frame = np.vstack([p for i, _, p, _, _ in desk if i[0] <= 21])
    desk_origin = (frame.min(0) + frame.max(0)) / 2
    desk_origin[2] = table[:, 2].min()
    height = frame[:, 2].max() - desk_origin[2]
    # The first block's local X runs along the screw. Undo the assembly's tilt.
    r = by_id[1,][2][:, :3]
    assert np.allclose(r.T @ r, np.eye(3)) and np.linalg.det(r) > 0

    def span(i):
        p = by_id[i,][1] @ r
        return p.min(0), p.max(0)

    def center(i):
        return np.mean(span(i), axis=0)

    guide = center(10)
    base = np.array([guide[0], guide[1], span(11)[0][2]])
    shaft = center(53)
    spindle = np.array([0.0, *(shaft - base)[1:]])
    shift = center(1)[0] - center(50)[0]
    guide_mm = span(10)[1][0] - span(10)[0][0]
    assert abs(guide_mm - 265) < 0.05 and abs(shift - 120) < 0.05
    stage = new_stage("/CAD")
    report = []
    for group in ["Desktop", "Fixed", "Carriage", "Screw", "Cover"]:
        UsdGeom.Xform.Define(stage, "/CAD/" + group)

    def add(group, key, name, p, idx, style):
        suffix = "_".join(f"{i:02d}" for i in key)
        path = f"/CAD/{group}/P{suffix}"
        shape = UsdGeom.Mesh.Define(stage, path)
        shape.GetPrim().SetDisplayName(f"{name} [{suffix}]")
        pts = np.ascontiguousarray(p / 1000, dtype=np.float32)
        shape.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts))
        shape.CreateFaceVertexCountsAttr(
            Vt.IntArray.FromNumpy(np.full(len(idx), 3, dtype=np.int32))
        )
        shape.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(idx.flatten()))
        shape.CreateSubdivisionSchemeAttr("none")
        shape.CreateExtentAttr([tuple(pts.min(0).tolist()), tuple(pts.max(0).tolist())])
        shape.CreateDisplayColorAttr([PALETTE[style][0]])
        shape.GetPrim().SetCustomDataByKey("finish", style)
        report.append(
            {"group": group, "id": suffix, "name": name, "triangles": len(idx)}
        )

    for key, name, p, idx, _ in desk:
        style = (
            "Deck"
            if name == "30X120X930"
            else ("Anodized" if "YKA" in name else "Aluminium")
        )
        add("Desktop", key, name, p - desk_origin, idx, style)
    for key, name, p, idx, _ in axis:
        i = key[0]
        p = p @ r - base
        style = {
            1: "Steel",
            2: "Green",
            3: "Red",
            4: "Green",
            5: "Red",
            10: "Steel",
            11: "Anodized",
            12: "Aluminium",
            42: "Anodized",
            43: "Anodized",
            49: "Aluminium",
            50: "Blue",
            54: "Blue",
            57: "Motor",
        }.get(i, "Steel")
        if i <= 9 or i in (50, 51, 52):
            group = "Carriage"
            p[:, 0] += guide[0] - center(1)[0] + (shift if i == 50 else 0)
        elif i in (53, 54):
            group = "Screw"
            p -= spindle
        elif i in (49, 55, 56):
            group = "Cover"
        else:
            group = "Fixed"
        add(group, key, name, p, idx, style)
    stage.GetRootLayer().Export(str(OUT / "cad.usdc"))
    stats = {
        "table_mm": [*np.ptp(frame, axis=0)[:2], height],
        "guide_mm": guide_mm,
        "screw_mm": np.subtract(*span(53)[::-1])[0],
        "bracket_shift_mm": shift,
        "spindle_xyz_mm": spindle.tolist(),
        "triangles": sum(p["triangles"] for p in report),
        "parts": report,
    }
    (OUT / "parts.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n"
    )
    print({k: v for k, v in stats.items() if k != "parts"})
    return height / 1000, spindle / 1000


if __name__ == "__main__":
    height, spindle = write_cad()
