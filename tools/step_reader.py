from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDF import TDF_Label, TDF_LabelSequence
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool as ST
from OCP.TopLoc import TopLoc_Location
from OCP.IFSelect import IFSelect_RetDone


def read(path):
    doc = TDocStd_Document(TCollection_ExtendedString("XCAF"))
    reader = STEPCAFControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone or not reader.Transfer(doc):
        raise ValueError(f"STEP import failed: {path}")
    tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots = TDF_LabelSequence()
    tool.GetFreeShapes(roots)

    def traverse(label, parent, num):
        if ST.IsReference_s(label):
            target = TDF_Label()
            ST.GetReferredShape_s(label, target)
            parent = parent.Multiplied(ST.GetLocation_s(label))
            label = target
        attr = TDataStd_Name()
        name = (
            attr.Get().ToExtString()
            if label.FindAttribute(TDataStd_Name.GetID_s(), attr)
            else "unknown"
        )
        if ST.IsAssembly_s(label):
            comps = TDF_LabelSequence()
            ST.GetComponents_s(label, comps)
            for i in range(1, comps.Length() + 1):
                yield from traverse(comps.Value(i), parent, num + (i,))
        else:
            shape = ST.GetShape_s(label).Moved(parent)
            if not shape.IsNull():
                yield num, name, shape

    for i in range(1, roots.Length() + 1):
        yield from traverse(roots.Value(i), TopLoc_Location(), (i,))
