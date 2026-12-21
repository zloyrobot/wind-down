"""Workbench and tools, mm: near the camera, materials + baked light. The watch lies on the mat at the origin.
The room around it — room.py (baked whole), clocks of different eras — clocks.py.
layout.py — dimensions, shop_materials.py — materials, sky, haze and steam, props.py — the tools and things on the table; this file puts the workbench together."""
from layout import *
from shop_materials import *
from props import *


# ───────────── workbench
def lamp():
    """Jointed desk lamp: the lampshade points at the watch."""
    m = Group('lamp'); d = nrm(LAMP - np.array([0, 0, 0.])); E = 'enamel'; base = np.array([-400., 235., BT]); elbow = np.array([-470., 330., BT + 400]); neck = LAMP + d * 122
    m.put(lathe('base', [(84, 0), (86, 2), (86, 12), (78, 18), (20, 24), (16, 40), (0, 40)], E, [0, 1, 3, 4, 6, 3, 0], 96), *base); m.put(lathe('ring', [(86.6, 4), (87, 7), (86.6, 10)], 'brass', .6, 96), *base)
    b = base + (0, 0, 38)
    for p, q in ((b, elbow), (elbow, neck)):
        u = nrm(q - p); s = nrm(np.cross(u, (0, 0, 1))) * 9
        for k in (1, -1): m.merge(tube([p + s * k, q + s * k], 4.2, 'brass', 16))
        c0, c1 = p + (q - p) * .06, p + (q - p) * .46; t = np.linspace(0, 1, 26 * 10); side = np.cross(u, nrm(s))
        X = c0 + np.outer(t, c1 - c0) + 6.0 * (np.cos(t * 26 * 6.283)[:, None] * nrm(s) + np.sin(t * 26 * 6.283)[:, None] * side); m.merge(tube(X, 1.0, 'chrome', 5))
    for p in (b, elbow, neck):
        u = nrm(np.cross(elbow - b, (0, 0, 1.))); m.merge(aim(lathe('j', [(0, -17), (11, -17), (13, -15), (13, 15), (11, 17), (0, 17)], 'brass', [0, 1, 1, 1, 1, 0], 32), p, u))
    m.merge(aim(lathe('shade', [(84, -46), (85.5, -45), (85.5, -42), (81.5, 4), (78, 16), (66, 46), (46, 70), (27, 82), (25, 104), (14, 112), (0, 113)], E, [0, .5, 1, 60, 30, 30, 30, 5, 5, 5, 0], 128), LAMP, d))
    m.merge(aim(lathe('in', [(0, 76), (26, 76), (45, 66), (64, 43), (76, 15), (80, 2), (84, -46)], 'white', [0, 8, 25, 25, 20, 30, 0], 128), LAMP, d)); m.merge(aim(lathe('rr', [(84, -46.4), (86.2, -46.2), (86.2, -41), (85.4, -41)], 'brass', .3, 128), LAMP, d))
    t = np.linspace(0, 1, 60); c = np.array([base + (-60, 40, 6), base + (-150, 110, 2), (-620, 395, BT + 4), (-640, 425, BT - 30), (-640, 428, BT - 300)]); P = np.array([[np.interp(x, np.linspace(0, 1, 5), c[:, k]) for k in range(3)] for x in t])
    for _ in range(30): P[1:-1] = (P[:-2] + P[1:-1] * 2 + P[2:]) / 4
    m.merge(tube(P, 3., 'matte', 8)); return m


def bulb():
    d = nrm(LAMP); f = np.radians(np.linspace(-90, 70, 18)); return aim(lathe('bulb', [(max(26 * math.cos(a), 0.), 36 + 26 * math.sin(a)) for a in f] + [(9, 72)], 'bulb', 0, 48), LAMP, d)


AXIS = nrm(LAMP); HALF = 46.           # lampshade axis (from the watch to the lamp) and half-angle of the beam


def dust(n=1100, seed=5):
    """Dust motes in the lamp beam: irregular grains and rare fibers."""
    r = np.random.default_rng(seed); m = Mesh('dust'); u = nrm(np.cross(AXIS, (0, 1, 0))); w = np.cross(AXIS, u)
    O = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); F = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]; k = 0
    while k < n:
        s = 620 * r.random() ** .6; a = r.uniform(0, 6.283); q = (70 + s * math.tan(math.radians(HALF))) * math.sqrt(r.random()); p = LAMP - AXIS * (46 + s) + (u * math.cos(a) + w * math.sin(a)) * q
        if p[2] < BT + 6: continue
        k += 1; z = min(.25 * math.exp(r.normal(0, .45)), .70)
        if k % 40: P = O * r.uniform(.6, 1.25, (6, 1)) * z @ np.linalg.qr(r.normal(size=(3, 3)))[0]; m.add(p + P, nrm(P), np.zeros((6, 2)), F, 'dust', P[:, :2])
        else:
            t = np.linspace(0, 1, 9)[:, None]; e = [nrm(r.normal(size=3)) for _ in range(3)]; L = r.uniform(2, 6); m.merge(tube(p + L * (t * e[0] + .35 * np.sin(3 * t) * e[1] + .2 * np.sin(6 * t) * e[2]), .055, 'dust', 4, caps=False))
    return m


def tome(w, d, t, c):                  # book: cover, spine, page block
    g = rbox((0, 0, 1.4), (w, d, 2.8), .8, c); g.merge(rbox((0, 0, t - 1.4), (w, d, 2.8), .8, c)); g.merge(rbox((-w / 2 + 1.6, 0, t / 2), (3.6, d, t), 1.5, c))
    g.merge(rbox((-.5, 0, t / 2), (w - 9, d - 8, t - 5.4), .3, 'page')); return g


def mat_():
    ol = rect(-235, -160, 235, 178); m = prism('mat', ol, 9, TABLE - .02, BT, dict(top='leather', side='leather', cham='leather', bot='leather'), cham=.7, cham_bot=.1, fil=.25, steps=8, grid=12)
    P, N, _ = path(rect(-229, -154, 229, 172), 5, True, 10); P = np.vstack([P, P[:1]]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    for s in np.arange(0, L[-1], 4.8):
        q = np.array([[np.interp(v, L, P[:, k]) for k in (0, 1)] for v in (s, s + .5, s + 1.8, s + 3.1, s + 3.6)]); m.merge(tube(np.column_stack([q, TABLE + np.array([-.3, .12, .28, .12, -.3])]), [.2, .42, .45, .42, .2], 'thread', 6, caps=False))
    return m


def near():
    import clocks
    g = Group('bench'); R.bit_generator.state = np.random.default_rng(7).bit_generator.state
    n = 6; y0, y1 = -330, 430; w = (y1 - y0) / n
    for i in range(n): g.put(rbox((-60, y0 + w * (i + .5), BT - 24), (1760, w - .7, 48), 1.6, 'bench', 0, R), dens=.8)
    for s in (1, -1): g.put(rbox((-60 + s * 898, (y0 + y1) / 2, BT - 24), (34, y1 - y0 + 4, 50), 3, 'bench', 1, R), dens=.5)
    for sx in (-1, 1): g.put(chest(430, 620, 800, 5, 1).transform(xf(o=(-60 + sx * 610, 60, FL))), dens=.25)
    g.put(rbox((-60, -250, BT - 95), (790, 22, 92), 2, 'walnut2', 0, R), dens=.3); g.put(rbox((-60, 400, BT - 250), (790, 18, 400), 2, 'walnut', 0, R), dens=.15)
    g.put(mat_(), dens=3.4)
    M, D = TABLE, 5.
    # on the mat — next to the watch
    g.put(tweezers(), -156, 62, M, -22, D); g.put(tweezers(112, 'steel', -.035), -150, 26, M, -9, D)
    g.put(screwdriver(98, 'c_blu'), 60, 14, M, 17, D); g.put(screwdriver(98, 'c_red', 1.6), 74, -14, M, 11, D)
    g.put(loupe(), -62, 104, M, 0, D); g.put(brush(), 160, -122, M, 138, D); g.put(tray(), 168, 96, M, -9, 4.); g.put(oilcups(), -172, 118, M, 14, 4.)
    g.put(brush(128, 'walnut2', .14, 150, 3.6, 15), -205, -52, M, 24, 4.)
    h = np.random.default_rng(2)
    for x, y, r, c in ((46, -30, 1.3, 'blue'), (52, -36, 1.3, 'polish'), (43, -44, 1.0, 'blue'), (-44, 34, 1.4, 'polish'), (-51, 42, 1.0, 'blue'), (-40, 52, 1.2, 'blue'), (62, -22, .9, 'polish'), (-60, 18, 1.2, 'polish')): g.put(screw(r, c, .24, .7), x, y, M, h.uniform(0, 360), 10.)
    for x, y, r, z in ((-48, -32, 4.6, 48), (-58, -24, 2.8, 30), (50, 52, 3.6, 40)): g.put(gear(r, z, .4, 'gold', 5, .3, 'polish', .5), x, y, M, h.uniform(0, 360), 9.)
    for x, y, a in ((-47, -52, 35), (-41, -58, 20)): g.put(lay(lathe('sb', [(0, -9), (.45, -9), (.45, -7.6), (.75, -7.4), (.75, 7.4), (.45, 7.6), (.45, 9), (0, 9)], 'applied', 0, 14, steps=1), .8), x, y, M, a, 9.)
    # in the corner: a movement clamped in its holder, and the case back taken off it
    g.put(holder(), -166, -108, M, 12, 6.); g.put(caseback(), -96, -132, M, 0, 8.)
    # on the workbench
    S = lathe('st', [(0, 0), (46, 0), (47, 1), (47, 8), (44, 11), (14, 13), (11, 30), (36, 33), (38, 35), (38, 41), (36, 43), (0, 43)], 'matte', [0, .5, 1, 2, 4, 4, 2, .5, 1, 1, .5, 0], 96)
    for i, c in enumerate(('c_red', 'c_org', 'c_yel', 'c_grn', 'c_blu', 'black', 'white', 'brass', 'c_red')):
        a = i * 6.283 / 9; k = screwdriver(92, c, .8 + i * .2, True); S.merge(k.transform(xf(o=(27 * math.cos(a), 27 * math.sin(a), 22))))
    g.put(S, 292, 214, BT, 12, 2.6)
    g.put(dome_base(), 150, 262, BT, 0, 2.4); mv = movement(); g.merge(mv.transform(xf((1, 0, 0), (0, math.cos(.75), math.sin(.75)), (0, -math.sin(.75), math.cos(.75)), (150, 262, BT + 40))), 4.)
    g.put(tube([(0, 6, 27), (0, 6, 38)], 2, 'brass', 12), 150, 262, BT, 0, 2)
    g.put(bottle(62, 17, 'oil'), -262, 238, BT, 14, 2.4); g.put(bottle(80, 20, 'H2O', 'c_blu'), -302, 262, BT, -6, 2.2); g.put(bottle(48, 14, '99%', 'c_red'), -286, 208, BT, 22, 2.4)
    g.put(blower(), 334, 6, BT, 167, 2.); g.put(hammer(), 282, -104, BT, -3, 2.); g.put(pliers(), 404, 44, BT, 74, 2.); g.put(pliers('c_blu'), 476, 34, BT, 98, 2.); g.put(caliper(), 284, -212, BT, 9, 2.6)
    nb = notebook().transform(rotz(math.radians(9), (-430, -90, BT))); g.merge(nb, 1.8)
    pc = lay(pencil(), 3.4).transform(rotz(math.radians(102), (-393, -169, BT + 11))); g.merge(pc.transform(settle([pc], nb, BT)), 2.)      # lies on the open notebook along the spine: across the curved pages a straight pencil can't touch them
    g.put(mug(), 400, 238, BT, -35, 2.); g.put(chest(290, 170, 178, 4, 2, 'oakd', 'honey'), 640, 318, BT, -7, 1.3); g.put(clocks.alarm(40), 560, 312, BT + 189, 8, 1.8); g.put(clocks.flip(c='orange'), 698, 318, BT + 189, -12, 1.8)
    k = xf((1.25, 0, 0), (0, 1.25, 0), (0, 0, 1.25)); (cm, cg), (hm, hg) = clocks.carriage(), clocks.hourglass(); g.put(cm.transform(k), -690, 300, BT, 24, 1.8); g.put(hm, -842, 262, BT, 10, 1.6)
    g.put(cup(), 612, -62, BT, -18, 2.6); g.put(trace(), 706, -196, BT, 0, 3.); g.put(trace(23, 1.7, 80, 300, 4), 676, -214, BT, 60, 3.); g.put(trace(36, 2.4, 10, 260, 7), 486, 176, BT, 200, 3.); g.put(receipts(), -686, -150, BT, 14, 1.5)
    sm, sg = specs(); q = rotz(math.radians(-22), (-496, -70, BT + 10.2)); sm.transform(q); sg.transform(q); q = settle([sm, sg], nb, BT); g.merge(sm.transform(q), 2.5); sg.transform(q)      # glasses too: down onto the page
    for i, (c, w_, d_, t, a) in enumerate((('book1', 230, 160, 30, 6), ('book3', 215, 150, 24, -4), ('book0', 190, 135, 34, 11))): g.put(tome(w_, d_, t, c), -760, 70, BT + (0, 30, 54)[i], a, 1.)
    g.merge(lamp(), 1.3)
    gl = Group('glass'); gl.put(cg.transform(k), -690, 300, BT, 24); gl.put(hg, -842, 262, BT, 10); gl.merge(sg); gl.put(dome_glass(), 150, 262, BT); gl.put(lens(11.4), -62, 104, M + 24.5)
    for k in (gl,): k.atlas = None
    return g, gl, bulb()
