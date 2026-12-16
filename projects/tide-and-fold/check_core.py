import rhino3dm as r
from forms import names, poles
from OCP.collections import Array2_gp_Pnt, Array1_double, Array1_int
from OCP.gp import gp_Pnt
from OCP.Geom import Geom_BSplineSurface
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeSolid
from OCP.BRep import BRep_Builder
from OCP.TopoDS import TopoDS_Shell
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepLib import BRepLib
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps


def rhino(p):
    u, v = p.shape[:2]
    sf = r.NurbsSurface.Create(3, False, 4, 4, u, v)
    assert sf.KnotsU.CreatePeriodicKnots(1.0) and sf.KnotsV.CreatePeriodicKnots(1.0)
    for i in range(u):
        for j in range(v):
            assert sf.Points.SetPoint(i, j, *p[i, j])
    print(
        "rhino surface",
        sf.IsValid,
        sf.Domain(0),
        sf.Domain(1),
        sf.IsClosed(0),
        sf.IsClosed(1),
        sf.IsPeriodic(0),
        sf.IsPeriodic(1),
    )
    b = r.Brep.CreateFromSurface(sf)
    print("rhino brep", b.IsValidWithLog(), b.IsManifold, b.IsSolid, b.SolidOrientation)
    print("edge count", len(b.Edges), [(e.TrimCount, e.Valence) for e in b.Edges])
    return sf, b


def knots(c):
    k = Array1_double(1, c + 4)
    m = Array1_int(1, c + 4)
    for i in range(1, c + 5):
        k.SetValue(i, i - 4.0)
        m.SetValue(i, 1)
    return k, m


def occ(p):
    u, v = p.shape[:2]
    ps = Array2_gp_Pnt(1, u, 1, v)
    for i in range(u):
        for j in range(v):
            ps.SetValue(i + 1, j + 1, gp_Pnt(*p[i, j]))
    ku, mu = knots(u)
    kv, mv = knots(v)
    s = Geom_BSplineSurface(ps, ku, kv, mu, mv, 3, 3, False, False)
    print("OCP surface", s.Bounds(), s.IsUClosed(), s.IsVClosed())
    f = BRepBuilderAPI_MakeFace(s, 1e-7).Face()
    sh = TopoDS_Shell()
    builder = BRep_Builder()
    builder.MakeShell(sh)
    builder.Add(sh, f)
    sh.Closed(True)
    sol = BRepBuilderAPI_MakeSolid(sh).Solid()
    print("OCCT closed", BRepLib.OrientClosedSolid_s(sol))
    vprop = GProp_GProps()
    BRepGProp.VolumeProperties_s(sol, vprop)
    print("solid checks", BRepCheck_Analyzer(sol).IsValid(), vprop.Mass())
    return s, sol


if __name__ == "__main__":
    for name in names:
        p = poles(name)
        sf, brep = rhino(p)
        S, solid = occ(p)
        print("match", sf.PointAt(0.5, 2.4), S.Value(0.5, 2.4).Coord())
