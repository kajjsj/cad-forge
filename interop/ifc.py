"""Minimal IFC4 export: one IfcBuildingElementProxy per named part,
geometry as IfcPolygonalFaceSet (tessellation) in builder coordinates
(Z-up, metres). Pure Python — no external IFC library needed.
"""
from __future__ import annotations

from pathlib import Path


class _Ifc:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self._n = 0

    def add(self, entity: str, *args) -> int:
        self._n += 1
        body = ",".join(self._fmt(a) for a in args)
        self.lines.append(f"#{self._n}= {entity}({body});")
        return self._n

    @staticmethod
    def _fmt(a) -> str:
        if isinstance(a, (tuple, list)):
            return "(" + ",".join(_Ifc._fmt(x) for x in a) + ")"
        if isinstance(a, str) and not (a == "$" or a == "*" or a.startswith(".")
                                       or a.startswith("#") or a.startswith("'")):
            return "'" + a.replace("'", "''") + "'"
        return str(a)

    @staticmethod
    def ref(i: int) -> str:
        return f"#{i}"

    @staticmethod
    def s(text: str) -> str:
        return "'" + text.replace("'", "''") + "'"

    @staticmethod
    def guid(i: int) -> str:
        base = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"
        out = []
        n = i * 268435456 + 12345
        for _ in range(22):
            out.append(base[n % 64])
            n //= 64
        return "2" + "".join(out[:21])

    def text(self, schema: str = "IFC4") -> str:
        header = (
            "ISO-10303-21;\n"
            "HEADER;\n"
            "FILE_DESCRIPTION(('cad-forge export'),'2;1');\n"
            "FILE_NAME('model.ifc','2026-01-01T00:00:00',('cad-forge'),('cad-forge'),"
            "'cad-forge','cad-forge','');\n"
            f"FILE_SCHEMA(('{schema}'));\n"
            "ENDSEC;\n"
            "DATA;\n"
        )
        return header + "\n".join(self.lines) + "\nENDSEC;\nEND-ISO-10303-21;\n"


def _tessellate_part(wp, tol: float = 0.01):
    verts: list[tuple[float, float, float]] = []
    index: dict[tuple[float, float, float], int] = {}
    tris: list[tuple[int, int, int]] = []
    for val in wp.vals():
        tv, tt = val.tessellate(tol)
        for v in tv:
            key = (round(v.x, 5), round(v.y, 5), round(v.z, 5))
            if key not in index:
                index[key] = len(verts) + 1
                verts.append(key)
        for a, b, c in tt:
            ka = (round(tv[a].x, 5), round(tv[a].y, 5), round(tv[a].z, 5))
            kb = (round(tv[b].x, 5), round(tv[b].y, 5), round(tv[b].z, 5))
            kc = (round(tv[c].x, 5), round(tv[c].y, 5), round(tv[c].z, 5))
            ia, ib, ic = index[ka], index[kb], index[kc]
            if ia != ib and ib != ic and ia != ic:
                tris.append((ia, ib, ic))
    return verts, tris


def export_ifc(parts, out_path: str | Path, site_name: str = "cad-forge site") -> Path:
    f = _Ifc()
    origin = f.add("IFCCARTESIANPOINT", (0.0, 0.0, 0.0))
    dir_z = f.add("IFCDIRECTION", (0.0, 0.0, 1.0))
    dir_x = f.add("IFCDIRECTION", (1.0, 0.0, 0.0))
    wcs = f.add("IFCAXIS2PLACEMENT3D", f.ref(origin), f.ref(dir_z), f.ref(dir_x))
    north = f.add("IFCDIRECTION", (0.0, 1.0, 0.0))
    ctx = f.add("IFCGEOMETRICREPRESENTATIONCONTEXT", "$", "Model", 3, 1.0e-5,
                f.ref(wcs), f.ref(north))
    unit_m = f.add("IFCSIUNIT", "*", ".LENGTHUNIT.", "$", ".METRE.")
    units = f.add("IFCUNITASSIGNMENT", (f.ref(unit_m),))

    person = f.add("IFCPERSON", "$", "cad-forge", "$", "$", "$", "$", "$", "$")
    org = f.add("IFCORGANIZATION", "$", "cad-forge", "$", "$", "$")
    pando = f.add("IFCPERSONANDORGANIZATION", f.ref(person), f.ref(org), "$")
    app = f.add("IFCAPPLICATION", f.ref(org), "1.0", "cad-forge", "CADFORGE")
    owner = f.add("IFCOWNERHISTORY", f.ref(pando), f.ref(app), "$", ".ADDED.",
                  "$", "$", 0)

    project = f.add("IFCPROJECT", f.guid(1), f.ref(owner), f.s("cad-forge project"),
                    "$", "$", "$", "$", f.ref(ctx), f.ref(units))
    site = f.add("IFCSITE", f.guid(2), f.ref(owner), f.s(site_name),
                 "$", "$", f.ref(wcs), "$", "$", "$", "$", "$", "$", "$", "$")
    building = f.add("IFCBUILDING", f.guid(3), f.ref(owner),
                     f.s("cad-forge building"), "$", "$", f.ref(wcs), "$",
                     "$", "$", "$", "$", "$")
    storey = f.add("IFCBUILDINGSTOREY", f.guid(4), f.ref(owner),
                   f.s("ground storey"), "$", "$", f.ref(wcs), "$",
                   "$", "$", 0.0)

    f.add("IFCRELAGGREGATES", f.guid(5), f.ref(owner), f.s("project to site"),
          "$", f.ref(project), (f.ref(site),))
    f.add("IFCRELAGGREGATES", f.guid(6), f.ref(owner), f.s("site to building"),
          "$", f.ref(site), (f.ref(building),))
    f.add("IFCRELAGGREGATES", f.guid(7), f.ref(owner), f.s("building to storey"),
          "$", f.ref(building), (f.ref(storey),))

    body_ctx = f.add("IFCGEOMETRICREPRESENTATIONSUBCONTEXT", "Body", "Model",
                     "*", "*", "*", "*", f.ref(ctx), "$", ".MODEL_VIEW.", "$")
    placement = f.add("IFCLOCALPLACEMENT", "$", f.ref(wcs))

    products = []
    for i, (name, wp) in enumerate(parts.items()):
        verts, tris = _tessellate_part(wp)
        if not tris:
            continue
        ptlist = f.add("IFCCARTESIANPOINTLIST3D",
                       tuple((round(x, 4), round(y, 4), round(z, 4))
                             for x, y, z in verts))
        faces = tuple(f.ref(f.add("IFCINDEXEDPOLYGONALFACE", tuple(t)))
                      for t in tris)
        faceset = f.add("IFCPOLYGONALFACESET", f.ref(ptlist), ".T.", faces, "$")
        shape = f.add("IFCSHAPEREPRESENTATION", f.ref(body_ctx), "Body",
                      "Tessellation", (f.ref(faceset),))
        pshape = f.add("IFCPRODUCTDEFINITIONSHAPE", "$", "$", (f.ref(shape),))
        prod = f.add("IFCBUILDINGELEMENTPROXY", f.guid(10 + i), f.ref(owner),
                     f.s(name), f.s(name), "$", f.ref(placement), f.ref(pshape),
                     "$", "$")
        products.append(f.ref(prod))

    if products:
        f.add("IFCRELCONTAINEDINSPATIALSTRUCTURE", f.guid(8), f.ref(owner),
              f.s("storey contents"), "$", tuple(products), f.ref(storey))

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f.text())
    return out
