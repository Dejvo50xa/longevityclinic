"""Erosion noise for the landscape: gullies that follow the slope, then water carving along the drainage lines.

Works on plain numpy height grids (metres), so it can be tested without Blender.
"""
import math

import numpy as np


def _hash(ix, iy, seed):
    """Two repeatable pseudo-random numbers in 0..1 for every grid cell."""
    a = np.sin(ix * 127.1 + iy * 311.7 + seed * 74.7) * 43758.5453
    b = np.sin(ix * 269.5 + iy * 183.3 + seed * 41.3) * 28001.8384
    return a - np.floor(a), b - np.floor(b)


def gullies(h, step, size, strength, octaves=4, seed=1.):
    """Erosion noise: stripes that run downhill. Each octave bends to the slope left by the previous one, so gullies branch.

    h[row, column] with `step` metres between samples; `size` is the widest gully spacing, `strength` its depth/spacing ratio.
    """
    h = h.astype(np.float64).copy()
    rows, cols = np.mgrid[0:h.shape[0], 0:h.shape[1]]
    X, Y = cols * step, rows * step
    for o in range(octaves):
        cell = size / 2 ** o
        if cell < step * 2.5:
            break
        gy, gx = np.gradient(h, step)
        slope = np.hypot(gx, gy)
        safe = np.maximum(slope, 1e-6)
        px, py = -gy / safe, gx / safe  # across the slope
        u, v = X / cell, Y / cell
        iu, iv = np.floor(u), np.floor(v)
        c_sum, s_sum = np.zeros_like(h), np.zeros_like(h)
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                jx, jy = _hash(iu + dx, iv + dy, seed + o)
                ex, ey = u - (iu + dx + .25 + jx * .5), v - (iv + dy + .25 + jy * .5)
                w = np.maximum(0., 1 - (ex * ex + ey * ey) / 1.5625) ** 2
                phase = math.tau * (ex * px + ey * py)
                c_sum += w * np.cos(phase)
                s_sum += w * np.sin(phase)
        wave = c_sum / np.maximum(np.hypot(c_sum, s_sum), .15)
        t = np.clip(slope / .45, 0, 1)
        h += (wave - .35) * cell * strength * t * t * (3 - 2 * t)
    return h


def flow(h):
    """Drainage area: how many samples of land pour their rain through each sample."""
    rows, cols = h.shape
    pad = np.pad(h, 1, constant_values=np.inf)
    best, target = np.zeros_like(h), np.full(h.shape, -1, dtype=np.int64)
    idx = np.arange(rows * cols).reshape(rows, cols)
    pidx = np.pad(idx, 1, constant_values=-1)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                drop = (h - pad[1 + dy:rows + 1 + dy, 1 + dx:cols + 1 + dx]) / math.hypot(dx, dy)
                better = drop > best
                best = np.where(better, drop, best)
                target = np.where(better, pidx[1 + dy:rows + 1 + dy, 1 + dx:cols + 1 + dx], target)
    area = [1.] * h.size
    tgt = target.ravel().tolist()
    for i in np.argsort(-h, axis=None).tolist():
        if tgt[i] >= 0:
            area[tgt[i]] += area[i]
    return np.array(area).reshape(h.shape), best


def carve(h, step, rounds=8, rate=.12, talus=1.1):
    """Water cuts where a lot of it runs down a steep slope; slopes steeper than `talus` crumble into scree."""
    h = h.astype(np.float64).copy()
    for _ in range(rounds):
        area, drop = flow(h)
        cut = rate * np.sqrt(area) * step * (drop / step)
        h -= np.minimum(cut, drop * .6)
        p = np.pad(h, 1, mode='edge')
        mean = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4
        gy, gx = np.gradient(h, step)
        loose = np.clip(np.hypot(gx, gy) - talus, 0, 1)
        h += (mean - h) * (.08 + .5 * loose)
    return h


class Sampler:
    """Bilinear lookup in a height grid starting at (x0, z0)."""

    def __init__(self, grid, x0, z0, step):
        self.g, self.x0, self.z0, self.step = grid, x0, z0, step

    def __call__(self, x, z):
        g = self.g
        u = min(max((x - self.x0) / self.step, 0), g.shape[1] - 1.001)
        v = min(max((z - self.z0) / self.step, 0), g.shape[0] - 1.001)
        i, j = int(u), int(v)
        a, b = u - i, v - j
        return float((g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b)
