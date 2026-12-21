"""The second watch: a vintage chronograph, mm, axes as in watch.py (+Y — 12 o'clock, +X — crown, +Z — up). It rusts: rust is its own dirt layer (dirt.py).
The same case as the diver (watch.py), with two pushers next to the crown, a smooth bezel with an engraved tachymeter scale, and a busier dial: blue sunburst,
three sunken silver subdials with circular graining (small seconds at 9, a 30-minute counter at 3, a 12-hour counter at 6), a moon phase under 12, a date at 4:30,
a railroad minute track in fifths of a second, applied batons and an applied 12. On a navy leather rally strap: three big round holes by the case on each half with the red lining showing, and on the 6 o'clock half a row of small holes for the tongue, through to the mat,
cream stitching along the edges, a keeper and a steel tang buckle on the 12 o'clock half. The strap lies along the diver bracelet's path and is as wide —
so the watch's shadow on the mat, baked into the workshop's light (bake.py), fits both. Leather doesn't rust (dirt.py: the face attribute bare).
Its parts keep the diver's names (case, bezel, crown, bracelet_*, crystal, hour, minute, seconds): the page and dirt.py look for them. seconds is the small seconds hand at 9,
its origin at the subdial's center; there is no balance window."""
import math
import numpy as np
import bpy
from geo import *
import watch
from watch import material, case, crystal, crown as diver_crown, baton, flat, hand, ATLAS, TABLE

SR = 3.85                                                   # subdial radius
SUBS = dict(sec=(-7.4, 0.), min=(7.4, 0.), hr=(0., -7.4))
SUB_Z = 1.84                                                # the subdials' floor: sunk .16 below the dial
MOON = (0., 5.0, 3.0)                                       # moon phase: a half-disc window, its flat side down — center and radius
DATE = (7.85, -7.85, 1.9, 1.45)                             # the date at 4:30: window center and size
DAY = '16'


def materials():
    m = watch.materials()
    m.update({
        'subdial': material('dial_azurage', (.70, .695, .68), .85, .30, aniso=.6, Coat_Weight=.4, Coat_Roughness=.06),
        'ink': material('print_black', (.018, .018, .02), 0, .5),
        'red': material('chrono_red', (.62, .045, .03), .2, .32),
        'enamel': material('moon_enamel', (.008, .022, .085), .1, .22, Coat_Weight=1, Coat_Roughness=.03),
        'datewheel': material('date_wheel', (.80, .79, .76), 0, .5),
        'leather': material('leather_strap', (.012, .022, .065), 0, .48, nmap='leather_n', nstr=.9, spec=.42),
        'edge': material('leather_edge', (.075, .035, .016), 0, .34),         # painted edges
        'lining': material('leather_lining', (.50, .035, .028), 0, .80),
        'stitch': material('stitch', (.80, .72, .55), 0, .70),
    })
    # the dial — blue: the same sunburst material as the diver's (the page sets its tangents along the radius by the name dial_sunburst), its own color
    for k, c in (('dial', (.006, .030, .135)), ('rehaut', (.004, .016, .065))):
        m[k].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*c, 1)
    for im in bpy.data.images:                          # the workshop's leather map is 4096 px for a 104 mm tile: on the strap 1024 is enough (a smaller watch.glb)
        if im.name.startswith('leather_n') and im.size[0] > 1024: im.scale(1024, 1024)
    return m


# ───────────── outside: pushers and the tachymeter bezel
def pushers():
    """Two round pushers on the case flank, at 2 and 4 o'clock, where the lugs begin. On the case's outline (the same Bézier curve as case() in watch.py)."""
    p0, p1, p2 = np.array([20 * math.cos(math.radians(17)), 20 * math.sin(math.radians(17))]), np.array([16.5, 14.45]), np.array([14.1, 24.2])
    t = .15; at = (1 - t) ** 2 * p0 + 2 * t * (1 - t) * p1 + t ** 2 * p2; d = 2 * (1 - t) * (p1 - p0) + 2 * t * (p2 - p1)
    n = nrm([d[1], -d[0]])                                  # outward, square to the flank
    prof = [(.78, -1.4), (.78, 1.55), (1.32, 1.75), (1.32, 3.35), (1.12, 3.62), (0, 3.66)]
    out = []
    for sy, name in ((1, 'crown_start'), (-1, 'crown_reset')):      # each a mesh of its own: the page presses them (hands.js; their places are there too, PUSH)
        p = lathe(name, prof, ['polish', 'polish', 'polish', 'polish', 'brushed'], [0, .05, .08, .10, .06, 0], 96)
        x, z = np.array([-n[1] * sy, n[0], 0.]), np.array([n[0], n[1] * sy, 0.])
        out.append(p.transform(xf(x, (0, 0, 1), z, (at[0], at[1] * sy, -.35))))
    return out


crown = diver_crown
METAL = ('case', 'bezel', 'crown', 'crown_start', 'crown_reset', 'bracelet_12', 'bracelet_6')      # dirt.py: the parts that carry dirt


def bezel():
    """Smooth polished bezel; on its sloping face — a tachymeter scale (km/h for a timed kilometre: 3600 / seconds), engraved, the tops of the numbers outward."""
    prof = [(18.9, 2.9), (19.0, 3.12), (19.75, 3.16), (19.75, 4.42), (19.45, 4.62), (19.3, 4.64), (19.12, 4.80)]
    m = lathe('bezel', prof, 'polish', [0, .04, .10, .10, .08, .05, 0], 512, steps=4)
    m.merge(lathe('lip', [(17.02, 5.50), (16.75, 5.40), (16.68, 4.2), (16.68, 2.0)], 'polish', [0, .06, .05, 0], 256))
    a, b = np.array([19.12, 4.80]), np.array([17.02, 5.50]); w = float(np.linalg.norm(b - a)); R = 18.1
    n2 = nrm([b[1] - a[1], a[0] - b[0]])
    L = 2 * math.pi * R; half = L / 2
    s_of = lambda sec: (half - sec * L / 60) % L          # along the slope, from 6 o'clock counterclockwise, as the diver's bezel; sec — seconds from 12, clockwise
    B = 6.95; sh = (-s_of(B)) % L                          # the UV map starts at 6.95 s and 36.95 s, where nothing is engraved
    g = []
    def put(loops, sec, dy):
        s = (s_of(sec) + sh) % L
        g.extend([-l + (s, dy) for l in loops])            # turned 180°: tops outward
    ticks = [v for v in range(200, 501, 20)] + [v for v in range(100, 200, 5)] + [v for v in range(60, 100, 2)]
    big = (500, 400, 300, 250, 200, 175, 150, 125, 110, 100, 90, 80, 70, 60)
    for v in ticks:
        sec = 3600 / v; c = (s_of(sec) + sh) % L; k = v in big or v % 50 == 0
        g.append(rect(c - (.07 if k else .045), .14, c + (.07 if k else .045), .14 + (.62 if k else .40)))
    for v in big:
        put(text_loops(str(v), .82, 1.02, .014), 3600 / v, 1.38)
    put(text_loops('TACHYMETER', .62, 1.18, .01), 3.6, 1.1)
    def surf(q):
        q = np.column_stack([q[:, 0] - sh, q[:, 1]])
        f = q[:, 0] / R - math.pi / 2; c = a + (b - a) * (q[:, 1:2] / w)
        return (np.column_stack([c[:, 0] * np.cos(f), c[:, 0] * np.sin(f), c[:, 1]]),
                np.column_stack([n2[0] * np.cos(f), n2[0] * np.sin(f), np.full(len(f), n2[1])]))
    for x0 in (0, half):
        sel = [l for l in g if x0 + .02 < l[:, 0].min() and l[:, 0].max() < x0 + half - .02]
        carve(m, rect(x0, 0, x0 + half, w, .28), [], sel, surf, .12, 'polish', 'polish', 'engrave', 0, lambda q: q / T)
    return m


# ───────────── the dial
def wall(loop, z0, z1, mat, name='wall'):
    """The side of a hole cut in the dial (loop — counterclockwise), facing into the hole."""
    q, nn, _ = path(loop, 0, True, smooth_deg=30); q = np.vstack([q, q[:1]]); nn = np.vstack([nn, nn[:1]])
    X = np.array([np.column_stack([q, np.full(len(q), z)]) for z in (z1, z0)])
    m = Mesh(name); m.grid(X, np.tile(np.column_stack([-nn, np.zeros(len(nn))]), (2, 1, 1)), X[..., :2] / T, [mat]); return m


def ring(r, w, z, mat, seg=160, name='ring'):
    """A printed circle: a flat annulus at height z."""
    return lathe(name, [(r + w / 2, z), (r - w / 2, z)], mat, 0, seg)


def at(m, c):
    return m.transform(xf(o=(c[0], c[1], 0)))


def numeral(body, size, mat, z, c, a=0., bold=.0):
    """Printed text centred at c; a — turn, clockwise (0 — upright)."""
    return flat_text(body, size, mat, z, 1.04, bold).transform(rotz(-a)).transform(xf(o=(c[0], c[1], 0)))


def moon_window():
    x, y, r = MOON
    return np.vstack([arc(x, y, r, 0, 180, 41), [(x - r * .6, y), (x + r * .6, y)]])


def date_window():
    x, y, w, h = DATE
    return rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def dial():
    m = Mesh('dial')
    holes = [arc(*c, SR, 0, 360, 121)[:-1] for c in SUBS.values()] + [moon_window(), date_window(), arc(0, 0, .5, 0, 360, 25)[:-1]]
    vo, fo = triangulate(arc(0, 0, 15.75, 0, 360, 361)[:-1], holes, .7)
    ang = np.arctan2(vo[:, 1], vo[:, 0]); rr = np.linalg.norm(vo, axis=1); P, UV = [], []
    for f in fo:                                            # sunburst: UV in polar coordinates, each face with its own vertices — no seam across 360° (as watch.dial)
        a = ang[f].copy(); a[a < a.max() - math.pi] += 2 * math.pi
        P += [(*vo[k], 2.0) for k in f]; UV += [(rr[k] / T * .05, a[i] / (2 * math.pi) * 5) for i, k in enumerate(f)]
    m.add(P, np.tile([0, 0, 1.], (len(P), 1)), UV, np.arange(len(P)).reshape(-1, 3), 'dial')
    # subdials: a polished wall and a floor of fine concentric grooves (azurage)
    r = np.linspace(SR, 0, 24 * 6 + 1)
    prof = [(SR + .0, 2.0), (SR, SUB_Z)] + [(x, SUB_Z - .006 * (1 - math.cos(2 * math.pi * x / .16))) for x in r[1:]]
    for c in SUBS.values():
        m.merge(at(lathe('sub', prof, ['applied'] + ['subdial'] * (len(prof) - 2), 0, 120), c))
    # the moon: under its window a dark blue disc with stars and a gold moon, the window's sides polished
    m.merge(wall(moon_window(), 1.55, 2.0, 'applied')); m.merge(wall(date_window(), 1.6, 2.18, 'applied'))
    mx, my, mr = MOON
    m.merge(at(lathe('sky', [(6.3, 1.5), (0, 1.5)], 'enamel', 0, 96), (0, my - 2.8)))
    m.merge(at(lathe('moon', [(1.35, 1.5), (1.35, 1.54), (1.28, 1.57), (0, 1.57)], 'gold', [0, .02, .02, 0], 64), (mx - 1.05, my + 1.4)))
    rng = np.random.default_rng(5)
    for k in range(9):
        a = rng.uniform(0, math.pi); rr = rng.uniform(.6, mr - .3); s = rng.uniform(.16, .30)
        p = (mx + rr * math.cos(a), my + rr * math.sin(a))
        if math.dist(p, (mx - 1.05, my + 1.4)) < 1.6: continue
        star = np.array([(math.cos(i * math.pi / 4) * (s if i % 2 == 0 else s * .35), math.sin(i * math.pi / 4) * (s if i % 2 == 0 else s * .35)) for i in range(8)])
        m.merge(at(prism('star', star, 0, 1.53, 1.5, dict(top='gold', side='gold', cham='gold'), cham=0, steps=1), p))
    # the date: a wheel under the window with today's number, a polished frame around it
    x, y, w, h = DATE
    m.merge(at(lathe('wheel', [(2.2, 1.6), (0, 1.6)], 'datewheel', 0, 48), (x, y)))
    m.merge(numeral(DAY, .95, 'ink', 1.605, (x, y)))
    fr = prism('frame', rect(x - w / 2 - .22, y - h / 2 - .22, x + w / 2 + .22, y + h / 2 + .22), .12, 2.18, 2.0, dict(top='applied', side='applied', cham='applied'),
               cham=.05, fil=.01, steps=2, holes=[date_window()])
    m.merge(fr)
    # rehaut
    m.merge(lathe('rehaut', [(16.75, 4.5), (16.55, 4.5), (15.5, 2.1), (15.5, 1.9)], ['polish', 'rehaut', 'rehaut'], [0, .05, .05, 0], 256))
    return m


def prints():
    """What is printed on the dial and the subdials, and the applied batons and 12."""
    m = Mesh('markers'); Z = 2.0
    # railroad track: fifths of a second between two circles, seconds longer, five-second numerals inside
    m.merge(ring(14.38, .05, Z + .012, 'print')); m.merge(ring(15.05, .05, Z + .012, 'print'))
    for i in range(300):
        a = i * 2 * math.pi / 300
        m.merge(flat('t', .09, 1.05, Z, .012, 'print', 14.52, a) if i % 5 == 0 else flat('t', .04, .67, Z, .012, 'print', 14.715, a))
    for k in range(5, 60, 5):
        m.merge(numeral(str(k), .52, 'print', Z + .012, (13.42 * math.sin(k * math.pi / 30), 13.42 * math.cos(k * math.pi / 30)), k * math.pi / 30))
    # applied batons between the subdials and an applied 12
    for h in (1, 2, 4, 5, 7, 8, 10, 11):
        m.merge(baton(.82, 2.3, .42, 10.4, h * math.pi / 6, lume=False))
    for loop in text_loops('12', 2.3, 1.0, .03):
        area = .5 * np.sum(loop[:, 0] * np.roll(loop[:, 1], -1) - np.roll(loop[:, 0], -1) * loop[:, 1])
        m.merge(prism('n12', (loop if area > 0 else loop[::-1]) + (0, 12.45), 0, Z + .40, Z, dict(top='applied', side='applied', cham='applied'), cham=.07, cham_bot=0, fil=.01, steps=2))
    m.merge(numeral('zloyrobot', 1.25, 'print', Z + .012, (0, 9.55)))
    m.merge(numeral('chronograph', .62, 'print', Z + .012, (0, -12.55), bold=.01))
    # subdials: a circle at the edge, ticks and numerals, black on the silver grained floor
    z = SUB_Z + .004
    def scale(c, n, every, nums, rn):
        s = Mesh('sub'); s.merge(ring(SR - .18, .045, z, 'ink', 96))
        for i in range(n):
            a = i * 2 * math.pi / n; big = i % every == 0
            s.merge(flat('t', .09 if big else .045, .62 if big else .36, z - .012, .012, 'ink', SR - .52 if big else SR - .41, a))
        for v, k in nums:
            a = k * 2 * math.pi / n; s.merge(numeral(v, .62, 'ink', z, (rn * math.sin(a), rn * math.cos(a))))
        return at(s, c)
    m.merge(scale(SUBS['sec'], 60, 5, [('60', 0), ('20', 20), ('40', 40)], SR - 1.35))
    m.merge(scale(SUBS['min'], 30, 5, [('30', 0), ('10', 10), ('20', 20)], SR - 1.35))
    m.merge(scale(SUBS['hr'], 12, 3, [('12', 0), ('3', 3), ('6', 6), ('9', 9)], SR - 1.3))
    return m


# ───────────── the strap
H = 2.9                     # leather thickness
Y0 = 25.6                   # where the diver's bracelet leaves the lugs: the strap's path is measured from here, s — mm along it
S12, S6 = 64., 77.          # the 12 o'clock half ends at its fold around the buckle bar, the 6 o'clock half — at the tip
LEATHER = dict(top='leather', side='edge', cham='leather', bot='lining')


def course():
    """The strap's center line: out of the lugs level, then down to the table. → s, y, z and the tangent (dy, dz) — arrays along s from 0."""
    zt, z0, a = TABLE + H / 2 + .02, -1.25, 3.4
    y = np.linspace(0, 160, 3201); z = zt + (z0 - zt) * (1 + y / a) * np.exp(-y / a)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(z)))])
    return s, y, z, np.gradient(y, s), np.gradient(z, s)


def bend(m):
    """A strap built flat (x across, y — s along, z — out of the top) → onto the course; before s = 0 — straight on, between the lugs."""
    s0, y0, z0, ty0, tz0 = course()
    for i, (P, N) in enumerate(zip(m.P, m.N)):
        s, h = P[:, 1], P[:, 2]
        y = np.where(s >= 0, np.interp(s, s0, y0), s * ty0[0]); zc = np.where(s >= 0, np.interp(s, s0, z0), z0[0] + s * tz0[0])
        ty, tz = np.interp(s, s0, ty0), np.interp(s, s0, tz0)
        m.P[i] = np.column_stack([P[:, 0], Y0 + y - h * tz, zc + h * ty])
        m.N[i] = nrm(np.column_stack([N[:, 0], N[:, 1] * ty - N[:, 2] * tz, N[:, 1] * tz + N[:, 2] * ty]))
    return m


def on_course(s, h=0.):
    """A point s along the strap, h over its center line."""
    s0, y0, z0, ty, tz = course()
    return np.array([Y0 + np.interp(s, s0, y0) - h * np.interp(s, s0, tz), np.interp(s, s0, z0) + h * np.interp(s, s0, ty)])


def width(s):
    return 19.8 - 3.8 * np.clip((s - 2) / 48, 0, 1)


def top(x, y):
    return H / 2 - .0028 * np.asarray(x) ** 2        # a little domed


def strap(sgn):
    """Half of the strap: 12 o'clock (sgn > 0) — to the fold around the buckle, with a keeper; 6 o'clock — to a round tip."""
    s0 = -4.8; end = S12 if sgn > 0 else S6
    tip = 0 if sgn > 0 else 7.5                                 # the tip: a half-ellipse this long
    ss = np.arange(s0, end - tip, .8); ss = np.append(ss, end - tip)
    right = [(width(v) / 2, v) for v in ss]
    if tip:
        w = width(end) / 2; a = np.linspace(0, math.pi, 25)[1:-1]
        right += [(w * math.cos(t), end - tip + tip * math.sin(t)) for t in a]
    left = [(-x, y) for x, y in reversed([(width(v) / 2, v) for v in ss])]
    ol = np.array(right + left)
    r = np.zeros(len(ol)); r[0] = r[-1] = .5                    # rounded corners at the lugs, and at the fold
    if not tip: r[len(right) - 1] = r[len(right)] = .5
    holes = [arc(0, v, 2.6, 0, 360, 41)[:-1] for v in (5.5, 13., 20.5)]       # rally, the classic: three big holes by the case, the lining shows
    # the tongue's holes on the 6 o'clock half — a row of small ones towards the tip, through both layers: the mat shows
    through = [] if sgn > 0 else [arc(0, v, 1.1, 0, 360, 25)[:-1] for v in np.arange(37., end - tip - 2, 5.5)]
    m = prism('strap', ol, r, top, -H / 2, LEATHER, cham=.42, fil=.12, cham_bot=.3, steps=4, grid=1.1, holes=through, glyphs=holes, gdepth=H * .78, gmat='lining')
    for h in through: m.merge(wall(h, -H / 2, top(0, 0), 'edge', 'punch'))
    # stitching along the edges (and across, where the 12 o'clock half is sewn around the bar)
    k = .95; side = [(width(v) / 2 - k, v) for v in np.arange(s0 + 1.6, end - tip - (4 if sgn > 0 else 0), .5)]
    if tip:
        w = width(end) / 2 - k; across = [(w * math.cos(t), end - tip + (tip - k) * math.sin(t)) for t in np.linspace(0, math.pi, 31)[1:-1]]
    else:
        e = end - 4; across = [(x, e) for x in np.linspace(width(e) / 2 - k, -(width(e) / 2 - k), 17)[1:-1]]
    line = np.array(side + across + [(-x, y) for x, y in reversed(side)])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    at_ = lambda a: np.array([np.interp(a, L, line[:, 0]), np.interp(a, L, line[:, 1])])
    for a in np.arange(.3, L[-1] - 1.2, 1.75):                  # dashes 1.15 mm, a hair over the leather
        p0, p1 = at_(a), at_(a + 1.15); d = nrm(p1 - p0) * .17; n = np.array([-d[1], d[0]])
        q = np.array([p0 - n, p1 - n, p1 + n, p0 + n]); z = top(q[:, 0], 0) + .05
        m.add(np.column_stack([q, z]), np.tile([0, 0, 1.], (4, 1)), q / T, [(0, 1, 2), (0, 2, 3)], 'stitch')
    if sgn > 0:
        # the fold: the leather wraps around the buckle bar
        w = width(end) / 2 - .3
        m.merge(tube([(x, end, 0) for x in np.linspace(-w, w, 24)], H / 2, 'leather', seg=20, name='fold'))
        # the keeper: a leather loop around the strap
        sk = end - 13; w = width(sk) + .1
        ko = rect(-w / 2 - .6, -H / 2 - .5, w / 2 + .6, H / 2 + .5); ki = rect(-w / 2, -H / 2 - .05, w / 2, H / 2 + .05)
        kp = prism('keeper', ko, .9, 2.3, -2.3, dict(top='edge', side='leather', cham='leather', bot='edge'), cham=.25, fil=.08, steps=3, holes=[ki[::-1]])
        m.merge(kp.transform(xf((1, 0, 0), (0, 0, 1), (0, -1, 0), (0, sk, 0))))
    for i in range(len(m.UV)): m.UV[i] = m.UV[i] * (T / 52)           # the leather map's tile — 52 mm on the strap (on the mat — 104)
    return bend(m)


def buckle():
    """Steel tang buckle at the end of the 12 o'clock half: the bar goes through the strap's fold, the frame lies on the table, the tongue over the frame."""
    m = Mesh('buckle')
    yb, zb = on_course(S12); w = width(S12) / 2 + 1.7; l = 15.5; r = .8; zf = TABLE + r
    c = []
    for cx, cy, R, a0, a1 in ((w - 1.2, yb, 1.2, -90, 0), (w - 3.6, yb + l, 3.6, 0, 90), (-w + 3.6, yb + l, 3.6, 90, 180), (-w + 1.2, yb, 1.2, 180, 270)):
        c += [(cx + R * math.cos(math.radians(t)), cy + R * math.sin(math.radians(t))) for t in np.linspace(a0, a1, 10)[:-1]]
    c = np.array(c); zz = zb + (zf - zb) * np.clip((c[:, 1] - yb) / l, 0, 1) ** .7
    m.merge(tube(np.column_stack([c, zz]), r, 'polish', seg=18, closed=True, name='frame'))
    k = np.array([(yb, zb), (yb + 3, zb + .5), (yb + l - 1.2, zf + r + .62), (yb + l + .4, zf + r + .5), (yb + l + 1.4, zf + .15)])
    u = np.linspace(0, 4, 33)
    m.merge(tube(np.column_stack([np.zeros(len(u)), np.interp(u, range(5), k[:, 0]), np.interp(u, range(5), k[:, 1])]), .55, 'polish', seg=14, name='tongue'))
    return m


def half(sgn):
    m = Mesh('bracelet_12' if sgn > 0 else 'bracelet_6')
    m.merge(strap(sgn))
    if sgn > 0: m.merge(buckle())
    else: m.transform(rotz(math.pi))
    return m


# ───────────── hands
def sub_hand(name, z=2.12):
    """A subdial hand: a polished lance, pointing at 12, centre — origin."""
    return hand(3.25, .85, .62, False, z, 0, name)


def hands(h=10, mi=9, s=22):
    """→ (the pin; the chronograph's seconds hand and its two counters' hands, each its own object pointing at 12: the page runs them (hands.js); hour, minute, small seconds; their turns about Z).
    The chronograph is stopped at zero."""
    m = Mesh('hands')
    hr = hand(8.0, 1.5, 1.6, False, 2.95, 0, 'hour')
    mn = hand(12.9, 1.8, 1.35, False, 3.40, 0, 'minute')
    m.merge(lathe('pin', [(.5, 1.9), (.5, 3.66)], 'applied', 0, 48))
    ol = [(-.15, -3.9), (.15, -3.9), (.10, 0), (.03, 14.6), (-.03, 14.6), (-.10, 0)]
    R = dict(top='red', side='red', cham='red')
    c = Mesh('chrono'); c.merge(prism('s', ol, .02, .09, 0, R, cham=.025, cham_bot=0, fil=.006, steps=2))
    c.merge(lathe('cw', [(.70, 0), (.70, .07), (.62, .10), (.30, .10), (.26, .06), (.26, 0)], 'red', 0, 40).transform(xf(o=(0, -3.5, 0))))
    c.merge(lathe('hub', [(.52, 0), (.52, .16), (.42, .24), (.2, .25), (0, .27)], 'applied', [0, .03, .04, 0, 0], 48))
    sec = sub_hand('seconds')
    return m, [c.transform(xf(o=(0, 0, 3.78))), sub_hand('sub_min'), sub_hand('sub_hr')], hr, mn, sec, (-(h + mi / 60) * math.pi / 6, -mi * math.pi / 30, -s * math.pi / 30)


def build():
    mats = materials()
    outer = [case(('zloyrobot', 'chronograph  ·  50 m')), bezel(), crown(), *pushers(), half(1), half(-1)]      # the pushers right after the crown: this order sets where the dirt's UV map packs them
    print('ATLAS %.1f px/mm' % pack(outer, ATLAS))
    cr = crystal()
    cr.atlas = np.concatenate(cr.P)[:, :2] / 34 + .5
    hd, stop, hr, mn, sec, turn = hands()
    obs = [x.build(mats) for x in outer + [cr, dial(), prints(), hd, *stop, hr, mn, sec]]
    for o, a in zip(obs[-3:], turn): o.rotation_euler[2] = a
    obs[-1].location = (*SUBS['sec'], 0)
    for o, k in zip(obs[-5:-3], ('min', 'hr')): o.location = (*SUBS[k], 0)
    return mats, {o.name: o for o in obs}
