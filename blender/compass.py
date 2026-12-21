"""The third thing to clean: an antique brass pocket compass, mm, axes as in watch.py (+Y — north on its card, +X — the pendant, +Z — up). It lies on the mat with its lid open.
After Victorian pocket compasses in museum photos: a turned brass case with a band of engraved vine, a push-button catch at the front, a knurled bezel holding a domed glass;
a printed paper card, yellowed and foxed, with a 32-point rose, a fleur-de-lis for north, a chequered degree ring and the points' names; a blued needle with an arrowhead,
a ring round the pivot and a feathered tail, under a brass cap; the lever that lifts the needle off its pivot when the lid shuts. The lid and the bezel with the glass are hinged
at the back (+Y) on one pin, five knuckles: the lid's three, the bezel's two. The bezel is built shut, the page opens it onto the open lid (door.js: the catch at the front). The lid lies open all the
way back, level with the glass, its inside up: engraved with a border, a star, "zloyrobot" in a cartouche, a laurel and "true north"; its outside is
engine-turned in rays, its edge reeded. The oval bow hangs from the pendant at the side down onto the mat.
The lid, the case and the bow tarnish (dirt.py: tarnish()), verdigris and grime sit in the engraving, the knurling and the hinge; under the glass — round the well's wall,
the lever and the pivot, dust on the card. Its own baked light on the mat (bake.py near --watch compass): the lid's shadow.
Parts the page looks for: case, bezel, lid, bail (brass); well (the seat and the wall under the glass), dial (the card, the pivot post, the lever), needle — dirty too, reached with the
glass open; crystal (the glass); needle — its own object, its origin on the pivot,
set by its rotation to where it stuck (STUCK); when the compass is clean it swings free and settles on north (main.js)."""
import math
import numpy as np
import bpy
from geo import *
from watch import material, TABLE

ATLAS = 4096
METAL = ('case', 'bezel', 'lid', 'bail', 'well', 'dial', 'needle')       # what carries the dirt (dirt.py); the last three are under the glass
GLASS_R = 21.0                                 # the glass's radius: the grime ring at its edge (dirt.py)
STUCK = 2.35                                   # where the needle stuck, radians counterclockwise from north
HINGE = (24.3, 4.6)                            # the hinge of the lid and the bezel: y, z of its axis (along X); the page turns the bezel on it (door.js)
OPEN = -180.                                   # how far the lid is open, degrees about the hinge: flat, level with the glass, its inside up
BRASS = (.80, .60, .33)
SYMBOLS = 'NotoSansSymbols-VariableFont_wght.woff2'      # Blender's own font with the fleur-de-lis


def materials():
    return {
        'brass': material('brass_polished', BRASS, 1, rmap='polish_r', nmap='polish_n', nstr=.22),
        'satin': material('brass_satin', (.76, .58, .33), 1, rmap='brushed_r', nmap='brushed_n', nstr=.25, aniso=.4),
        'deep': material('brass_dark', (.30, .19, .09), 1, .50),                   # the floor of the engraving
        'card': material('compass_card', (.78, .71, .55), 0, .55, Coat_Weight=.3, Coat_Roughness=.12),      # old paper under glass, yellowed
        'fox': material('card_foxing', (.62, .49, .31), 0, .6),                     # brown age spots on the paper
        'ink': material('print_black', (.020, .018, .018), 0, .8, spec=.3),
        'red': material('rose_red', (.36, .028, .018), 0, .8, spec=.3),
        'ochre': material('rose_ochre', (.58, .40, .17), 0, .5),
        'blue': material('steel_blued', (.018, .042, .20), 1, .18),
        'steel': material('steel_polished', (.67, .655, .635), 1, rmap='polish_r', nmap='polish_n', nstr=.22),
        'glass': glass(),
    }


def glass():
    from watch import glass as g
    return g()


def rotx(a, o=(0, 0, 0)):
    c, s = math.cos(a), math.sin(a)
    M = xf((1, 0, 0), (0, c, s), (0, -s, c)); M[:3, 3] = np.asarray(o, float) - M[:3, :3] @ np.asarray(o, float); return M


def roty(a, o=(0, 0, 0)):
    c, s = math.cos(a), math.sin(a)
    M = xf((c, 0, -s), (0, 1, 0), (s, 0, c)); M[:3, 3] = np.asarray(o, float) - M[:3, :3] @ np.asarray(o, float); return M


def circle(r, n=None):
    return arc(0, 0, r, 0, 360, (n or max(48, int(r * 12))) + 1)[:-1]


def leaf(c, a, l, w):
    """An almond (a leaf) centred at c, pointing along the angle a, l long, w wide."""
    t = np.linspace(0, 2 * math.pi, 25)[:-1]; p = np.column_stack([np.cos(t) * l / 2, np.sin(t) * w / 2 * np.abs(np.cos(t)) ** .2 * (1 - .15 * np.cos(t))])
    return p @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + c


def line(pts, w):
    """A thin engraved line along a polyline: its outline."""
    pts = np.asarray(pts, float); d = np.gradient(pts, axis=0); n = nrm(np.column_stack([-d[:, 1], d[:, 0]])) * w / 2
    return np.vstack([pts + n, (pts - n)[::-1]])


# ───────────── the case
R = 23.6                                       # the band


def band():
    """The band: an engraved vine — a wavy stem with a leaf in each bend — between two lines, broken at the pendant (0°), the hinge (90°) and the catch (270°)."""
    m = Mesh('band'); L = 2 * math.pi * R; H = 3.6; z0 = -2.0; s = lambda deg: math.radians(deg) * R; P = 6.4; A = .42
    g = []
    for a0, a1 in ((9, 80), (100, 179.4), (180.6, 261), (279, 351)):
        for y0, y1 in ((.40, .60), (3.0, 3.2)): g.append(rect(s(a0), y0, s(a1), y1, .4))
        x = np.arange(s(a0) + .9, s(a1) - .9, .12); y = 1.8 + A * np.sin((x - s(a0)) * 2 * math.pi / P)
        g.append(line(np.column_stack([x, y]), .17))
        for k in range(int((x[-1] - x[0]) // (P / 2))):                    # a leaf in each bend, inside it, and a dot past it
            xc = s(a0) + P / 4 + k * P / 2; up = math.sin((xc - s(a0)) * 2 * math.pi / P) > 0
            if xc > x[-1] - .6: break
            g.append(leaf((xc, 1.8 + (A - .62 if up else -A + .62)), math.pi / 2 + (.5 if up else -.5), .95, .42))
            g.append(circle(.13, 10) + (xc + P / 4, 1.8 + (.95 if up else -.95)))
    def surf(q):
        f = q[:, 0] / R
        return np.column_stack([R * np.cos(f), R * np.sin(f), z0 + q[:, 1]]), np.column_stack([np.cos(f), np.sin(f), 0 * f])
    for x0 in (0, L / 2):
        sel = [l for l in g if x0 < l[:, 0].min() and l[:, 0].max() < x0 + L / 2]
        carve(m, rect(x0, 0, x0 + L / 2, H, .3), [], sel, surf, .12, 'brass', 'brass', 'deep', .7)
    return m


def case():
    m = lathe('case', [(0, -5.4), (19.5, -5.4), (21.8, -5.0), (23.1, -3.9), (23.6, -2.6), (23.6, -2.0)], 'brass', [0, 0, 1.0, .7, .4, 0], 360)
    m.merge(band())
    m.merge(lathe('top', [(23.6, 1.6), (23.6, 1.8), (23.2, 2.2)], 'brass', [0, .3, 0], 360))
    m.merge(lathe('bead', [(23.15, -4.0), (23.45, -3.6), (23.75, -3.1), (23.6, -2.6)], 'brass', [0, .2, .2, 0], 360))
    y, z = HINGE                                                           # the case's leaf of the hinge, under the bezel's
    m.merge(prism('leaf', [(-3.7, 22.6), (3.7, 22.6), (3.7, y), (-3.7, y)], .2, 2.1, 1.0, dict(top='brass', side='brass', cham='brass', bot='brass'), cham=.15, fil=.04, steps=3))
    btn = lathe('catch', [(1.6, 22.8), (1.6, 24.2), (1.25, 24.5), (1.25, 25.0), (.9, 25.35), (0, 25.4)], 'brass', [0, .1, .05, .1, .15, 0], 64)      # the push-button catch that pops the lid
    m.merge(btn.transform(xf((1, 0, 0), (0, 0, 1), (0, -1, 0), (0, 0, 2.9))))
    return m


def well():
    """Under the bezel: the seat it shuts on and the wall round the card. Seen only with the glass open."""
    return lathe('well', [(23.2, 2.2), (21.0, 2.2), (21.0, .1)], 'brass', [0, .08, 0], 360)


def knuckles(xs):
    """Knuckles of the hinge on its pin, from x0 to x1 each."""
    k = Mesh('k'); y, z = HINGE
    for x0, x1 in xs: k.merge(lathe('knuckle', [(0, x0), (1.3, x0), (1.48, x0 + .15), (1.48, x1 - .15), (1.3, x1), (0, x1)], 'brass', [0, .05, .05, .05, .05, 0], 48))
    return k.transform(xf((0, 1, 0), (0, 0, 1), (1, 0, 0), (0, y, z)))


def bezel():
    """Knurled (milled) bezel, its lip holding the glass, a fine bead on top; at the back two leaves up to its two knuckles of the hinge."""
    def wave(th, s): return .16 * (np.abs(np.sin(th * 90)) ** .6 - 1) if s == 2 else 0 * th
    y, z = HINGE; xs = ((-3.7, -1.25), (1.25, 3.7)); m = Mesh('bezel')
    for x0, x1 in xs: m.merge(prism('leaf', [(x0, 22.6), (x1, 22.6), (x1, y), (x0, y)], .2, z, 2.25, dict(top='brass', side='brass', cham='brass', bot='brass'), cham=.15, fil=.04, steps=3))
    return m.merge(knuckles(xs)).merge(lathe('ring', [(21.2, 2.2), (23.3, 2.2), (23.4, 2.35), (23.4, 3.85), (23.05, 4.45), (22.6, 4.62), (22.35, 4.82), (21.9, 4.75), (21.45, 4.62), (21.05, 4.05), (21.05, 3.35)],
                 'brass', [0, .05, .05, .05, .2, .05, .12, .12, .2, .08, 0], 1440, wave=wave))


def crystal():
    Rg = GLASS_R - .05; r2 = np.linspace(0, Rg, 14); r = np.linspace(Rg, 0, 26)[1:]
    bot = [(x, 3.4 + .25 * (1 - (x / Rg) ** 2)) for x in r2]
    top = [(Rg, 3.4), (Rg, 4.15)] + [(x, 4.15 + .85 * (1 - (x / Rg) ** 2)) for x in r]
    return lathe('crystal', bot[:-1] + top, 'glass', [0] * (len(bot) - 1) + [.05, .1] + [0] * len(r), 256)


# ───────────── the card
def flat(m, P, mat, z, F=None):
    P = np.asarray(P, float)
    if F is None: P, F = triangulate(P)
    m.add(np.column_stack([P, np.full(len(P), z)]), np.tile([0, 0, 1.], (len(P), 1)), P / T, F, mat)


def sector(r0, r1, a0, a1):
    """A piece of a ring between radii r0, r1 and angles a0, a1 (degrees, clockwise from north)."""
    t = np.radians(np.linspace(a0, a1, max(3, int(abs(a1 - a0) * 2))))
    o = np.column_stack([np.sin(t), np.cos(t)])
    return np.vstack([o * r1, o[::-1] * r0])


def ring(m, r, w, z, mat):
    m.merge(lathe('r', [(r + w / 2, z), (r - w / 2, z)], mat, 0, 256))


def text_on(m, body, size, r, deg, mat, z, font='Inter.woff2', bold=.01, solid=False):
    """Printed text on the card at radius r, angle deg clockwise from north, its top outward. solid — only the outline of the whole, filled."""
    L = text_loops(body, size, 1.04, bold, font)
    if solid: L = [max(L, key=lambda l: np.ptp(l, 0).prod())]
    q = Mesh('t'); carve_flat(q, L, mat, z)
    m.merge(q.transform(xf(o=(0, r, 0))).transform(rotz(-math.radians(deg))))


def dial():
    """The card: yellowed paper with brown foxing; a 32-point rose (the cardinal points half black, half red; the intercardinal half black, half ochre; the rest in outline),
    a fleur-de-lis for north, the points' names, numbers every 30°, a chequered ring of 5° and a tick every degree. The pivot post, and the lever that lifts the needle."""
    Z = .3; m = lathe('card', [(GLASS_R, Z), (0, Z)], 'card', 0, 256); m.name = 'dial'
    rng = np.random.default_rng(7)
    for _ in range(16):                                                     # foxing: irregular brown spots, a few big and faint, most small
        c = rng.uniform(-17, 17, 2)
        if np.hypot(*c) > 19.3: continue
        r = rng.choice([.25, .4, .7, 1.4], p=[.4, .3, .2, .1]); t = np.linspace(0, 2 * math.pi, 29)[:-1]
        rr = r * (1 + .35 * np.sin(3 * t + rng.uniform(0, 6)) * rng.uniform(.3, 1) + .15 * np.sin(5 * t + rng.uniform(0, 6)))
        flat(m, np.column_stack([np.cos(t) * rr, np.sin(t) * rr]) + c, 'fox', Z + .001)
    for i in range(32):
        a = i * math.pi / 16; k = 0 if i % 8 == 0 else 1 if i % 4 == 0 else 2 if i % 2 == 0 else 3
        L, w, z, (ml, mr) = [(13.4 if i == 0 else 15.0, 1.9, .016, ('ink', 'red')), (11.5, 1.5, .012, ('ink', 'ochre')), (8.8, .9, .008, ('ink', 'card')), (6.6, .55, .004, ('ink', 'card'))][k]
        tip, left, right = np.array([0, L]), np.array([-w, w * 1.05]), np.array([w, w * 1.05])
        M = rotz(-a)[:2, :2]
        for (p, q), mt in (((left, tip), ml), ((tip, right), mr)):
            flat(m, [np.zeros(2), M @ p, M @ q], mt, Z + z, [(0, 1, 2)])
        if k >= 2:                                                           # the minor points: their cream half drawn in outline
            for p, q in ((tip, right), (right, np.zeros(2))):
                d = nrm(q - p) * .06; n = np.array([-d[1], d[0]])
                flat(m, [M @ (p + n), M @ (q + n), M @ (q - n), M @ (p - n)], 'ink', Z + z + .002, [(0, 1, 2, 3)])
    ring(m, 2.2, .08, Z + .02, 'ink'); ring(m, 3.1, .05, Z + .02, 'ink')
    for i in range(32): flat(m, circle(.09, 8) + np.array([math.sin(i * math.pi / 16), math.cos(i * math.pi / 16)]) * 2.65, 'ink', Z + .02)
    # the rings outward: a double line, the names and numbers, a chequered ring of 5°, the degree ticks
    ring(m, 15.55, .10, Z + .004, 'ink'); ring(m, 15.8, .04, Z + .004, 'ink'); ring(m, 18.25, .06, Z + .004, 'ink'); ring(m, 18.95, .06, Z + .004, 'ink'); ring(m, 19.8, .14, Z + .004, 'ink')
    for d in range(0, 360, 10): flat(m, sector(18.25, 18.95, d, d + 5), 'ink', Z + .005)
    for d in range(360):
        big = d % 5 == 0; w = .06 if big else .035
        P = np.array([(-w, 18.95), (w, 18.95), (w, 19.75 if big else 19.4), (-w, 19.75 if big else 19.4)]) @ rotz(-math.radians(d))[:2, :2].T
        flat(m, P, 'ink', Z + .006, [(0, 1, 2, 3)])
    for d in range(30, 360, 30):
        if d % 90: text_on(m, str(d), .8, 17.65, d, 'ink', Z + .006)
    for d, t in ((90, 'E'), (180, 'S'), (270, 'W')): text_on(m, t, 1.75, 16.85, d, 'ink', Z + .008, bold=.03)
    for d, t in ((45, 'NE'), (135, 'SE'), (225, 'SW'), (315, 'NW')): text_on(m, t, 1.05, 16.9, d, 'ink', Z + .008, bold=.02)
    text_on(m, '⚜', 10.5, 15.0, 0, 'red', Z + .02, SYMBOLS, 0, True)      # the fleur-de-lis caps the north point (the glyph is ~0.4 of the font size)
    m.merge(lathe('post', [(.28, Z), (.28, 2.0), (.12, 2.25), (0, 2.25)], 'steel', [0, .05, .03, 0], 32))
    lever = lathe('lever', [(19.4, Z + .05), (20.7, Z + .05), (20.7, Z + .45), (19.4, Z + .45)], 'brass', .05, 60, closed=True, steps=2, a0=-24, a1=12)
    m.merge(lever)
    m.merge(lathe('screw', [(.55, Z), (.55, Z + .55), (.4, Z + .7), (0, Z + .72)], 'brass', [0, .05, .08, 0], 24).transform(xf(o=(20.05 * math.cos(math.radians(-24)), 20.05 * math.sin(math.radians(-24)), 0))))
    return m


def needle():
    """A blued needle: north — a blade with an arrowhead, south — bright steel with a feathered tail; a ring round the pivot, a brass cap.
    Points north (+Y) at rotation 0."""
    m = Mesh('needle'); z0, z1 = 2.22, 2.44; S = dict(top='steel', side='steel', cham='steel'); Bl = dict(top='blue', side='blue', cham='blue')
    north = [(.5, 1.75), (.72, 5.0), (.42, 10.6), (1.3, 11.1), (0, 15.2), (-1.3, 11.1), (-.42, 10.6), (-.72, 5.0), (-.5, 1.75)]
    south = [(-.5, -1.75), (-.68, -5.0), (-.36, -11.4), (-1.55, -12.1), (-1.55, -12.75), (-.36, -12.45), (-.36, -13.9), (-.95, -14.9), (0, -14.4), (.95, -14.9),
             (.36, -13.9), (.36, -12.45), (1.55, -12.75), (1.55, -12.1), (.36, -11.4), (.68, -5.0), (.5, -1.75)]
    m.merge(prism('n', north, .02, z1, z0, Bl, cham=.06, fil=.01, steps=2))
    m.merge(prism('s', south, .02, z1, z0, S, cham=.06, fil=.01, steps=2))
    m.merge(lathe('hub', [(1.35, z0), (2.0, z0), (2.0, z1), (1.35, z1)], 'blue', .03, 64, closed=True, steps=2))
    m.merge(lathe('cap', [(1.2, z1 - .1), (1.2, z1 + .2), (1.0, z1 + .45), (.4, z1 + .6), (0, z1 + .62)], 'steel', [0, .05, .1, .08, 0], 48))
    return m


# ───────────── the lid
def lid():
    """Built closed, on the bezel, then turned open about the hinge. Outside: engine-turned in rays, a reeded edge. Inside, engraved: a double border, a star,
    zloyrobot in a cartouche, a laurel, "true north"."""
    Ri = 21.8; zi = 4.95
    def wave(th, s):
        if s == 3: return .09 * (np.abs(np.sin(th * 110)) ** .6 - 1)           # the reeded edge
        if s in (5, 6): return .05 * (np.abs(np.sin(th * 72)) ** .5 - 1)       # engine-turned rays
        return 0 * th
    m = lathe('lid', [(Ri, zi), (23.0, zi), (23.0, 4.05), (23.75, 4.05), (23.75, 5.4), (23.35, 6.05), (20, 6.9), (10.5, 7.42), (10.2, 7.38), (0, 7.55)], 'brass',
              [0, .08, .05, .1, .1, .5, 0, .05, .05, 0], 1440, wave=wave)
    star = []
    for i in range(16):                                                    # an eight-pointed star, the cardinal points longer
        a = i * math.pi / 8; r = (4.0 if i % 4 == 0 else 2.5) if i % 2 == 0 else .9
        star.append((r * math.sin(a), r * math.cos(a)))
    g = [circle(20.8), circle(20.45), circle(19.75), circle(19.6), np.array(star) + (0, 10.6)]
    def rounded(w, h, r, n=8):
        c = []
        for cx, cy, a0 in ((w - r, h - r, 0), (-w + r, h - r, 90), (-w + r, -h + r, 180), (w - r, -h + r, 270)): c += list(arc(cx, cy, r, a0, a0 + 90, n))
        return np.array(c)
    g += [rounded(14.6, 4.6, 1.6), rounded(14.3, 4.3, 1.35)]                   # the cartouche: a thin frame
    for sx in (1, -1):                                                      # its ears: a curl each side
        t = np.linspace(0, 1.75 * math.pi, 40); r = 1.25 - .32 * t / math.pi
        g.append(line(np.column_stack([sx * (15.9 + r * np.cos(t)), r * np.sin(t)]), .16))
    g += [l + (0, -.15) for l in text_loops('zloyrobot', 4.9, 1.04, .01)]
    for sx in (1, -1):                                                      # the laurel: a stem along an arc under the cartouche on each side, leaves in pairs off it, pointing on along the stem
        a = np.radians(-90 + sx * np.linspace(9, 66, 50)); g.append(line(np.column_stack([np.cos(a), np.sin(a)]) * 14.6, .2))
        for k in range(5):
            a = math.radians(-90 + sx * (16 + k * 11)); u = np.array([math.cos(a), math.sin(a)]); tan = a + sx * math.pi / 2; d = np.array([math.cos(tan), math.sin(tan)])
            for side in (1, -1): g.append(leaf(u * (14.6 + side * 1.1) + d * .5, tan - side * sx * .55, 1.9, .72))
    g += [l + (0, -7.6) for l in text_loops('true north', 1.7, 1.12, .005)]
    def surf(q): return np.column_stack([q[:, 0], -q[:, 1], np.full(len(q), zi)]), np.tile([0, 0, -1.], (len(q), 1))      # seen from below when closed: mirrored, so it reads upright once open
    carve(m, circle(Ri, 1440), [], g, surf, .14, 'satin', 'brass', 'deep', .7)
    y, z = HINGE
    for x0, x1 in ((-6.2, -3.8), (-1.15, 1.15), (3.8, 6.2)):                   # the lid's leaves of the hinge, under its three knuckles
        m.merge(prism('leaf', [(x0, 22.4), (x1, 22.4), (x1, y), (x0, y)], .2, 5.75, zi - .05, dict(top='brass', side='brass', cham='brass', bot='brass'), cham=.15, fil=.04, steps=3))
    k = knuckles(((-6.2, -3.8), (-1.15, 1.15), (3.8, 6.2)))                   # its three knuckles, the pin's ends
    k.merge(Mesh('p').merge(lathe('pin', [(.55, 6.2), (.55, 6.32), (.3, 6.42), (0, 6.45)], 'brass', 0, 24)).merge(lathe('pin', [(0, -6.45), (.3, -6.42), (.55, -6.32), (.55, -6.2)], 'brass', 0, 24)).transform(xf((0, 1, 0), (0, 0, 1), (1, 0, 0), (0, y, z))))
    m.transform(rotx(math.radians(OPEN), (0, y, z)))
    return m.merge(k)


# ───────────── the pendant and the bow
def bail():
    zp = -.2; m = Mesh('bail')
    p = lathe('pendant', [(2.5, 22.6), (2.5, 24.4), (1.9, 25.1), (1.9, 25.9), (2.55, 26.25), (2.55, 27.8), (2.15, 28.4), (1.1, 28.8), (0, 28.8)], 'brass',
              [0, .15, .2, .1, .1, .1, .2, .2, 0], 240, wave=lambda th, s: .14 * (np.abs(np.sin(th * 12)) ** .6 - 1) if s == 4 else 0 * th)
    m.merge(p.transform(xf((0, 1, 0), (0, 0, 1), (1, 0, 0), (0, 0, zp))))
    m.merge(tube([(27.4, -2.9, zp), (27.4, 2.9, zp)], .45, 'brass', 16, name='pin'))      # the cross pin the bow turns on
    Rx, Ry = 8.0, 6.6                                                      # the bow: an oval, thicker at its ends, its near end through the knob, its far end on the mat
    f = np.linspace(0, 2 * math.pi, 129)[:-1]; rr = .78 + .22 * np.cos(f) ** 2
    th = math.asin((zp - TABLE - rr[0]) / (2 * Rx)); c = (27.6 + Rx * math.cos(th), 0, (zp + TABLE + rr[0]) / 2)
    t = tube(np.column_stack([Rx * np.cos(f), Ry * np.sin(f), 0 * f]), rr, 'brass', 18, True, 'ring')
    m.merge(t.transform(roty(th)).transform(xf(o=c)))
    return m


def build():
    mats = materials()
    outer = [case(), bezel(), lid(), bail(), well(), dial(), needle()]       # all of them dirty: one map
    print('ATLAS %.1f px/mm' % pack(outer, ATLAS))
    cr = crystal(); cr.atlas = np.concatenate(cr.P)[:, :2] / 46 + .5       # the glass — a top view, its own map
    obs = {o.name: o for o in (x.build(mats) for x in outer + [cr])}
    obs['needle'].rotation_euler[2] = STUCK
    return mats, obs
