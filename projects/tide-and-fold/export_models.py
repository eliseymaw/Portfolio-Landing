"""Write 3DM, STEP, STL and check the files after reading them back separately."""

from pathlib import Path
import math, json, hashlib, struct, zlib
import numpy as np
import rhino3dm as r
import trimesh
from forms import names, poles, nu, nv
from check_core import rhino, occ
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer, STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.StlAPI import StlAPI_Writer
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer
from OCP.BRep import BRep_Tool
from OCP.TopoDS import TopoDS

here = Path(__file__).absolute().parent
build = here / "build"
build.mkdir(exist_ok=True)


def portable_bytes(model):
    """Keep local paths and the automatically inserted Windows account out of a new model."""
    opts = r.File3dmWriteOptions()
    opts.Version = 8
    data = bytearray(model.ToByteArray(opts))
    snapshot = r.File3dm.FromByteArray(bytes(data))
    values = {
        s.encode("utf-16le") for s in (snapshot.CreatedBy, snapshot.LastEditedBy) if s
    }
    if not values:
        return data
    # openNURBS always adds revision metadata to a fresh archive. Only that record
    # contains local user names. Preserve its layout, timestamps and CRC.
    prop = data.index(struct.pack("<I", 0x20008021), 32, 2048)
    size = struct.unpack_from("<Q", data, prop + 4)[0]
    start, end = prop + 12, prop + 12 + size - 4
    assert zlib.crc32(data[start:end]) == struct.unpack_from("<I", data, end)[0]
    record = data[start:end]
    for v in values:
        length = len(v) // 2
        prefix = struct.pack("<I", length + 1)
        name = "Study"[:length].ljust(length).encode("utf-16le")
        assert prefix + v in record
        record = record.replace(prefix + v, prefix + name)
    data[start:end] = record
    struct.pack_into("<I", data, end, zlib.crc32(record))
    return data


def write_native(file, name, brep):
    model = r.File3dm()
    model.Settings.ModelUnitSystem = r.UnitSystem.Millimeters
    model.Settings.ModelAbsoluteTolerance = 0.001
    model.Settings.ModelRelativeTolerance = 0.001
    model.ApplicationName = "Form study"
    model.ApplicationDetails = "Freeform study, created with openNURBS via rhino3dm"
    attr = r.ObjectAttributes()
    attr.Name = name
    model.Objects.AddBrep(brep, attr)
    file.write_bytes(portable_bytes(model))
    read = r.File3dm.Read(str(file))
    assert read.CreatedBy.strip().startswith("S") or not read.CreatedBy
    assert read.Settings.ModelUnitSystem == r.UnitSystem.Millimeters
    assert len(read.Objects) == 1
    br = next(iter(read.Objects)).Geometry
    print(br.IsValidWithLog(), br.IsSolid, br.IsManifold, br.SolidOrientation)
    assert br.IsValid and br.IsSolid and br.IsManifold
    assert len(br.Faces) == 1 and len(br.Edges) == 2
    assert all(
        e.TrimCount == 2 and e.Valence == r.EdgeAdjacency.Interior for e in br.Edges
    )
    sf = next(iter(br.Surfaces))
    assert all(
        sf.IsClosed(k) and sf.IsPeriodic(k) and sf.Degree(k) == 3 for k in (0, 1)
    )
    return read, br, sf


def metrics(solid):
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid, props, 1.0e-9, True, False)
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid, box, False, False)
    lohi = np.array([box.CornerMin().Coord(), box.CornerMax().Coord()], dtype=float)
    return lohi, props.Mass()


def elements(shape, t):
    e = TopExp_Explorer(shape, t)
    while e.More():
        yield e.Current()
        e.Next()


def write_step(file, solid):
    w = STEPControl_Writer()
    assert w.Transfer(solid, STEPControl_AsIs) == IFSelect_RetDone
    assert w.Write(str(file)) == IFSelect_RetDone
    reader = STEPControl_Reader()
    assert reader.ReadFile(str(file)) == IFSelect_RetDone
    assert reader.TransferRoots() == 1
    obj = reader.OneShape()
    assert BRepCheck_Analyzer(obj).IsValid()
    assert len(list(elements(obj, TopAbs_SOLID))) == 1
    assert len(list(elements(obj, TopAbs_FACE))) == 1
    check = BOPAlgo_ArgumentAnalyzer()
    check.SetShape1(obj)
    check.SelfInterMode = True
    check.Perform()
    assert not check.HasErrors() and not check.HasFaulty()
    return obj


def write_stl(file, solid):
    mesh = BRepMesh_IncrementalMesh(solid, 0.045, False, 0.12, False)
    assert mesh.IsDone()
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    assert writer.Write(solid, str(file))
    # Weld identical vertices only. No repair or remeshing.
    data = trimesh.load_mesh(str(file), process=False)
    vert, inds = np.unique(data.vertices, axis=0, return_inverse=True)
    faces = inds.ravel()[data.faces]
    edges = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, ct = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    print("Mesh loaded", len(vert), len(faces), np.unique(ct, return_counts=True))
    assert np.all(ct == 2)
    mesh = trimesh.Trimesh(vert, faces, process=False)
    assert (
        mesh.is_watertight
        and mesh.is_winding_consistent
        and mesh.volume > 0
        and mesh.euler_number == 0
    )
    assert np.min(mesh.area_faces) > 1.0e-10
    return mesh


def compare(sf, surface):
    delta = []
    for i in range(65):
        for j in range(33):
            u, v = i * nu / 64, j * nv / 32
            R = sf.PointAt(u, v)
            P = surface.Value(u, v)
            delta.append(math.dist((R.X, R.Y, R.Z), P.Coord()))
    return max(delta), len(delta)


def run(name):
    p = poles(name)
    sf, brep = rhino(p)
    S, solid = occ(p)
    assert BRepCheck_Analyzer(solid).IsValid()
    native = build / (name + ".3dm")
    step = build / (name + ".step")
    stl = build / (name + ".stl")
    model, br, sf2 = write_native(native, name, brep)
    print("Wrote", native.name)
    reference, base_vol = metrics(solid)
    obj = write_step(step, solid)
    print("Wrote", step.name)
    bbox, volume = metrics(obj)
    face = TopoDS.Face(next(elements(obj, TopAbs_FACE)))
    step_surf = BRep_Tool.Surface_s(face)
    print("Domain after STEP", step_surf.Bounds())
    delta, count = compare(sf2, step_surf)
    print("3DM / STEP", delta, count)
    assert delta < 1.0e-5
    assert volume > 0 and abs(volume / base_vol - 1) < 1.0e-6
    assert np.max(np.abs(bbox - reference)) < 0.001
    mesh = write_stl(stl, obj)
    print("Volume", volume, "STL", mesh.volume, "Box", bbox, "STL", mesh.bounds)
    assert abs(mesh.volume / volume - 1) < 0.001
    diff = np.abs(mesh.bounds - bbox).max()
    assert diff < 0.1
    return dict(
        name=name,
        unit="mm",
        span_mm=[round(float(k), 3) for k in bbox[1] - bbox[0]],
        bounds_mm=bbox.round(6).tolist(),
        volume_mm3=round(volume, 4),
        files={
            file.name: hashlib.sha256(file.read_bytes()).hexdigest()
            for file in [native, step, stl]
        },
        openNURBS={
            "valid": True,
            "solid": True,
            "manifold": True,
            "naked_edges": 0,
            "faces": 1,
            "degree": [3, 3],
            "periodic": [True, True],
            "file_version": model.ArchiveVersion,
        },
        step={
            "valid": True,
            "solids": 1,
            "faces": 1,
            "compared_surface_points": count,
            "max_sample_distance_mm": delta,
        },
        stl={
            "triangles": len(mesh.faces),
            "vertices": len(mesh.vertices),
            "watertight": True,
            "consistent_winding": True,
            "boundary_edges": 0,
            "relative_volume_change": round(mesh.volume / volume - 1, 8),
            "max_bounds_change_mm": round(float(diff), 6),
        },
    )


if __name__ == "__main__":
    report = [run(n) for n in names]
    (build / "verification.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )
    print("Verified", len(report), "models")
