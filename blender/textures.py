"""Seamless maps: brushed finish (normals + roughness), marks on the polished finish, stains."""
import os, sys
import numpy as np
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths

D = paths.TEX


def noise(n, su, sv, seed):
    """Noise blurred by su pixels along u and by sv pixels along v (periodic)."""
    f = np.fft.fft2(np.random.default_rng(seed).standard_normal((n, n)))
    k = np.fft.fftfreq(n)
    f *= np.exp(-2 * (np.pi * k[None] * su) ** 2) * np.exp(-2 * (np.pi * k[:, None] * sv) ** 2)
    x = np.fft.ifft2(f).real
    return (x - x.mean()) / x.std()


def save(name, rgb, srgb=False):
    h, w = rgb.shape[:2]
    if rgb.ndim == 2:
        rgb = np.repeat(rgb[..., None], 3, 2)
    im = bpy.data.images.new(name, w, h, alpha=False)
    im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    im.pixels.foreach_set(np.dstack([np.clip(rgb, 0, 1), np.ones((h, w))]).astype('f').ravel())
    im.filepath_raw = os.path.join(D, name + '.png'); im.file_format = 'PNG'; im.save()
    bpy.data.images.remove(im)


def normal(h, k):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def scratches_h(n=2048, count=160, seed=21):
    g = np.random.default_rng(seed); a = np.zeros((n, n))
    for _ in range(count):
        L = int(g.uniform(50, 500)); f = g.uniform(0, 2 * np.pi); t = np.arange(L * 2) / 2
        x = (g.uniform(0, n) + np.cos(f) * t).astype(int) % n; y = (g.uniform(0, n) + np.sin(f) * t).astype(int) % n
        a[y, x] = np.maximum(a[y, x], g.uniform(.2, 1) ** 2 * np.sin(np.pi * t / L) ** .5)
    return a


def make():
    n = 2048
    h = noise(n, 260, 1.1, 1) + .8 * noise(n, 500, 2.2, 2) + .5 * noise(n, 90, .7, 3)
    h /= h.std(); h = h - 2.2 * scratches_h()
    save('brushed_n', normal(h, .25))
    r = noise(n, 300, 1.6, 4) * .03 + noise(n, 200, 40, 5) * .015 + .30
    save('brushed_r', np.dstack([np.ones((n, n)), r, np.ones((n, n))]))
    # scratches: thin arcs in random directions — visible only in highlights
    def scratches(count, seed, lmin, lmax):
        g = np.random.default_rng(seed); a = np.zeros((n, n))
        for _ in range(count):
            L = int(g.uniform(lmin, lmax)); t = np.arange(L * 2) / 2
            f = g.uniform(0, 2 * np.pi); cv = g.normal(0, .0012)
            x = g.uniform(0, n) + np.cumsum(np.cos(f + cv * t)) / 2; y = g.uniform(0, n) + np.cumsum(np.sin(f + cv * t)) / 2
            w = g.uniform(.2, 1) ** 2 * np.sin(np.pi * np.arange(L * 2) / (L * 2)) ** .5
            ix, iy = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - ix, y - iy
            for dx, dy, k in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
                np.add.at(a, ((iy + dy) % n, (ix + dx) % n), w * k * .5)
        return np.clip(a, 0, 1.2)
    sc = scratches(900, 11, 60, 900)
    save('polish_n', normal(-sc, .30))
    # polished finish: almost a mirror, barely visible marks and hairlines
    s = noise(n, 60, 60, 6); t = noise(n, 14, 14, 7)
    r = .055 + .018 * np.clip(s, 0, 3) + .006 * np.clip(t, 0, 3) + .16 * sc
    save('polish_r', np.dstack([np.ones((n, n)), r, np.ones((n, n))]))


def perlage():
    """Perlage on the mainplate: overlapping circular polishing marks."""
    n, k = 1024, 8; y, x = np.mgrid[0:n, 0:n] / n * k; nx = np.zeros((n, n)); ny = np.zeros((n, n))
    for j in range(-1, k + 1):
        for i in range(-1, k + 1):
            cx, cy = i + .5 + (j % 2) * .5, j + .5; dx, dy = x - cx, y - cy; r = np.hypot(dx, dy); m = r < .68
            w = np.sin(r * 130) * .5 + .8 * np.sin(r * 47 + 1)
            nx[m] = (dx / np.maximum(r, 1e-3) * w)[m]; ny[m] = (dy / np.maximum(r, 1e-3) * w)[m]
    v = np.dstack([nx * .22, ny * .22, np.ones((n, n))]); save('perlage_n', v / np.linalg.norm(v, axis=2, keepdims=True) * .5 + .5)


def shop():
    """Workshop: wood (500 mm tile), leather (104 mm), cloth (12 mm)."""
    n = 4096; v, u = (np.mgrid[0:n, 0:n] / n).astype('f')
    warp = (noise(n, 920, 240, 31) * .34 + noise(n, 340, 90, 32) * .07).astype('f')
    ph = (v * 13 + warp * 1.6) % 1; ring = np.where(ph < .86, ph / .86, (1 - ph) / .14) ** 2.2             # growth rings: darkens gradually, lightens abruptly
    ph2 = (v * 41 + warp * 5.05 + .25 * noise(n, 500, 30, 38)) % 1; ring2 = np.where(ph2 < .8, ph2 / .8, (1 - ph2) / .2) ** 2
    row = v * n + warp * 1.6 / 13 * n; r0 = np.floor(row).astype(int); fr = row - r0; cx = np.arange(n)[None]   # fibers and pores run along the rings
    along = lambda a: a[r0 % n, cx] * (1 - fr) + a[(r0 + 1) % n, cx] * fr
    g = np.random.default_rng(36)
    def ticks(p, su, sv, seed):                                                                            # vessels: thin dark dashes along the fibers
        k = np.fft.fftfreq(n); f = np.fft.fft2((g.random((n, n)) < p) * g.uniform(.5, 1.2, (n, n)))
        f *= np.exp(-2 * (np.pi * k[None] * su) ** 2) * np.exp(-2 * (np.pi * k[:, None] * sv) ** 2)
        return np.fft.ifft2(f).real * 2 * np.pi * su * sv
    big, small = along(ticks(.0011, 15, .75, 0)), along(ticks(.005, 6, .5, 0))
    pore = np.clip(np.clip(big - .15, 0, 1) * (.35 + 1.1 * ring) + np.clip(small - .2, 0, 1) * (.25 + .5 * ring2), 0, 1)
    fib = along(noise(n, 240, 1.7, 33) * .5 + noise(n, 80, .8, 34) * .5 + noise(n, 26, .5, 39) * .45); tone = noise(n, 1000, 120, 35); sheen = noise(n, 70, 600, 40)
    k = np.clip(.60 - .17 * ring - .07 * ring2 + .062 * fib + .085 * tone + .018 * sheen, 0, 1) * (1 - .62 * pore)
    c = np.dstack([.16 + .84 * k, .11 + .84 * k ** 1.12, .07 + .80 * k ** 1.3])
    save('wood_c', np.clip(c, 0, 1), True)
    save('wood_n', normal(.16 * fib - 2.6 * pore - .07 * ring - .03 * ring2, .9))
    save('wood_r', np.dstack([np.ones((n, n)), np.clip(.36 + .09 * ring + .035 * fib + .30 * pore + .03 * noise(n, 240, 240, 37), 0, 1), np.ones((n, n))]))
    # leather: cells with grooves; 104 mm tile so the pattern doesn't visibly repeat
    n, q = 4096, 136; g = np.random.default_rng(41); jit = g.random((q, q, 2)).astype('f'); y, x = (np.mgrid[0:n, 0:n] / n * q).astype('f')
    w = 1 + .35 * np.clip(noise(n, 300, 300, 47), -1.5, 1.5); x = (x + noise(n, 22, 22, 42) * .22 * w).astype('f'); y = (y + noise(n, 22, 22, 43) * .22 * w).astype('f')
    iy, ix = np.floor(y).astype(int), np.floor(x).astype(int); d0 = np.full((n, n), 9., 'f'); d1 = d0.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            j = jit[(iy + dy) % q, (ix + dx) % q]; d = np.hypot(ix + dx + j[..., 0] - x, iy + dy + j[..., 1] - y).astype('f'); d1 = np.minimum(d1, np.maximum(d, d0)); d0 = np.minimum(d0, d)
    crease = np.exp(-(noise(n, 120, 120, 48) / .035) ** 2) * np.clip(noise(n, 260, 260, 49), 0, 1)
    h = np.clip((d1 - d0) * 2.6, 0, 1) ** .6 * 3.2 - d0 + .22 * noise(n, 1.6, 1.6, 44) - 1.3 * crease
    save('leather_n', normal(h, .85))
    save('leather_r', np.dstack([np.ones((n, n)), np.clip(.62 - .10 * np.clip(h / 3, 0, 1) + .012 * noise(n, 9, 9, 45), 0, 1), np.ones((n, n))]))
    n, q = 512, 12; y, x = np.mgrid[0:n, 0:n] / n * q; a = (np.floor(x) + np.floor(y)) % 2 == 0
    h = np.where(a, np.sin(np.pi * (x % 1)) ** .6 * (1 + .25 * np.cos(2 * np.pi * (y % 1))), np.sin(np.pi * (y % 1)) ** .6 * (1 + .25 * np.cos(2 * np.pi * (x % 1))))
    save('cloth_n', normal(h + .08 * noise(n, 1, 1, 46), 2.2))


def bench(n=4096, seed=61):
    """Workbench top: the same walnut, but half a century of use — light scratches, dents, dark stains."""
    def load(f):
        im = bpy.data.images.load(os.path.join(D, f + '.png')); im.colorspace_settings.name = 'Non-Color'; a = np.empty(n * n * 4, 'f'); im.pixels.foreach_get(a); return a.reshape(n, n, 4)[..., :3].astype('f')
    c, nm, r = load('wood_c'), load('wood_n'), load('wood_r'); g = np.random.default_rng(seed); sc = np.zeros((n, n), 'f'); dk = np.zeros((n, n), 'f')
    def line(a, L, w, k, cv):
        t = np.arange(L * 2) / 2; f = g.uniform(0, 2 * np.pi); x = g.uniform(0, n) + np.cumsum(np.cos(f + cv * t)) / 2; y = g.uniform(0, n) + np.cumsum(np.sin(f + cv * t)) / 2; v = k * np.sin(np.pi * np.arange(L * 2) / (L * 2)) ** .4
        for dx in range(-w, w + 1):
            for dy in range(-w, w + 1):
                if dx * dx + dy * dy <= w * w + .5: ix, iy = (x + dx).astype(int) % n, (y + dy).astype(int) % n; a[iy, ix] = np.maximum(a[iy, ix], v * (1 - .5 * np.hypot(dx, dy) / (w + 1)))
    for _ in range(420): line(sc, int(g.uniform(40, 700)), int(g.random() < .25), g.uniform(.12, .8) ** 1.5, g.normal(0, .0008))
    for _ in range(60): line(sc, int(g.uniform(200, 1800)), 1, g.uniform(.5, 1), g.normal(0, .0003))
    for _ in range(90): line(dk, int(g.uniform(6, 60)), int(g.integers(1, 5)), g.uniform(.3, .9), 0)
    soft = lambda a, s: np.fft.ifft2(np.fft.fft2(a) * np.exp(-2 * (np.pi * np.fft.fftfreq(n)[None] * s) ** 2) * np.exp(-2 * (np.pi * np.fft.fftfreq(n)[:, None] * s) ** 2)).real.astype('f')
    sc, dk = soft(sc, .7), soft(dk, 1.6); stain = np.clip(noise(n, 150, 150, 62) - 1.5, 0, 1).astype('f'); pale = np.clip(noise(n, 420, 300, 63) * .5 + .3, 0, 1).astype('f')
    c = (c * 1.14 + .025) * (1 + .10 * pale[..., None]); c = c + (np.array([.93, .84, .70], 'f') - c) * (sc * .70)[..., None]; c = c * (1 - .55 * dk - .16 * stain)[..., None]; save('bench_c', np.clip(c, 0, 1), True)
    q = nm * 2 - 1; h = normal(-1.5 * sc - 2.2 * dk, .9) * 2 - 1; q = np.dstack([q[..., 0] + h[..., 0], q[..., 1] + h[..., 1], q[..., 2]]); save('bench_n', q / np.linalg.norm(q, axis=2, keepdims=True) * .5 + .5)
    r[..., 1] = np.clip(r[..., 1] + .22 * sc + .10 * dk - .05 * pale, 0, 1); save('bench_r', r)


if __name__ == '__main__':
    import sys
    if 'bench' not in sys.argv:
        if 'shop' not in sys.argv: make(); perlage()
        shop()
    bench()
