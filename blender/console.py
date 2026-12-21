"""The fourth thing to clean: a retro handheld game console, mm, axes as in watch.py (+Y — the console's top edge, +X — its right, +Z — up). Our own design, no real console's
shape, name or colors: a portrait body of yellowed cream plastic, 64 × 104 × 15 mm, with soft corners, rounder at the bottom; a charcoal screen bezel with a teal line
and "zloyrobot" printed on it, a 4:3 window over an unlit LCD and a red power LED; under it a black d-pad and two brick-red buttons, two grey pill buttons (MENU, PLAY),
a round speaker grille of small holes, four screws in counterbores (one of them chewed by a screwdriver), a contrast wheel on the left side, a headphone and a power jack
in the bottom edge, and a cartridge with a paper label in the slot on the top edge, a name scrawled on it in marker. The battery bay in the right side is open: its door,
with grip ridges, lies on the mat beside it, and in the bay two cells between a spring and a plate, their contacts crusted where they leaked (dirt.py). A wrist strap of
cord, with a cord lock, is tied to a post on the top right corner and lies on the mat.
Portrait: the workshop's screws, gears and screwdrivers lie on the mat about 40 mm left and right of the watch (shop.near()).
It lies on the mat where the watch does, so the page's camera, light and tools work as they are. Its parts take the watch's names, so the page and dirt.py find them:
case — the body, the battery bay with its cells, the cartridge and its slot, the jacks, the screws, the strap; bezel — the screen surround and the LED;
crystal — the screen's window; lcd — the screen under it: dark here, the page lights it up when the console is clean (screen.js).
What moves under a hand is a part of its own (the page: web/src/hands.js, with the same places and the door's two poses): case_door — the battery door;
crown_dpad, crown_a, crown_b, crown_menu, crown_play, crown_wheel — the controls. All the parts share one dirt map."""
import math
import numpy as np
import bpy
from geo import *
import watch
from watch import material, ATLAS, TABLE

TOP = 9.5                                   # the body's top face; its bottom lies on the mat (TABLE)
W, H = 32., 52.                             # half width, half height
R_TOP, R_BOT = 8., 18.                      # corner radii
BEZEL = (-27., 3., 27., 47.)                # the screen surround
WIN = (-20., 12.5, 20., 42.5)               # the screen's window, 4:3
WIN_Z = 9.8                                 # the window's top; the LCD under it, both over the body's top face (the bezel is .5 over it)
DPAD, A_BTN, B_BTN = (-15., -15.), (22., -11.), (12., -19.)
PILLS = ((-11.5, -35.), (-1.5, -35.))
GRILLE = (19., -38., 5.5)
FLOOR = TOP - 2.0                           # the floor of the pockets the buttons sit in
CART = (-17.5, 17.5, -2.2, 4.6, 48., 64.)   # the cartridge: x, z, y ranges
BAY = (10., -25., 9., -4.2, 6.2)            # the battery bay in the right side: from x to the side, y range, z range
LIP = .25                                   # the bevel around its opening; the closed door covers it
SCREWS = ((-25., -1.5), (25., -1.5), (-25., -30.), (25., -30.))
WHEEL = (-W + 2.6, 20., 5.6)                # the contrast wheel: its axis is upright, it sticks out of the left side
JACKS = ((-7., 1.), (5., 1.))               # in the bottom edge: x, z — headphones, power
POST = (30.1, 50.1, 2.)                     # the strap's post on the top right corner
DOOR = (45., -2., -11.)                     # the battery door on the mat: its middle, its turn in degrees (closed, its outside is at x = W; hands.js takes it there)
PARTS = ('case', 'case_door', 'bezel', 'crown_dpad', 'crown_a', 'crown_b', 'crown_menu', 'crown_play', 'crown_wheel')      # what gets dirty, the window aside (dirt.py)
METAL = PARTS                               # dirt.py: the parts that carry dirt


def materials():
    m = watch.materials()
    m.update({
        'shell': material('shell_plastic', (.60, .54, .42), 0, .46, spec=.45),
        'shell_in': material('shell_inside', (.11, .10, .085), 0, .7),
        'bezel': material('bezel_plastic', (.016, .016, .018), 0, .30, spec=.5),
        'teal': material('print_teal', (.02, .30, .30), 0, .5),
        'light': material('print_light', (.62, .60, .55), 0, .55),
        'ink': material('print_ink', (.10, .085, .07), 0, .55),
        'dpad': material('dpad_plastic', (.018, .018, .02), 0, .40),
        'button': material('button_red', (.40, .055, .03), 0, .30),
        'rubber': material('rubber_grey', (.075, .075, .08), 0, .75, spec=.3),
        'lcd': material('lcd', (.115, .12, .095), 0, .42),
        'led': material('led', (.30, .015, .01), 0, .15, spec=.8),
        'cart': material('cart_plastic', (.075, .075, .085), 0, .42),
        'label': material('cart_label', (.72, .66, .52), 0, .62),
        'label_ink': material('cart_label_ink', (.30, .07, .04), 0, .6),
        'marker': material('marker_ink', (.025, .05, .22), 0, .5),
        'steel': material('screw_steel', (.62, .61, .58), 1, .32),
        'cell': material('cell_wrap', (.02, .026, .05), 0, .35, spec=.5),
        'cell_band': material('cell_band', (.55, .30, .12), 1, .3),
        'cord': material('strap_cord', (.03, .075, .08), 0, .8, spec=.3),
    })
    return m


def ccw(loop):
    loop = np.asarray(loop, float)
    a = .5 * np.sum(loop[:, 0] * np.roll(loop[:, 1], -1) - np.roll(loop[:, 0], -1) * loop[:, 1])
    return loop if a > 0 else loop[::-1]


def rrect(x0, y0, x1, y1, r, n=8):
    """A rounded rectangle as a polyline (counterclockwise)."""
    out = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        out += list(arc(cx, cy, r, a, a + 90, n + 1)[:-1] if r > 0 else [(cx, cy)])
    return np.array(out)


def outline():
    out = []
    for cx, cy, r, a in ((W - R_BOT, -H + R_BOT, R_BOT, -90), (W - R_TOP, H - R_TOP, R_TOP, 0), (-W + R_TOP, H - R_TOP, R_TOP, 90), (-W + R_BOT, -H + R_BOT, R_BOT, 180)):
        out += list(arc(cx, cy, r, a, a + 90, max(6, int(r * 1.4)))[:-1])
    return np.array(out)


def cross(c, a, reach):
    """The d-pad's outline: a plus, arms 2a wide, reaching `reach` from the middle."""
    p = [(a, -reach), (a, -a), (reach, -a), (reach, a), (a, a), (a, reach), (-a, reach), (-a, a), (-reach, a), (-reach, -a), (-a, -a), (-a, -reach)]
    return ccw(np.array(p) + c)


def pill(c, L, w, ang, n=10):
    """A stadium L long and w wide, turned by ang degrees."""
    r = w / 2; h = L / 2 - r
    p = list(arc(h, 0, r, -90, 90, n)) + list(arc(-h, 0, r, 90, 270, n))
    a = math.radians(ang); R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    return ccw(np.array(p) @ R.T + c)


def circle(c, r, n=48):
    return ccw(arc(c[0], c[1], r, 0, 360, n + 1)[:-1])


def holes():
    """The speaker grille: small holes on a hexagonal grid within a circle."""
    cx, cy, R = GRILLE; out = []; s = 1.75
    for j in range(-6, 7):
        for i in range(-6, 7):
            x, y = cx + (i + (j % 2) * .5) * s, cy + j * s * .866
            if math.hypot(x - cx, y - cy) <= R - .6: out.append(circle((x, y), .55, 14))
    return out


def text(body, size, mat, z, c, a=0., bold=0.):
    return flat_text(body, size, mat, z, 1.06, bold).transform(rotz(math.radians(a))).transform(xf(o=(c[0], c[1], 0)))


def wall(loop, z0, z1, mat, name='wall'):
    """The side of a hole (loop — counterclockwise), facing into it."""
    q, nn, _ = path(loop, 0, True, smooth_deg=30); q = np.vstack([q, q[:1]]); nn = np.vstack([nn, nn[:1]])
    X = np.array([np.column_stack([q, np.full(len(q), z)]) for z in (z1, z0)])
    m = Mesh(name); m.grid(X, np.tile(np.column_stack([-nn, np.zeros(len(nn))]), (2, 1, 1)), X[..., :2] / T, [mat]); return m


# ───────────── the body
def quad(m, c, u, v, mat):
    """A flat rectangle: corner c, sides u and v (its face is u × v)."""
    c, u, v = (np.asarray(a, float) for a in (c, u, v)); P = np.array([c, c + u, c + u + v, c + v]); n = np.cross(u, v)
    ch = np.array([(0, 0), (np.linalg.norm(u), 0), (np.linalg.norm(u), np.linalg.norm(v)), (0, np.linalg.norm(v))])
    m.add(P, np.tile(n, (4, 1)), ch / T, [(0, 1, 2, 3)], mat, ch)


def bay(m):
    """Cut the battery bay into the body's right side: the side's flat faces there make way for a frame around the opening, a bevel around it, and a box facing inwards behind it."""
    P = np.concatenate(m.P); x0, y0, y1, z0, z1 = BAY; e, xe = LIP, W - LIP
    side = [i for i, f in enumerate(m.F) if (P[list(f), 0] > W - .1).all()]       # the side's straight run: it starts a hair inside, where the corner's arc ends
    Q = np.concatenate([P[list(m.F[i])] for i in side]); ylo, yhi, zlo, zhi = Q[:, 1].min(), Q[:, 1].max(), Q[:, 2].min(), Q[:, 2].max()
    xs = [Q[np.abs(Q[:, 1] - y) < 1e-4, 0].mean() for y in (ylo, yhi)]
    drop = set(side); m.F = [f for i, f in enumerate(m.F) if i not in drop]; m.M = [k for i, k in enumerate(m.M) if i not in drop]
    vo, fo = triangulate(rect(ylo, zlo, yhi, zhi), [rect(y0 - e, z0 - e, y1 + e, z1 + e)])
    assert zlo < z0 - e and z1 + e < zhi, ('the opening is wider than the side is flat', zlo, zhi)
    m.add(np.column_stack([np.interp(vo[:, 0], (ylo, yhi), xs), vo]), np.tile([1., 0, 0], (len(vo), 1)), vo / T, fo, 'shell', vo)
    a, o = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], [(y0 - e, z0 - e), (y1 + e, z0 - e), (y1 + e, z1 + e), (y0 - e, z1 + e)]
    for i in range(4):                                                    # the bevel: from the side in to the box's rim
        (ya, za), (yb, zb), (yc, zc), (yd, zd) = o[i], o[(i + 1) % 4], a[(i + 1) % 4], a[i]; n = [1., *{0: (0, 1), 1: (-1, 0), 2: (0, -1), 3: (1, 0)}[i]]
        L = math.hypot(yb - ya, zb - za); m.add([(W, ya, za), (W, yb, zb), (xe, yc, zc), (xe, yd, zd)], np.tile(n, (4, 1)), np.array([(0, 0), (L, 0), (L - e, e), (e, e)]) / T, [(0, 1, 2, 3)], 'shell', np.array([(0, 0), (L, 0), (L - e, e * 1.4), (e, e * 1.4)]))
    X, Y, Z = (xe - x0, 0, 0), (0, y1 - y0, 0), (0, 0, z1 - z0)            # quad() faces u × v: each of these into the box — outwards, the page doesn't draw them, and the console's inside shows
    quad(m, (x0, y0, z0), X, Y, 'shell')                                  # the floor
    quad(m, (x0, y0, z1), Y, X, 'shell')                                  # the ceiling
    quad(m, (x0, y0, z0), Y, Z, 'shell')                                  # the back
    quad(m, (x0, y0, z0), Z, X, 'shell')                                  # the ends
    quad(m, (x0, y1, z0), X, Z, 'shell')
    for z, t in ((z0, 1.7), (z1, -1.3)):                                  # rails between the cells, on the floor and the ceiling
        m.merge(rbox(((x0 + W) / 2, (y0 + y1) / 2, z + t / 2), (1.1, y1 - y0 - 8, abs(t) + .1), .2, 'shell'))


def cells():
    """Two cells in the bay, side by side, opposite ways round: each between a plate (its + end) and a spring."""
    x0, y0, y1, z0, z1 = BAY; zc = z0 + 5.05; m = Mesh('cells')
    pts = [(0, 0), (4.5, 0), (5, .5), (5, 2.2), (5, 28.3), (5, 29.5), (4.5, 30), (1.9, 30), (1.9, 30.7), (1.5, 31), (0, 31)]
    mt = ['steel', 'steel', 'cell_band', 'cell', 'cell', 'cell', 'steel', 'steel', 'steel', 'steel']
    for xc, s in ((W - 5.6, -1), (x0 + 5.6, 1)):
        a = y1 - 2.6 if s < 0 else y0 + 2.6                                # its − end, by the spring
        M = xf((-s, 0, 0), (0, 0, 1), (0, s, 0), (xc, a, zc))
        m.merge(lathe('cell', pts, mt, .1, 64).transform(M))
        t = np.linspace(0, 4.5 * 2 * math.pi, 120); sp = np.column_stack([xc + 3.2 * np.cos(t), np.linspace(a, y1 - .1 if s < 0 else y0 + .1, len(t)), zc + 3.2 * np.sin(t)])
        m.merge(tube(sp, .32, 'steel', 8, name='spring'))
        yp = y0 + .2 if s < 0 else y1 - .2                                  # the plate at its + end
        m.merge(rbox((xc, yp, zc), (7, .35, 7), .12, 'steel'))
    return m


def body():
    S = dict(top='shell', side='shell', cham='shell')                     # no bottom: it lies on the mat, nobody sees it, and it would take a share of the dirt map
    pockets = [cross(DPAD, 3.8 + .6, 11 + .6), circle(A_BTN, 5.2), circle(B_BTN, 5.2)] + [pill(c, 9 + 1.1, 3.4 + 1.1, 25) for c in PILLS] + [circle(c, 2.3, 32) for c in SCREWS]
    m = prism('case', outline(), 0, TOP, TABLE, S, cham=2.4, fil=1.0, cham_bot=.8, steps=5, glyphs=pockets + holes(), gdepth=TOP - FLOOR, gmat='shell_in')
    bay(m)
    for i, c in enumerate(SCREWS):                                          # screws down in their counterbores; the third one's slot chewed by a screwdriver
        m.merge(lathe('screw', [(2.0, FLOOR), (2.0, TOP - .75), (1.7, TOP - .45), (0, TOP - .36)], 'steel', .08, 48).transform(xf(o=(*c, 0))))      # heads just under the surface, so the counterbore doesn't read as an empty hole
        k = 1.5 if i == 2 else 1.
        for a in (0, 90):
            m.merge(rbox((0, 0, TOP - .6), (2.6, .42 * k, .5), .1 * k, 'shell_in').transform(rotz(math.radians(a + 20 * i))).transform(xf(o=(*c, 0))))
    # the contrast wheel's label by the left edge, the jacks' names on the bottom edge
    m.merge(text('CONTRAST', 1.0, 'ink', TOP + .012, (-28.4, WHEEL[1]), 90, .01))
    m.merge(prism('wedge', ccw(np.array([(-28.9, WHEEL[1] - 6.6), (-27.9, WHEEL[1] - 6.6), (-28.4, WHEEL[1] - 4.8)])), 0, TOP + .012, TOP + .002, dict(top='ink', side='ink', cham='ink'), cham=0, steps=1))
    end = xf((1, 0, 0), (0, 0, 1), (0, -1, 0), (0, -H, 0))                 # the bottom edge: its face looks at −Y
    for (x, z), t in zip(JACKS, ('PHONES', 'DC 4.5V')):
        m.merge(lathe('jack', [(2.5, 0), (2.5, .22), (2.2, .34), (1.6, .34), (1.6, .12)], 'steel', .05, 48).transform(xf(o=(x, z, 0))).transform(end))
        m.merge(lathe('jack_in', [(1.62, .1), (0, .1)], 'shell_in', 0, 48).transform(xf(o=(x, z, 0))).transform(end))
        m.merge(text(t, .9, 'ink', .012, (x, z - 3.6), 0, .01).transform(end))
    m.merge(lathe('pin', [(.55, .1), (.55, .25), (0, .28)], 'steel', .05, 24).transform(xf(o=(JACKS[1][0], JACKS[1][1], 0))).transform(end))
    # labels printed on the body: the buttons' letters, the pills' names, a little sign by the grille
    for t, c in (('R', (A_BTN[0] + 5.6, A_BTN[1] + 4.6)), ('Z', (B_BTN[0] - 6.2, B_BTN[1] - 3.2))):
        m.merge(text(t, 2.0, 'ink', TOP + .012, c, 0, .02))
    for t, c in zip(('MENU', 'PLAY'), PILLS):
        m.merge(text(t, 1.35, 'ink', TOP + .012, (c[0] - 1.6, c[1] - 4.3), 25, .01))
    return m


def battery_door():
    """The bay's door, taken off and lying on the mat right of the console, outside up: a ridged tab to slide it, an arrow, OPEN. A little larger than the bay: closed, it covers it."""
    m = prism('case_door', rrect(-25.6, -4.7, 9.6, 6.7, 1.2), 0, .35, -.6, dict(top='shell', side='shell', cham='shell', bot='shell'), cham=.18, fil=.05, steps=3)
    for u in np.arange(-23.6, -16.5, 1.1):
        m.merge(prism('ridge', rrect(u - .25, -2.4, u + .25, 4.4, .2, 2), 0, .7, .2, dict(top='shell', side='shell', cham='shell'), cham=.12, fil=.03, steps=2))
    m.merge(prism('arrow', ccw(np.array([(-12.5, 1.), (-9.5, 1.8), (-9.5, .2)])), 0, .36, .3, dict(top='ink', side='ink', cham='ink'), cham=0, steps=1))
    m.merge(text('OPEN', 1.1, 'ink', .36, (-5.8, 1.), 0, .01))
    return m.transform(xf((0, 1, 0), (-1, 0, 0), (0, 0, 1), (1., 8, 0))).transform(rotz(math.radians(DOOR[2]), (DOOR[0], DOOR[1], TABLE + .6)))


def cartridge():
    """The cartridge in its slot in the top edge: a dark grey shell with a grip of ridges and a paper label; a black lip around the slot."""
    x0, x1, z0, z1, y0, y1 = CART
    m = Mesh('cart'); m.merge(rbox(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), .9, 'cart'))
    for y in np.arange(y1 - 4.2, y1 - .6, .9):
        m.merge(rbox((0, y, z1 + .15), (x1 - x0 - 7, .45, .5), .2, 'cart'))
    lb = rrect(-14.5, 53.4, 14.5, 59.4, .8, 3)
    m.add(np.column_stack([lb, np.full(len(lb), z1 + .02)]), np.tile([0, 0, 1.], (len(lb), 1)), lb / T, [tuple(range(len(lb)))], 'label')
    m.merge(text('zloyrobot', 2.0, 'label_ink', z1 + .035, (0, 57.5), 0, .03)); m.merge(text('WIND  DOWN', 1.5, 'label_ink', z1 + .035, (0, 55.0), 0, .01)); marker(m, z1 + .05)
    m.merge(prism('stripe', rrect(-13, 53.9, 13, 54.2, 0, 1), 0, z1 + .03, z1 + .01, dict(top='label_ink', side='label_ink', cham='label_ink'), cham=0, steps=1))
    lip = prism('lip', ccw(rect(x0 - 1.1, z0 - 1.1, x1 + 1.1, z1 + 1.1)), .6, .5, -.4, dict(top='dpad', side='dpad', cham='dpad'), cham=.2, fil=.05, steps=2,
                holes=[ccw(rect(x0 - .1, z0 - .1, x1 + .1, z1 + .1))])
    m.merge(lip.transform(xf((1, 0, 0), (0, 0, 1), (0, 1, 0), (0, H, 0))))       # in the top end face, its top facing +Y (a mirror: build() turns the faces round)
    return m


def marker(m, z):
    """MAX in marker on the cartridge's label, underlined: strokes of a felt tip, a little shaky."""
    rng = np.random.default_rng(5)
    S = [[(0, 0), (.05, 1), (.5, .42), (.92, 1.04), (1, 0)], [(1.3, 0), (1.72, 1.02), (2.12, -.02)], [(1.47, .42), (1.98, .45)], [(2.4, 0), (3.3, 1.03)], [(2.42, 1.0), (3.35, -.04)],
         [(-.1, -.32), (1.6, -.42), (3.5, -.30)]]
    for s in S:
        q = np.array(s, float); q = np.concatenate([np.linspace(a, b, 8, endpoint=False) for a, b in zip(q[:-1], q[1:])] + [q[-1:]])
        q[:, 0] += q[:, 1] * .22; q = q * 2.7 + rng.normal(0, .035, q.shape)
        t = np.gradient(q, axis=0); nn = np.column_stack([-t[:, 1], t[:, 0]]); nn /= np.linalg.norm(nn, axis=1, keepdims=True); w = .21 * (1 - .25 * np.linspace(0, 1, len(q)))
        X = np.array([np.column_stack([q + nn * w[:, None] * k, np.full(len(q), z)]) for k in (-1, 1)])
        r = Mesh('marker'); r.grid(X, np.tile([0, 0, 1.], (2, len(q), 1)), X[..., :2] / T, ['marker'], chart=X[..., :2])
        m.merge(r.transform(rotz(math.radians(-9), (4.6, 54.1, 0))))


def strap():
    """A cord loop through a post on the top right corner, its two strands through a cord lock, lying on the mat right of the cartridge."""
    m = rbox((0, 0, 0), (4.2, 3.0, 3.6), .9, 'shell').transform(rotz(math.radians(45), POST))
    z = TABLE + .62; d = np.array([.85, -.53]); s = np.array([.53, .85]) * .62
    a = [(31.2, 51.0, POST[2] + .3), (33.2, 51.6, 1.0), (35.0, 51.2, -2.6)]
    loop = [(41.5, 47.3), (45.5, 45.0), (50.5, 41.3), (54.0, 35.5), (53.6, 29.5), (50.0, 25.6), (45.6, 26.6), (42.6, 31.5), (41.0, 37.5), (40.3, 43.0), (39.8, 46.6)]
    b0 = np.array([37.8, 49.6])
    pts = [p for p in a] + [(*(b0 + s), z)] + [(x, y, z) for x, y in loop] + [(*(b0 - s), z), (35.4, 50.2, -2.6), (33.4, 50.4, 1.0), (31.0, 50.2, POST[2] - .3)]
    P = np.array(pts, float); n = len(P); C = []
    for i in range(n):                                                      # Catmull-Rom through the points, closed
        p0, p1, p2, p3 = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        for t in np.linspace(0, 1, 9, endpoint=False):
            C.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    m.merge(tube(np.array(C), .6, 'cord', 10, closed=True, name='cord'))
    lk = lathe('lock', [(0, -2.2), (1.5, -2.2), (1.75, -1.8), (1.75, 1.8), (1.5, 2.2), (0, 2.2)], 'cart', .2, 32)
    return m.merge(lk.transform(xf((-d[1], d[0], 0), (0, 0, 1), (d[0], d[1], 0), (*b0, TABLE + 1.75))))


def case():
    m = body(); m.merge(cells()); m.merge(cartridge()); m.merge(strap()); m.name = 'case'; return m


# ───────────── the screen
def bezel():
    x0, y0, x1, y1 = BEZEL; win = rrect(*WIN, .8, 3)
    m = prism('bezel', rrect(x0, y0, x1, y1, 4, 6), 0, TOP + .5, TOP - .2, dict(top='bezel', side='bezel', cham='bezel'), cham=.35, fil=.1, steps=3, holes=[win])
    m.merge(wall(win, WIN_Z - .2, TOP + .5, 'bezel'))
    z = TOP + .5 + .012
    m.merge(prism('line', rrect(-23, 10.2, 23, 10.55, 0, 1), 0, z, z - .01, dict(top='teal', side='teal', cham='teal'), cham=0, steps=1))
    m.merge(text('zloyrobot', 2.4, 'light', z, (0, 6.9), 0, .025))
    m.merge(lathe('led', [(.95, TOP + .45), (.95, TOP + .62), (.7, TOP + .82), (0, TOP + .88)], 'led', [0, .1, .1, 0], 32).transform(xf(o=(-23.5, 38.5, 0))))
    m.merge(text('PWR', .8, 'light', z, (-23.5, 36.3), 0, .01))
    return m


def window():
    w = rrect(WIN[0] - .4, WIN[1] - .4, WIN[2] + .4, WIN[3] + .4, 1.1, 3)
    m = prism('crystal', w, 0, WIN_Z, WIN_Z - .15, dict(top='glass', side='glass', cham='glass', bot='glass'), cham=.08, fil=0, steps=1)
    return m


def lcd():
    w = rrect(WIN[0] - .6, WIN[1] - .6, WIN[2] + .6, WIN[3] + .6, 1., 3)
    return prism('lcd', w, 0, TOP + .08, TOP - .1, dict(top='lcd', side='lcd', cham='lcd'), cham=0, steps=1)


# ───────────── the controls
def controls():
    """Each control is a mesh of its own: the page presses them (hands.js)."""
    out = []; m = Mesh('crown_dpad')
    D = dict(top='dpad', side='dpad', cham='dpad')
    top = lambda x, y: TOP + 1.65 - .045 * np.clip(3.2 - np.hypot(np.asarray(x) - DPAD[0], np.asarray(y) - DPAD[1]), 0, None)      # a shallow dimple in the middle
    m.merge(prism('dpad', cross(DPAD, 3.8, 11), [.9, .55, .55, .9, .55, .55, .9, .55, .55, .9, .55, .55], top, FLOOR + .1, D, cham=.55, fil=.15, steps=4))
    for k in range(4):                                                      # arrows pressed into each arm
        a = k * math.pi / 2; c = np.array(DPAD) + 8.4 * np.array([math.cos(a), math.sin(a)])
        tri = np.array([(1.1, 0), (-.6, .9), (-.6, -.9)]) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + c
        m.merge(prism('arrow', ccw(tri), 0, TOP + 1.664, TOP + 1.6, dict(top='rubber', side='rubber', cham='rubber'), cham=0, steps=1))
    out.append(m)
    for n, c in (('crown_a', A_BTN), ('crown_b', B_BTN)):
        out.append(Mesh(n).merge(lathe('button', [(4.6, FLOOR + .1), (4.6, TOP + .9), (4.2, TOP + 1.55), (2.6, TOP + 1.85), (0, TOP + 1.95)], 'button', [0, .3, .4, .3, 0], 72).transform(xf(o=(*c, 0)))))
    for n, c in zip(('crown_menu', 'crown_play'), PILLS):
        out.append(prism(n, pill(c, 9, 3.4, 25), 0, TOP + .75, FLOOR + .1, dict(top='rubber', side='rubber', cham='rubber'), cham=.75, fil=.3, steps=4))
    x, y, r = WHEEL                                                         # the contrast wheel: knurled, half of it out of the left side
    kn = lambda th, s: .16 * np.cos(th * 44) * (s == 2)
    out.append(lathe('crown_wheel', [(0, 1.2), (r - .5, 1.2), (r, 1.6), (r, 3.8), (r - .5, 4.2), (0, 4.2)], 'dpad', .1, 176, wave=kn).transform(xf(o=(x, y, 0))))
    return out


def build():
    mats = materials()
    outer = [case(), battery_door(), bezel(), *controls()]; assert {m.name for m in outer} == set(PARTS)
    print('ATLAS %.1f px/mm' % pack(outer, ATLAS))
    cr = window()
    cr.atlas = (np.concatenate(cr.P)[:, :2] - (0, 27.5)) / 44 + .5        # the window — seen from above, its own map
    obs = [x.build(mats) for x in outer + [cr, lcd()]]
    return mats, {o.name: o for o in obs}
