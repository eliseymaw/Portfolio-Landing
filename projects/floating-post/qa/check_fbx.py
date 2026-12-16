"""Re-import Post.fbx or Post.glb into an empty Blender scene and audit it.

Run with the Python environment that contains bpy 5.3.1.
    python -B -X utf8 check_fbx.py
    python -B -X utf8 check_fbx.py ../build/Post.fbx ../build/Post.glb --report

The default input and report paths are relative to this script. Coordinates are
measured in world space with no rescaling, rounded to the nearest millimetre.
The reference drawing is built in. When present, both SVG files and metrics.json
beside the model are checked against the same independently reconstructed plan.
No scene or model is saved. Exit codes: 0 passed, 1 failed, 2 invalid arguments.
"""
import argparse
import hashlib
import json
import logging
import re
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from xml.etree import ElementTree

QA = Path(__file__).resolve().parent
ROOT = QA.parent
BUILD = ROOT / "build"
# All lengths below are in millimetres. Boxes use (min xyz, max xyz).
STEP, HALF, TOP, SLAB, WIDTH, HEAD = 4000, 100, 4500, 240, 2400, 2800
EXTENTS = ((-100, -100, -SLAB), (52100, 36100, TOP))
# Independently transcribed room grid and clear opening centres in plan metres.
# Coordinates in Blender are x-26, 18-y, z. No generator code is executed.
DRAWING = (
    "..AAAABBBBB..",
    "WWAAAABBBBBEE",
    "WWcccccccccEE",
    "..cDDDDFFFc..",
    "GGcDDDDFFFcHH",
    "GGcDDDDFFFcHH",
    "GGcccccccccHH",
    "..IIIJJJKKK..",
    "..IIIJJJKKK..",
)
CENTRES = {
    (8, 10): "Wc", (44, 10): "cE", (14, 8): "Ac", (34, 8): "Bc",
    (24, 6): "AB", (18, 12): "cD", (12, 18): "cD", (28, 18): "DF",
    (40, 18): "Fc", (34, 24): "Fc", (8, 22): "Gc", (44, 22): "cH",
    (14, 28): "cI", (26, 28): "cJ", (38, 28): "cK", (20, 34): "IJ", (32, 34): "JK",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prism(axis, start, end, normal, z0=0, z1=TOP, depth=HALF):
    """Make a box along a horizontal or vertical plan edge."""
    if axis == "H":
        return (start, normal-depth, z0), (end, normal+depth, z1)
    return (normal-depth, start, z0), (normal+depth, end, z1)


def segment(edge):
    axis, col, row = edge
    return (col*STEP, row*STEP) if axis == "H" else (row*STEP, col*STEP)


def reference():
    """Rebuild boundaries directly from adjacent letters in the drawing."""
    rows = DRAWING
    doors = {("H" if y % 4 == 0 else "V", x//4, y//4): pair
             for (x, y), pair in CENTRES.items()}
    require(len(rows) == 9 and all(len(row) == 13 for row in rows), "План должен занимать 13 × 9 клеток")
    require(len(doors) == 17, "В чертеже должно быть 17 проёмов")
    cells = {(x, y): code for y, row in enumerate(rows)
             for x, code in enumerate(row) if code != "."}
    require(len(cells) == 101, "Площадь по сетке должна составлять 101 клетку")
    boxes = defaultdict(list)
    for x, y in cells:
        boxes["Floor"].append(((x*STEP, y*STEP, -SLAB), ((x+1)*STEP, (y+1)*STEP, 0)))

    nodes, edges, links = set(), set(), defaultdict(set)
    for axis, x, y in product("HV", range(14), range(10)):
        e = (axis, x, y)
        p = (x, y-1) if axis == "H" else (x-1, y)
        q = (x, y)
        a, b = cells.get(p, "."), cells.get(q, ".")
        if e in doors:
            require(a != b and "." not in (a, b) and a+b == doors[e],
                    f"Проём {e} указан между неправильными помещениями")
        if a != "." and (a == b or e in doors):
            links[p].add(q)
            links[q].add(p)
        if a == b:
            continue
        edges.add(e)
        nodes.update(((x, y), (x + (axis == "H"), y + (axis == "V"))))
        s, n = segment(e)
        left, right = s+HALF, s+STEP-HALF
        if e in doors:
            lo, hi = s+(STEP-WIDTH)//2, s+(STEP+WIDTH)//2
            boxes["Wall"].extend((prism(axis, left, lo, n), prism(axis, hi, right, n)))
            boxes["Crown"].append(prism(axis, lo, hi, n, z0=HEAD))
        else:
            boxes["Wall"].append(prism(axis, left, right, n))
    require(set(doors) <= edges, "Проём вне границ помещений")
    boxes["Post"] = [prism("H", x*STEP-HALF, x*STEP+HALF, y*STEP) for x, y in nodes]

    seen, todo = set(), [next(iter(cells))]
    while todo:
        cell = todo.pop()
        if cell not in seen:
            seen.add(cell)
            todo.extend(links[cell] - seen)
    require(seen == cells.keys(), "На плане есть недоступные клетки")
    gallery = {p for p, letter in cells.items() if letter == "c"}
    require(len(gallery) == 24 and all(len(links[p] & gallery) == 2 for p in gallery),
            "Нарушена кольцевая галерея из 24 клеток")
    return boxes, edges, doors, len(seen)


def verify_drawing_files(directory, ref):
    """Compare visible drawing elements to the reference, not their labels."""
    boxes, edges, doors, count = ref
    checked = []
    metrics = directory / "metrics.json"
    if metrics.is_file():
        data = json.loads(metrics.read_text(encoding="utf-8-sig"))
        for key, value in dict(grid_m=4, corridor_m=3.8, opening_m=[2.4, 2.8],
                               height_m=4.5, extent_m=[52, 36], rooms=11, doors=17,
                               reachable_cells=count, gallery_cells=24,
                               occupied_grid_area_m2=1616).items():
            require(data.get(key) == value, f"metrics.json: не совпадает поле {key}")
        spans = {}
        for e, pair in doors.items():
            s, n = segment(e)
            a, b = s+(STEP-WIDTH)//2, s+(STEP+WIDTH)//2
            spans[e] = pair, (a, n, b, n) if e[0] == "H" else (n, a, n, b)
        published = {tuple(p["edge"]): (p["spaces"], tuple(round(x*1000) for x in p["line"]))
                     for p in data["openings"]}
        require(len(data["openings"]) == 17 and published == spans, "metrics.json: не совпали проёмы")
        checked.append(metrics.name)
    for name in ("Level-00.svg", "Outline.svg"):
        path = directory / name
        if not path.is_file():
            continue
        root = ElementTree.parse(path).getroot()
        layers = {"outline": ("Wall", "Post")}
        if name == "Level-00.svg":
            layers["wash"] = ("Floor",)
        for key, roles in layers.items():
            group = root.find(f'./*[@id="{key}"]')
            require(group is not None and "transform" not in group.attrib, f"{name}: нет слоя {key} в масштабе плана")
            drawing = Counter()
            for shape in group:
                require("transform" not in shape.attrib, f"{name}: преобразование геометрии слоя {key}")
                if shape.tag.endswith("}rect"):
                    x, y, w, h = (round(float(shape.attrib[k])*1000) for k in ("x", "y", "width", "height"))
                    drawing[(x, y), (x+w, y+h)] += 1
                else:
                    line = re.fullmatch(r"M(-?[\d.]+)\s+(-?[\d.]+)L(-?[\d.]+)\s+(-?[\d.]+)", shape.get("d", ""))
                    require(line and shape.get("stroke-linecap", "butt") == "butt", f"{name}: неверный отрезок")
                    x, y, u, v = (round(float(t)*1000) for t in line.groups())
                    radius = round(float(shape.get("stroke-width"))*500)
                    dx, dy = (0, radius) if y == v else (radius, 0)
                    drawing[(min(x, u)-dx, min(y, v)-dy), (max(x, u)+dx, max(y, v)+dy)] += 1
            target = Counter((a[:2], b[:2]) for role in roles for a, b in boxes[role])
            require(drawing == target, f"{name}: контур слоя {key} расходится с чертежом")
        checked.append(name)
    return checked


def mesh_box(obj):
    """Check all six surfaces, allowing the split vertices used by glTF."""
    vertices = []
    for v in obj.data.vertices:
        x, y, z = obj.matrix_world @ v.co
        vertices.append((round((x+26)*1000), round((18-y)*1000), round(z*1000)))
    coords = [sorted(set(values)) for values in zip(*vertices)]
    require(len(coords) == 3 and all(len(c) == 2 for c in coords)
            and set(vertices) == set(product(*coords)), f"{obj.name}: неверные углы блока")
    lo, hi = tuple(zip(*coords))
    counts, sides = Counter(), Counter()
    for face in obj.data.polygons:
        points = [vertices[i] for i in face.vertices]
        fixed = [i for i in range(3) if len({v[i] for v in points}) == 1]
        require(len(fixed) == 1 and len(points) in (3, 4) and len(set(points)) == len(points),
                f"{obj.name}: грань не лежит на плоскости блока")
        i = fixed[0]
        j, k = (i+1) % 3, (i+2) % 3
        twice_area = 0
        for u, v in zip(points, points[1:]+points[:1]):
            twice_area += u[j]*v[k] - u[k]*v[j]
            counts[u, v] += 1
        # The Y reflection into drawing coordinates reverses winding.
        upper = points[0][i] == hi[i]
        require(twice_area != 0 and (twice_area < 0) == upper,
                f"{obj.name}: вырожденная или перевёрнутая грань")
        sides[i, upper] += abs(twice_area)
    require(all(v == 1 and counts[b, a] == 1 for (a, b), v in counts.items()),
            f"{obj.name}: незамкнутые или дублированные рёбра")
    for i, upper in product(range(3), (False, True)):
        j, k = (i+1) % 3, (i+2) % 3
        require(sides[i, upper] == 2*(hi[j]-lo[j])*(hi[k]-lo[k]),
                f"{obj.name}: неверная площадь грани")
    return lo, hi


def import_model(path):
    import bpy
    require(path.is_file() and path.suffix.lower() in (".fbx", ".glb"), f"Нет файла FBX/GLB {path}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    if path.suffix.lower() == ".fbx":
        result = bpy.ops.wm.fbx_import(filepath=str(path), global_scale=1.0, use_anim=False)
    else:
        previous = logging.root.manager.disable
        try:
            logging.disable(logging.INFO)
            result = bpy.ops.import_scene.gltf(filepath=str(path))
        finally:
            logging.disable(previous)
    require("FINISHED" in result and scene.unit_settings.scale_length == 1.0,
            "Импорт с масштабом 1 м на единицу не завершён")
    bpy.context.view_layer.update()
    groups = defaultdict(list)
    for obj in scene.objects:
        if obj.type == "EMPTY":
            continue
        require(obj.type == "MESH", f"Неожиданный тип объекта {obj.name}: {obj.type}")
        role = obj.name.partition("_")[0]
        groups[role].append(mesh_box(obj))
    return groups, bpy.app.version_string


def overlaps(a, b):
    # Face contact is allowed. Only a positive-volume intersection blocks a gap.
    return all(a[0][i] < b[1][i] and b[0][i] < a[1][i] for i in range(3))


def measure_edges(solids, edges, doors):
    """Scan every wall across its full thickness. Return actual clear spans."""
    measured = []
    for e in sorted(edges):
        axis = e[0]
        s, n = segment(e)
        idx = 0 if axis == "H" else 1
        strip = prism(axis, s, s+STEP, n, z1=1)
        intervals = sorted((max(lo[idx], s), min(hi[idx], s+STEP))
                           for lo, hi in solids if overlaps((lo, hi), strip))
        cursor, gaps = s, []
        for a, b in intervals + [(s+STEP, s+STEP)]:
            if a > cursor:
                gaps.append((cursor, a))
            cursor = max(cursor, b)
        if e not in doors:
            require(not gaps, f"Незапланированный проход {e}, интервалы в мм {gaps}")
            continue
        require(len(gaps) == 1, f"Ожидался один проход {e}, найдено {len(gaps)}")
        a, b = gaps[0]
        require(b-a == WIDTH and a+b == 2*s+STEP, f"Неверная ширина или центр {e}: {a}–{b} мм")
        # Test all space between adjacent cell centres, including projecting trims.
        sweep = prism(axis, a, b, n, depth=STEP//2)
        heights = [lo[2] for lo, hi in solids if overlaps((lo, hi), sweep)]
        height = min(heights, default=TOP)
        require(height == HEAD, f"Просвет {e}: {height} мм вместо {HEAD} мм")
        point = ((a+b)//2, n) if axis == "H" else (n, (a+b)//2)
        measured.append(dict(edge=e, rooms=doors[e], center_xy_m=[t/1000 for t in point],
                             width_m=(b-a)/1000, height_m=height/1000))
    return measured


def audit(groups, ref):
    expected, edges, doors, reachable = ref
    all_boxes = [b for values in groups.values() for b in values]
    require(all_boxes, "После импорта нет геометрии")
    extent = tuple(tuple(fn(b[side][i] for b in all_boxes) for i in range(3))
                   for side, fn in enumerate((min, max)))
    require(extent == EXTENTS, f"Границы в мм {extent}, ожидались {EXTENTS}")
    solids = [b for b in all_boxes if b[1][2] > 0]
    gaps = measure_edges(solids, edges, doors)
    require(len(gaps) == 17, f"Найдено {len(gaps)} проёмов вместо 17")
    # Compare complete 3D volumes, including gaps above the floor and under lintels.
    for role, targets in expected.items():
        actual = Counter(groups.get(role, []))
        target = Counter(targets)
        if actual != target:
            missing = next(iter(target-actual), None)
            extra = next(iter(actual-target), None)
            raise ValueError(f"{role}: отсутствует {missing}, лишний блок {extra} (мм плана)")
    require(not (set(groups)-set(expected)-{"Frame"}), f"Неизвестный тип блока {set(groups)-set(expected)}")
    area = sum((hi[0]-lo[0])*(hi[1]-lo[1]) for lo, hi in groups["Floor"]) / 1e6
    sizes = [(b-a)/1000 for a, b in zip(*extent)]
    return dict(extent_m=sizes, floor_base_m=extent[0][2]/1000, wall_top_m=extent[1][2]/1000,
                wall_thickness_m=2*HALF/1000, grid_floor_m2=area, reachable_cells=reachable,
                boundary_segments=len(edges), openings=gaps,
                blocks={name: len(items) for name, items in sorted(groups.items())})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="*", type=Path, default=[BUILD / "Post.fbx"])
    parser.add_argument("--report", action="store_true", help="Write qa/geometry.json")
    args = parser.parse_args()
    records = []
    try:
        ref = reference()
    except Exception as exc:
        print(f"ОШИБКА ЧЕРТЕЖА — {exc}", file=sys.stderr)
        return 1
    for path in args.models:
        item = {"file": path.name, "passed": False}
        records.append(item)
        try:
            groups, item["blender"] = import_model(path.resolve())
            item["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            item.update(audit(groups, ref))
            item["matched_files"] = verify_drawing_files(path.resolve().parent, ref)
            item["passed"] = True
            print(f"{path.name} — ПРОВЕРЕНО. Блоков {sum(item['blocks'].values())}, "
                  f"участков стен {item['boundary_segments']}, проёмов {len(item['openings'])} "
                  f"(2,40 × 2,80 м).\nГабариты 52,20 × 36,20 × 4,74 м. "
                  f"Пол от −0,24 до 0 м. Стены толщиной 0,20 м и высотой 4,50 м.\n"
                  f"Площадь по сетке {item['grid_floor_m2']:g} м². "
                  f"Связных клеток {item['reachable_cells']}.")
            if item["matched_files"]:
                print("Совпадение с " + ", ".join(item["matched_files"]) + ".")
        except Exception as exc:
            item["error"] = str(exc)
            print(f"{path.name} — ОШИБКА. {exc}", file=sys.stderr)
    if args.report:
        data = {"rounding_mm": 1, "models": records}
        (QA / "geometry.json").write_text(json.dumps(data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return int(any(not item["passed"] for item in records))


if __name__ == "__main__":
    sys.exit(main())
