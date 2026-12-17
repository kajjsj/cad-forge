"""Tessellate CAD parts → textured glTF scene.

Exact B-REP (CadQuery) is faceted once, here, into glTF. The mesh is never
edited afterwards: "change the model" always means re-running the recipe.
Materials come from cad/palette.py as full PBR definitions; UVs use box
projection per part so procedural textures land correctly on walls.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import numpy as np
import trimesh
from PIL import Image
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals

from cad.palette import PALETTE, MaterialSpec


def _box_uv(vertices: np.ndarray, faces: np.ndarray) -> np.ndarray:
    """Per-corner UVs by projecting each triangle on its dominant bbox axis."""
    tri_verts = vertices[faces]                      # (n, 3, 3)
    normals = np.cross(
        tri_verts[:, 1] - tri_verts[:, 0], tri_verts[:, 2] - tri_verts[:, 0]
    )
    normals /= np.linalg.norm(normals, axis=1, keepdims=True) + 1e-12
    lo, hi = vertices.min(axis=0), vertices.max(axis=0)
    span = np.maximum(hi - lo, 1e-6)
    axes = np.argmax(np.abs(normals), axis=1)
    uvs = np.zeros((len(faces), 3, 2))
    proj = [(1, 2), (0, 2), (0, 1)]                  # normal axis → (u, v) coords
    for i in range(len(faces)):
        u_idx, v_idx = proj[axes[i]]
        corners = tri_verts[i]
        uvs[i, :, 0] = (corners[:, u_idx] - lo[u_idx]) / span[u_idx]
        uvs[i, :, 1] = (corners[:, v_idx] - lo[v_idx]) / span[v_idx]
    return uvs


def _metallic_roughness(spec: MaterialSpec) -> Image.Image:
    size = (512, 512)
    rough = spec.textures.get("roughness")
    if rough is not None:
        rough_img = rough.convert("L")
    else:
        rough_img = Image.new("L", size, int(np.clip(spec.roughness, 0, 1) * 255))
    roughness_channel = np.asarray(rough_img.resize(size), dtype=np.uint8)
    metal = int(np.clip(spec.metalness, 0, 1) * 255)
    img = np.zeros((size[1], size[0], 3), dtype=np.uint8)
    img[..., 1] = roughness_channel                  # G = roughness
    img[..., 2] = metal                              # B = metalness
    return Image.fromarray(img)


def _pbr_material(spec: MaterialSpec) -> PBRMaterial:
    alpha_mode = "BLEND" if spec.opacity < 1.0 else "OPAQUE"
    mat = PBRMaterial(
        name="material",
        baseColorFactor=list(np.array(spec.base_color) / 255.0) + [spec.opacity],
        metallicFactor=spec.metalness,
        roughnessFactor=spec.roughness,
        alphaMode=alpha_mode,
        doubleSided=spec.double_sided or spec.opacity < 1.0,
    )
    tex = spec.textures
    if "base_color" in tex:
        mat.baseColorTexture = tex["base_color"]
        mat.baseColorFactor = [1.0, 1.0, 1.0, spec.opacity]
    if "normal" in tex:
        mat.normalTexture = tex["normal"]
    mat.metallicRoughnessTexture = _metallic_roughness(spec)
    return mat


def parts_to_trimesh_scene(parts: List) -> trimesh.Scene:
    scene = trimesh.Scene()
    for part in parts:
        vertices, triangles = part.shape.val().tessellate(0.005)
        vertices = np.asarray([(v.x, v.y, v.z) for v in vertices], dtype=np.float64)
        triangles = np.asarray(triangles, dtype=np.int64)
        if len(triangles) == 0:
            continue

        corners = vertices[triangles]                # (n, 3, 3) unindexed
        flat_verts = corners.reshape(-1, 3)
        flat_faces = np.arange(len(flat_verts)).reshape(-1, 3)
        uvs = _box_uv(vertices, triangles).reshape(-1, 2)

        spec: MaterialSpec = PALETTE[part.material]
        visual = TextureVisuals(uv=uvs, image=None, material=_pbr_material(spec))
        mesh = trimesh.Trimesh(
            vertices=flat_verts, faces=flat_faces, visual=visual, process=False
        )
        scene.add_geometry(mesh, node_name=part.name, geom_name=part.name)
    return scene


def export_gltf(parts: List, out_path: Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scene = parts_to_trimesh_scene(parts)
    scene.export(str(out_path))
    return out_path
