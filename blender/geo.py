"""Geometry with exact normals: solids of revolution and chamfered prisms. Units — millimeters."""
import math
import numpy as np
import bpy
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector

T = 9.0  # texture tile side, mm


def nrm(v):
    v = np.asarray(v, float)
    l = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(l < 1e-12, 1, l)


def path(pts, radii=0.0, closed=False, steps=6, smooth_deg=14):
    """Polyline → points with exact normals (outward — to the right of travel). Corner with a radius — fillet,
    without a radius — crease (point doubled), shallow — smooth. → P (n,2), N (n,2), S (n,) — segment index."""
    pts = np.asarray(pts, float)
    n = len(pts)
    if np.isscalar(radii):
        radii = [radii] * n
    P, N, S = [], [], []

    def out(p, q):
        d = nrm(q - p)
        return np.array([d[1], -d[0]])

    for i in range(n):
        p = pts[i]
        if not closed and i == 0:
            P.append(p); N.append(out(p, pts[1])); S.append(0); continue
        if not closed and i == n - 1:
            P.append(p); N.append(out(pts[i - 1], p)); S.append(n - 2); continue
        a, b = pts[i - 1], pts[(i + 1) % n]
        n0, n1 = out(a, p), out(p, b)
        ang = math.acos(max(-1, min(1, float(n0 @ n1))))
        si, so = (i - 1) % n, i
        if ang < math.radians(smooth_deg):
            P.append(p); N.append(nrm(n0 + n1)); S.append(so); continue
        r = radii[i]
        if r <= 0:
            P += [p, p]; N += [n0, n1]; S += [si, so]; continue
        d0, d1 = nrm(a - p), nrm(b - p)
        t = r * math.tan(ang / 2)
        t = min(t, 0.49 * np.linalg.norm(a - p), 0.49 * np.linalg.norm(b - p))
        r = t / math.tan(ang / 2)
        convex = float(np.cross(-d0, d1)) > 0
        s = 1 if convex else -1
        c = p + d0 * t - n0 * r * s
        a0 = math.atan2(*(n0 * s)[::-1]); a1 = math.atan2(*(n1 * s)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        k = max(2, int(math.ceil(steps * ang / (math.pi / 2))))
        for j in range(k + 1):
            f = a0 + da * j / k
            e = np.array([math.cos(f), math.sin(f)])
            P.append(c + e * r); N.append(e * s); S.append(si if j < k / 2 else so)
    return np.array(P), np.array(N), np.array(S)


def arc(cx, cy, r, a0, a1, n):
    f = np.radians(np.linspace(a0, a1, n))
    return np.stack([cx + r * np.cos(f), cy + r * np.sin(f)], 1)


SPLIT = 80.    # mm: longer — the piece's UV map is split
GRAIN = set()  # wood: on solids of revolution the grain runs along the axis
TILE = {}      # material → tile side, mm (default T)


class Mesh:
    def __init__(self, name):
        self.name = name
        self.P, self.N, self.UV, self.F, self.M = [], [], [], [], []
        self.C = []          # second UV map: each piece has its coordinates in mm
        self.atlas = None
        self.n = 0
        self.mats = []

    def mat(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def add(self, P, N, UV, F, mat, chart=None):
        P = np.asarray(P, float); F = np.asarray(F, int)
        if len(F) == 0:
            return
        self.P.append(P); self.N.append(nrm(N)); self.UV.append(np.asarray(UV, float))
        self.C.append(np.asarray(P[:, :2] if chart is None else chart, float))
        self.F += [tuple(int(i) + self.n for i in f) for f in F]
        mi = mat if isinstance(mat, (list, np.ndarray)) else [self.mat(mat)] * len(F)
        self.M += list(mi)
        self.n += len(P)

    def grid(self, P, N, UV, rowmats, flip=False, chart=None):
        """P (rows, cols, 3); material — per strip between rows."""
        R, C, _ = P.shape
        u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2).max(0))])
        v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))])
        k = int(np.searchsorted(u, u[-1] / 2))
        if chart is None and u[-1] > SPLIT and C > 8 and 0 < k < C - 1:   # long strip — split in half so it fits the atlas
            self.grid(P[:, :k + 1], N[:, :k + 1], UV[:, :k + 1], rowmats, flip)
            self.grid(P[:, k:], N[:, k:], UV[:, k:], rowmats, flip)
            return
        ch = np.stack(np.meshgrid(u, v), -1) if chart is None else chart
        F, M = [], []
        for i in range(R - 1):
            if np.abs(P[i + 1] - P[i]).max() < 1e-7:
                continue
            m = self.mat(rowmats[i])
            for j in range(C - 1):
                a, b, c, d = i * C + j, i * C + j + 1, (i + 1) * C + j + 1, (i + 1) * C + j
                F.append((d, c, b, a) if flip else (a, b, c, d)); M.append(m)
        self.add(P.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), F, np.array(M), ch.reshape(-1, 2))

    def transform(self, M4):
        M4 = np.asarray(M4, float)
        self.P = [p @ M4[:3, :3].T + M4[:3, 3] for p in self.P]
        self.N = [nrm(n @ M4[:3, :3].T) for n in self.N]
        return self

    def merge(self, o, dens=1.):
        for p, n, u, c in zip(o.P, o.N, o.UV, o.C):
            self.P.append(p); self.N.append(n); self.UV.append(u); self.C.append(c * dens)
        self.F += [tuple(i + self.n for i in f) for f in o.F]
        self.M += [self.mat(o.mats[m]) for m in o.M]
        self.n += o.n
        return self

    def build(self, mats, coll=None, again=True):
        me = bpy.data.meshes.new(self.name)
        P, N, UV = np.concatenate(self.P), np.concatenate(self.N), np.concatenate(self.UV)
        me.from_pydata(P.tolist(), [], self.F)
        me.polygons.foreach_set('use_smooth', [True] * len(self.F))
        me.polygons.foreach_set('material_index', self.M)
        for m in self.mats:
            me.materials.append(mats[m])
        uv = me.uv_layers.new(name='UVMap')
        li = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', li)
        k = np.array([T / TILE.get(n, T) for n in self.mats])
        lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt)
        uv.data.foreach_set('uv', (UV[li] * k[np.repeat(np.asarray(self.M, int), lt)][:, None]).ravel())
        if self.atlas is not None:
            u2 = me.uv_layers.new(name='UVDirt')
            u2.data.foreach_set('uv', self.atlas[li].ravel())
            me.uv_layers['UVMap'].active = True; me.uv_layers['UVMap'].active_render = True
        # faces point the same way as the normals
        fn = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3)
        bad = [i for i, f in enumerate(self.F) if fn[i] @ N[list(f)].sum(0) < 0]
        if len(bad) and again:
            F = [tuple(reversed(f)) if i in set(bad) else f for i, f in enumerate(self.F)] if len(bad) < 50 else None
            if F is None:
                s = set(bad); F = [tuple(reversed(f)) if i in s else f for i, f in enumerate(self.F)]
            self.F = F
            bpy.data.meshes.remove(me)
            return self.build(mats, coll, False)        # degenerate faces can't be flipped — don't try a second time
        me.normals_split_custom_set_from_vertices(N.tolist())
        me.update()
        ob = bpy.data.objects.new(self.name, me)
        (coll or bpy.context.scene.collection).objects.link(ob)
        return ob


def lathe(name, pts, mats, radii=0.06, seg=256, closed=False, wave=None, steps=5, radial_uv=False, a0=0, a1=360):
    """Solid of revolution around Z. pts — (r, z) ordered "outside on the right": bottom to top along the outer side.
    mats — material per segment. wave(theta, seg_id) → radius offset (knurling)."""
    P, N, S = path(pts, radii, closed, steps)
    if closed:
        P, N, S = np.vstack([P, P[:1]]), np.vstack([N, N[:1]]), np.append(S, S[0])
    th = np.radians(np.linspace(a0, a1, seg + 1))
    c, s = np.cos(th), np.sin(th)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    R = np.repeat(P[:, :1], seg + 1, 1)
    if wave:
        R = R + np.stack([wave(th, si) for si in S])
    X = np.stack([R * c, R * s, np.repeat(P[:, 1:], seg + 1, 1)], -1)
    Nn = np.stack([N[:, :1] * c, N[:, :1] * s, np.repeat(N[:, 1:], seg + 1, 1)], -1)
    if wave:  # normal from the tangents
        dth = np.gradient(R, th, axis=1)
        dth[:, 0] = dth[:, -1] = (dth[:, 0] + dth[:, -1]) / 2
        rr = np.maximum(R, 1e-6)
        tang = -dth / rr * N[:, :1]
        Nn = Nn + np.stack([-s * tang, c * tang, 0 * tang], -1)
    rm = max(1, round(2 * math.pi * float(P[:, 0].max()) / T))
    u = np.repeat((th / (2 * math.pi) * rm)[None], len(P), 0)
    v = np.repeat((L / T)[:, None], seg + 1, 1)
    UV = np.stack([v, u], -1) if radial_uv or (isinstance(mats, str) and mats in GRAIN) else np.stack([u, v], -1)
    m = Mesh(name)
    rows = [mats if isinstance(mats, str) else mats[S[i + 1] if S[i + 1] == S[i] else S[i]] for i in range(len(P) - 1)]
    # flat bottom right up to the axis — "top view" UV map, not a fan (at the center the fan is thinner than a pixel)
    flat = np.abs(N[:, 1]) > .97
    i0, i1 = 0, len(P) - 1
    if P[0, 0] < 1e-6:
        while i0 < i1 and flat[i0]: i0 += 1
        i0 = max(0, i0 - 1)
    if P[-1, 0] < 1e-6:
        while i1 > i0 and flat[i1]: i1 -= 1
        i1 = i1 if flat[i1] else min(len(P) - 1, i1 + 1)          # entirely flat — all of it "from above"
    for a, b, pl in ((0, i0, 1), (i0, i1, 0), (i1, len(P) - 1, 1)):
        if b > a:
            q = slice(a, b + 1)
            m.grid(X[q], Nn[q], UV[q], rows[a:b], chart=X[q][..., :2] if pl else None)
    return m


def inside(poly, q):
    x, y = q[:, 0:1], q[:, 1:2]
    a, b = poly, np.roll(poly, -1, 0)
    cond = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'):
        xi = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    return (cond & (x < xi)).sum(1) % 2 == 1


def triangulate(outer, holes=(), grid=0):
    loops = [outer, *holes]
    V, E, k = [], [], 0
    for lp in loops:
        V += [Vector(p) for p in lp]; n = len(lp)
        E += [(k + i, k + (i + 1) % n) for i in range(n)]; k += n
    if grid:
        lo, hi = outer.min(0), outer.max(0)
        g = np.stack(np.meshgrid(np.arange(lo[0] + grid / 2, hi[0], grid), np.arange(lo[1] + grid / 2, hi[1], grid)), -1).reshape(-1, 2)
        ok = inside(outer, g)
        for h in holes:
            ok &= ~inside(h, g)
        g = g[ok]
        allb = np.vstack(loops)
        g = g[[np.min(np.linalg.norm(allb - p, axis=1)) > grid * .35 for p in g]] if len(g) else g
        V += [Vector(p) for p in g]
    vo, _, fo, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-6)
    vo = np.array([tuple(v) for v in vo]); fo = np.array([tuple(f) for f in fo])
    c = vo[fo].mean(1)
    ok = inside(outer, c)
    for h in holes:
        ok &= ~inside(h, c)
    return vo, fo[ok]


def prism(name, outline, radii, ztop, zbot, mats, cham=0.4, fil=0.05, cham_bot=None, holes=(), steps=6, grid=0,
          brush='y', side_uv='u', glyphs=None, gdepth=.15, gmat='dark'):
    """Outline (counterclockwise) × height, with a polished chamfer. ztop/zbot — number or f(x, y).
    mats: top, side, cham, bot."""
    cham_bot = cham if cham_bot is None else cham_bot
    ft = ztop if callable(ztop) else (lambda x, y: np.full_like(np.asarray(x, float), ztop))
    fb = zbot if callable(zbot) else (lambda x, y: np.full_like(np.asarray(x, float), zbot))
    P, N, S = path(outline, radii, True, steps)
    Pc, Nc = np.vstack([P, P[:1]]), np.vstack([N, N[:1]])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Pc, axis=0), axis=1))])

    def gradn(f, x, y, sgn):
        h = 1e-3
        gx, gy = (f(x + h, y) - f(x - h, y)) / (2 * h), (f(x, y + h) - f(x, y - h)) / (2 * h)
        return nrm(np.stack([-gx * sgn, -gy * sgn, np.full_like(gx, sgn)], -1))

    m = Mesh(name)
    rows = []  # (inset, dz, n_out, n_up, base)

    def edge(c):
        if c <= 0:
            return [(0, 0, 1, 0, 'c')]
        p, n, s = path([(0, -c * 4), (0, -c), (-c, 0), (-c * 4, 0)], [0, fil, fil, 0], steps=4)
        return [(p[i][0], p[i][1], n[i][0], n[i][1], s[i]) for i in range(1, len(p) - 1)]
    bot = [(a, b, c, d, 'b', e) for a, b, c, d, e in reversed(edge(cham_bot))]
    top = [(a, b, c, d, 't', e) for a, b, c, d, e in edge(cham)]
    rows = bot + top
    X, Nn, UV, rm = [], [], [], []
    for i, (ins, dz, no, nu, base, e) in enumerate(rows):
        q = Pc + Nc * ins
        f, sg = (ft, 1) if base == 't' else (fb, -1)
        up = gradn(f, q[:, 0], q[:, 1], sg)
        z = f(q[:, 0], q[:, 1]) + dz * sg
        X.append(np.column_stack([q, z]))
        n3 = np.column_stack([Nc, np.zeros(len(Nc))])
        Nn.append(nrm(n3 * no + up * nu))
    X, Nn = np.array(X), np.array(Nn)
    for i in range(len(rows)):
        v = X[i, :, 2] / T
        UV.append(np.stack([L / T, v], -1))
    for i in range(len(rows) - 1):
        side = rows[i][4] != rows[i + 1][4]
        rm.append(mats['side'] if side else mats['cham'])
    m.grid(X, Nn, np.array(UV), rm)
    for ring, f, sg, key in ((X[-1], ft, 1, 'top'), (X[0], fb, -1, 'bot')):
        if key not in mats:
            continue
        ol = ring[:-1, :2]
        keep = np.linalg.norm(ol - np.roll(ol, 1, 0), axis=1) > 1e-5
        if glyphs and key == 'top':
            h = 1e-3
            def surf(q):
                x, y = q[:, 0], q[:, 1]
                return np.column_stack([q, f(x, y)]), gradn(f, x, y, sg)
            carve(m, ol[keep], list(holes), glyphs, surf, gdepth, mats[key], mats['cham'], gmat, grid, (lambda q: q[:, ::-1] / T) if brush == 'y' else None)
            continue
        vo, fo = triangulate(ol[keep], holes, grid)
        x, y = vo[:, 0], vo[:, 1]
        uv = np.stack([y, x], -1) / T if brush == 'y' else np.stack([x, y], -1) / T
        m.add(np.column_stack([vo, f(x, y)]), gradn(f, x, y, sg), uv, fo, mats[key])
    return m


def xf(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1), o=(0, 0, 0)):
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, o
    return M


def rotz(a, o=(0, 0, 0)):
    c, s = math.cos(a), math.sin(a)
    return xf((c, s, 0), (-s, c, 0), (0, 0, 1), o)


def pack(meshes, size, pad=5):
    """One shared "dirt" UV map for all parts: pieces — rectangles in mm, shelf packing. → pixels per mm."""
    items = []
    for m in meshes:
        for i, c in enumerate(m.C):
            lo = c.min(0); w, h = c.max(0) - lo
            items.append((m, i, lo, w, h, h > w))
    items = [(m, i, lo, *((h, w) if t else (w, h)), t) for m, i, lo, w, h, t in items]
    order = sorted(range(len(items)), key=lambda k: -items[k][4])

    def place(d):
        x = y = pad; shelf = 0; pos = {}
        for k in order:
            w, h = max(items[k][3] * d, 2.), max(items[k][4] * d, 2.)      # thinner than two pixels — stretch, otherwise it bakes to black
            if x + w + pad > size:
                x = pad; y += shelf + pad; shelf = 0
            if x + w + pad > size or y + h + pad > size:
                return None
            pos[k] = (x, y); x += w + pad; shelf = max(shelf, h)
        return pos
    lo, hi = .02, 200.
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if place(mid) else (lo, mid)
    pos = place(lo)
    res = {id(m): [None] * len(m.C) for m in meshes}
    for k, (m, i, o, w, h, t) in enumerate(items):
        c = (m.C[i] - o) * np.array([max(lo, 2 / max(v, 1e-6)) for v in ((h, w) if t else (w, h))])
        res[id(m)][i] = ((c[:, ::-1] if t else c) + pos[k]) / size
    for m in meshes:
        m.atlas = np.concatenate(res[id(m)])
    return lo


# ───────────── engraving, text, helper parts
def text_loops(body, size, spacing=1.06, bold=.0, font='Inter.woff2'):
    """Text outlines (list of polylines), center — origin. font — one of Blender's own (datafiles/fonts)."""
    import bmesh, os
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.space_character = spacing; cu.resolution_u = 4; cu.offset = bold * size
    cu.font = bpy.data.fonts.load(os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles', 'fonts', font), check_existing=True)
    ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=size * 1e-4)
    nx = {}
    for e in bm.edges:
        if len(e.link_faces) == 1:
            a, b = e.verts
            nx.setdefault(a.index, []).append(b.index); nx.setdefault(b.index, []).append(a.index)
    co = {v.index: (v.co.x, v.co.y) for v in bm.verts}; bm.free(); bpy.data.meshes.remove(me)
    loops = []
    while nx:
        s = next(iter(nx)); lp = [s]; cur = s
        while True:
            n = nx[cur].pop()
            nx[n].remove(cur)
            if not nx[cur]: del nx[cur]
            if n == s:
                if n in nx and not nx[n]: del nx[n]
                break
            lp.append(n); cur = n
        if len(lp) > 2: loops.append(np.array([co[i] for i in lp]))
    # Inter digits are wider than the line box — center on the actual extent
    allp = np.vstack(loops); c = (allp.min(0) + allp.max(0)) / 2
    return [l - c for l in loops]


def parity(loops, q):
    return sum((inside(l, q).astype(int) for l in loops), np.zeros(len(q), int)) % 2 == 1


def carve(m, outer, holes, glyphs, surf, depth, top, wall, floor, grid=0, uv=None):
    """Sheet outer−holes on the surface surf(uv)→(P, N) with glyphs cut in to depth."""
    uv = uv or (lambda q: q / T)
    loops = [outer, *holes, *glyphs]
    V, E, k = [], [], 0
    for lp in loops:
        V += [Vector(p) for p in lp]; n = len(lp); E += [(k + i, k + (i + 1) % n) for i in range(n)]; k += n
    if grid:
        lo, hi = outer.min(0), outer.max(0)
        g = np.stack(np.meshgrid(np.arange(lo[0] + grid / 2, hi[0], grid), np.arange(lo[1] + grid / 2, hi[1], grid)), -1).reshape(-1, 2)
        ok = inside(outer, g)
        for h in holes: ok &= ~inside(h, g)
        g = g[ok]; allb = np.vstack(loops)
        g = g[[np.min(np.abs(allb - p).sum(1)) > grid * .3 for p in g]] if len(g) else g
        V += [Vector(p) for p in g]
    vo, _, fo, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-6)
    vo = np.array([tuple(v) for v in vo]); fo = np.array([tuple(f) for f in fo]); c = vo[fo].mean(1)
    ok = inside(outer, c)
    for h in holes: ok &= ~inside(h, c)
    cut = parity(glyphs, c) if glyphs else np.zeros(len(c), bool)
    P, N = surf(vo)

    def sub(F, off, mat):
        if not len(F): return
        u, inv = np.unique(F, return_inverse=True)
        m.add(P[u] - N[u] * off, N[u], uv(vo[u]), inv.reshape(-1, 3), mat, vo[u])
    sub(fo[ok & ~cut], 0, top); sub(fo[ok & cut], depth, floor)
    for lp in glyphs:
        q, n, _ = path(lp, 0, True, smooth_deg=32)
        q = np.vstack([q, q[:1]]); n = np.vstack([n, n[:1]])
        mid = (lp[0] + lp[1]) / 2; d = lp[1] - lp[0]; pn = nrm(np.array([d[1], -d[0]]))
        s = 1 if parity(glyphs, (mid + pn * 1e-3)[None])[0] else -1     # the wall faces into the cut
        A, Na = surf(q); B, _ = surf(q + n * 1e-3)
        wn = nrm(B - A) * s
        X = np.array([A, A - Na * depth]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]) / T
        m.grid(X, np.array([nrm(wn + Na * .35), wn]), np.stack([np.stack([L, L * 0 + i * depth / T], -1) for i in (0, 1)]), [wall])


def rect(x0, y0, x1, y1, step=0):
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if not step: return np.array(c, float)
    out = []
    for i in range(4):
        a, b = np.array(c[i], float), np.array(c[(i + 1) % 4], float); n = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
        out += [a + (b - a) * j / n for j in range(n)]
    return np.array(out)


def flat_text(body, size, mat, hgt=.01, spacing=1.06, bold=0):
    m = Mesh('text'); carve_flat(m, text_loops(body, size, spacing, bold), mat, hgt); return m


def carve_flat(m, loops, mat, z=0.):
    V, E, k = [], [], 0
    for lp in loops:
        V += [Vector(p) for p in lp]; n = len(lp); E += [(k + i, k + (i + 1) % n) for i in range(n)]; k += n
    vo, _, fo, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-6)
    vo = np.array([tuple(v) for v in vo]); fo = np.array([tuple(f) for f in fo]); fo = fo[parity(loops, vo[fo].mean(1))]
    m.add(np.column_stack([vo, np.full(len(vo), z)]), np.tile([0, 0, 1.], (len(vo), 1)), vo / T, fo, mat)


def tube(pts, r, mat, seg=12, closed=False, name='tube', caps=True):
    """Tube along points; r — number or array."""
    pts = np.asarray(pts, float); n = len(pts); r = np.broadcast_to(np.asarray(r, float), n)
    t = nrm(np.roll(pts, -1, 0) - np.roll(pts, 1, 0)) if closed else nrm(np.gradient(pts, axis=0))
    up = np.array([0, 0, 1.]) if abs(t[0][2]) < .9 else np.array([1., 0, 0])
    u = nrm(np.cross(t[0], up)); U = [u]
    for i in range(1, n):
        u = nrm(u - t[i] * (u @ t[i])); U.append(u)
    U = np.array(U); W = np.cross(t, U); f = np.linspace(0, 2 * math.pi, seg + 1)
    Nn = U[:, None] * np.cos(f)[None, :, None] + W[:, None] * np.sin(f)[None, :, None]
    X = pts[:, None] + Nn * r[:, None, None]
    if closed: X, Nn, pts, n = np.concatenate([X, X[:1]]), np.concatenate([Nn, Nn[:1]]), np.vstack([pts, pts[:1]]), n + 1        # close the ring, otherwise a gap remains
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]) / T
    UV = np.stack([np.repeat(L[:, None], seg + 1, 1), np.repeat((f * r.max() / T)[None], n, 0)], -1)
    m = Mesh(name); m.grid(X, Nn, UV, [mat] * (n - 1))
    if caps and not closed:
        for i, s in ((0, -1), (-1, 1)):
            if r[i] > 1e-6:
                ring = X[i][:-1]; F = [(0, j, j + 1) for j in range(1, seg - 1)]
                m.add(ring, np.tile(t[i] * s, (seg, 1)), np.zeros((seg, 2)), F, mat, np.stack([np.cos(f[:-1]), np.sin(f[:-1])], -1) * r[i])
    return m


def rbox(c, s, b, mat, grain=None, rng=None, name='box', skip=''):
    """Block with an edge that looks rounded: center, size, chamfer. grain — grain axis (0, 1, 2)."""
    c, h = np.asarray(c, float), np.asarray(s, float) / 2
    b = min(b, h.min() * .9); m = Mesh(name); k = .42 * b
    grain = int(np.argmax(h)) if grain is None else grain
    for ax in range(3):
        for sg in (1, -1):
            if 'xyz'[ax] + ('+' if sg > 0 else '-') in skip: continue
            a1, a2 = [(1, 2), (2, 0), (0, 1)][ax]
            if sg < 0: a1, a2 = a2, a1
            e = np.eye(3); n = e[ax] * sg
            def pt(x, y, ins_out, depth): return c + n * (h[ax] - depth) + e[a1] * x * (h[a1] - ins_out) + e[a2] * y * (h[a2] - ins_out)
            P, N, F = [], [], []
            cs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            for x, y in cs: P.append(pt(x, y, b, 0)); N.append(n)
            F.append((0, 1, 2, 3)); sd = [(0, -1), (1, 0), (0, 1), (-1, 0)]
            for i in range(4):
                o = nrm(n + e[a1] * sd[i][0] + e[a2] * sd[i][1]); j = (i + 1) % 4; q = len(P)
                P += [pt(*cs[i], k, k), pt(*cs[j], k, k)]; N += [o, o]; F.append((i, q, q + 1, j))
            P = np.array(P); ch = np.stack([P[:, a1], P[:, a2]], -1)
            u, v = (a1, a2) if a1 == grain else (a2, a1)
            off = rng.random(2) * TILE.get(mat, T) / T if rng is not None else (0, 0)
            m.add(P, N, np.stack([P[:, u], P[:, v]], -1) / T + off, F, mat, ch)
    return m


def gear(r, n, h, mat, spokes=5, tooth=None, hub='applied', z=0., hole=.12):
    """Wheel with teeth, spokes and an arbor."""
    t = tooth or r * 2.2 / n * 2
    a = []
    for i in range(n):
        f0 = 2 * math.pi * i / n; w = 2 * math.pi / n
        for df, rr in ((0, r - t), (.22, r - t), (.36, r), (.60, r), (.74, r - t)): a.append((rr * math.cos(f0 + df * w), rr * math.sin(f0 + df * w)))
    ol = np.array(a); holes = []
    ri, ro = r * .26, (r - t) * .82
    if spokes:
        for i in range(spokes):
            f0, f1 = 2 * math.pi * i / spokes, 2 * math.pi * (i + 1) / spokes; g0, g1 = r * .055 / ro, r * .055 / ri
            holes.append(np.vstack([arc(0, 0, ro, math.degrees(f0 + g0), math.degrees(f1 - g0), 9), arc(0, 0, ri, math.degrees(f1 - g1), math.degrees(f0 + g1), 5)]))
    m = prism('gear', ol, 0, z + h, z, dict(top=mat, side=mat, cham=mat, bot=mat), cham=0, holes=holes, steps=2)
    for hl in holes:
        q, nn, _ = path(hl, 0, True, smooth_deg=30); q = np.vstack([q, q[:1]]); nn = np.vstack([nn, nn[:1]])
        X = np.array([np.column_stack([q, np.full(len(q), zz)]) for zz in (z, z + h)])
        m.grid(X, np.tile(np.column_stack([-nn, np.zeros(len(nn))]), (2, 1, 1)), X[..., :2] / T, [mat])
    m.merge(lathe('hub', [(r * hole, z - h * .5), (r * hole, z + h * 2.2), (r * hole * .6, z + h * 2.8), (0, z + h * 2.8)], hub, 0, 14, steps=2))
    return m
