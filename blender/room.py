"""Room "Three Generations", mm. Grandfather: mahogany — display cabinet, longcase clock, armchair. Father: oak apothecary chest, radio, green lamp.
Grandson: painted metal locker and open rack. Everything beyond the workbench: baked as one piece (bake.py)."""
from shop import *
import shop, clocks
from clocks import S, front, quads, glyphs, finial, chain, arch


def panel(w, h, W, V, t=22, st=58, knob=0):
    """Raised-panel door facing −Y, center at the origin; knob: −1/1 — handle on the left/right."""
    m = rbox((0, 0, 0), (w - 8, t * .5, h - 8), 1, W, 2, R)
    for s in (1, -1): m.merge(rbox((s * (w / 2 - st / 2), -t * .3, 0), (st, t, h), 3, W, 2, R)); m.merge(rbox((0, -t * .3, s * (h / 2 - st / 2)), (w - st * 2 + 2, t, st), 3, W, 0, R))
    m.merge(rbox((0, -t * .28, 0), (w - st * 2 - 26, t * .6, h - st * 2 - 26), 9, V, 2, R))
    if knob: m.merge(aim(lathe('k', [(5, 0), (5, 8), (12, 14), (12, 19), (8, 24), (0, 25)], 'brass_old', [0, 1, 2, 2, 3, 0], 24, steps=2), (knob * (w / 2 - st / 2), -t * .8, h * .06), (0, -1, 0))); m.merge(rbox((knob * (w / 2 - st / 2), -t * .82, h * .06 - 48), (14, 2, 30), .6, 'brass_old'))
    return m


def vitrine():
    """Grandfather, 1900s: mahogany display cabinet. Back — y = 0, floor — z = 0."""
    W, V, m = 'mahog', 'mahog2', Group('vitrine'); b = lambda c, s, r=4, w=W, g=None: m.merge(rbox(c, s, r, w, g, R)); D = 420
    b((0, -D / 2, 450), (690, D, 740), 4, W, 2); b((0, -D / 2 - 4, 50), (716, D + 18, 100), 6, W, 0); b((0, -D / 2 - 4, 112), (706, D + 10, 26), 8, V, 0); b((0, -D / 2 - 8, 836), (738, D + 34, 34), 9, V, 0); b((0, -D / 2 - 4, 812), (712, D + 14, 18), 5, W, 0)
    for s in (1, -1):
        m.put(panel(316, 660, W, V, knob=-s), s * 160, -D - 2, 462)
        m.merge(lathe('c', [(19, 126), (19, 146), (14, 154), (17, 200), (13, 470), (17, 740), (14, 780), (19, 786), (19, 802)], V, [0, 2, 2, 60, 200, 60, 2, 2, 0], 24).transform(xf(o=(s * 338, -D - 2, 0))))
    z0, H = 853., 1130.; b((0, -10, z0 + H / 2), (660, 14, H), 1, V, 2)
    for s in (1, -1): b((s * 331, -165, z0 + H / 2), (24, 320, H), 3, W, 2)
    sh = [z0 + 8, z0 + 408, z0 + 760, z0 + H - 8]
    for z in sh: b((0, -164, z), (640, 300, 20), 2, V, 0)
    for s in (1, -1):                  # glass doors with Gothic glazing bars
        c = s * 170; w, y = 336, -330
        for q in (1, -1): b((c + q * (w / 2 - 19), y, z0 + H / 2), (38, 22, H - 4), 3, W, 2); b((c, y, z0 + H / 2 + q * (H / 2 - 26)), (w - 74, 22, 48), 3, W, 0)
        b((c, y, z0 + 330), (w - 74, 14, 12), 2, W, 0); b((c, y, z0 + 185), (11, 14, 280), 2, W, 2); iw = w / 2 - 38; b((c, y, z0 + 560), (11, 14, 450), 2, W, 2)
        for q in (1, -1):
            for e in (0, 1): t = np.linspace(0, 1, 17); x = (iw * np.sin(t * math.pi / 2)) if e else iw * (1 - np.sin(t * math.pi / 2)); m.merge(strip(np.column_stack([c + q * x, np.full(17, y), z0 + 780 + 262 * (1 - np.cos(t * math.pi / 2))]), 11, 14, (0, -1, 0), W))
        m.merge(aim(lathe('k', [(5, 0), (5, 8), (11, 14), (11, 18), (0, 22)], 'brass_old', [0, 1, 2, 2, 0], 20, steps=2), (s * 21, y - 11, z0 + 470), (0, -1, 0)))
    for i, (w, d, h) in enumerate(((716, 356, 26), (752, 384, 30), (790, 410, 20))): b((0, -d / 2, z0 + H + (12, 40, 64)[i]), (w, d, h), 8, (W, V, W)[i], 0)
    ol = np.array([(-330, 0), (330, 0), (330, 14), (70, 92), (52, 70), (-52, 70), (-70, 92), (-330, 14)], float); m.merge(front(prism('p', ol, [0, 0, 3, 10, 12, 12, 10, 3], 34, 0, S(W), cham=6, steps=4), -330, z0 + H + 74)); m.merge(finial(110, 'brass_old').transform(xf(o=(0, -350, z0 + H + 144))))
    for z in sh[1:]: m.merge(rbox((0, -292, z - 15), (560, 9, 7), 2, 'strip', 0)); b((0, -308, z - 16), (636, 10, 34), 2, W, 0)      # lamp behind the rail
    return m, [z + 10 for z in sh[:3]]


def apothecary(w=1180, D=390, H=900):
    """Father, 1930s: honey-oak apothecary chest, enamel number plates, faience knobs."""
    W, V, m = 'honey2', 'honey', Group('apothecary'); b = lambda c, s, r=4, w_=W, g=None: m.merge(rbox(c, s, r, w_, g, R)); b((0, -D / 2, H / 2 + 30), (w - 10, D - 12, H - 70), 3, W, 0); b((0, -D / 2 - 6, H - 16), (w + 44, D + 34, 34), 8, V, 0); b((0, -D / 2 - 2, 96), (w + 12, D + 12, 24), 6, W, 0)
    for x in (-w / 2 + 50, w / 2 - 50):
        for y in (-40, -D + 40): m.merge(lathe('leg', [(0, 0), (16, 0), (24, 14), (20, 30), (30, 60), (26, 84)], W, [0, 2, 8, 6, 14, 0], 28, steps=3).transform(xf(o=(x, y, 0))))
    for s in (1, -1): b((s * (w / 2 - 14), -D + 2, H / 2 + 30), (30, 20, H - 90), 3, W, 2)
    k = 0; z = H - 42.
    for rows, cols, rh in ((4, 9, 92.), (2, 5, 118.), (1, 3, 152.)):
        dw = (w - 64) / cols
        for i in range(rows):
            for j in range(cols):
                k += 1; o = float(R.choice([0, 0, 0, 0, 3, 9])); o = {11: 74., 29: 40., 44: 96.}.get(k, o); x = -w / 2 + 32 + dw * (j + .5); c = z - rh / 2; y = -D + 2 - o
                b((x, y, c), (dw - 8, 20, rh - 8), 3, V, 0)
                if o > 30: b((x, y + 56, c - 8), (dw - 24, 104, rh - 28), 1, 'birch', 1)
                q = min(dw * .30, 46); m.merge(front(lathe('pl', [(q, 0), (q, 1.6), (q - 2, 2.4), (0, 2.4)], 'enamel_w', [0, .4, .6, 0], 28).transform(xf((1, 0, 0), (0, .48, 0), (0, 0, 1))), y - 10, c + rh * .20, x)); t = Mesh('n'); carve_flat(t, glyphs(str(k), q * .52), 'inkf', 0); m.merge(front(t, y - 12.8, c + rh * .20, x))
                for s in ((0,) if cols > 5 else (-.28, .28)): m.merge(aim(lathe('k', [(4, 0), (4, 6), (12, 11), (14, 18), (9, 24), (0, 26)], 'enamel_w', [0, 1, 3, 4, 5, 0], 24, steps=2), (x + s * dw, y - 10, c - rh * .20), (0, -1, 0)))
            z -= rh
    return m


def locker(w=620, D=430, H=1760):
    """The grandson found it at a sale: 1950s metal locker, paint peeling."""
    P, m = 'cream', Group('locker'); b = lambda c, s, r=4, w_=P: m.merge(rbox(c, s, r, w_, None, R)); b((0, -D / 2, H / 2 + 45), (w, D, H - 90), 9)
    for x in (-w / 2 + 36, w / 2 - 36):
        for y in (-40, -D + 36): m.merge(lathe('leg', [(0, 0), (13, 0), (15, 3), (21, 92)], 'iron', [0, 1, 4, 0], 20).transform(xf(o=(x, y, 0))))
    for s in (1, -1):
        dw = w / 2 - 12; m.merge(front(prism('door', rect(-dw / 2, -H / 2 + 62, dw / 2, H / 2 - 66), 20, 17, 0, S(P), cham=3, cham_bot=1, steps=5), -D, H / 2 + 45, s * (w / 4 - 1)))
        for q in (1, -1):
            for i in range(6): m.merge(rbox((s * (w / 4 - 1), -D - 19, H / 2 + 45 + q * (H / 2 - 170) + i * 20 - 50), (150, 9, 11), 4, P)); m.merge(rbox((s * (w / 4 - 1), -D - 17.6, H / 2 + 45 + q * (H / 2 - 170) + i * 20 - 58), (146, 1, 4), .3, 'matte'))
        for z in (300, 1500): m.merge(lathe('hg', [(0, 0), (7, 0), (7, 84), (0, 84)], 'iron', [0, 1, 1, 0], 14).transform(xf(o=(s * (w / 2 - 1), -D - 8, z))))
    m.merge(rbox((22, -D - 21, 985), (26, 7, 150), 3, 'chrome')); m.merge(rbox((34, -D - 38, 985), (15, 28, 110), 7, 'chrome')); m.merge(aim(lathe('lk', [(9, 0), (9, 5), (0, 6)], 'brass', [0, 1, 0], 24), (22, -D - 24, 880), (0, -1, 0)))
    for x, z, a, b_, r, c in ((-150, 1210, 110, 150, 4, 'page'), (-105, 1060, 92, 70, -7, 'c_yel'), (-195, 1040, 74, 96, 3, 'paper')):      # notes under magnets
        m.merge(front(rbox((0, 0, 0), (a, b_, .8), .2, c).transform(rotz(math.radians(r))), -D - 18.4, z, x)); m.merge(front(lathe('mg', [(8, 0), (8, 4), (6, 5), (0, 5)], 'c_red', [0, .5, .5, 0], 20), -D - 19, z + b_ * .40, x)); t = Mesh('t'); g = np.random.default_rng(int(z)); quads(t, [rect(-a * .38, b_ * (.22 - i * .11), a * g.uniform(.05, .38), b_ * (.22 - i * .11) + 2.4) for i in range(6)], 'ink', 0); m.merge(front(t.transform(rotz(math.radians(r))), -D - 19.2, z, x))
    return m


def kbox(w, d, h, c='kraft', tape=True):
    m = rbox((0, 0, h / 2), (w, d, h), 2, c, 0, R)
    if tape: m.merge(rbox((0, 0, h + .2), (46, d + 1, .6), .1, 'paper')); m.merge(rbox((0, -d / 2 - .3, h - 24), (46, .8, 48), .1, 'paper'))
    m.merge(rbox((w * .18, -d / 2 - .5, h * .42), (w * .36, .9, min(h * .34, 60)), .1, 'page')); t = Mesh('t'); quads(t, [rect(-w * .13, 6 - i * 10, w * (.04 + .09 * R.random()), 9.5 - i * 10) for i in range(3)], 'ink', 0); return m.merge(front(t, -d / 2 - 1.2, h * .42, w * .18))


def bins(w, d, h, cols=3, rows=2):     # plastic parts cabinet with colored drawers
    m = rbox((0, 6, h / 2), (w, d - 12, h), 3, 'iron')
    for i in range(rows):
        for j in range(cols): m.merge(rbox((-w / 2 + w / cols * (j + .5), -d / 2 + 4, h / rows * (i + .5)), (w / cols - 7, 18, h / rows - 8), 3, ('c_blu', 'c_org', 'c_grn', 'c_yel', 'c_red')[int(R.integers(0, 5))])); m.merge(rbox((-w / 2 + w / cols * (j + .5), -d / 2 - 6, h / rows * (i + .62)), (w / cols * .5, 1.4, h / rows * .22), .2, 'page'))
    return m


def rack(w=980, D=360, H=1880):
    """Grandson: rack — black uprights, light boards, boxes of movements."""
    m = Group('rack'); Z = (120, 500, 880, 1250, 1600, H - 20)
    for x in (-w / 2, w / 2):
        for y in (-20, -D + 20): m.merge(rbox((x, y, H / 2), (30, 30, H), 2, 'iron', 2))
        for z in Z: m.merge(rbox((x, -D / 2, z - 22), (22, D - 50, 22), 2, 'iron', 1))
    for z in Z: m.merge(rbox((0, -D / 2, z), (w - 34, D, 26), 3, 'birch', 0, R))
    return m, [z + 13 for z in Z[:-1]]


def radio(w=430, h=290, d=210):
    """Tube radio: walnut case with rounded shoulders, cloth, warm dial."""
    W, m = 'walnut2', Mesh('radio'); m = front(prism('r', rect(-w / 2, 0, w / 2, h), [8, 8, 62, 62], d, 0, S(W), cham=7, cham_bot=4, steps=9), d / 2, 12); m.merge(rbox((0, 0, 8), (w + 14, d + 12, 16), 4, 'walnut', 0, R))
    for x in (-78, 78): m.merge(front(prism('cl', rect(-62, 0, 62, 128), [4, 4, 30, 30], 1.5, 0, S('cloth_r'), cham=.4, steps=7), -d / 2 + .4, 140, x))
    for i in range(7): m.merge(rbox((-132 + i * 44, -d / 2 - 3, 204), (6, 7, 128), 2.5, 'walnut', 2, R))
    m.merge(rbox((0, -d / 2 - 2, 100), (290, 7, 52), 3, 'brass')); m.merge(rbox((0, -d / 2 - 5, 100), (274, 3, 38), 1, 'glow')); t = Mesh('t'); quads(t, [rect(-128 + i * 8, -14, -127 + i * 8, -14 + (12 if i % 4 == 0 else 7)) for i in range(33)] + [rect(-128, 8, 128, 9.4), rect(38, -18, 39.6, 18)], 'inkf', 0)
    m.merge(front(t, -d / 2 - 7, 100))
    for x in (-150, -50, 50, 150): m.merge(aim(grip([(19, 0), (19, 12), (16, 16), (0, 16)], 'ivory', (0,), 24, .9, [0, 1, 2, 0], 72), (x, -d / 2, 44), (0, -1, 0)))
    return m


def banker():
    """Father's green lamp."""
    m = lathe('b', [(0, 0), (92, 0), (95, 4), (88, 14), (40, 24), (18, 34), (12, 60), (9, 64)], 'brass', [0, 1, 4, 8, 20, 8, 2, 0], 64); m.merge(lathe('s', [(9, 60), (14, 76), (8, 92), (7.5, 250), (13, 262), (9, 276), (9, 300)], 'brass', [0, 8, 6, 20, 6, 4, 0], 32)); n = 25; t = np.radians(np.linspace(4, 176, n)); o = np.column_stack([np.cos(t) * 74, np.sin(t) * 62])
    for L, k in ((1., 0), (.955, 1)):  # lampshade: half of an oval cylinder, green outside, white inside
        q = o * L; X = np.array([np.column_stack([np.full(n, x), q[:, 0] - 18, q[:, 1] + 262]) for x in (-138, 138)]); N = np.tile(np.column_stack([0 * t, np.cos(t) / 74, np.sin(t) / 62])[None], (2, 1, 1)) * (-1 if k else 1); s = Mesh('sh'); s.grid(X, nrm(N), X[..., :2] / T, ['white' if k else 'shade']); m.merge(s)
    for s in (1, -1): V = np.column_stack([np.full(n, s * 138.), o[:, 0] - 18, o[:, 1] + 262]); m.add(V, np.tile([s, 0, 0.], (n, 1)), V[:, 1:] / T, [tuple(range(n))], 'shade', V[:, 1:])
    m.merge(tube([(0, 0, 300), (0, -18, 322)], 5, 'brass', 12)); m.merge(tube([(-100, -18, 294), (100, -18, 294)], 11, 'tube', 14)); return m.merge(chain((60, -40, 262), (60, -40, 170), 5))


def cushion(c, s, mat, p=.34, n=28, puff=0.):     # cushion: superellipsoid
    u, v = np.linspace(-np.pi / 2, np.pi / 2, n), np.linspace(-np.pi, np.pi, n * 2); f = lambda x, q: np.sign(x) * np.abs(x) ** q; U, V = np.meshgrid(u, v, indexing='ij'); h = np.array(s) / 2
    X = np.stack([h[0] * f(np.cos(U), p) * f(np.cos(V), p), h[1] * f(np.cos(U), p) * f(np.sin(V), p), h[2] * f(np.sin(U), p)], -1); N = np.stack([f(np.cos(U), 2 - p) * f(np.cos(V), 2 - p) / h[0], f(np.cos(U), 2 - p) * f(np.sin(V), 2 - p) / h[1], f(np.sin(U), 2 - p) / h[2]], -1)
    X = X + np.array(c, float); m = Mesh('cu'); m.grid(X, nrm(N), np.stack([V * h[0] / T * .6, U * h[2] / T], -1), [mat] * (n - 1)); return m


def armchair():
    """Grandfather's armchair: tan leather, nails along the edge."""
    C, m = 'cognac', Group('chair'); m.merge(cushion((0, 30, 300), (620, 620, 230), C, .22)); m.merge(cushion((0, -20, 440), (500, 560, 150), C, .34)); b = cushion((0, 0, 0), (640, 190, 720), C, .30); b.transform(xf((1, 0, 0), (0, .97, .24), (0, -.24, .97), (0, 330, 690))); m.merge(b)
    for i in range(3):                 # tufting: recessed buttons
        for j in range(4 - i % 2): x, z = (j - (3 - i % 2) / 2) * 135, 560 + i * 130; m.merge(aim(lathe('bt', [(11, 0), (8, 5), (0, 6)], 'cognac2', [0, 2, 0], 16), (x, 232 + (z - 690) * .247 - 2, z), (0, -.97, .24)))
    for s in (1, -1):
        m.merge(cushion((s * 330, -10, 400), (150, 640, 420), C, .28)); m.merge(cushion((s * 336, -10, 610), (190, 660, 110), C, .5)); t = np.linspace(0, 2 * np.pi, 19)[:-1]
        for a in t: m.merge(aim(lathe('nl', [(5, 0), (4, 3), (0, 4)], 'brass_old', [0, 1, 0], 10, steps=2), (s * 336 + 74 * math.cos(a), -337, 612 + 40 * math.sin(a)), (0, -1, 0)))
        for y_ in (-230, 290): m.merge(lathe('lg', [(0, 0), (16, 0), (18, 4), (30, 120), (34, 190)], 'mahog', [0, 1, 4, 20, 0], 20).transform(xf(o=(s * 270, y_, 0))))
    return m


def stool(h=560):
    m = lathe('st', [(0, h - 44), (150, h - 44), (166, h - 34), (168, h - 12), (158, h), (60, h - 7), (0, h - 9)], 'honey', [0, 4, 10, 10, 10, 60, 0], 64); m.merge(lathe('sc', [(0, 250), (17, 250), (17, h - 44)], 'iron', [0, 1, 0], 20)); m.merge(lathe('hb', [(0, 258), (44, 258), (46, 300), (28, 312), (18, 312)], 'iron', [0, 3, 3, 2, 0], 28))
    for i in range(4): a = i * math.pi / 2 + .6; m.merge(tube([(34 * math.cos(a), 34 * math.sin(a), 290), (110 * math.cos(a), 110 * math.sin(a), 250), (170 * math.cos(a), 170 * math.sin(a), 120), (205 * math.cos(a), 205 * math.sin(a), 0)], 13, 'iron', 12))
    t = np.linspace(0, 2 * np.pi, 49)[:-1]; return m.merge(tube(np.column_stack([172 * np.cos(t), 172 * np.sin(t), 0 * t + 130]), 7, 'iron', 8, closed=True))


def key(L=92, c='iron'):               # hangs from its bow, pointing down
    t = np.linspace(0, 2 * np.pi, 21)[:-1]; m = tube(np.column_stack([L * .15 * np.cos(t), 0 * t, -L * .13 + L * .17 * np.sin(t)]), L * .030, c, 8, closed=True); m.merge(tube([(0, 0, -L * .29), (0, 0, -L)], L * .034, c, 8)); m.merge(lathe('cl', [(L * .05, -L * .36), (L * .07, -L * .34), (L * .05, -L * .31)], c, 0, 14))
    for z, w in ((.94, .20), (.82, .15)): m.merge(rbox((L * w / 2, 0, -L * z), (L * w, L * .035, L * .08), .4, c))
    return m


def keyboard():
    """Board with hooks: winding keys and door keys."""
    m = rbox((0, -8, 0), (330, 16, 62), 4, 'oakd', 0, R)
    for i in range(7):
        x = -132 + i * 44; m.merge(tube([(x, -14, 4), (x, -30, 2), (x, -34, 10)], 2, 'brass_old', 8))
        for j in range(int(R.integers(0, 3)) if i not in (1, 4) else 2): m.merge(key(float(R.uniform(54, 110)), ('iron', 'brass_old', 'steel')[int(R.integers(0, 3))]).transform(rotz(float(R.uniform(-.5, .5)))).transform(xf((.995, 0, .1 * (j - .5)), (0, 1, 0), (-.1 * (j - .5), 0, .995), (x + j * 3, -30 - j * 3, 12))))
    return m


def drawing(w, h, seed=0, frame='mahog'):
    """Framed technical drawing of a movement."""
    m = Mesh('dr'); g = np.random.default_rng(seed); m.merge(rbox((0, -5, 0), (w, 6, h), .5, 'page'))
    for s in (1, -1): m.merge(rbox((s * (w / 2 + 9), -10, 0), (22, 20, h + 40), 4, frame, 2, R)); m.merge(rbox((0, -10, s * (h / 2 + 9)), (w, 20, 22), 4, frame, 0, R))
    k = Mesh('k'); r = min(w, h) * .33
    for q in (1., .93, .30): k.merge(lathe('c', [(r * q + .9, 0), (r * q, 0)], 'ink', 0, 64))
    for _ in range(5):
        a, q, e = g.uniform(0, 6.28), r * g.uniform(.2, .6), r * g.uniform(.16, .36)
        for i in (1., .8): k.merge(lathe('c', [(e * i + .7, 0), (e * i, 0)], 'ink', 0, 48).transform(xf(o=(q * math.cos(a), q * math.sin(a), 0))))
        quads(k, [clocks.turn(rect(e, -.8, e * 1.12, .8), f, q * math.cos(a), q * math.sin(a)) for f in np.linspace(0, 6.283, 41)[:-1]], 'ink', 0)
    quads(k, [rect(-w * .46, -.4, w * .46, .4), rect(-.4, -h * .46, .4, h * .46)] + [rect(-w * .40, -h * .40 - i * 9, w * g.uniform(-.2, .3), -h * .40 - i * 9 + 1.6) for i in range(3)], 'ink', 0); return m.merge(front(k, -8.6, 0))


def suitcase(w=470, d=300, h=150):
    m = rbox((0, 0, h / 2), (w, d, h), 12, 'cognac2'); m.merge(rbox((0, 0, h * .56), (w + 2, d + 2, 5), 1, 'iron'))
    for x in (-w * .30, w * .30): m.merge(rbox((x, 0, h / 2), (30, d + 4, h + 4), 3, 'cognac')); m.merge(rbox((x, -d / 2 - 4, h * .58), (36, 5, 30), 1, 'brass_old'))
    t = np.linspace(0, np.pi, 17); m.merge(tube(np.column_stack([54 * np.cos(t), -d / 2 - 2 - 26 * np.sin(t), 0 * t + h * .44]), 6, 'cognac', 10))
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (14, h - 14): m.merge(rbox((x * (w / 2 - 13), y * (d / 2 - 13), z), (32, 32, 32), 9, 'brass_old'))
    return m


def bits(n, seed, w=200, d=120):       # wheels and plates scattered on a shelf
    g = np.random.default_rng(seed); m = Mesh('bits')
    for i in range(n): m.merge(gear(g.uniform(14, 46), int(g.integers(30, 60)), 3, ('brass', 'brass_old', 'steel')[i % 3], int(g.integers(3, 6)), None, 'brass').transform(xf(*tilt(g.uniform(-.1, .1), g.uniform(-.1, .1)), (g.uniform(-w, w) / 2, g.uniform(-d, d) / 2, 4 + i * 2.5))))
    return m


def far():
    g = Group('room'); W = X1 - X0; R.bit_generator.state = np.random.default_rng(11).bit_generator.state
    def wall(a, b, n, mat, dens, holes=()):     # rectangle a→b in the plane with normal n, with cutouts
        ax = int(np.argmax(np.abs(n))); u, v = [(1, 2), (0, 2), (0, 1)][ax]; ol = rect(a[u], a[v], b[u], b[v]); vo, fo = triangulate(ol, [rect(*h) for h in holes], 0)
        P = np.zeros((len(vo), 3)); P[:, ax] = a[ax]; P[:, u], P[:, v] = vo[:, 0], vo[:, 1]; m = Mesh('w'); m.add(P, np.tile(np.asarray(n, float), (len(vo), 1)), vo / T, fo, mat, vo); g.merge(m, dens)
    WY0, WY1, WZ0, WZ1 = 150., 1750., FL + 850, FL + 2250
    wall((X0, Y1, FL), (X1, Y1, CE), (0, -1, 0), 'wall', .16); wall((X0, Y0, FL), (X1, Y0, CE), (0, 1, 0), 'wall', .07); wall((X1, Y0, FL), (X1, Y1, CE), (-1, 0, 0), 'wall', .12); wall((X0, Y0, FL), (X0, Y1, CE), (1, 0, 0), 'wall', .15, [(WY0, WZ0, WY1, WZ1)])
    wall((X0, Y0, CE), (X1, Y1, CE), (0, 0, -1), 'ceil', .07); wall((X0, Y0, FL - 6), (X1, Y1, FL - 6), (0, 0, 1), 'iron', .02)
    x = X0
    while x < X1:                                # floor: staggered boards
        y = Y0 - R.uniform(0, 1500)
        while y < Y1:
            L = R.uniform(1300, 2100); a, b = max(y, Y0), min(y + L, Y1)
            if b - a > 5: g.merge(rbox((x + 70, (a + b) / 2, FL - 5), (138.6, b - a - 1.5, 10), 1.5, ('oak', 'oak2')[int(R.integers(0, 2))], 1, R, skip='z-x-x+y-y+'), .30)
            y += L
        x += 140
    for y in (-700, 500, 1700): g.merge(rbox(((X0 + X1) / 2, y, CE - 70), (W, 130, 140), 6, 'beam', 0, R, skip='z+'), .12)
    # panelling along the lower walls: rebated boards, skirting and a rail
    PH = 820
    for (p, q, fx, ax) in ((X0, X1, Y1, 0), (X0, X1, Y0, 0), (Y0, Y1, X0, 1), (Y0, Y1, X1, 1)):
        s = -1 if fx in (Y1, X1) else 1; n = round((q - p) / 95); w = (q - p) / n; pt = lambda u, o, z: (u, fx + s * o, z) if ax == 0 else (fx + s * o, u, z); sz = lambda l, d, h: (l, d, h) if ax == 0 else (d, l, h)
        for i in range(n): g.merge(rbox(pt(p + w * (i + .5), 6, FL + PH / 2), sz(w - .5, 12, PH), 3, 'sage', 2, skip='z-'), .12)
        g.merge(rbox(pt((p + q) / 2, 12, FL + 70), sz(q - p, 24, 140), 5, 'sage', ax), .12); g.merge(rbox(pt((p + q) / 2, 16, FL + PH + 8), sz(q - p, 34, 34), 8, 'sage', ax), .18)
    # window: reveals, glazing bars, sill, yard
    yc, zc = (WY0 + WY1) / 2, (WZ0 + WZ1) / 2; ww, wh = WY1 - WY0, WZ1 - WZ0
    for y in (WY0, WY1): g.merge(rbox((X0 - 70, y, zc), (150, 14, wh + 14), 2, 'paint', 2), .2)
    for z in (WZ0, WZ1): g.merge(rbox((X0 - 70, yc, z), (150, ww + 14, 14), 2, 'paint', 1), .2)
    for i in range(5): g.merge(rbox((X0 - 60, WY0 + ww * i / 4, zc), (44, 46 if i % 2 == 0 else 26, wh), 4, 'paint', 2), .3)
    for i in range(4): g.merge(rbox((X0 - 60, yc, WZ0 + wh * i / 3), (40, ww, 46 if i in (0, 3) else 24), 4, 'paint', 1), .3)
    g.merge(rbox((X0 + 70, yc, WZ0 - 14), (260, ww + 160, 34), 5, 'honey2', 1, R), .3)
    for y in (WY0 - 45, WY1 + 45): g.merge(rbox((X0 + 8, y, zc), (22, 90, wh + 180), 4, 'paint', 2), .2)
    g.merge(rbox((X0 + 10, yc, WZ1 + 45), (26, ww + 200, 90), 4, 'paint', 1), .2)
    s = Mesh('sky'); s.add(np.array([(X0 - 420, WY0 - 900, WZ0 - 700), (X0 - 420, WY1 + 900, WZ0 - 700), (X0 - 420, WY1 + 900, WZ1 + 700), (X0 - 420, WY0 - 900, WZ1 + 700)]), np.tile([1., 0, 0], (4, 1)), np.zeros((4, 2)), [(0, 1, 2, 3)], 'sky', np.array([(0, 0), (3400, 0), (3400, 2800), (0, 2800)])); g.merge(s, .1)
    Z = WZ0 + 3; g.put(plant(26, 1.), X0 + 90, 420, Z, 0, .5); g.put(plant(18, .72, 9), X0 + 100, 1560, Z, 40, .5); g.put(jar(40, 110, 'amber', 'brass_old'), X0 + 90, 860, Z, 80, .5); g.put(jar(30, 84, 'faience'), X0 + 100, 960, Z, 60, .5); g.put(bits(6, 4, 120, 110), X0 + 110, 1200, Z, 0, .5)
    rz = WZ0 + 1010; g.merge(tube([(X0 + 26, WY0 - 60, rz), (X0 + 26, WY1 + 60, rz)], 7, 'brass', 10), .5)      # pocket watches in the window, facing the room
    P = [(250, 30, 'chrome', 'roman', 'enamel_w', 5, 12, 150, 'spade'), (470, 25, 'gold', 'arabic', 'enamel_w', 1, 34, 260, 'sword'), (690, 34, 'brass_old', 'roman', 'silver', 11, 5, 110, 'spade'), (930, 27, 'chrome', 'arabic', 'matte', 8, 48, 230, 'sword'), (1160, 31, 'gold', 'roman', 'enamel_w', 3, 21, 130, 'breguet'), (1370, 25, 'iron', 'arabic', 'enamel_w', 6, 40, 270, 'baton'), (1590, 33, 'chrome', 'roman', 'ivory', 12, 55, 170, 'breguet')]
    for y, r, c, n, f, h, mi, l, st in P: g.put(clocks.pocket(r, c, n, f, h, mi, l, st), X0 + 36, y, rz - 6, 90 + float(R.uniform(-14, 14)), 1.1)
    # ── far wall, left to right: grandfather, father, grandson
    B = Y1 - 26
    g.put(clocks.longcase(), -1795, B, FL, 0, .55)
    v, sh = vitrine(); g.put(v, -1185, B, FL, 0, .5); q = lambda it, x, y, i, a=0, d=.8: g.put(it, -1185 + x, B - y, FL + sh[i], a, d)
    q(clocks.lantern(), -160, 170, 0, 12); q(books(230, 270, 160), 60, 150, 0); q(jar(44, 150, 'porcelain', 'mahog'), 240, 170, 0)
    q(clocks.tambour(), -60, 190, 1, 5); q(jar(34, 110, 'amber', 'brass_old'), 262, 160, 1); q(clocks.pocket(40, 'gold', 'roman', 'enamel_w', 7, 25).transform(xf((1, 0, 0), (0, .94, .34), (0, -.34, .94), (0, 0, 98))), 216, 240, 1, -14)
    q(books(260, 240, 150), -180, 150, 2); q(bits(7, 8, 130, 90), 40, 200, 2); q(clocks.front(movement(58).transform(xf((1, 0, 0), (0, 1, 0), (0, 0, 1))), 0, 66), 190, 170, 2, -10)
    C = -205; top = FL + 901; g.put(apothecary(), C, B, FL, 0, .7)
    g.put(clocks.deco(), -622, B - 215, top, 9, .9); g.put(banker(), -372, B - 200, top, -6, .8); g.put(clocks.chronometer(), -138, B - 215, top, 8, .9); g.put(radio(), 180, B - 190, top, -5, .7)
    g.put(clocks.regulator(), -650, Y1, FL + 1870, 0, .9); g.put(clocks.station(), -272, Y1, FL + 1745, 0, 1.1); g.put(keyboard(), -272, Y1, FL + 1432, 0, .7); g.put(clocks.cuckoo(), 262, Y1, FL + 1800, 0, .9)
    p = Mesh('ghost'); ol = np.vstack([[(-62, -170), (62, -170), (62, 90)], arch(62, 0, 90, 21), [(-62, 90)]]); carve_flat(p, [ol * 1.05], 'soot', .4); carve_flat(p, [ol], 'wallnew', .8); p.merge(lathe('nail', [(2.4, 0), (2.4, 14), (5, 15), (0, 17)], 'iron', 0, 10).transform(xf(o=(0, 104, 0)))); g.put(front(p, 0, 0), 35, Y1, FL + 1760, 0, .5)      # the pale mark of a clock that hung here too
    g.put(locker(), 765, B, FL, 0, .5); g.put(suitcase(), 730, B - 210, FL + 1716, 4, .4); g.put(suitcase(360, 240, 110), 752, B - 215, FL + 1866, -9, .4)
    k, sh = rack(); rx = 1600; g.put(k, rx, B, FL, 0, .4); q = lambda it, x, i, a=0, y=180, d=.5: g.put(it, rx + x, B - y, FL + sh[i], a, d)
    for i, row in enumerate((((kbox(330, 280, 220), -290, 3), (kbox(260, 260, 180), 40, -5), (kbox(230, 240, 260), 320, 2)), ((bins(400, 260, 240, 4, 3), -240, 0), (kbox(280, 230, 120), 150, 4), (kbox(250, 210, 110), 160, -6, 122), (jar(52, 170, 'white'), 390, 0)),
                             ((books(330, 270, 170), -280, 0), (movement(80), 20, 0), (jar(46, 150, 'amber'), 190, 0), (kbox(230, 220, 170, 'leather2', False), 350, -8)), ((kbox(250, 240, 200), -320, -4), (bins(300, 220, 180, 3, 2), 10, 0), (bits(9, 21, 180, 140), 320, 0)), ((kbox(300, 240, 160), -270, 5), (plant(16, .62, 3), 60, 0), (kbox(220, 220, 130, 'c_blu', False), 330, 4)))):
        for it, x_, a, *z in row: g.put(it, rx + x_, B - 180, FL + sh[i] + (z[0] if z else 0), a, .5)
    g.merge(rbox((rx, B - 330, FL + sh[3] + 322), (700, 12, 8), 2, 'strip', 0), .3)
    for y, w, h, z, sd in ((2030, 230, 300, 720, 3), (2270, 180, 240, 560, 5)): g.put(drawing(w, h, sd, ('mahog', 'birch')[sd % 3 % 2]), X0, y, z, 90, .5)
    g.put(armchair(), -1440, 1500, FL, 52, .4); g.put(stool(), -330, -640, FL, 20, .4)
    # right wall: tool board and clocks; behind the viewer — door and rack
    px = X1 - 26; g.merge(rbox((px, 900, 420), (20, 1300, 760), 3, 'ply'), .4)
    to = lambda m, y, z: m.transform(xf((0, 1, 0), (0, 0, 1), (-1, 0, 0), (px - 12, y, z)))
    for i, y in enumerate((420, 560, 700, 820, 940)): g.merge(to((pliers('c_red'), pliers('c_blu'), hammer(), hammer(), caliper())[i].transform(rotz(math.pi / 2)), y, 560), .8)
    for i in range(9): g.merge(to(screwdriver(150 + i * 8, ('c_red', 'c_yel', 'c_grn')[i % 3], 2).transform(rotz(-math.pi / 2)), 1060 + i * 42, 700), .8)
    for i in range(6): g.merge(to(gear(60 + 18 * (i % 3), 40, 6, 'brass_old', 5), 440 + i * 190, 230), .7)
    for it, y, z in ((clocks.drop(), -60, 720), (clocks.kitchen(), -560, 640), (clocks.sunburst(), -1080, 660)): g.put(it, X1, y, z, -90, .7)
    g.merge(rbox((-900, Y0 + 20, FL + 1040), (920, 40, 2080), 6, 'green', 2), .2); g.merge(rbox((-900, Y0 + 44, FL + 1040), (760, 10, 1900), 8, 'green', 2, R), .15)
    for z in (480, 1480): g.merge(rbox((-900, Y0 + 50, FL + z), (560, 12, 760), 8, 'green', 2, R), .2)
    g.merge(aim(lathe('kn', [(26, 0), (26, 4), (9, 8), (9, 34), (26, 44), (24, 60), (0, 64)], 'brass_old', [0, 1, 2, 4, 8, 8, 0], 32), (-575, Y0 + 49, FL + 1000), (0, 1, 0)), .4)
    for i in range(4): g.merge(rbox((700, Y0 + 180, FL + 500 + i * 420), (1700, 320, 30), 3, 'walnut', 0, R), .2)
    for i in range(3):
        for j in range(4): g.put(books(370, 260), 80 + j * 415, Y0 + 180, FL + 515 + i * 420, 180, .3)
    # pendant lamp
    g.merge(lathe('ch', [(60, CE - 1), (58, CE - 24), (6, CE - 30), (6, CE - 420)][::-1], 'brass_old', 0, 32).transform(xf(o=(250, 1150, 0))), .4)
    f = np.radians(np.linspace(-90, 80, 18)); g.merge(lathe('gl', [(max(150 * math.cos(a), 0.), 150 * math.sin(a)) for a in f], 'globe', 0, 48).transform(xf(o=(250, 1150, CE - 560))), .3)
    return g
