"""Stable, dependency-free 2-D value noise, including for negative coordinates."""
import math

MASK = (1 << 64) - 1


def hash01(x: int, y: int, seed: int) -> float:
    z = ((x * 0x9E3779B97F4A7C15) ^
         (y * 0xBF58476D1CE4E5B9) ^
         (seed * 0x94D049BB133111EB)) & MASK
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9 & MASK
    z = (z ^ (z >> 27)) * 0x94D049BB133111EB & MASK
    z ^= z >> 31
    return z / MASK


def smooth_noise(x: float, y: float, seed: int) -> float:
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = hash01(ix, iy, seed)
    b = hash01(ix + 1, iy, seed)
    c = hash01(ix, iy + 1, seed)
    d = hash01(ix + 1, iy + 1, seed)
    return ((a * (1 - fx) + b * fx) * (1 - fy) +
            (c * (1 - fx) + d * fx) * fy)


def fractal(x: int, y: int, seed: int) -> float:
    return (0.56 * smooth_noise(x / 94, y / 94, seed) +
            0.31 * smooth_noise(x / 29, y / 29, seed + 101) +
            0.13 * smooth_noise(x / 9, y / 9, seed + 202))
