"""Generate textures/env.hdr — an equirectangular sky environment in
Radiance RGBE format: blue-to-horizon gradient, warm sun disc at the
scene sun position, and a dim ground half. Loaded by the viewer and
booth through RGBELoader for image-based lighting.

Usage: python tools/make_env_hdr.py [sun_azimuth_deg] [sun_elevation_deg]
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

W, H = 1024, 512
OUT = Path(__file__).resolve().parent.parent / "textures" / "env.hdr"


def sky_rgb(v: float) -> np.ndarray:
    """v: 0=top .. 1=bottom. Returns (W, 3) linear RGB for one row."""
    top = np.array([0.22, 0.42, 0.75])
    horizon = np.array([0.79, 0.86, 0.94])
    ground = np.array([0.09, 0.10, 0.08])
    t = min(max(v, 0.0), 1.0)
    if t < 0.62:
        col = top + (horizon - top) * (t / 0.62)
    else:
        col = horizon + (ground - horizon) * ((t - 0.62) / 0.38)
    return np.broadcast_to(col, (W, 3))


def main() -> None:
    sun_az = float(sys.argv[1]) if len(sys.argv) > 1 else 45.0
    sun_el = float(sys.argv[2]) if len(sys.argv) > 2 else 55.0

    u = (np.arange(W) + 0.5) / W
    v = (np.arange(H) + 0.5) / H
    img = np.zeros((H, W, 3))
    for r, vv in enumerate(v):
        img[r] = sky_rgb(vv)

    el = math.radians(sun_el)
    az = math.radians(sun_az - 90.0)
    sun_u = ((az / (2 * math.pi)) % 1.0)
    sun_v = 1 - min(max(el / math.pi, 0.0), 1.0)
    du = np.abs(u - sun_u)
    du = np.minimum(du, 1 - du)
    dv = v[:, None] - sun_v
    ang = np.sqrt(du[None, :] ** 2 + dv ** 2)
    sun = 60.0 * np.exp(-(ang / 0.035) ** 2)
    halo = 3.0 * np.exp(-(ang / 0.25) ** 2) * (v[:, None] < 0.62)
    img += (sun + halo)[:, :, None] * np.array([1.0, 0.93, 0.82])

    rgbe = np.zeros((H, W, 4), dtype=np.uint8)
    m = img.max(axis=-1)
    nz = m > 1e-32
    e = np.zeros_like(m)
    e[nz] = np.ceil(np.log2(m[nz]))
    stored = np.clip(img * 255.0 / np.power(2.0, e)[..., None], 0, 255)
    rgbe[..., :3] = stored.astype(np.uint8)
    rgbe[..., 3] = np.where(nz, (e + 128).astype(np.uint8), 0).astype(np.uint8)

    with open(OUT, "wb") as f:
        f.write(b"#?RADIANCE\n")
        f.write(b"FORMAT=32-bit_rle_rgbe\n\n")
        f.write(f"-Y {H} +X {W}\n".encode())
        f.write(rgbe.tobytes())
    print(f"env.hdr: {W}x{H}, sun az {sun_az} el {sun_el}")


if __name__ == "__main__":
    main()
