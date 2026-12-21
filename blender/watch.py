"""Watch: all parts, mm. +Y — 12 o'clock, +X — crown, +Z — up."""
import math, os
import numpy as np
import bpy
from geo import *

import paths
TABLE = -5.5          # table plane
LUG_TOP = lambda y: 3.0 - .024 * np.clip(np.abs(y) - 13.5, 0, None) ** 2
LUG_BOT = lambda y: -3.5 - .004 * np.clip(np.abs(y) - 15, 0, None) ** 2


# ───────────── materials (only what glTF understands: color, metal, roughness, normals)
def material(name, color, metal=0., rough=.5, rmap=None, nmap=None, nstr=1., aniso=0., spec=.5, cmap=None, **kw):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec

    def img(f):
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(paths.TEX, f + '.png'), check_existing=True)
        t.image.colorspace_settings.name = 'Non-Color'
        return t
    if cmap:
        t = img(cmap); t.image.colorspace_settings.name = 'sRGB'
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        mx.inputs[7].default_value = (*color, 1)
        nt.links.new(t.outputs['Color'], mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    if rmap:
        t = img(rmap); s = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(t.outputs['Color'], s.inputs['Color']); nt.links.new(s.outputs['Green'], b.inputs['Roughness'])
    if nmap:
        t = img(nmap); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
        nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if aniso:
        tg = nt.nodes.new('ShaderNodeTangent'); tg.direction_type = 'UV_MAP'; tg.uv_map = 'UVMap'
        b.inputs['Anisotropic'].default_value = aniso
        nt.links.new(tg.outputs['Tangent'], b.inputs['Tangent'])
    for k, v in kw.items():
        b.inputs[k.replace('_', ' ')].default_value = v
    return m


STEEL = (.63, .615, .59)


def materials():
    return {
        'brushed': material('steel_brushed', STEEL, 1, rmap='brushed_r', nmap='brushed_n', nstr=.30, aniso=.55),
        'polish': material('steel_polished', (.67, .655, .635), 1, rmap='polish_r', nmap='polish_n', nstr=.22),
        'dark': material('steel_dark', (.10, .10, .10), 1, .45),
        'dial': material('dial_sunburst', (.004, .050, .056), .9, .27, nmap='brushed_n', nstr=.17, aniso=.75,
                         Coat_Weight=.6, Coat_Roughness=.04),
        'subdial': material('dial_sub', (.004, .042, .047), .85, .30, Coat_Weight=.4, Coat_Roughness=.06),
        'rehaut': material('rehaut', (.003, .030, .034), .6, .36),
        'print': material('print', (.80, .79, .74), 0, .55),
        'lume': material('lume', (.84, .80, .60), 0, .60, Subsurface_Weight=.0),
        'applied': material('applied', (.80, .785, .76), 1, .07),
        'engrave': material('engrave_black', (.012, .012, .013), 0, .55),
        'gold': material('gold', (.86, .58, .26), 1, .18),
        'blue': material('steel_blued', (.018, .042, .20), 1, .18),
        'ruby': material('ruby', (.55, .012, .05), 0, .06, spec=.9),
        'plate': material('perlage', (.62, .60, .56), 1, .26, nmap='perlage_n', nstr=.8),
        'stripes': material('bridge', (.68, .66, .62), 1, rmap='brushed_r', nmap='brushed_n', nstr=.18, aniso=.5),
        'glass': glass(),
    }


def glass():
    """Sapphire with anti-reflective coating: transparent to shadow and diffuse rays, reflection weakened."""
    m = bpy.data.materials.new('crystal'); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new
    out, mix, gl, tr, lp, mx = (N('ShaderNode' + k) for k in ('OutputMaterial', 'MixShader', 'BsdfGlass', 'BsdfTransparent', 'LightPath', 'Math'))
    gl.inputs['IOR'].default_value = 1.24; gl.inputs['Roughness'].default_value = 0
    gl.inputs['Color'].default_value = (.985, .99, .995, 1)
    mx.operation = 'MAXIMUM'
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); nt.links.new(lp.outputs['Is Diffuse Ray'], mx.inputs[1])
    nt.links.new(mx.outputs[0], mix.inputs[0]); nt.links.new(gl.outputs[0], mix.inputs[1]); nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return m


# ───────────── case
def case(back=('zloyrobot', 'automatic  ·  100 m')):
    """back — the two lines engraved on the case back."""
    R = 20.0
    q = []
    xi, xo, yt = 10.08, 14.6, 24.2
    a_out = 17.0      # where the lug leaves the circle
    q += list(arc(0, 0, R, -a_out, a_out, 61))
    po = q[-1]
    # outer side of the lug — smooth arc from the circle to the tip
    t = np.linspace(0, 1, 12)[1:]
    p0, p1, p2 = np.array(po), np.array([16.5, 14.45]), np.array([xo - .5, yt])
    bez = (1 - t)[:, None] ** 2 * p0 + 2 * (t * (1 - t))[:, None] * p1 + (t ** 2)[:, None] * p2
    right_top = [*bez, np.array([xi, yt]), np.array([xi, math.sqrt(R * R - xi * xi)])]
    nb = len(bez)
    pts, rad = list(q), [0] * len(q)
    pts += right_top; rad += [0] * (nb - 1) + [1.5, 1.0, .25]
    top = arc(0, 0, R, 90 - math.degrees(math.asin(xi / R)), 90 + math.degrees(math.asin(xi / R)), 31)[1:-1]
    pts += list(top); rad += [0] * len(top)
    half = [(-p[0], p[1]) for p in reversed(right_top)]
    pts += half; rad += [.25, 1.0, 1.5] + [0] * (nb - 1)
    pts = np.array(pts); n_up = len(pts)
    # lower half — symmetry: left arc and bottom lugs
    left = -np.array(q)
    low_r = [-p for p in right_top]; low_rr = [0] * (nb - 1) + [1.5, 1.0, .25]
    low = -top
    low_l = [np.array([p[0], -p[1]]) for p in reversed(right_top)]; low_lr = [.25, 1.0, 1.5] + [0] * (nb - 1)
    allp = np.vstack([pts, left, low_r, low, low_l])
    allr = rad + [0] * len(left) + low_rr + [0] * len(low) + low_lr
    hole = arc(0, 0, 16.8, 0, 360, 181)[:-1]
    m = prism('case', allp, allr, lambda x, y: LUG_TOP(y), lambda x, y: LUG_BOT(y),
              dict(top='brushed', side='brushed', cham='polish', bot='brushed'),
              cham=.62, cham_bot=.3, fil=.07, holes=[hole], steps=8, grid=.9, brush='y')
    # caseback
    m.merge(lathe('back', [(0, -5.35), (10.9, -5.35), (11.1, -5.22), (11.3, -5.35)], ['brushed', 'polish', 'polish'], 0, 160))
    m.merge(lathe('back2', [(15.2, -5.35), (16.6, -4.9), (17.6, -4.9), (17.6, -3.2)], 'brushed', [0, .1, .15, 0], 160))
    Rb = 13.25; Lb = 2 * math.pi * Rb
    def sb(q):
        f = -q[:, 0] / Rb; rr = 15.2 - q[:, 1]
        rr = 11.3 + q[:, 1]
        return np.column_stack([rr * np.cos(f), rr * np.sin(f), np.full(len(f), -5.35)]), np.tile([0, 0, -1.], (len(f), 1))
    for k, t in enumerate(back):
        carve(m, rect(k * Lb / 2, 0, (k + 1) * Lb / 2, 3.9, .4), [], [l + (Lb / 4 + k * Lb / 2, 1.95) for l in text_loops(t, 2.5 if k == 0 else 1.9, 1.15, .012)], sb, .18, 'brushed', 'polish', 'engrave', 0)
    # spring-bar holes in the lugs
    for sx in (1, -1):
        for sy in (1, -1):
            h = lathe('h', [(.66, -.05), (.62, .025), (.50, .025), (.46, .015), (0, .012)], ['polish', 'polish', 'polish', 'dark'], 0, 40)
            t = np.linspace(0, 1, 400)
            bx = (1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t ** 2 * p2[0]
            by = (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t ** 2 * p2[1]
            y = 21.6; x = float(np.interp(y, by, bx)); k = float(np.interp(y + .5, by, bx) - np.interp(y - .5, by, bx))
            nx = nrm([1, -k, 0]); nx = np.array([nx[0] * sx, nx[1] * sy, 0])
            m.merge(h.transform(xf(np.cross([0, 0, 1], nx), (0, 0, 1), nx)).transform(xf(o=(sx * x, sy * y, -1.75))))
            continue
            m.merge(h.transform(xf((0, 1, 0), (0, 0, 1), (1, 0, 0)) if sx > 0 else xf((0, -1, 0), (0, 0, 1), (-1, 0, 0))).transform(
                xf(o=(sx * x, sy * y, -1.7))))
    return m


def bezel():
    nt = 132
    def wave(th, s):
        if s != 2:
            return 0 * th
        w = np.abs(np.sin(th * nt / 2))           # sharp valleys, rounded teeth
        return .34 * (w ** .55 - 1)
    prof = [(18.9, 2.9), (19.0, 3.12), (19.75, 3.16), (19.75, 4.42), (19.45, 4.62), (19.3, 4.64), (19.12, 4.80)]
    m = lathe('bezel', prof, 'polish', [0, .04, .10, .10, .08, .05, 0], nt * 12, wave=wave, steps=4)
    m.merge(lathe('lip', [(17.02, 5.50), (16.75, 5.40), (16.68, 4.2), (16.68, 2.0)], 'polish', [0, .06, .05, 0], 256))
    a, b = np.array([19.12, 4.80]), np.array([17.02, 5.50]); w = float(np.linalg.norm(b - a)); R = 18.1
    n2 = nrm([b[1] - a[1], a[0] - b[0]])
    def surf(q):
        f = q[:, 0] / R - math.pi / 2; c = a + (b - a) * (q[:, 1:2] / w)
        return (np.column_stack([c[:, 0] * np.cos(f), c[:, 0] * np.sin(f), c[:, 1]]),
                np.column_stack([n2[0] * np.cos(f), n2[0] * np.sin(f), np.full(len(f), n2[1])]))
    L = 2 * math.pi * R; mid = w * .52; g = []
    put = lambda loops, s, dy=0.: g.extend([l + (s % L, mid + dy) for l in loops])
    put(text_loops('zloyrobot', 1.62, 1.12, .022), L / 2 * 0 + 1e-9 + L * 0)  # 6 o'clock — start of the UV map, shifted below
    half = L / 2
    for k in range(60):                      # k — minutes from 12, clockwise
        s0 = (half - k * L / 60) % L
        if k in (27, 28, 29, 30, 31, 32, 33): continue
        if k == 0:
            g.append(np.array([(s0 - .62, mid + .55), (s0, mid - .62), (s0 + .62, mid + .55)]))
        elif k % 5 == 0:
            put(text_loops('%02d' % k, 1.22, 1.04, .016), s0)
        else:
            g.append(rect(s0 - .075, mid - .34, s0 + .075, mid + .34))
    # UV map starts at 3 o'clock so the text at 6 doesn't land on the seam
    sh = L / 4
    def surf2(q): return surf(np.column_stack([q[:, 0] - sh, q[:, 1]]))
    G = []
    for l in g:
        c = l[:, 0].mean(); l = l.copy()
        if c > L * .9 or (c < 0): pass
        l[:, 0] += sh
        if l[:, 0].mean() > L: l[:, 0] -= L
        G.append(l)
    half2 = L / 2
    for x0 in (0, half2):
        sel = [l for l in G if x0 < l[:, 0].mean() < x0 + half2]
        sel = [l for l in sel if l[:, 0].min() > x0 + .02 and l[:, 0].max() < x0 + half2 - .02]
        carve(m, rect(x0, 0, x0 + half2, w, .28), [], sel, surf2, .13, 'brushed', 'polish', 'engrave', 0, lambda q: q / T)
    return m


def crystal():
    top = [(16.62, 4.5), (16.62, 5.55), (16.2, 5.98)]
    r = np.linspace(16.2, 0, 22)[1:]
    top += [(x, 5.98 + .42 * (1 - (x / 16.2) ** 2)) for x in r]
    r2 = np.linspace(0, 16.5, 12)
    bot = [(x, 4.5 + .28 * (1 - (x / 16.5) ** 2)) for x in r2]
    m = lathe('crystal', bot[:-1] + [(16.62, 4.5)] + top[1:], 'glass', [0] * (len(bot) - 1) + [.05, .08, .08] + [0] * len(r), 192)
    return m


# ───────────── dial
SUB = (0, -7.5); SR = 4.15


def dial():
    m = Mesh('dial')
    # disc with a cutout: sunburst brushing rays — UV in polar coordinates
    th = arc(0, 0, 15.75, 0, 360, 361)[:-1]
    h = arc(*SUB, SR, 0, 360, 121)[:-1]
    c = arc(0, 0, .5, 0, 360, 25)[:-1]
    # mesh in rings so polar UVs don't tear
    vo, fo = triangulate(th, [h, c], .7)
    F = fo; V = vo
    ang = np.arctan2(V[:, 1], V[:, 0]); rr = np.linalg.norm(V, axis=1)
    P, UV, FF = [], [], []
    for f in F:                                   # each face has its own vertices — no seam across 360°
        a = ang[f].copy()
        a[a < a.max() - math.pi] += 2 * math.pi
        for i, k in enumerate(f):
            P.append((*V[k], 2.0)); UV.append((rr[k] / T * .05, a[i] / (2 * math.pi) * 5))
        FF.append((len(P) - 3, len(P) - 2, len(P) - 1))
    m.add(P, np.tile([0, 0, 1.], (len(P), 1)), UV, FF, 'dial')
    # window: dial wall and the dark movement well
    m.merge(lathe('well', [(SR, 2.0), (SR, 1.55), (SR + .9, 1.5), (SR + .9, .3)], ['applied', 'dark', 'dark'], 0, 128).transform(xf(o=(*SUB, 0))))
    ring = [(SR + .16, 2.0), (SR + .16, 2.10), (SR + .02, 2.13), (SR - .06, 2.05), (SR - .06, 1.9)]
    m.merge(lathe('ring', ring, 'applied', [0, .03, .03, .03, 0], 160).transform(xf(o=(*SUB, 0))))
    # rehaut
    m.merge(lathe('rehaut', [(16.75, 4.5), (16.55, 4.5), (15.5, 2.1), (15.5, 1.9)], ['polish', 'rehaut', 'rehaut'], [0, .05, .05, 0], 256))
    return m


def flat(name, w, l, z, hgt, mat, o, a, r=.0):
    """Thin printed marker: rectangle w × l, center at radius o, rotation a (0 — 12 o'clock)."""
    P, _, _ = path([(-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2)], r, True, 4)
    vo, fo = triangulate(P) if r else (P[::2], np.array([(0, 1, 2), (0, 2, 3)]))
    m = Mesh(name); m.add(np.column_stack([vo, np.full(len(vo), z + hgt)]), np.tile([0, 0, 1.], (len(vo), 1)), vo / T, fo, mat)
    return m.transform(xf(o=(0, o, 0))).transform(rotz(-a))


def baton(w, l, hgt, r0, a, dx=0, lume=True):
    """Applied marker: faceted bar with polished bevels and a lume strip."""
    ol = [(-w / 2, 0), (w / 2, 0), (w / 2, l), (-w / 2, l)]
    m = prism('b', ol, .10, hgt, 0, dict(top='applied', side='applied', cham='applied'), cham=.0001 + w * .24, cham_bot=0, fil=.02, steps=3)
    if lume:
        lw, ll = w * .40, l - w * .62
        o2 = [(-lw / 2, (l - ll) / 2), (lw / 2, (l - ll) / 2), (lw / 2, (l + ll) / 2), (-lw / 2, (l + ll) / 2)]
        m.merge(prism('l', o2, .06, hgt + .035, hgt - .05, dict(top='lume', side='lume', cham='lume'), cham=.03, cham_bot=0, fil=.01, steps=3))
    return m.transform(xf(o=(dx, r0, 2.0))).transform(rotz(-a))


def markers():
    m = Mesh('markers')
    for i in range(60):
        a = i * math.pi / 30
        big = i % 5 == 0
        m.merge(flat('t', .16 if big else .085, .95 if big else .7, 2.0, .012, 'print', 14.85 if big else 14.97, a))
        if not big:
            continue
    for h in range(12):
        a = h * math.pi / 6
        if h == 0:
            m.merge(baton(1.0, 3.5, .62, 10.4, a, -.68)); m.merge(baton(1.0, 3.5, .62, 10.4, a, .68))
        elif h == 6:
            m.merge(baton(1.15, 1.5, .62, 12.4, a, lume=False))
        else:
            m.merge(baton(1.15, 3.5 if h % 3 == 0 else 3.1, .62, 10.4 if h % 3 == 0 else 10.8, a))
    # applied emblem: two "mountains" — just geometry, not a logo
    for dx, s in ((-.62, 1.0), (.55, .72)):
        tri = np.array([(-1.0, 0), (1.0, 0), (0, 1.75)]) * s
        m.merge(prism('e', tri, .05, .34, 0, dict(top='applied', side='applied', cham='applied'), cham=.16 * s, cham_bot=0, fil=.02, steps=3)
                .transform(xf(o=(dx, 6.55, 2.0))))
    return m


def hand(L, tail, w, lume, z, a, name):
    """Lance hand: two facets with a ridge down the middle, thickening at the pivot, lume strip."""
    ys = np.concatenate([np.linspace(-tail, 0, 10), np.linspace(0, L, 46)[1:]])
    def half(y):
        if y < 0:
            return w * (.34 - .14 * (-y / tail))
        t = y / L
        return w * (.34 + .16 * math.sin(min(t / .42, 1) * math.pi / 2)) if t < .42 else max(.012, w * .5 * max(0, 1 - (t - .42) / .58) ** .92)
    W = np.array([half(y) for y in ys])
    m = Mesh(name); hg = .20
    for s in (1, -1):
        n = nrm(np.array([s * hg * .9, 0, w * .5]))
        A = np.column_stack([0 * ys, ys, np.full_like(ys, hg) * (.35 + .65 * np.minimum(1, W / (w * .3)))])
        B = np.column_stack([s * W, ys, np.full_like(ys, .05)])
        C = np.column_stack([s * W, ys, np.full_like(ys, -.06)])
        P = np.array([A, B]); m.grid(P, np.tile(n, (2, len(ys), 1)), P[..., :2] / T, ['applied'])
        P = np.array([B, C]); m.grid(P, np.tile([s, 0, 0.], (2, len(ys), 1)), P[..., 1:] / T, ['applied'])
    if lume:
        y0, y1 = L * .20, L * .74
        yy = np.linspace(y0, y1, 24)
        ww = np.array([half(y) for y in yy]) * .50
        ol = np.vstack([np.column_stack([ww, yy]), np.column_stack([-ww, yy])[::-1]])
        m.merge(prism('l', ol, .04, hg + .045, .02, dict(top='lume', side='lume', cham='lume'), cham=.03, cham_bot=0, fil=.01, steps=3))
    b = w * .62
    m.merge(lathe('hub', [(b, -.06), (b, .20), (b - .12, .27), (0, .27)], 'applied', [0, .04, .04, 0], 64))
    return m.transform(rotz(-a, (0, 0, z)))


def hands(h=10, mi=9, s=22):
    """Pin; hour, minute and seconds hands — each its own object, pointing at 12 and set to the time by its rotation (the page turns them on: main.js).
    → (pin, hour, minute, seconds, their rotations about Z)"""
    m = Mesh('hands')
    hr = hand(8.9, 1.5, 1.75, True, 2.95, 0, 'hour')
    mn = hand(13.6, 1.8, 1.45, True, 3.40, 0, 'minute')
    m.merge(lathe('pin', [(.5, 1.9), (.5, 3.66)], 'applied', 0, 48))
    n = Mesh('sec')                                   # central seconds hand — blued, with counterweight
    ol = [(-.17, -3.6), (.17, -3.6), (.11, 0), (.035, 14.5), (-.035, 14.5), (-.11, 0)]
    B = dict(top='blue', side='blue', cham='blue')
    n.merge(prism('s', ol, .02, .09, 0, B, cham=.025, cham_bot=0, fil=.006, steps=2))
    n.merge(lathe('cw', [(.62, 0), (.62, .07), (.56, .10), (.34, .10), (.30, .06), (.30, 0)], 'blue', 0, 40).transform(xf(o=(0, -3.4, 0))))
    n.merge(lathe('hub', [(.52, 0), (.52, .16), (.42, .24), (.2, .25), (0, .27)], 'applied', [0, .03, .04, 0, 0], 48))
    n.name = 'seconds'; return m, hr, mn, n.transform(xf(o=(0, 0, 3.78))), (-(h + mi / 60) * math.pi / 6, -mi * math.pi / 30, -s * math.pi / 30)


# ───────────── balance window
def movement():
    """Static parts: mainplate with perlage, wheels, balance cock, jewels, screws."""
    m = Mesh('movement')
    m.merge(lathe('plate', [(SR + 1.0, .35), (0, .35)], 'plate', 0, 64))
    X = arc(0, 0, SR + .95, 0, 360, 65)[:-1]; vo, fo = triangulate(X, [], .8)
    m.add(np.column_stack([vo, np.full(len(vo), .355)]), np.tile([0, 0, 1.], (len(vo), 1)), vo / T * 1.6, fo, 'plate')
    m.merge(gear(2.5, 62, .16, 'gold', 5, .17, 'polish', .62).transform(xf(o=(2.9, -2.35, 0))))
    m.merge(gear(1.25, 15, .14, 'polish', 4, .34, 'polish', .80).transform(xf(o=(-2.95, 1.75, 0))))
    m.merge(gear(1.9, 46, .14, 'gold', 4, .15, 'polish', .52).transform(xf(o=(-3.1, -2.6, 0))))
    for x, y in ((2.9, -2.35), (-2.95, 1.75), (-3.1, -2.6)):
        m.merge(jewel(.42).transform(xf(o=(x, y, .98))))
    # balance cock: from the center toward 2 o'clock, mirror-polished chamfer
    a = math.radians(38); c, s = math.cos(a), math.sin(a)
    ol = np.vstack([arc(0, 0, .95, 90, 270, 15), [(2.0, -.62)], [(3.3, -1.25), (5.0, -1.45), (5.0, 1.45), (3.3, 1.25), (2.0, .62)]])
    b = prism('cock', ol, [0] * 15 + [.8, .5, 0, 0, .5, .8], 1.50, 1.18, dict(top='stripes', side='polish', cham='polish', bot='dark'), cham=.13, cham_bot=.03, fil=.02, steps=5, brush='x')
    b.merge(jewel(.50).transform(xf(o=(0, 0, 1.50)))); b.merge(screw(.48, 'blue').transform(rotz(.7, (3.65, .05, 1.50))))
    m.merge(b.transform(rotz(a)))
    m.merge(screw(.36, 'blue').transform(rotz(1.1, (-1.1, -3.45, .36)))); m.merge(screw(.36, 'blue').transform(rotz(.2, (.2, 3.5, .36))))
    return m.transform(xf(o=(*SUB, 0)))


def jewel(r):
    m = lathe('ch', [(r, -.05), (r, .05), (r * .86, .09), (r * .74, .03)], 'gold', [0, .02, .02, 0], 32, steps=2)
    return m.merge(lathe('j', [(r * .74, .02), (r * .70, .06), (r * .22, .02), (r * .16, -.03), (0, -.03)], ['ruby', 'ruby', 'ruby', 'dark'], [0, .02, .02, 0, 0], 28, steps=2))


def screw(r, mat, slot=.22, h=.14):
    """Screw with a real slot."""
    ol = arc(0, 0, r, 0, 360, 33)[:-1]; w = r * slot
    q = rect(-r * .93, -w / 2, r * .93, w / 2)
    return prism('screw', ol, 0, h, -.02, dict(top=mat, side=mat, cham=mat), cham=r * .12, cham_bot=0, fil=.01, steps=2, glyphs=[q], gdepth=h * .7, gmat='dark')


def balance():
    """Balance wheel with hairspring — a separate part: it swings in the game. Center — origin."""
    m = Mesh('balance'); R = 3.1
    m.merge(lathe('rim', [(R - .38, .78), (R, .78), (R, 1.06), (R - .38, 1.06)], 'gold', .03, 96, closed=True, steps=2))
    for i in range(3):
        a = 2 * math.pi * i / 3 + .4
        m.merge(prism('sp', [(.25, -.17), (R - .36, -.10), (R - .36, .10), (.25, .17)], 0, 1.0, .86, dict(top='gold', side='gold', cham='gold', bot='gold'), cham=.03, cham_bot=0, fil=.01).transform(rotz(a)))
    for i in range(14):
        a = 2 * math.pi * i / 14
        s = lathe('w', [(.13, -.05), (.13, .22), (.17, .22), (.17, .36), (.12, .40), (0, .40)], 'gold', 0, 12, steps=2)
        m.merge(s.transform(xf((0, 0, 1), (0, 1, 0), (-1, 0, 0))).transform(xf((-1, 0, 0), (0, -1, 0), (0, 0, 1))).transform(xf(o=(R - .02, 0, .92))).transform(rotz(a)))
    m.merge(lathe('staff', [(.30, .6), (.30, 1.05), (.14, 1.12), (.09, 1.45)], 'polish', 0, 24))
    t = np.linspace(0, 1, 520); f = t * 11 * 2 * math.pi; r = .34 + 1.45 * t
    c, s = np.cos(f), np.sin(f); X, N, UV = [], [], []
    for dr, z in ((-.018, .60), (-.018, .74), (.018, .74), (.018, .60)):     # hairspring — a ribbon on edge
        X.append(np.column_stack([(r + dr) * c, (r + dr) * s, np.full_like(c, z)]))
    X = np.array(X)
    for a, b, n in ((0, 1, (-1, 0)), (1, 2, (0, 1)), (2, 3, (1, 0))):
        nn = np.column_stack([c * n[0], s * n[0], np.full_like(c, n[1])]); m.grid(X[[a, b]], np.array([nn, nn]), X[[a, b]][..., :2] / T, ['blue'])
    return m


def text(body, size, loc, mats, mat='print', depth=.008, spacing=1.12, rot=0):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.space_character = spacing; cu.extrude = depth; cu.resolution_u = 6
    f = os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles', 'fonts', 'Inter.woff2')
    cu.font = bpy.data.fonts.load(f, check_existing=True)
    ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    o = bpy.data.objects.new('text_' + body.split()[0].lower(), me); me.materials.clear(); me.materials.append(mats[mat])
    if not me.uv_layers: me.uv_layers.new(name='UVMap')
    else: me.uv_layers[0].name = 'UVMap'
    o.location = loc; o.rotation_euler[2] = rot
    bpy.context.scene.collection.objects.link(o)
    return o


def crown():
    nt = 34
    def wave(th, s):
        return .30 * (np.abs(np.sin(th * nt / 2)) ** .6 - 1) if s == 4 else 0 * th
    prof = [(2.1, -1.2), (2.1, .25), (2.75, .25), (3.0, .5), (3.25, .62), (3.25, 3.1), (2.95, 3.45), (2.35, 3.62), (2.2, 3.5), (0, 3.62)]
    m = lathe('crown', prof, ['polish', 'polish', 'polish', 'polish', 'polish', 'polish', 'polish', 'polish', 'brushed'],
              [0, .05, .1, .05, .12, .12, .12, .06, .06, 0], nt * 14, wave=wave)
    for dx, s in ((-.5, .8), (.42, .58)):
        tri = np.array([(-1.0, -.7), (1.0, -.7), (0, 1.0)]) * s
        m.merge(prism('e', tri, .05, .16, 0, dict(top='polish', side='polish', cham='polish'), cham=.08, cham_bot=0, fil=.02, steps=3)
                .transform(xf(o=(dx, 0, 3.58))))
    # crown axis — along +X, emblem — "top" toward 12 o'clock
    return m.transform(xf((0, 1, 0), (0, 0, 1), (1, 0, 0), (19.9, 0, -.35)))


# ───────────── bracelet
def piece(x0, x1, y0, y1, h, mat, cham=.35, r=.9, crown=0., name='link'):
    """Link: profile in the (y, z) plane, extruded along X. Center — origin."""
    n = 9
    top = np.column_stack([np.linspace(y1, y0, n), h / 2 - crown * np.linspace(-1, 1, n) ** 2])
    bot = np.array([(y0, -h / 2), (y1, -h / 2)])
    ol = np.vstack([top, bot]); rad = [r] + [0] * (n - 2) + [r] + [r * .9, r * .9]
    m = prism(name, ol, rad, x1, x0, dict(top=mat['side'], side=mat['top'], cham=mat['cham'], bot=mat['side']),
              cham=cham, fil=.05, steps=6, brush='x')
    return m.transform(xf((0, 1, 0), (0, 0, 1), (1, 0, 0)))


BR = dict(top='brushed', side='brushed', cham='polish'); PO = dict(top='polish', side='polish', cham='polish')
PITCH = 6.3; HL = 2.9


def width(i):
    return 19.6 - 3.4 * min(1, i / 8)


def bracelet(sgn, n, flat_pose=True):
    """Half of the bracelet. The path runs from the lugs down to the table and on along the table."""
    m = Mesh('bracelet_12' if sgn > 0 else 'bracelet_6')
    zt = TABLE + HL / 2 + .02
    z0 = -2.15
    ys = np.linspace(0, 160, 3201)
    z = zt + (z0 - zt) * np.exp(-ys / 3.6)
    L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ys), np.diff(z)))])
    Y0 = 25.6
    def frame(s):
        y, zz = np.interp(s, L, ys), np.interp(s, L, z)
        y2, z2 = np.interp(s + PITCH * .45, L, ys), np.interp(s + PITCH * .45, L, z)
        y1, z1 = np.interp(max(0, s - PITCH * .45), L, ys), np.interp(max(0, s - PITCH * .45), L, z)
        d = nrm([y2 - y1, z2 - z1]); c = np.array([(y1 + y2) / 2, (z1 + z2) / 2])
        return xf((1, 0, 0), (0, d[0], d[1]), (0, -d[1], d[0]), (0, Y0 + c[0], c[1]))
    g = .07
    for i in range(n):
        w = width(i); cw = w * .43
        s = PITCH * (i + .5)
        F = frame(s)
        for x0, x1 in ((-w / 2, -cw / 2 - g), (cw / 2 + g, w / 2)):
            m.merge(piece(x0, x1, -PITCH / 2 + g, PITCH / 2 - g, HL, BR, cham=.32, r=.62).transform(F))
        for sx in (1, -1):
            k = screw(.62, 'polish', .26, .05).transform(rotz(i * 2.4 + sx)).transform(xf((0, sx, 0), (0, 0, 1), (sx, 0, 0), (sx * (w / 2 + .0), 0, 0)))
            m.merge(k.transform(F))
        F2 = frame(s + PITCH / 2)
        m.merge(piece(-cw / 2, cw / 2, -PITCH / 2 + g, PITCH / 2 - g, HL + .12, PO, cham=.34, r=.80, crown=.30).transform(F2))
    # end link: hugs the case between the lugs
    w = 19.96; cw = 19.6 * .43
    top = lambda x, y: np.where(np.asarray(y) < 25, LUG_TOP(y), LUG_TOP(25.) - .42 * (np.asarray(y) - 25)) - .22 - .0045 * np.asarray(x) ** 2 * (np.abs(x) < cw / 2 + .01)
    bot = lambda x, y: np.full_like(np.asarray(y, float), -3.2) - .1 * np.clip(y - 20, 0, None)
    def arcpts(xa, xb, R=20.12):
        x = np.linspace(xa, xb, 9); return np.column_stack([x, np.sqrt(R * R - x * x)])
    for xa, xb, ye, mt, mm in ((-w / 2, -cw / 2 - g, Y0 - g, 'brushed', BR), (cw / 2 + g, w / 2, Y0 - g, 'brushed', BR),
                               (-cw / 2, cw / 2, Y0 + PITCH / 2 - g, 'polish', PO)):
        a = arcpts(xa, xb)
        ol = np.vstack([a, [(xb, ye), (xa, ye)]])
        k = .9 if mt == 'brushed' else .8
        m.merge(prism('end', ol, [.2] + [0] * (len(a) - 2) + [.2, .3, .3], top, bot,
                      dict(top=mt, side=mt, cham='polish', bot='brushed'), cham=.24, cham_bot=.1, fil=.05, steps=4, grid=.9))
    sEnd = PITCH * n
    if sgn > 0:   # clasp: cover with chamfers
        w = width(n) + .9; l = 31
        F = frame(sEnd + l / 2 + PITCH / 2 + .12)
        F = xf((1, 0, 0), (0, 1, 0), (0, 0, 1), (0, F[1, 3], TABLE + 2.0))
        ol = [(-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2)]
        m.merge(prism('clasp', ol, 1.3, lambda x, y: 2.15 - .0022 * np.asarray(y) ** 2 - .004 * np.asarray(x) ** 2, -1.9,
                      dict(top='brushed', side='brushed', cham='polish', bot='brushed'), cham=.55, cham_bot=.2, fil=.06, grid=1.3,
                      glyphs=[-l + (0, -6.2) for l in text_loops('zloyrobot', 2.75, 1.08, .012)] + [rect(-5.6, 9.2, 5.6, 9.42), rect(-5.6, -11.9, 5.6, -11.68)], gdepth=.22, gmat='engrave').transform(F))
        for sx in (1, -1):                        # clasp buttons
            p = prism('btn', [(-2.6, -.85), (2.6, -.85), (2.6, .85), (-2.6, .85)], .5, .75, 0, dict(top='brushed', side='polish', cham='polish'), cham=.2, cham_bot=0, fil=.04, steps=4, brush='x')
            m.merge(p.transform(xf((0, sx, 0), (0, 0, 1), (sx, 0, 0), (sx * w / 2, 3.0, .15))).transform(F))
        for dx, s in ((-1.3, 2.0), (1.15, 1.45)):
            tri = np.array([(1.0, 0), (-1.0, 0), (0, -1.75)]) * s
            m.merge(prism('e', tri, .08, 2.42, 1.9, dict(top='polish', side='polish', cham='polish'), cham=.22, cham_bot=0, fil=.03, steps=3)
                    .transform(xf(o=(-dx, 3.4, 0))).transform(F))
    else:
        # the last link covers the half-link of the center row
        w = width(n); cw = w * .43
        for x0, x1 in ((-w / 2, -cw / 2 - g), (cw / 2 + g, w / 2)):
            m.merge(piece(x0, x1, -PITCH / 2 + g, PITCH / 2 - g, HL, BR, cham=.32, r=.62).transform(frame(sEnd + PITCH / 2)))
    if sgn < 0:
        m.transform(rotz(math.pi))
    return m


ATLAS = 4096


def build():
    mats = materials()
    outer = [f() for f in (case, bezel, crown)] + [bracelet(1, 9), bracelet(-1, 11)]
    print('ATLAS %.1f px/mm' % pack(outer, ATLAS))
    cr = crystal()
    cr.atlas = np.concatenate(cr.P)[:, :2] / 34 + .5      # crystal — top view, its own map
    mk = markers()
    for t, z, y in (('zloyrobot', 1.34, 5.25), ('automatic', .78, 3.95)):
        mk.merge(flat_text(t, z, 'print', 2.012, 1.06, .008).transform(xf(o=(0, y, 0))))
    hd, hr, mn, sec, turn = hands()
    obs = [m.build(mats) for m in outer + [cr, dial(), mk, hd, movement(), hr, mn, sec]]
    for o, a in zip(obs[-3:], turn): o.rotation_euler[2] = a
    b = balance().build(mats); b.location = (*SUB, 0); obs.append(b)
    return mats, {o.name: o for o in obs}
