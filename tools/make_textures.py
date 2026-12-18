"""Generate tileable grayscale detail maps + normal maps into textures/.

Usage: python tools/make_textures.py
Outputs textures/<name>.png (luminance detail, white base so palette
colors tint through) and textures/<name>_n.png (tangent-space normal).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 512
OUT = Path(__file__).resolve().parent.parent / "textures"


def _blur(a: np.ndarray, r: int) -> np.ndarray:
    if r <= 0:
        return a
    k = 2 * r + 1
    p = np.pad(a, ((r, r), (0, 0)), mode="wrap")
    c = np.vstack([np.zeros((1, a.shape[1])), np.cumsum(p, axis=0)])
    v = (c[k:k + a.shape[0]] - c[:a.shape[0]]) / k
    p = np.pad(v, ((0, 0), (r, r)), mode="wrap")
    c = np.hstack([np.zeros((a.shape[0], 1)), np.cumsum(p, axis=1)])
    return (c[:, k:k + a.shape[1]] - c[:, :a.shape[1]]) / k


def _noise(h: int, w: int, blur: int = 0, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return _blur(rng.random((h, w)), blur)


def wood() -> np.ndarray:
    img = np.ones((SIZE, SIZE))
    plank = 64
    n_planks = SIZE // plank
    rng = np.random.default_rng(11)
    for i in range(n_planks):
        y0, y1 = i * plank, (i + 1) * plank
        img[y0:y1] *= 0.86 + 0.14 * rng.random()
    x = np.arange(SIZE)[None, :]
    y = np.arange(SIZE)[:, None]
    grain = 0.5 + 0.5 * np.sin((x * 0.12
                                + 6.0 * _noise(SIZE, SIZE, blur=3, seed=5)
                                + 2.5 * _noise(SIZE, SIZE, blur=1, seed=7)) * np.pi)
    img *= 0.93 + 0.07 * grain
    for i in range(n_planks):
        img[i * plank:i * plank + 2, :] *= 0.55
    for i in range(n_planks):
        x0 = int(rng.random() * SIZE)
        img[i * plank + 8:i * plank + 11, np.roll(np.arange(SIZE), -x0)] *= 0.9
    return np.clip(img, 0.0, 1.0)


def brick() -> np.ndarray:
    img = np.ones((SIZE, SIZE))
    bh, bw, mort = 64, 128, 5
    rng = np.random.default_rng(21)
    for row in range(SIZE // bh):
        y0 = row * bh
        off = (row % 2) * (bw // 2)
        for col in range(-1, SIZE // bw + 1):
            x0 = col * bw + off
            patch = img[y0 + mort:y0 + bh, max(0, x0 + mort):min(SIZE, x0 + bw)]
            if patch.shape[1] < 2:
                continue
            patch *= 0.9 + 0.1 * rng.random()
            patch *= 0.94 + 0.12 * _noise(patch.shape[0], patch.shape[1],
                                          blur=1, seed=row * 31 + col + 1)
    img *= 0.82 + 0.18 * (1 - _mortar_mask(bh, bw, mort))
    return np.clip(img, 0.0, 1.0)


def _mortar_mask(bh: int, bw: int, mort: int) -> np.ndarray:
    y = np.arange(SIZE)[:, None] % bh
    x = (np.arange(SIZE)[None, :] % (2 * bw))
    row = (np.arange(SIZE)[:, None] // bh) % 2
    xm = (x + row * (bw // 2)) % bw
    mask = ((y < mort) | (xm < mort)).astype(float)
    return _blur(mask, 1)


def stucco() -> np.ndarray:
    img = 1.0 - 0.10 * _noise(SIZE, SIZE, blur=0, seed=31) ** 2 * 4
    img *= 0.97 + 0.03 * (1 - _noise(SIZE, SIZE, blur=24, seed=33))
    return np.clip(img, 0.0, 1.0)


def shingles() -> np.ndarray:
    img = np.ones((SIZE, SIZE))
    rh = 46
    rng = np.random.default_rng(41)
    for row in range(SIZE // rh + 1):
        y0 = row * rh
        off = (row % 2) * 64
        for col in range(-1, SIZE // 64 + 1):
            x0 = col * 128 + off
            x1 = min(SIZE, x0 + 128)
            if x1 <= 0:
                continue
            img[y0:min(SIZE, y0 + rh - 3), max(0, x0):x1] *= 0.84 + 0.16 * rng.random()
        img[min(SIZE, y0 + rh - 3):min(SIZE, y0 + rh), :] *= 0.45
    img *= 0.92 + 0.08 * (1 - _noise(SIZE, SIZE, blur=2, seed=43))
    return np.clip(img, 0.0, 1.0)


def concrete() -> np.ndarray:
    img = 0.96 + 0.04 * (1 - _noise(SIZE, SIZE, blur=18, seed=51))
    img *= 1.0 - 0.05 * _noise(SIZE, SIZE, blur=0, seed=53) ** 2 * 4
    rng = np.random.default_rng(55)
    for _ in range(140):
        img[rng.integers(SIZE), rng.integers(SIZE)] *= 0.7
    return np.clip(img, 0.0, 1.0)


def normal_from_height(h: np.ndarray, strength: float = 2.0) -> np.ndarray:
    gy, gx = np.gradient(h)
    gy = np.roll(np.pad(gy[1:], ((0, 1), (0, 0)), mode="wrap"), 0, axis=0)
    gx = np.roll(np.pad(gx[:, 1:], ((0, 0), (0, 1)), mode="wrap"), 0, axis=1)
    nx, ny, nz = -gx * strength * SIZE / 8, gy * strength * SIZE / 8, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([(nx / ln + 1) * 127.5, (ny / ln + 1) * 127.5, (nz / ln + 1) * 127.5],
                   axis=-1).astype(np.uint8)
    return rgb


GENERATORS = {"wood": wood, "brick": brick, "stucco": stucco,
              "shingles": shingles, "concrete": concrete}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, gen in GENERATORS.items():
        h = gen()
        Image.fromarray((h * 255).astype(np.uint8), "L").save(OUT / f"{name}.png")
        Image.fromarray(normal_from_height(h), "RGB").save(OUT / f"{name}_n.png")
        print(f"{name}: {SIZE}x{SIZE} map + normal")


if __name__ == "__main__":
    main()
