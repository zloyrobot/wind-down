"""Clocks of different eras, mm: one function per item. Table clocks — bottom at z = 0, wall clocks — dial center at the origin, wall — y = 0.
All face −Y. Nothing copied from real models: only types — lantern, longcase, Vienna, cuckoo, carriage…"""
from shop import *


def S(m): return dict(top=m, side=m, cham=m, bot=m)
def front(m, y=0., z=0., x=0.): return m.transform(xf((1, 0, 0), (0, 0, 1), (0, -1, 0), (x, y, z)))        # built lying face up — stand it facing −Y
def seg(ax, ay, bx, by, w): return np.array([(ax - w / 2, ay), (ax + w / 2, ay), (bx + w / 2, by), (bx - w / 2, by)])
def turn(q, a, x=0., y=0.): c, s = math.cos(a), math.sin(a); return q @ np.array([(c, s), (-s, c)]) + (x, y)


def quads(m, Q, mat, z):               # many quads as one piece: one UV map for all of the dial's paint
    V = np.vstack(Q); m.add(np.column_stack([V, np.full(len(V), z)]), np.tile([0, 0, 1.], (len(V), 1)), V / T, [tuple(range(i * 4, i * 4 + 4)) for i in range(len(Q))], mat, V)


def roman(n, h):
    s = ('I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII')[n - 1]; t, f, a, b = .17 * h, .055 * h, -h / 2, h / 2; W = dict(I=.29 * h, V=.64 * h, X=.64 * h); X = sum(W[c] for c in s) / 2; x = -X; Q = []
    for c in s:
        w = W[c]; l, r, q = x + .05 * h, x + w - .05 * h, x + w / 2; x += w
        if c == 'I': Q.append(seg(q, a, q, b, t))
        if c == 'V': Q += [seg(l + t / 2, b, q, a, t), seg(r - f, b, q + t * .25, a, f)]
        if c == 'X': Q += [seg(l + t / 2, b, r - t / 2, a, t), seg(l + f, a, r - f, b, f)]
    return Q + [rect(-X + .03 * h, b - f, X - .03 * h, b), rect(-X + .03 * h, a, X - .03 * h, a + f)]


GLYPH = {}
def glyphs(s, size):
    if s not in GLYPH: GLYPH[s] = text_loops(s, 10., 1., .012)
    return [l * size / 10 for l in GLYPH[s]]


def hand(l, w, style, mat, th):
    p = lambda ol: prism('h', np.array(ol, float), 0, th, 0, S(mat), cham=0, steps=1)
    if style == 'sword': return p([(-w * .4, -l * .18), (w * .4, -l * .18), (w * 1.1, l * .62), (0, l), (-w * 1.1, l * .62)])
    if style == 'spade':
        r = [(w * .35, -l * .16), (w * .35, l * .60), (w * 1.5, l * .64), (w * 2.1, l * .72), (w * 1.5, l * .80), (w * .35, l * .90)]; return p(r + [(0, l)] + [(-x, y) for x, y in r[::-1]])
    if style == 'breguet':
        m = p([(-w * .35, -l * .14), (w * .35, -l * .14), (w * .3, l * .66), (-w * .3, l * .66)]); m.merge(p([(-w * .35, l * .80), (w * .35, l * .80), (0, l)]))
        return m.merge(lathe('o', [(w * 1.5, 0), (w * 1.5, th), (w * .95, th), (w * .95, 0)], mat, 0, 24, closed=True).transform(xf(o=(0, l * .73, 0))))
    return p([(-w * .5, -l * .20), (w * .5, -l * .20), (w * .42, l), (-w * .42, l)])


def dial(r, nums='roman', hr=10, mi=9, face='enamel_w', ink='inkf', mat='iron', style='spade', ring=None, rail=True, sec=None, name='', size=None, only=range(1, 13), hands=True):
    """Dial face up. nums: roman, arabic, bars or None; ring — applied chapter ring under the numerals; sec — small seconds."""
    m = lathe('face', [(r, 0), (0, 0)], face, 0, 72); z = max(.12, r * .005); Q = []
    if ring: m.merge(lathe('ring', [(r * .985, 0), (r * .985, z), (r * .58, z), (r * .58, 0)], ring, 0, 72)); z *= 2
    if rail:
        for q in (.955, .895): m.merge(lathe('rl', [(r * (q + .006), z), (r * (q - .006), z)], ink, 0, 72))
        for i in range(60): w = .022 if i % 5 == 0 else .008; Q.append(turn(rect(-r * w / 2, r * .895, r * w / 2, r * .955), -i * math.pi / 30))
    elif nums != 'bars':
        for i in range(60): q = i % 5 == 0; w = .026 if q else .009; Q.append(turn(rect(-r * w / 2, r * (.86 if q else .91), r * w / 2, r * .96), -i * math.pi / 30))
    h = size or (.25 if nums == 'roman' else .24); ry = (.885 if rail else .85) - .03 - h * (.5 if nums == 'roman' else .42)
    for i in only:
        a = i * math.pi / 6; x, y = math.sin(a) * r * ry, math.cos(a) * r * ry
        if nums == 'roman': Q += [turn(q, -a, x, y) for q in roman(i, h * r)]
        if nums == 'bars': w, l = (.05, .26) if i % 3 == 0 else (.03, .18); Q.append(turn(rect(-r * w / 2, r * (.93 - l), r * w / 2, r * .93), -a))
        if nums == 'arabic': carve_flat(m, [l + (x, y) for l in glyphs(str(i), r * h * 1.25)], ink, z)
    if name: carve_flat(m, [l + (0, r * .30) for l in glyphs(name, r * .10)], ink, z)
    if sec is not None:
        m.merge(lathe('s', [(r * .19, z), (r * .175, z)], ink, 0, 36).transform(xf(o=(0, -r * .40, 0)))); Q += [turn(rect(-r * .004, r * .15, r * .004, r * .19), -i * math.pi / 6, 0, -r * .40) for i in range(12)]
        m.merge(hand(r * .15, r * .012, 'baton', mat, z).transform(rotz(-sec * math.pi / 30, (0, -r * .40, z * 1.5))))
    if Q: quads(m, Q, ink, z)
    if not hands: return m
    th = max(.25, r * .010); z0 = z + r * .02
    m.merge(hand(r * .52, r * .055, style, mat, th).transform(rotz(-(hr + mi / 60) * math.pi / 6, (0, 0, z0)))); m.merge(hand(r * .84, r * .040, style, mat, th).transform(rotz(-mi * math.pi / 30, (0, 0, z0 + th * 2))))
    return m.merge(lathe('c', [(r * .045, z0), (r * .045, z0 + th * 4), (0, z0 + th * 4.5)], mat, 0, 20))


def bezel(r, w, h, mat):               # bezel around a dial of radius r
    return lathe('bz', [(r + w, 0), (r + w, h * .5), (r + w * .55, h), (r + w * .2, h * .9), (r - .2, h * .12)], mat, [0, w * .3, w * .3, w * .1, 0], 72)


def finial(h, mat): k = h / 60.; return lathe('fin', [(9 * k, 0), (10 * k, 4 * k), (4 * k, 9 * k), (5 * k, 14 * k), (13 * k, 24 * k), (11 * k, 35 * k), (4 * k, 43 * k), (2 * k, 54 * k), (0, 60 * k)], mat, [0, 1, 2, 2, 6 * k, 6 * k, 4 * k, 1, 0], 28, steps=3)
def arch(r, cx, cy, n=33): return arc(cx, cy, r, 0, 180, n)


def chain(a, b, d=3.):                 # chain seen from afar: beads on a thread
    a, b = np.array(a, float), np.array(b, float); n = max(6, int(np.linalg.norm(b - a) / d) * 2); t = np.linspace(0, 1, n)[:, None]; return tube(a + (b - a) * t, np.where(np.arange(n) % 2, d * .36, d * .16), 'brass_old', 5, caps=False)


# ───────────── 17th–18th century
def lantern(hr=4, mi=0):
    """Lantern clock: brass, bell on top, one hand."""
    B, m = 'brass', Mesh('lantern'); H = 200
    for z in (34, 34 + H): m.merge(rbox((0, 0, z), (136, 136, 7), 1.5, B))
    for x in (-58, 58):
        for y in (-58, 58):
            m.merge(lathe('f', [(0, 0), (9, 3), (12, 12), (9, 22), (5, 26), (7, 31)], B, [0, 3, 5, 5, 2, 0], 24).transform(xf(o=(x, y, 0))))
            m.merge(lathe('p', [(9, 37), (9, 48), (6, 53), (6.5, 118), (9, 130), (6.5, 142), (6, 217), (9, 222), (9, 231)], B, [0, 1, 2, 6, 4, 6, 2, 1, 0], 24).transform(xf(o=(x, y, 0)))); m.merge(finial(48, B).transform(xf(o=(x, y, 237))))
    m.merge(rbox((0, -50, 134), (112, 4, 190), .6, 'brass_old')); m.merge(rbox((0, 50, 134), (112, 4, 190), .6, 'iron'))
    for s in (1, -1): m.merge(rbox((s * 54, 0, 134), (4, 98, 190), .6, 'brass_old'))
    m.merge(front(dial(84, 'roman', hr, mi, 'brass', 'inkf', 'iron', 'spade', ring='silver', rail=False, hands=False), -60, 130)); m.merge(front(hand(58, 5, 'spade', 'iron', 1.6).transform(rotz(-(hr + mi / 60) * math.pi / 6, (0, 0, 3))), -60, 130))
    for s in (0, 1):                   # fret above the dial and the bell under the arches
        c = [(0, 0), *[(46 * math.cos(a), 46 * math.sin(a)) for a in np.radians(np.linspace(0, 180, 17))]]; q = prism('fr', np.array(c[1:], float), 0, 3, 0, S(B), cham=.5, steps=1, holes=[arc(x, y, r, 0, 360, 13)[:-1] for x, y, r in ((0, 24, 10), (-23, 12, 8), (23, 12, 8))]); m.merge(front(q, -62, 237) if s == 0 else q.transform(xf((0, 1, 0), (0, 0, 1), (1, 0, 0), (62, 0, 237))))
        t = np.radians(np.linspace(0, 180, 25)); q = 72 * np.cos(t); m.merge(tube(np.column_stack([q * .707, q * .707 * (1 if s else -1), 240 + 96 * np.sin(t)]), 2.6, B, 8))
    m.merge(lathe('bell', [(60, 252), (61, 254), (56, 285), (40, 312), (0, 324)], 'brass_old', [0, .5, 20, 24, 0], 48)); return m.merge(finial(56, B).transform(xf(o=(0, 0, 332))))


def longcase(hr=1, mi=17):
    """Grandfather's longcase clock: mahogany, arch with moon phases. Back — y = 0."""
    W, V = 'mahog', 'mahog2'; m = Mesh('longcase'); b = lambda c, s, r=4, w=W, g=None: m.merge(rbox(c, s, r, w, g, R))
    b((0, -120, 235), (430, 240, 400), 4, W, 2); b((0, -122, 45), (462, 262, 90), 5, W, 0); b((0, -121, 442), (448, 256, 24), 7, V, 0); b((0, -118, 466), (396, 232, 24), 7, W, 0); b((0, -243, 250), (300, 12, 250), 8, V, 2)
    b((0, -105, 930), (330, 210, 920), 4, W, 2); b((0, -214, 930), (244, 16, 800), 5, V, 2); b((0, -223, 1080), (190, 8, 430), 4, W, 2)
    for s in (1, -1):
        m.merge(lathe('qc', [(15, 480), (15, 500), (11, 508), (11, 1352), (15, 1360), (15, 1380)], ['brass_old', 'brass_old', W, 'brass_old', 'brass_old'], [0, 1, 1, 1, 1, 0], 20).transform(xf(o=(s * 158, -204, 0))))
        m.merge(lathe('hc', [(16, 1440), (16, 1462), (11, 1470), (12, 1640), (11, 1806), (16, 1814), (16, 1836)], ['brass_old', 'brass_old', W, W, 'brass_old', 'brass_old'], [0, 1, 1, 90, 1, 1, 0], 20).transform(xf(o=(s * 196, -238, 0)))); m.merge(finial(120, 'brass_old').transform(xf(o=(s * 196, -150, 1862))))
    m.merge(front(bezel(44, 12, 8, 'brass'), -222, 720)); m.merge(front(lathe('d', [(44, 0), (0, 0)], 'matte', 0, 40), -223, 720)); m.merge(front(lathe('bob', [(60, 0), (0, 7)], 'brass', 0, 40, a0=0, a1=360).transform(xf((.72, 0, 0), (0, .72, 0), (0, 0, 1), (-9, 0, 0))), -223, 720))
    b((0, -118, 1400), (396, 236, 24), 7, W, 0); b((0, -122, 1424), (452, 264, 26), 7, V, 0); b((0, -110, 1640), (404, 220, 410), 3, W, 2)
    ol = np.vstack([[(-222, 0), (222, 0), (222, 30), (140, 30)], arc(0, 30, 134, 3, 177, 33), [(-140, 30), (-222, 30)]]); m.merge(front(prism('top', ol, 0, 262, 0, S(V), cham=5, cham_bot=2, steps=3), 0, 1832)); m.merge(finial(130, 'brass_old').transform(xf(o=(0, -150, 1994))))
    cz = 1610; ol = np.vstack([[(-148, -148), (148, -148), (148, 148)], arc(0, 148, 112, 0, 180, 33), [(-148, 148)]]); m.merge(front(prism('pl', ol, 0, 3, 0, S('brass_old'), cham=.5, steps=1), -222, cz))
    m.merge(front(dial(128, 'roman', hr, mi, 'brass', 'inkf', 'iron', 'spade', ring='silver', sec=22), -226, cz)); k = Mesh('moon'); up = np.vstack([arc(0, 0, 98, 0, 180, 33)])
    carve_flat(k, [up], 'night', 0); carve_flat(k, [arc(26, 50, 27, 0, 360, 33)[:-1]], 'ivory', .5); g = np.random.default_rng(2)
    for _ in range(16):
        a, q = g.uniform(.15, 3.0), g.uniform(30, 92); x, y = q * math.cos(a), q * math.sin(a)
        if math.hypot(x - 26, y - 50) > 34: carve_flat(k, [np.array([(x + (4.2 if i % 2 else 1.6) * math.cos(i * math.pi / 4), y + (4.2 if i % 2 else 1.6) * math.sin(i * math.pi / 4)) for i in range(8)])], 'gold', .6)
    for s in (1, -1): carve_flat(k, [np.vstack([arc(s * 64, 0, 33, 0, 180, 21)])], 'brass', .8)
    m.merge(front(k, -225.5, cz + 148))
    for x in (-1, 1):                  # applied corner spandrels
        for y in (-1, 1): m.merge(front(gear(26, 8, 3, 'gold', 4, 8, 'gold'), -226, cz + y * 121, x * 121))
    for s in (1, -1): b((s * 163, -228, cz - 6), (26, 20, 316), 4, V, 2)
    b((0, -228, cz - 161), (350, 20, 24), 4, V, 0); t = arc(0, 0, 124, 0, 180, 33); m.merge(strip(np.column_stack([t[:, 0], np.full(33, -228.), cz + 148 + t[:, 1]]), 20, 24, (0, -1, 0), V)); return m


def carriage(hr=8, mi=26):
    """Carriage clock: brass house with a handle and glass panels. → (metal, glass)"""
    B, m, g = 'brass', Mesh('carriage'), Mesh('cg'); H = 136
    for z, w, d, h in ((5, 104, 92, 10), (13, 97, 85, 6), (H - 4, 97, 85, 6), (H + 4, 106, 94, 10), (H + 12, 84, 72, 6)): m.merge(rbox((0, 0, z), (w, d, h), 1.6, B))
    for x in (-43, 43):
        for y in (-37, 37): m.merge(lathe('p', [(5, 15), (5, 20), (3.6, 23), (3.8, 70), (3.6, H - 14), (5, H - 11), (5, H - 6)], B, [0, .6, 1, 40, 1, .6, 0], 20).transform(xf(o=(x, y, 0))))
    m.merge(rbox((0, -31, 72), (74, 1.6, 108), .3, 'gold')); m.merge(front(dial(30, 'roman', hr, mi, 'enamel_w', 'inkf', 'blue', 'breguet'), -32.4, 84)); m.merge(front(bezel(30, 2, 2, 'gold'), -32, 84)); m.merge(front(dial(9, 'arabic', 6, 30, 'enamel_w', 'inkf', 'blue', 'baton', rail=False, only=(12, 3, 6, 9)), -32.4, 36))
    for y in (-14, 22): m.merge(rbox((0, y, 70), (62, 2.4, 92), .4, B))
    for r, n, x, z in ((19, 72, -8, 50), (15, 60, 14, 84), (11, 48, -14, 98)): m.merge(front(gear(r, n, 1.6, 'gold', 5), 2, z, x))
    t = np.radians(np.linspace(0, 180, 25)); m.merge(tube(np.column_stack([38 * np.cos(t), 0 * t, H + 20 + 30 * np.sin(t) ** .8]), 3.2, B, 12))
    for s in (1, -1): m.merge(lathe('e', [(0, -6), (5, -5), (5, 5), (0, 6)], B, [0, 1, 1, 0], 20).transform(xf((0, 0, 1), (0, 1, 0), (-1, 0, 0), (s * 38, 0, H + 18))))
    g.merge(rbox((0, -38, 70), (78, 1.2, 106), .2, 'lens'))
    for s in (1, -1): g.merge(rbox((s * 44, 0, 70), (1.2, 66, 106), .2, 'lens'))
    return m, g


def chronometer(hr=11, mi=48):
    """Marine chronometer: mahogany box, brass bowl in a gimbal, dial up."""
    W, B, m = 'mahog', 'brass', Mesh('chron'); w = 190; h = 104
    for s in (1, -1): m.merge(rbox((0, s * (w / 2 - 6), h / 2), (w, 12, h), 2, W, 0, R)); m.merge(rbox((s * (w / 2 - 6), 0, h / 2), (12, w - 22, h), 2, W, 1, R))
    m.merge(rbox((0, 0, 5), (w - 4, w - 4, 10), 1, 'matte')); lid = rbox((0, 0, 20), (w, w, 10), 2, W, 0, R)
    for s in (1, -1): lid.merge(rbox((0, s * (w / 2 - 6), 2), (w, 12, 32), 2, W, 0, R)); lid.merge(rbox((s * (w / 2 - 6), 0, 2), (12, w - 22, 32), 2, W, 1, R))
    m.merge(lid.transform(xf((-1, 0, 0), (0, .20, .98), (0, .98, -.20), (0, w / 2 + 14, h + w / 2))))       # lid tipped back
    m.merge(lathe('bowl', [(40, 20), (62, 40), (69, 86), (72, 90), (72, 96), (64, 98), (62, 93)], B, [0, 14, 14, 1, 1, 1, 0], 72)); m.merge(dial(62, 'roman', hr, mi, 'silver', 'inkf', 'gold', 'spade', sec=41).transform(xf(o=(0, 0, 93))))
    t = np.linspace(0, 2 * math.pi, 49)[:-1]; m.merge(tube(np.column_stack([79 * np.cos(t), 79 * np.sin(t), 0 * t + 84]), 3, B, 8, closed=True))
    for s in (1, -1):
        m.merge(rbox((s * 81, 0, 84), (12, 8, 8), 1, B)); m.merge(rbox((0, s * 76, 84), (8, 10, 8), 1, B)); m.merge(rbox((s * (w / 2 + .6), -10, h * .62), (3, 34, 12), .8, B))
        for q in (1, -1): m.merge(rbox((s * (w / 2 - 8), q * (w / 2 - 8), h - 8), (20, 20, 17), 1, B))
    return m.merge(rbox((0, -w / 2 - 1, h * .66), (44, 2.4, 18), .6, B))


# ───────────── 19th century
def regulator(hr=2, mi=33, sw=.03):
    """Vienna regulator: narrow case, pendulum and weight behind the door. Dial center — origin."""
    W, m = 'walnut', Mesh('regulator'); b = lambda c, s, r=3, w=W, g=None: m.merge(rbox(c, s, r, w, g, R)); D = 130
    b((0, -8, -230), (226, 14, 720), 2, W, 2); b((0, -17, -230), (196, 4, 690), .5, 'birch', 2)
    for s in (1, -1): b((s * 107, -D / 2, -230), (14, D - 10, 720), 2, W, 2); b((s * 105, -D, -230), (24, 12, 720), 3, W, 2); m.merge(finial(58, W).transform(xf(o=(s * 112, -D / 2 - 30, 152))))
    for z in (118, -578): b((0, -D, z), (226, 12, 26), 3, W, 0)
    b((0, -D / 2 - 4, 140), (258, D + 24, 22), 6, W, 0); b((0, -D / 2 - 4, -600), (258, D + 24, 22), 6, W, 0); b((0, -D / 2, -622), (190, D - 10, 24), 8, W, 0); b((0, -D / 2, -645), (120, D - 40, 24), 8, W, 0)
    m.merge(front(prism('ped', np.array([(-108, 0), (108, 0), (60, 34), (0, 76), (-60, 34)], float), 0, 96, 0, S(W), cham=4, steps=3), -14, 150)); m.merge(finial(70, W).transform(xf(o=(0, -62, 222)))); m.merge(finial(60, W).transform(xf((1, 0, 0), (0, -1, 0), (0, 0, -1), (0, -D / 2, -656))))
    m.merge(front(dial(78, 'roman', hr, mi, 'enamel_w', 'inkf', 'blue', 'breguet', sec=10), -66, 0)); m.merge(front(bezel(78, 7, 7, 'brass'), -65, 0)); m.merge(front(lathe('drum', [(70, 0), (70, 42), (0, 42)], 'brass_old', 0, 48), -20, 0))
    u = np.array([math.sin(sw), 0, -math.cos(sw)]); m.merge(tube([np.array([0, -32, -60]), np.array([0, -32, 0]) + u * 440], 4, 'fumed', 8)); m.merge(aim(lathe('bob', [(0, -9), (46, -2), (48, 0), (46, 2), (0, 9)], 'brass', [0, 1, 1, 1, 0], 56), np.array([0, -32, 0]) + u * 455, (0, -1, 0)))
    for s in (1, -1): m.merge(tube([(s * 13, -52, -70), (s * 13, -52, -262)], .8, 'brass', 5))
    m.merge(lathe('pul', [(0, -3), (14, -3), (12, 0), (14, 3), (0, 3)], 'brass', 0, 32).transform(xf((1, 0, 0), (0, 0, 1), (0, -1, 0), (0, -52, -264)))); return m.merge(lathe('w', [(0, -372), (21, -372), (23, -369), (23, -292), (21, -289), (4, -284), (4, -276), (0, -276)], 'brass', [0, 1, 1, 1, 1, 1, 1, 0], 36).transform(xf(o=(0, -52, 0))))


def leaf(p, d, l, w, mat, lift=10.):   # carved leaf in the wall plane
    d = nrm(np.array([d[0], 0, d[1]], float)); t = np.linspace(0, 1, 9)[:, None]; n = np.array([0, -1., 0]); c = np.array([p[0], p[1], p[2]], float) + d * l * t + n * lift * np.sin(np.pi * t * .9); return strip(c, w * np.maximum(np.sin(np.pi * (t[:, 0] * .92 + .06)) ** .75, .06), 5, n, mat)


def cuckoo(hr=3, mi=0):
    """Black Forest cuckoo clock: little house, carved leaves, pine cones on chains. Striking three — the cuckoo is out."""
    W, V, m = 'fumed', 'oakd', Mesh('cuckoo'); D = 120
    m.merge(front(prism('house', np.array([(-86, -86), (86, -86), (86, 58), (0, 138), (-86, 58)], float), 0, D, 0, S(W), cham=3, steps=2), 0, 0)); a = math.atan2(80, 86); c, s = math.cos(a), math.sin(a)
    for q in (1, -1):
        for i in range(5): u = 14 + i * 30; m.merge(rbox((0, 0, 0), (33, D + 46, 8), 1.5, V, 1, R).transform(xf((q * c, 0, -s), (0, q, 0), (q * s, 0, c), (q * u * c, -D / 2 - 14, 150 - u * s + (i % 2) * 3))))
        for i in range(1, 4): u = 26 + i * 32; m.merge(leaf((q * u * c, -D - 36, 150 - u * s - 6), (q * .55, -1), 46, 24, V))
        for i in range(3): m.merge(leaf((q * (20 + i * 26), -D, -80), (q * (.25 + i * .5), -1), 52 - i * 8, 24, V, 8))
        m.merge(leaf((q * 62, -D, -56), (q * .5, 1), 60, 26, V, 6)); m.merge(leaf((q * 10, -D - 38, 150), (q * .9, 1), 66, 30, V, 14))
    m.merge(leaf((0, -D - 38, 146), (0, 1), 78, 34, V, 16)); m.merge(front(dial(46, 'roman', hr, mi, 'fumed', 'ivory', 'ivory', 'spade', rail=False, size=.30), -D - 4, -16)); m.merge(front(bezel(46, 9, 8, V), -D, -16))
    m.merge(front(prism('dr', np.vstack([[(-19, 0), (19, 0)], arch(19, 0, 26)]), 0, 1.5, 0, S('matte'), cham=0, steps=1), -D - .5, 52)); m.merge(rbox((32, -D - 13, 76), (3, 30, 44), .8, V, 2, R)); m.merge(rbox((0, -D - 18, 54), (8, 42, 4), 1, V, 1, R))
    f = np.radians(np.linspace(-90, 90, 13)); m.merge(lathe('bird', [(11 * math.cos(q) ** .8 if abs(q) < 1.56 else 0., 21 * math.sin(q)) for q in f], 'c_org', 0, 20).transform(xf((1, 0, 0), (0, .5, .87), (0, -.87, .5), (0, -D - 24, 70)))); m.merge(lathe('hd', [(8.5 * math.cos(q) if abs(q) < 1.56 else 0., 8.5 * math.sin(q)) for q in f], 'c_org', 0, 18).transform(xf(o=(0, -D - 38, 84)))); m.merge(aim(lathe('bk', [(3, 0), (0, 11)], 'c_yel', 0, 10), (0, -D - 45, 84), (0, -1, -.1)))
    g = [(r, z) for i in range(9) for r, z in ((15 * math.sin((i + .6) / 9.6 * math.pi) ** .7 + 7, -i * 11.), (15 * math.sin((i + .9) / 9.6 * math.pi) ** .7 + 10, -i * 11. - 8))]
    for x, l in ((-30, 430), (30, 300)): m.merge(chain((x, -60, -86), (x, -60, -l), 5)); m.merge(chain((x + 10, -60, -86), (x + 10, -60, -l - 190 + x), 5)); m.merge(lathe('cone', [(0, 6), *g, (0, -104)][::-1], 'pine', 0, 28).transform(xf(o=(x, -60, -l - 10))))
    m.merge(tube([(4, -34, -86), (20, -34, -210)], 2, 'fumed', 6)); return m.merge(aim(lathe('pd', [(0, -5), (25, -2), (27, 0), (25, 2), (0, 5)], V, 0, 32), (22, -34, -226), (0, -1, 0)))


def drop(hr=5, mi=52):
    """School clock: octagon and pendulum window."""
    W, m = 'honey', Mesh('drop'); o = lambda r: arc(0, 0, r, 22.5, 382.5, 9)[:-1]; m.merge(front(prism('o', o(186), 0, 62, 0, S(W), cham=9, cham_bot=1, steps=2), 0, 0)); m.merge(front(prism('o2', o(160), 0, 8, 0, S('walnut'), cham=2, steps=2), -62, 0))
    m.merge(front(dial(120, 'roman', hr, mi, 'dialw', 'inkf', 'iron', 'spade'), -74, 0)); m.merge(front(bezel(120, 12, 12, 'brass'), -70, 0)); m.merge(front(prism('b', np.array([(-92, -330), (92, -330), (104, -150), (-104, -150)], float), [26, 26, 4, 4], 54, 0, S(W), cham=6, cham_bot=1, steps=4), 0, 0))
    m.merge(front(lathe('w', [(38, 0), (0, 0)], 'matte', 0, 32), -54.5, -240)); m.merge(front(bezel(38, 8, 7, 'brass'), -54, -240)); return m.merge(front(lathe('bob', [(24, 0), (0, 5)], 'brass', 0, 32), -55, -248, 8))


# ───────────── 20th century
def station(r=190, hr=10, mi=9):
    """The workshop's master clock: all the others are set by it."""
    m = front(lathe('rim', [(r * 1.20, 0), (r * 1.22, 26), (r * 1.17, 52), (r * 1.08, 58), (r * 1.03, 46), (r * 1.0, 40)], 'honey2', [0, 12, 14, 8, 4, 0], 96), 0, 0); m.merge(front(bezel(r, 8, 9, 'brass'), -40, 0))
    m.merge(front(dial(r, 'arabic', hr, mi, 'enamel_w', 'inkf', 'iron', 'spade', name='zloyrobot'), -40, 0)); return m.merge(front(hand(r * .86, r * .012, 'baton', 'c_red', 1.2).transform(rotz(-math.radians(36 * 6), (0, 0, r * .07))), -40, 0))


def deco(hr=6, mi=21):
    """Art Deco: stepped black marble, green onyx, chrome."""
    M, O, C, m = 'marble', 'onyx', 'chrome', Mesh('deco'); b = lambda c, s, r, w: m.merge(rbox(c, s, r, w, None, R))
    b((0, 0, 9), (330, 92, 18), 2, M); b((0, 0, 21), (316, 84, 5), 1, C); b((0, 0, 92), (170, 76, 138), 3, M); b((0, 0, 168), (118, 66, 16), 3, M); b((0, 0, 178), (112, 60, 4), .8, C)
    for s in (1, -1): b((s * 106, 0, 70), (42, 64, 94), 3, O); b((s * 106, 0, 119), (46, 68, 5), 1, C); b((s * 142, 0, 48), (30, 52, 50), 3, M); b((s * 142, 0, 75), (33, 55, 4), 1, C)
    o = lambda q: arc(0, 0, q, 22.5, 382.5, 9)[:-1]; m.merge(front(prism('oc', o(68), 0, 7, 0, S(C), cham=2.4, steps=2), -38, 94)); return m.merge(front(dial(52, 'arabic', hr, mi, 'ivory', 'inkf', 'iron', 'sword', rail=False, size=.27), -45.4, 94))


def tambour(hr=12, mi=40):
    """Mantel clock, Napoleon-hat shape, 1920s."""
    x = np.linspace(-236, 236, 121); q = np.abs(x); z = np.maximum(26 + 62 * np.exp(-(np.maximum(q - 70, 0) / 78) ** 2) * (q > 0), np.where(q < 92, 96 + np.sqrt(np.maximum(92. ** 2 - q ** 2, 0)), 0)); z[[0, -1]] = 24
    m = front(prism('hat', np.vstack([[(-236, 0), (236, 0)], np.column_stack([x, z])[::-1]]), 0, 96, 0, S('walnut2'), cham=3, cham_bot=2, steps=2), 48, 8); m.merge(rbox((0, 0, 5), (500, 112, 10), 3, 'walnut', 0, R)); m.merge(front(bezel(70, 9, 9, 'brass'), -48, 103)); return m.merge(front(dial(70, 'arabic', hr, mi, 'silver', 'inkf', 'iron', 'spade'), -49, 103))


def alarm(r=46, c='ivory', hr=7, mi=2):
    """1950s alarm clock: enamel, twin bells, luminous numerals."""
    z0 = r + 12; m = front(dial(r * .90, 'arabic', hr, mi, 'cream_d', 'inkf', 'iron', 'sword', rail=False), -2, z0); m.merge(front(lathe('rim', [(r, -8), (r * 1.02, 0), (r * .99, 5), (r * .92, 5), (r * .90, .4)], 'brass', [0, 2, 1.5, 1, 0], 72), -2, z0)); m.merge(front(hand(r * .34, r * .03, 'baton', 'c_red', .4).transform(rotz(-3.4, (0, 0, .4))), -2, z0))
    m.merge(aim(lathe('b', [(0, -40), (r * .80, -40), (r * .98, -30), (r * .99, -6)], c, [0, 8, 10, 0], 64), (0, 0, z0), (0, -1, 0)))
    for s in (1, -1):
        m.merge(aim(lathe('bell', [(r * .40, 0), (r * .42, 1), (r * .36, r * .2), (r * .18, r * .32), (0, r * .34)], 'brass', [0, .3, 4, 4, 0], 40), (s * r * .52, 19, r * 1.88 + 12), (s * .55, 0, 1))); m.merge(tube([(s * r * .6, 10, r * .34), (s * r * .85, 4, 0)], 4, 'brass', 10))
    t = np.radians(np.linspace(0, 180, 17)); m.merge(tube(np.column_stack([r * .42 * np.cos(t), 0 * t + 19, r * 2.15 + 12 + r * .30 * np.sin(t)]), 2.6, 'brass', 8)); return m.merge(tube([(0, 19, r * 1.9 + 10), (0, 19, r * 2.2 + 12)], 2, 'steel', 8))


def flip(hr='10', mi='09', c='c_org'):
    """Flip clock, 1970s."""
    m = front(prism('fl', rect(-96, 0, 96, 92), 26, 88, 0, S(c), cham=5, cham_bot=5, steps=8), 44, 8); m.merge(rbox((0, 0, 5), (120, 60, 12), 3, 'black')); m.merge(front(prism('wn', rect(-82, 14, 82, 78), 14, 1.2, 0, S('matte'), cham=.4, steps=6), -43.6, 8))
    for x, s in ((-37, hr), (37, mi)):
        for z, h in ((38.6, 25), (64.6, 25)): m.merge(rbox((x, -45.6, 8 + z - 5.6), (62, 2, h), .8, 'black'))
        k = Mesh('d'); carve_flat(k, glyphs(s, 56), 'ivory', 0); m.merge(front(k, -46.9, 54, x)); m.merge(rbox((x, -47.2, 54), (62, .8, 1.1), .1, 'matte'))
    return m.merge(aim(grip([(13, 0), (13, 9), (11, 11), (0, 11)], 'black', (0,), 36, .5, [0, .6, 1, 0], 108), (96, 6, 54), (1, 0, 0)))


def sunburst(hr=9, mi=14):
    """1960s sunburst: walnut and brass rays."""
    m = Mesh('sun')
    for i in range(24): l, w = ((250, 13) if i % 2 == 0 else (190, 7)); m.merge(front(prism('r', np.array([(-w * .35, 60), (w * .35, 60), (w, l - 24), (0, l), (-w, l - 24)], float), 0, 8, 0, S('walnut2' if i % 2 == 0 else 'brass'), cham=1.2, steps=1).transform(rotz(i * math.pi / 12)), -16 - (i % 2) * 6, 0))
    m.merge(front(lathe('b', [(74, 0), (76, 30), (70, 36), (64, 34)], 'brass', [0, 4, 4, 0], 64), 0, 0)); return m.merge(front(dial(65, 'bars', hr, mi, 'ivory', 'inkf', 'iron', 'baton', rail=False), -33, 0))


def kitchen(hr=8, mi=4):
    """Kitchen clock, 1930s: light-blue faience, timer below."""
    m = front(prism('k', rect(-104, -168, 104, 110), 62, 44, 0, S('faience'), cham=10, cham_bot=1, steps=10), 0, 0); m.merge(front(dial(84, 'arabic', hr, mi, 'enamel_w', 'inkf', 'iron', 'sword'), -45, 8)); m.merge(front(bezel(84, 6, 7, 'chrome'), -44, 8)); m.merge(front(dial(27, 'bars', 2, 0, 'enamel_w', 'inkf', 'iron', 'baton', rail=False), -45, -122)); return m.merge(front(bezel(27, 4, 5, 'chrome'), -44, -122))


def pocket(r=26, case='chrome', nums='roman', face='enamel_w', hr=3, mi=8, l=0., style='spade'):
    """Pocket watch: hangs on a chain; origin — top of the chain."""
    z = -l - r * 1.62; m = front(lathe('cs', [(0, -r * .34), (r * .7, -r * .32), (r * 1.06, -r * .10), (r * 1.10, 0), (r * 1.04, r * .10), (r * .98, r * .09), (r * .96, .2)], case, [0, r * .3, r * .12, r * .08, r * .05, .3, 0], 56), 0, z)
    m.merge(front(dial(r * .96, nums, hr, mi, face, 'ivory' if face in ('matte', 'teal') else 'inkf', 'blue' if face == 'enamel_w' else 'gold', style, sec=20 + r), 0, z)); m.merge(lathe('cr', [(r * .12, r * 1.06), (r * .12, r * 1.18), (r * .20, r * 1.20), (r * .20, r * 1.38), (0, r * 1.42)], case, .3, 20).transform(xf(o=(0, 0, z))))
    t = np.linspace(0, 2 * math.pi, 25)[:-1]; m.merge(tube(np.column_stack([r * .34 * np.cos(t), 0 * t, z + r * 1.36 + r * .30 * np.sin(t)]), r * .055, case, 8, closed=True)); return m.merge(chain((0, 0, 0), (0, 0, z + r * 1.62), 3.4)) if l else m


def hourglass(r=34, h=150):
    """Hourglass. → (stand with sand, glass)"""
    m, g = Mesh('hg'), Mesh('hgg')
    for z in (0, h): m.merge(lathe('pl', [(0, z), (r + 14, z), (r + 16, z + 2), (r + 16, z + 7), (r + 12, z + 11), (0, z + 11)], 'mahog', [0, 1, 1.5, 2, 2, 0], 56))
    for i in range(3): a = i * 2.094 + .5; m.merge(lathe('p', [(5, 11), (5, 18), (3, 22), (5.5, h * .5 + 5), (3, h - 11), (5, h - 7), (5, h)], 'mahog', [0, 1, 2, 30, 2, 1, 0], 20).transform(xf(o=((r + 7) * math.cos(a), (r + 7) * math.sin(a), 0))))
    c = h / 2 + 5; u = np.linspace(-1, 1, 41); rr = 2.6 + (r - 6) * np.sin(np.pi * np.clip(np.abs(u) * .93, 0, 1) * .62) ** 1.5 / math.sin(np.pi * .93 * .62) ** 1.5; zz = c + u * (h / 2 - 7); o = np.column_stack([rr, zz]); g.merge(lathe('gl', [(0, zz[0] - .5), *o, (0, zz[-1] + .5)], 'lens', 0, 48)); g.merge(lathe('gi', [(0, zz[0] + .9), *(o[1:-1] - (1.1, 0)), (0, zz[-1] - .9)][::-1], 'lens', 0, 48))
    q = lambda z: float(np.interp(z, zz, rr)) - 1.6; lo, up = zz[0] + 1.2, c + 26; m.merge(lathe('s1', [(0, lo), (q(lo + 1), lo), (q(lo + 9), lo + 9), (q(lo + 16), lo + 16), (0, lo + 34)], 'sand', [0, 0, 0, 2, 0], 40)); m.merge(lathe('s2', [(0, c - 1), *[(q(z), z) for z in np.linspace(c, up, 8)], (0, up - 9)], 'sand', 0, 40)); m.merge(tube([(0, 0, lo + 30), (0, 0, c)], .5, 'sand', 6)); return m, g
