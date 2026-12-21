"""Tools and things on the workbench, mm: one function per object (helpers first)."""
from layout import *


# ───────────── helpers
class Group(Mesh):
    def put(self, m, x=0., y=0., z=0., rot=0., dens=1.):
        self.merge(m.transform(rotz(math.radians(rot), (x, y, z))), dens); return self


def lay(m, z=0.):                      # rotation axis: vertical → along +X
    return m.transform(xf((0, 1, 0), (0, 0, 1), (1, 0, 0), (0, 0, z)))


def rest(m):                           # lay it down as in real life: touches the table at its two lowest points, center of mass between them
    P = np.vstack(m.P); o = np.lexsort((P[:, 2], P[:, 0])); H = []
    for x, z in P[o][:, (0, 2)]:
        while len(H) > 1 and (H[-1][0] - H[-2][0]) * (z - H[-2][1]) - (H[-1][1] - H[-2][1]) * (x - H[-2][0]) <= 0: H.pop()
        H.append((x, z))
    c = (P[:, 0].min() + P[:, 0].max()) / 2; a, b = next((p, q) for p, q in zip(H, H[1:]) if q[0] >= c)
    t = math.atan2(b[1] - a[1], b[0] - a[0]); C, S = math.cos(t), math.sin(t); m.transform(xf((C, 0, -S), (0, 1, 0), (S, 0, C)))
    return m.transform(xf(o=(0, 0, -min(p[:, 2].min() for p in m.P))))


def settle(ms, ground, floor, tilt=.12, n=49):
    """Things already in their place, set down on what lies under them — the mesh ground, or where it has none the plane z = floor: tilted by up to `tilt` (slope) each way and moved up or down until they touch, the pose with the lowest middle wins, as a thing comes to rest. → matrix, the same for every mesh in ms (frame and lenses)."""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    tree, dn = BVHTree.FromPolygons(np.vstack(ground.P).tolist(), [list(f) for f in ground.F]), Vector((0, 0, -1))

    def under(Q):
        hs = (tree.ray_cast(Vector((x, y, z + 50)), dn)[0] for x, y, z in Q); return np.array([max(floor, h.z) if h else floor for h in hs])
    V = [np.vstack(m.P) for m in ms]; E = [(v[f[i]], v[f[i - 1]]) for v, m in zip(V, ms) for f in m.F for i in range(len(f))]
    P = np.vstack([a + np.outer(np.linspace(0, 1, int(np.linalg.norm(b - a) / 2) + 2), b - a) for a, b in E])      # along the edges every 2 mm: a long face (the pencil's side) has vertices only at its ends
    P = np.unique(P.round(2), axis=0); c = (P.min(0) + P.max(0)) / 2; d = P - c; S = under(P); t = np.linspace(-tilt, tilt, n)
    a, b = (k.ravel() for k in np.meshgrid(t, t)); dz = (S[None] - P[None, :, 2] - a[:, None] * d[None, :, 0] - b[:, None] * d[None, :, 1]).max(1)
    a, b = a[dz.argmin()], b[dz.argmin()]; y, x = -math.atan(a), math.atan(b)      # small tilts: search on slopes, then turn for real
    R = xf((math.cos(y), 0, -math.sin(y)), (0, 1, 0), (math.sin(y), 0, math.cos(y))) @ xf((1, 0, 0), (0, math.cos(x), math.sin(x)), (0, -math.sin(x), math.cos(x)))
    M = xf(o=c) @ R @ xf(o=-c); Q = P @ M[:3, :3].T + M[:3, 3]
    return xf(o=(0, 0, (under(Q) - Q[:, 2]).max())) @ M


def aim(m, at, d):                     # the part's Z axis — along direction d
    d = nrm(np.asarray(d, float)); u = nrm(np.cross([0, 0, 1.] if abs(d[2]) < .95 else [1., 0, 0], d)); return m.transform(xf(u, np.cross(d, u), d, at))


def strip(c, w, t, up, mat, name='strip'):
    """Strip of rectangular cross-section along polyline c: width w, thickness t, top normal up(i)."""
    c = np.asarray(c, float); n = len(c); w = np.broadcast_to(w, n) / 2; t = np.broadcast_to(t, n) / 2
    d = nrm(np.gradient(c, axis=0)); up = np.broadcast_to(np.asarray(up, float), (n, 3)); s = nrm(np.cross(d, up)); u = np.cross(s, d)
    K = [c + s * (a * w)[:, None] + u * (b * t)[:, None] for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]) / T; m = Mesh(name)
    for i, nn in ((0, u), (1, s), (2, -u), (3, -s)):
        X = np.array([K[i], K[(i + 1) % 4]]); W = np.array([np.zeros(n), np.linalg.norm(X[1] - X[0], axis=1) / T])
        m.grid(X, np.array([nn, nn]), np.stack([np.array([L, L]), W], -1), [mat])
    for i, sg in ((0, -1), (-1, 1)):
        m.add(np.array([k[i] for k in K]), np.tile(d[i] * sg, (4, 1)), np.zeros((4, 2)), [(0, 1, 2, 3)], mat, np.array([(-w[i], t[i]), (w[i], t[i]), (w[i], -t[i]), (-w[i], -t[i])]))
    return m


def knurl(n, d):                       # knurling along the axis
    return lambda th, s: d * np.abs(np.sin(n * th / 2)) if s in knurl.seg else 0 * th


def grip(pts, mats, seg, n, d, radii=.15, N=96):
    f = lambda th, s: -d * np.abs(np.cos(n * th / 2)) ** 1.5 if s in seg else 0 * th
    return lathe('grip', pts, mats, radii, N, wave=f, steps=2)


# ───────────── tools (lying along +X, bottom — z = 0)
def screwdriver(L, c, tip=1.2, stand=False):
    h = L
    p = [(0, 0), (tip * .5, 0), (tip * .5, 16), (2.0, 20), (2.0, 22), (3.1, 24), (3.1, h * .62), (2.5, h * .64), (2.5, h * .70), (3.1, h * .72), (3.1, h * .86), (2.2, h * .88), (2.2, h * .91), (4.6, h * .925), (4.6, h * .975), (3.9, h), (0, h)]
    m = ['steel'] * 5 + ['chrome', 'chrome', c, c, 'chrome', 'chrome', 'chrome', 'chrome', c, c, c]
    s = grip(p[1:], m[1:], (4, 8), 30, .28, [0, 0, .5, .3, .3, .3, .3, .3, .3, .3, .3, .3, .3, .5, .5, 0], 90)
    s.merge(prism('tip', [(-tip * .9, -.16), (tip * .9, -.16), (tip * .9, .16), (-tip * .9, .16)], 0, 3, -2.2, dict(top='steel', side='steel', cham='steel', bot='steel'), cham=0, steps=1))
    return s if stand else rest(lay(s))


def tweezers(L=122, mat='chrome', curve=0.):
    x = np.linspace(0, 1, 40); m = Mesh('tw'); w = np.interp(x, [0, .10, .45, .80, .97, 1], [7.5, 9.5, 8.8, 4.2, 1.1, .9]); w = np.convolve(np.pad(w, 2, 'edge'), np.ones(5) / 5, 'valid')
    g = np.interp(x, [0, .07, .35, .62, 1], [.0, .2, 4.2, 5.2, .9]); g = np.convolve(np.pad(g, 3, 'edge'), np.ones(7) / 7, 'valid')
    for s in (1, -1):
        c = np.column_stack([x * L, curve * np.clip(x - .72, 0, 1) ** 2 * 400, 6.0 + s * (g + .45)]); m.merge(strip(c, w, np.interp(x, [0, .9, 1], [.9, .9, .5]), (0, 0, 1), mat))
    for i in range(9):                     # finger grip ribbing
        m.merge(rbox((L * (.40 + i * .021), 0, 6.0 + float(np.interp(.40 + i * .021, x, g)) + 1.02), (.9, 6.5, .35), .1, mat))
    return m


def loupe():
    m = lathe('lp', [(15.2, 0), (16.4, 1), (16.4, 4), (14.6, 6), (13.0, 22), (14.4, 23), (14.4, 27.5), (13.4, 28.5), (12.0, 28.5)], 'black', [0, .6, .5, 1, .6, .4, .5, .4, 0], 96, steps=4)
    m.merge(lathe('in', [(12.0, 28.5), (12.0, 26), (11.6, 25.5), (11.6, 21), (14.0, 0), (15.2, 0)], ['brass', 'brass', 'matte', 'matte', 'black'], 0, 96))
    m.merge(lathe('lnb', [(11.6, 23), (0, 22)], 'dark', 0, 48)); return m


def lens(r, h=2.2):                    # convex lens, top side
    f = np.linspace(0, 1, 10); return lathe('lens', [(r * (1 - a), h * (1 - (1 - a) ** 2)) for a in f], 'lens', 0, 64)


def brush(L=150, mat='beech', br=.22, n=170, spread=5.2, hl=20):
    h = [(0, 0), (3.2, .6), (4.6, 10), (5.6, 34), (4.2, 72), (4.0, L - hl - 30), (4.9, L - hl - 18)]
    m = lathe('h', h, mat, [0, 2, 30, 30, 30, 20, 0], 40, steps=6)
    z = L - hl - 18; m.merge(grip([(4.9, z), (5.1, z), (5.1, z + 4), (4.7, z + 5), (5.1, z + 6), (5.1, z + 17), (4.4, z + 18), (0, z + 18)], 'brass', (), 1, 0, .25, 48)); g = np.random.default_rng(3)
    for i in range(n):
        a, r = g.uniform(0, 6.283), 4.0 * math.sqrt(g.random()); e = r / 4.0 * spread + g.normal(0, .5); l = hl * g.uniform(.86, 1.02) * (1 - .10 * (r / 4) ** 2)
        p = [(r * math.cos(a), r * math.sin(a), z + 17), (r * 1.12 * math.cos(a), r * 1.12 * math.sin(a), z + 17 + l * .55), (e * math.cos(a) + g.normal(0, .3), e * math.sin(a) + g.normal(0, .3), z + 17 + l)]
        m.merge(tube(p, [br, br * .8, br * .35], 'bristle', 4, caps=False))
    return rest(lay(m))


def blower():
    f = np.radians(np.linspace(-84, 84, 170)); z = 25 + 27 * np.sin(f) * np.where(f < 0, 1, 1.1)          # ribs are part of the profile, no seams
    r = 25 * np.cos(f) + sum(.85 * np.exp(-((z - q) / .75) ** 4) for q in (21, 26, 31))
    m = lathe('b', [(0, -1.5), *zip(r, z), (5, 55), (5, 57)], 'rubber', 0, 96, steps=1)
    m.merge(lathe('n', [(6.5, 55), (6.5, 60), (4.2, 62), (2.2, 96), (1.4, 96), (1.4, 80)], 'black', [0, .6, 2, .3, .2, 0], 36))
    return rest(lay(m))


def hammer():
    m = lay(lathe('h', [(0, -27), (8.5, -27), (9, -26.5), (9, -14), (6, -11), (6, 10), (4, 27), (3, 28), (0, 28)], ['steel', 'steel', 'steel', 'brass', 'brass', 'brass', 'steel', 'steel'], [0, .5, .3, 1, 1.5, 3, .6, 0, 0], 64)).transform(rotz(math.pi / 2))
    h = lay(lathe('s', [(3.6, -8), (3.9, 8), (4.2, 60), (6.6, 110), (7.0, 150), (5.5, 172), (0, 174)], 'beech', [0, 20, 60, 60, 20, 4, 0], 40))
    return m.merge(h).transform(xf(o=(0, 0, 9)))


def pliers(c='c_red'):
    m = Mesh('p')
    for s in (1, -1):
        z = 5 + s * 1.2
        j = np.array([(2, .25), (44, .5), (46, 1.6), (44, 3.4), (16, 8.2), (4, 8.6), (-5, 6.5), (-9, 1), (-7, -5), (-1, -6), (1, -2)]) * (1, s)
        m.merge(prism('j', j if s > 0 else j[::-1], [0, .5, 1, 3, 8, 4, 4, 4, 3, 2, 1], 8.0, 2.0, dict(top='steel', side='steel', cham='chrome', bot='steel'), cham=.7, fil=.1, steps=3, brush='x'))
        t = np.linspace(0, 1, 26); y = -s * (3.5 + 15 * np.sin(np.pi * t * .62) ** .9); xx = -5 - 92 * t
        m.merge(tube(np.column_stack([xx, y, np.full(26, 5.)]), np.interp(t, [0, .10, .14, .9, 1], [3.0, 3.2, 4.6, 4.9, 3.6]), c, 14))
    return m.merge(lathe('r', [(5.2, 7.9), (5.2, 9.0), (4.4, 9.6), (0, 9.6)], 'chrome', [0, .3, .3, 0], 40))


def caliper():
    B = dict(top='steel', side='steel', cham='chrome', bot='steel'); m = Mesh('cal'); g = []
    for i in range(0, 151): g.append(rect(i + 8 - .075, -7.4, i + 8 + .075, -7.4 + (5.2 if i % 10 == 0 else 4 if i % 5 == 0 else 2.8)))
    for i in range(0, 16): g += [l + (i * 10 + 8, -.2) for l in text_loops(str(i), 2.9, 1, .01)]
    g += [l + (181, .5) for l in text_loops('zloyrobot', 3.6, 1.06, .012)]
    m.merge(prism('beam', rect(0, -8, 214, 8), [0, 1, 1, 0], 3.6, 0, B, cham=.35, cham_bot=.2, fil=.05, steps=3, glyphs=g, gdepth=.12, gmat='engrave', brush='x'))
    J = [(6.5, -7.9), (6.5, -42), (2.5, -42), (-9, -22), (-12, -6), (-12, 10), (-3, 10), (4, 26), (6.0, 26), (6.5, 7.9)]
    m.merge(prism('jaw', J[::-1], [0, 0, .5, 1, 4, 6, 6, .4, .4, 0][::-1], 3.9, -.3, B, cham=.35, cham_bot=.2, fil=.05, steps=4, brush='y'))
    d = 38.4; S = [(6.7, -7), (6.7, -42), (10.5, -42), (20, -24), (26, -11.5), (64, -11.5), (64, 11.5), (22, 11.5), (12, 26), (9.5, 26), (6.7, 12)]
    S = np.array(S, float) + (d, 0); hole = rect(d + 14, -5.6, d + 58, 3.6); t = [rect(d + 17 + i * 1.9 - .07, -9.6, d + 17 + i * 1.9 + .07, -9.6 + (3.2 if i % 5 == 0 else 2.2)) for i in range(21)]
    m.merge(prism('slide', S, [0, .4, .4, 2, 3, 1.5, 1.5, 2, .4, .4, 1], 5.6, 1.2, B, cham=.4, cham_bot=.2, fil=.05, steps=3, holes=[hole], glyphs=t, gdepth=.12, gmat='engrave', brush='x'))
    m.merge(grip([(3.4, 5.5), (3.4, 10.5), (2.9, 11), (0, 11)], 'chrome', (0,), 28, .3, .2, 84).transform(xf(o=(d + 40, 8.2, 0))))
    return m.merge(grip([(5.4, 1.4), (5.4, 4.6)], 'chrome', (0,), 40, .35, .1, 120).transform(xf(o=(d + 52, -14.0, 0))))


def oilcups():
    m = prism('b', rect(-44, -13, 44, 13), 6, 9, 0, dict(top='matte', side='matte', cham='matte', bot='matte'), cham=1.2, cham_bot=.3, steps=5)
    for i, c in enumerate(('c_red', 'c_grn', 'c_yel', 'c_blu')):
        x = -31.5 + i * 21; open_ = i == 1
        m.merge(lathe('c', [(8.4, 8.9), (8.4, 12), (7.8, 12.4), (6.6, 12.4), (5.8, 10.0), (3, 9.4), (0, 9.4)], ['chrome'] * 5 + ['amber'] * 2, [0, .3, .3, .3, 1, 0, 0], 40, steps=2).transform(xf(o=(x, 0, 0))))
        l = lathe('l', [(0, -.1), (8.0, -.1), (8.0, 2.2), (6.8, 3.2), (2.2, 3.4), (2.2, 5.6), (1.6, 6.2), (0, 6.2)], c, [0, .2, .5, 2, .3, .5, .4, 0], 40, steps=2)
        m.merge(l.transform(xf(o=(x, 0, 12.5) if not open_ else (x + 4, -24, 0.1))))
    return m


def movement(r=14.):
    """Movement without a case: mainplate, striped bridges, wheels, jewels, balance."""
    m = lathe('pl', [(r - .6, 0), (r, .3), (r, 2.2), (r - .3, 2.5), (0, 2.5)], ['dark', 'polish', 'polish', 'plate'], [0, .1, .1, .1, 0], 160); s = r / 14
    V = arc(0, 0, r - .35, 0, 360, 97)[:-1]; v, f = triangulate(V, [], 1.4); m.add(np.column_stack([v, np.full(len(v), 2.51)]), np.tile([0, 0, 1.], (len(v), 1)), v / T * 1.2, f, 'plate')
    St = dict(top='stripes', side='polish', cham='polish', bot='dark'); K = dict(cham=.16, cham_bot=.03, fil=.02, steps=4, brush='x')
    a = np.vstack([arc(0, 0, r - .7, 20, 168, 40), [(-9.6, -1.2), (-5.2, -2.4), (-3.4, 1.6), (2.2, 2.6), (7.2, -.2)]]); m.merge(prism('b1', a, [0] * 40 + [.8, 1, 1.4, 1.4, 1], 4.3, 3.3, St, **K))
    b = np.vstack([arc(0, 0, r - .7, 182, 226, 14), [(-6.0, -6.6), (-4.4, -3.2)]]); m.merge(prism('b2', b, [0] * 14 + [.8, .8], 4.3, 3.3, St, **K))
    m.merge(gear(4.6, 72, .3, 'gold', 5, .25, 'polish', 4.5).transform(xf(o=(-4.2, 6.6, 0)))); m.merge(gear(3.1, 54, .3, 'polish', 0, .25, 'polish', 4.5).transform(xf(o=(4.6, 7.6, 0))))
    m.merge(gear(3.4, 60, .2, 'gold', 4, .2, 'polish', 2.9).transform(xf(o=(6.8, -4.4, 0))))
    q = balance().transform(xf((1.35, 0, 0), (0, 1.35, 0), (0, 0, 1.2), (.6, -7.6, 2.4))); m.merge(q)
    c = np.vstack([arc(.6, -7.6, 1.2, 100, 280, 12), [(4.5, -10.4), (6.8, -10.3), (7.2, -8.2), (4, -6.4)]]); m.merge(prism('ck', c, [0] * 12 + [1, .8, .8, 1], 5.0, 4.2, St, **K)); m.merge(jewel(.7).transform(xf(o=(.6, -7.6, 5.0))))
    for x, y in ((-9.8, 1.4), (-1, 9.8), (9.6, 3.6), (1.2, 4.2), (-8.4, -5.0)): m.merge(jewel(.62).transform(xf(o=(x, y, 4.3))))
    for i, (x, y) in enumerate(((-11.2, 4.6), (2.2, 12.0), (11.2, 4.9), (-7.2, 10.0), (-10.8, -3.4), (5.9, -9.2))): m.merge(screw(.8, 'blue', .22, .3).transform(rotz(i * 1.3, (x, y, 4.3 if i < 5 else 5.0))))
    return m


def holder(k=1.3):
    """Movement holder: plastic base, two steel jaws with V-notches, a knurled screw that moves one of them; a movement (k × movement()) clamped between them."""
    r = 14 * k; w, d = 2 * r + 32, 2 * r + 14
    m = prism('hb', rect(-w / 2, -d / 2, w / 2, d / 2), 5, 9, 0, dict(top='matte', side='matte', cham='matte', bot='matte'), cham=1., cham_bot=.3, steps=5)
    m.merge(prism('slot', rect(-w / 2 + 4, -2.2, w / 2 - 4, 2.2), 1.5, 9.05, 8.2, dict(top='dark', side='dark', cham='dark', bot='dark'), cham=.1, steps=3))
    J = [(r + 9, -11), (r + 9, 11), (r - 2.5, 11), (r + .3, 2.2), (r + .3, -2.2), (r - 2.5, -11)]
    for s in (1, -1):
        o = J if s > 0 else [(-x, y) for x, y in J[::-1]]
        m.merge(prism('jaw', o, .5, 12.5, 8.9, dict(top='steel', side='steel', cham='polish', bot='steel'), cham=.4, steps=4))
    knurl.seg = (4,); knob = lathe('kn', [(0, 0), (1.4, 0), (1.4, 9), (4.6, 9.4), (4.8, 10), (4.8, 17), (4.2, 17.6), (0, 17.6)], 'chrome', [0, .1, .3, .5, .3, .3, .5, 0], 64, wave=knurl(40, .25), steps=3)
    m.merge(lay(knob).transform(xf(o=(w / 2 - 6, 0, 4.9))))
    return m.merge(movement().transform(xf((k, 0, 0), (0, k, 0), (0, 0, k), (0, 0, 10.))))


def caseback(r=19.):
    """Screw-down case back lying face down, the inside up: stepped rim, threaded collar, black o-ring, brushed floor."""
    t = [(r - 1.4 - .3 * (i % 2), 3.6 + i * .35) for i in range(8)]
    m = lathe('cb', [(0, 0), (r - 3, .4), (r - .3, 1.2), (r, 1.8), (r, 3.2), (r - .5, 3.6), *t, (r - 2.2, 6.2), (r - 2.2, 2.2), (0, 2.2)],
              ['polish'] * 5 + ['steel'] * (len(t) + 1) + ['polish', 'steel'], [0, .3, .4, .3, .2, .1, *[.05] * len(t), .1, .2, 0], 128, steps=3)
    a = np.radians(np.linspace(0, 360, 97)[:-1]); return m.merge(tube(np.column_stack([(r - .9) * np.cos(a), (r - .9) * np.sin(a), np.full_like(a, 4.1)]), .55, 'black', 10, True))


def dome_base(r=44):
    m = lathe('db', [(r + 3, 0), (r + 5, 2), (r + 5, 9), (r + 1, 13), (r - 2, 13), (r - 3, 12), (0, 12)], 'walnut', [0, .6, 2, 1.5, .4, .4, 0], 96)
    m.merge(lathe('st', [(17, 12), (17, 14), (6, 16), (5, 24), (12, 26), (12.6, 27), (0, 27)], 'brass', [0, .6, 3, 3, .8, .4, 0], 72)); return m


def dome_glass(r=40, h=58):
    f = np.radians(np.linspace(0, 88, 14)); p = [(r, 12), (r, 12 + h - r * .8), *[(r * math.cos(a), 12 + h - r * .8 + r * .8 * math.sin(a)) for a in f[1:]], (2, 12 + h + .5), (5, 12 + h + 5), (4.5, 12 + h + 9), (0, 12 + h + 10)]
    return lathe('dome', p, 'lens', [0] * (len(p) - 4) + [.8, 2, 2, 0], 96)


def tray(nx=3, ny=2, w=104, h=70):
    W = 'walnut2'; m = Mesh('tray'); m.merge(rbox((0, 0, 1.5), (w - 2, h - 2, 3), .3, W, rng=R))      # the bottom 1 mm in from the sides, so its edges don't flicker through the walls
    for s in (1, -1): m.merge(rbox((0, s * (h / 2 - 2), 6), (w, 4, 12), .8, W, 0, R)); m.merge(rbox((s * (w / 2 - 2), 0, 6), (4, h - 8, 12), .8, W, 1, R))
    for i in range(1, nx): m.merge(rbox((-w / 2 + w * i / nx, 0, 5), (2, h - 8, 8), .4, W, 1, R))
    for i in range(1, ny): m.merge(rbox((0, -h / 2 + h * i / ny, 5), (w - 8, 2, 8), .4, W, 0, R))
    g = np.random.default_rng(12)
    cell = lambda i, j: (-w / 2 + w * (i + .5) / nx, -h / 2 + h * (j + .5) / ny)
    def scatter(i, j, n, fn, zr=1.):
        cx, cy = cell(i, j)
        for k in range(n): m.merge(fn(k).transform(rotz(g.uniform(0, 6.28))).transform(xf(*tilt(g.uniform(-.16, .16) * zr, g.uniform(-.16, .16) * zr), (cx + g.uniform(-11, 11), cy + g.uniform(-10, 10), 3.2 + k * .22))))
    scatter(0, 0, 9, lambda k: gear(g.uniform(2, 5.2), int(g.integers(28, 60)), .35, 'gold' if k % 3 else 'polish', int(g.integers(3, 6)), .3, 'polish'))
    scatter(1, 0, 26, lambda k: screw(g.uniform(.7, 1.4), 'blue' if k % 2 else 'polish', .24, .6))
    scatter(2, 0, 12, lambda k: jewel(g.uniform(.8, 1.3)), .3)
    scatter(0, 1, 7, lambda k: lay(lathe('sb', [(0, -9), (.45, -9), (.45, -7.6), (.75, -7.4), (.75, 7.4), (.45, 7.6), (.45, 9), (0, 9)], 'applied', 0, 14, steps=1), .8), .4)
    scatter(1, 1, 5, lambda k: lathe('ring', [(5.5, 0), (6.4, 0), (6.4, .7), (5.5, .7)], 'polish', 0, 64, closed=True), .8)
    scatter(2, 1, 4, lambda k: grip([(0, 0), (2.6, 0), (2.6, 2.6), (2.0, 3), (0, 3)], 'polish', (1,), 30, .25, .2, 90), .6)
    return m


def tilt(a, b): return (math.cos(a), 0, math.sin(a)), (0, math.cos(b), math.sin(b)), nrm(np.array([-math.sin(a), -math.sin(b), 1.]))


def bottle(h=62, r=17, txt='oil', cap='black'):
    m = lathe('bt', [(0, 0), (r - 1, 0), (r, 1), (r, h * .66), (r * .42, h * .82), (r * .42, h * .92)], 'amber', [0, .4, 1.5, 7, 3, 0], 72)
    m.merge(grip([(r * .55, h * .86), (r * .55, h * 1.04), (r * .45, h * 1.07), (r * .22, h * 1.08), (r * .26, h * 1.3), (r * .15, h * 1.38), (0, h * 1.39)], cap, (0,), 36, .4, [0, .5, .5, 1, 2, 1, 0], 108))
    a = np.linspace(-1.25, 1.25, 33) - math.pi / 2; X = np.array([np.column_stack([(r + .08) * np.cos(a), (r + .08) * np.sin(a), np.full(33, z)]) for z in (h * .12, h * .58)]); N = np.column_stack([np.cos(a), np.sin(a), 0 * a])
    m.grid(X, np.array([N, N]), X[..., :2] / T, ['paper'])
    for t, s, z in ((txt, 7.2, h * .38), ('zloyrobot', 2.6, h * .22)):
        k = Mesh('t'); carve_flat(k, text_loops(t, s, 1.04, .01), 'ink')
        for p in k.P: q = p[:, 0] / r - math.pi / 2; p[:] = np.column_stack([(r + .14) * np.cos(q), (r + .14) * np.sin(q), p[:, 1] + z])
        k.N = [np.column_stack([np.cos(p[:, 0] * 0 + np.arctan2(p[:, 1], p[:, 0])), np.sin(np.arctan2(p[:, 1], p[:, 0])), p[:, 0] * 0]) for p in k.P]; m.merge(k)
    return m


def pencil(L=165, c='c_yel'):
    ol = arc(0, 0, 3.7, 0, 360, 7)[:-1]; m = prism('p', ol, .4, L - 22, 8, dict(top='beech', side=c, cham=c), cham=0, steps=2)
    m.merge(lathe('t', [(3.4, L - 22), (.8, L - 4), (.25, L), (0, L)], ['beech', 'graphite', 'graphite'], 0, 24)); m.merge(lathe('e', [(0, 0), (3.3, 0), (3.5, .5), (3.5, 7), (3.7, 7), (3.7, 14)], ['rubber', 'rubber', 'rubber', 'brass', 'brass'], 0, 24)); return m


def notebook():
    """Open notebook with a sketch of this watch."""
    m = rbox((0, 0, 1.2), (304, 214, 2.4), .8, 'leather2')
    for s in (1, -1):
        x = np.linspace(0, 1, 24); z = 2.4 + 7.5 * np.sin(np.pi * np.clip(x * .62 + .08, 0, 1)) * (1 - x) ** .35; X = np.array([np.column_stack([s * x * 148, np.full(24, y), z]) for y in (-104, 104)])
        d = np.gradient(z, x * 148); N = nrm(np.column_stack([-s * d, 0 * d, 1 + 0 * d])); m.grid(X, np.array([N, N]), X[..., :2] / T, ['page'])
        for y, q in ((-104, -1), (104, 1)):
            Y = np.array([X[0] * (1, 0, 1) + (0, y, 0), X[0] * (1, 0, 0) + (0, y, 2.3)]); m.grid(Y, np.tile([0, q, 0.], (2, 24, 1)), Y[..., [0, 2]] / T, ['paper'])
        m.add(np.array([(s * 148, -104, 2.3), (s * 148, 104, 2.3), (s * 148, 104, z[-1]), (s * 148, -104, z[-1])]), np.tile([s, 0, 0.], (4, 1)), np.zeros((4, 2)), [(0, 1, 2, 3)], 'paper', np.array([(0, 0), (208, 0), (208, 3), (0, 3)]))
    k = Mesh('draw'); cx, cy = 74, 14
    ring = lambda r, w=.35, a=0, b=360: k.merge(lathe('r', [(r + w, 0), (r, 0)], 'ink', 0, 96, a0=a, a1=b).transform(xf(o=(cx, cy, 0))))
    for r, w in ((39, .5), (36.4, .3), (32, .3), (30.4, .25)): ring(r, w)
    L = lambda a, b, w=.35: carve_flat(k, [np.array([np.array(a) + o for o in (-n, n)] + [np.array(b) + o for o in (n, -n)]) for n in [np.array([-(b[1] - a[1]), b[0] - a[0]]) / max(math.hypot(b[0] - a[0], b[1] - a[1]), 1e-6) * w / 2]], 'ink')
    for i in range(60):
        a = i * math.pi / 30; u = np.array([math.cos(a), math.sin(a)]); L(np.array([cx, cy]) + u * (32.4 if i % 5 else 24), np.array([cx, cy]) + u * (34.6 if i % 5 else 29.4), .3 if i % 5 else .7)
    L((cx, cy), (cx - 12, cy + 9), .9); L((cx, cy), (cx + 19, cy + 14), .7); L((cx - 52, cy), (cx + 52, cy), .18); L((cx, cy - 78), (cx, cy + 78), .18)
    for s in (1, -1):
        for q in (1, -1): L((cx + s * 30, cy + q * 25), (cx + s * 23, cy + q * 44), .45); L((cx + s * 23, cy + q * 44), (cx + s * 19, cy + q * 44), .45); L((cx + s * 19, cy + q * 44), (cx + s * 19, cy + q * 34), .45); L((cx + s * 18, cy + q * 36), (cx + s * 16, cy + q * 72), .35)
    L((cx - 39, cy - 80), (cx + 39, cy - 80), .22); g = np.random.default_rng(4)
    for t, s, x, y in (('40 mm', 5, cx, cy - 86), ('zloyrobot', 9, -74, 84), ('No. 001', 5, -74, 72)): carve_flat(k, [l + (x, y) for l in text_loops(t, s, 1.02, .0)], 'ink')
    for i in range(13):
        x = -134 + g.uniform(0, 3); y = 56 - i * 10.5
        while x < -20 - g.uniform(0, 40): w = g.uniform(5, 17); L((x, y + g.uniform(-.3, .3)), (x + w, y + g.uniform(-.3, .3)), .55); x += w + 3
    zf = lambda x: np.interp(np.abs(x) / 148, np.linspace(0, 1, 24), z) + .12
    for p in k.P: p[:, 2] = zf(p[:, 0])
    return m.merge(k)


def mug():
    m = lathe('mg', [(0, 0), (36, 0), (38, 2), (40, 92), (39, 94), (37.5, 92), (35.5, 8), (0, 6)], 'ceramic', [0, 1, 2, 1, .8, 3, 3, 0], 96); t = np.radians(np.linspace(-78, 78, 24))
    m.merge(tube(np.column_stack([38 + 26 * np.cos(t), 0 * t, 47 + 30 * np.sin(t)]), 4.6, 'ceramic', 12))
    g = np.random.default_rng(8)
    for i in range(7):
        a = i * .9 + .3; d = np.array([math.cos(a) * .26, math.sin(a) * .26, 1.]); p = np.array([-math.cos(a) * 16, -math.sin(a) * 16, 7.])
        k = pencil(g.uniform(130, 170), ('c_yel', 'c_red', 'black', 'c_blu')[i % 4]) if i % 3 else brush(176, ('beech', 'walnut2')[i % 2], .3, 70, 5, 22).transform(xf((0, 0, 1), (0, 1, 0), (-1, 0, 0), (5.6, 0, 0)))
        m.merge(aim(k, p, d))
    return m


def cup():
    """Cup with saucer and spoon: the tea is unfinished."""
    P = 'porcelain'; m = lathe('sc', [(0, 1.6), (26, 1.6), (27, 0), (30, 0), (32, 3.4), (52, 7), (73, 14.2), (74.6, 15.4), (73, 16.6), (51, 9.8), (31, 6.2), (27, 7.2), (0, 7.2)], P, [0, .3, .6, .6, 2, 30, 1, .9, 1, 30, 4, 1, 0], 112, steps=4)
    m.merge(lathe('cp', [(0, 8.6), (21, 8.6), (22, 7.2), (24.4, 7.2), (24.6, 10.5), (22, 14), (34, 25), (41.5, 44), (45, 67), (44.2, 68.6), (43.2, 67), (39.4, 45), (32, 27.2), (18, 17), (0, 16)], P, [0, .3, .6, .8, 1, 3, 16, 40, .7, .6, .7, 40, 16, 10, 0], 112, steps=5))
    f = lambda z: float(np.interp(z, [25, 44, 67], [34, 41.5, 45])) + .12
    for a, b, c in ((55, 61, 'cobalt'), (52.6, 53.6, 'gold'), (62.4, 63.4, 'gold')): m.merge(lathe('bd', [(f(a), a), (f(b), b)], c, 0, 112))
    for r0, r1, c in ((62, 68.5, 'cobalt'), (59.6, 60.6, 'gold'), (69.8, 70.8, 'gold')): z = lambda r: float(np.interp(r, [51, 73], [9.8, 16.6])) + .12; m.merge(lathe('bs', [(r1, z(r1)), (r0, z(r0))], c, 0, 112))
    m.merge(lathe('tea', [(39.9, 45.4), (38.6, 44.6), (0, 44.6)], 'tea', [0, 1.5, 0], 96)); t = np.linspace(0, 1, 30); a = np.radians(112 - 215 * t); c = np.column_stack([47 + 17.5 * np.cos(a), 0 * t, 42 + 18.5 * np.sin(a)]); c[0] = (43.7, 0, 58.5); c[-1] = (36.0, 0, 28.5)
    for _ in range(4): c[1:-1] = (c[:-2] + c[1:-1] * 2 + c[2:]) / 4
    m.merge(tube(c, np.interp(t, [0, .15, .5, .85, 1], [3.6, 2.8, 2.5, 2.9, 3.8]), P, 14))
    q = np.linspace(0, 1, 30); c = np.column_stack([-74 + 94 * q, -60 + 7 * q, 21.5 - 8.5 * q + 2.2 * np.sin(q * 3.1)]); m.merge(strip(c, np.interp(q, [0, .06, .2, .7, 1], [5, 9, 6, 3.4, 4]), np.interp(q, [0, .5, 1], [1.1, 1.6, 2.2]), (0, 0, 1), 'chrome'))
    return m.merge(lathe('sp', [(0, -5.2), (8, -3.6), (12.6, .6), (12.2, 1.1), (7.6, -2.4), (0, -4)], 'chrome', [0, 6, .4, .4, 6, 0], 48).transform(xf((1.55, .05, 0), (-.03, 1, 0), (0, 0, 1), (38, -51.5, 16.5))))


def trace(r=23, w=2.2, a0=20, a1=330, seed=1):     # ring left by a cup bottom on wood: uneven, broken in places
    g = np.random.default_rng(seed); a = np.radians(np.linspace(a0, a1, 90)); k = 1 + .35 * np.sin(a * 3 + g.uniform(0, 6)) + .2 * np.sin(a * 11 + g.uniform(0, 6)); k *= np.clip(np.minimum(a - a[0], a[-1] - a) * 3, .12, 1); m = Mesh('tr')
    X = np.array([np.column_stack([(r + s * w * k) * np.cos(a), (r + s * w * k) * np.sin(a), 0 * a + .06]) for s in (1, -1)]); m.grid(X, np.tile([0, 0, 1.], (2, 90, 1)), X[..., :2] / T, ['ring']); return m


def specs():
    """Round glasses, folded. → (frame, lenses)"""
    m, g = Mesh('sp'), Mesh('spg'); t = np.linspace(0, 2 * np.pi, 49)[:-1]
    for s in (1, -1): m.merge(tube(np.column_stack([s * 31 + 22 * np.cos(t), 20.5 * np.sin(t), 0 * t + 7]), 1.05, 'brass_old', 8, closed=True)); g.merge(lathe('l', [(0, 5.9), (21.4, 6.4), (21.4, 7.4), (0, 8.1)], 'lens', 0, 48).transform(xf((1, 0, 0), (0, .93, 0), (0, 0, 1), (s * 31, 0, 0)))); q = np.linspace(0, 1, 24); m.merge(tube(np.column_stack([s * (53 - 104 * q), 9 - 7 * q - 26 * np.clip(q - .72, 0, 1) ** 1.3 * 3, (4.6 if s > 0 else 2.2) + .6 * np.sin(q * 3)]), np.interp(q, [0, .7, .8, 1], [.9, .9, 1.9, 1.7]), 'brass_old', 8)); m.merge(rbox((s * 53.5, 5, 5.6), (3, 6, 4), .6, 'brass_old'))
    u = np.radians(np.linspace(20, 160, 15)); m.merge(tube(np.column_stack([9.8 * np.cos(u) / math.cos(math.radians(20)), 4 + 6 * np.sin(u), 0 * u + 7.6]), 1.1, 'brass_old', 8)); return m, g


def receipts(n=34):                    # receipts on a spike
    m = lathe('b', [(0, 0), (40, 0), (42, 2), (42, 7), (36, 11), (6, 13), (0, 13)], 'iron', [0, .6, 1, 3, 3, 1, 0], 56); m.merge(lathe('n', [(1.5, 12), (1.3, 140), (0, 152)], 'steel', [0, 2, 0], 14)); g = np.random.default_rng(9)
    for i in range(n):
        w, h = g.uniform(70, 112), g.uniform(54, 78); o = (g.uniform(-16, 16), g.uniform(-12, 12)); z = 14 + i * 1.15; a, b = g.normal(0, .025, 2); s = rbox((*o, 0), (w, h, .35), .1, ('paper', 'page', 'page', 'kraft_s')[int(g.integers(0, 4))])
        if i == n - 1:
            for j in range(6): k = Mesh('l'); carve_flat(k, [rect(o[0] - w * .40, o[1] + h * .30 - j * 8, o[0] + w * g.uniform(0, .40), o[1] + h * .30 - j * 8 + 1.1)], 'ink', .22); s.merge(k)
        m.merge(s.transform(xf(*tilt(a, b), (0, 0, z))).transform(rotz(g.normal(0, .35))))
    return m


def chest(w=300, d=190, h=250, rows=5, cols=2, W='walnut', V='walnut2'):
    m = rbox((0, 4, h / 2), (w, d - 8, h), 3, W, 0, R); m.merge(rbox((0, 0, h + 5), (w + 14, d + 12, 12), 3, W, 0, R)); m.merge(rbox((0, 0, 5), (w + 10, d + 6, 14), 3, W, 0, R)); rh = (h - 26) / rows; cw = (w - 12) / cols
    for i in range(rows):
        for j in range(cols):
            x, z = -w / 2 + 6 + cw * (j + .5), 16 + rh * (i + .5); o = R.choice([0, 0, 1.5, 4]) if (i, j) != (3, 1) else 34
            m.merge(rbox((x, -d / 2 - 1 - o, z), (cw - 5, 14, rh - 5), 1.6, V, 0, R))
            if o > 10: m.merge(rbox((x, -d / 2 + 18 - o, z - 3), (cw - 14, 40, rh - 12), .6, 'beech', 1, R, skip='z+'))
            m.merge(aim(lathe('k', [(3, 0), (3, 5), (6.5, 8), (6.5, 11), (4, 13.5), (0, 14)], 'brass_old', [0, 1, 1.5, 1, 1.5, 0], 24), (x, -d / 2 - 8 - o, z), (0, -1, 0)))
    return m


def books(w, hmax, d=150, lean=True):
    m = Mesh('bk'); x = -w / 2; g = R
    while x < w / 2 - 40:
        t, h = g.uniform(16, 44), hmax * g.uniform(.70, .98); c = 'book%d' % g.integers(0, 8); y = g.uniform(-6, 6)
        m.merge(rbox((x + t / 2, y, h / 2), (t - 1.2, d, h), 1.6, c)); 
        if g.random() < .7: m.merge(rbox((x + t / 2, y - d / 2 - .2, h * g.uniform(.62, .8)), (t - 5, .8, h * .10), .1, ('brass_old', 'page')[int(g.integers(0, 2))]))
        x += t
    return m


def jar(r=34, h=90, c='ceramic', lid='walnut2'):
    m = lathe('j', [(0, 0), (r * .85, 0), (r, 4), (r, h * .8), (r * .7, h * .95), (r * .72, h)], c, [0, 3, 8, 12, 3, 0], 40, steps=3); m.merge(lathe('l', [(r * .78, h), (r * .8, h + 5), (r * .5, h + 10), (r * .14, h + 12), (r * .2, h + 20), (0, h + 23)], lid, [0, 1, 3, 2, 3, 0], 40, steps=3))
    return m.merge(rbox((0, -r - .2, h * .42), (r * .8, .8, h * .26), .1, 'paper'))


def box(w, d, h, c): m = rbox((0, 0, h / 2), (w, d, h), 1.5, c, 0, R); m.merge(rbox((0, 0, h + 5), (w + 5, d + 5, 16), 1.5, c, 0, R)); return m.merge(rbox((0, -d / 2 - .6, h * .45), (w * .34, 1, h * .26), .1, 'paper'))


def plant(n=26, s=1., seed=5):
    g = np.random.default_rng(seed); m = lathe('pot', [(0, 0), (52, 0), (70, 96), (76, 96), (77, 118), (70, 118), (68, 104), (0, 104)], ['pot'] * 6 + ['soil'], [0, 2, 1, 1, 2, 2, 0, 0], 48, steps=2)
    for i in range(n):
        a = i * 2.4 + g.uniform(-.3, .3); L = g.uniform(170, 330); e = g.uniform(.35, 1.1); t = np.linspace(0, 1, 12)
        rr = 10 + L * (np.sin(e) * t + .28 * t ** 2); z = 104 + L * (np.cos(e) * t - .42 * t ** 2 * np.sin(e)); c = np.column_stack([rr * math.cos(a), rr * math.sin(a), z]); w = 4 + g.uniform(26, 44) * np.sin(np.pi * np.clip(t * 1.05 - .12, 0, 1)) ** .8
        m.merge(strip(c, w, 1.0, (0, 0, 1), 'leaf'))
    for k in range(len(m.P)): m.P[k] = m.P[k] * s
    return m
