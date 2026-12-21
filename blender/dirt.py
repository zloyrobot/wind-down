"""Dirt in layers: grease and soap in the crevices, greasy film with fingerprints, dust.
bake: layers on the second UV map (UVDirt) — the same ones the game wipes off, each with its own tool:
  tex/<layer>_metal.png, tex/<layer>_glass.png; layers: gunk — crevice gunk (thickness), grease — grease, dust — dust; ao_metal — crevice shading
  rust_metal — rust, only on the chronograph (RUST): from the crevices out, blotches and pits on open steel; the page keeps it in the mask's alpha
  tarnish_metal — tarnish, only on the compass (TARNISH): a mottled, fine-grained darkening of all the brass, worn off the edges; also the mask's alpha on the page
  sticky_metal — only on the console (CONSOLE), on the page also the mask's alpha: sticky residue — what's left of a torn-off sticker, dried soda splashes; and in the
  battery bay the white-green crust where the cells leaked on their contacts (the page tells them apart by where they are: BAY — and each has its own swab).
  The console's other layers: grime packed in the gaps around the d-pad, the buttons, the screws and in the wheel's knurls (gunk, from the same occlusion as on the watch),
  thumb prints on the controls, fingerprints and smudges on the screen's window, dust thicker in the speaker grille and in the jacks, crumbs by the controls, lint fibers
apply: dirty materials for the render (without the rust: it's only on the page). half — the right part is washed clean.
  tools/blender.sh dirt.py [--watch chrono|compass|console]  — bake into tex/ (the chronograph: tex/chrono/, the compass: tex/compass/, the console: tex/console/)"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import paths
import bpy
import numpy as np
from mathutils import Vector

METAL = getattr(paths.model(), 'METAL', ('case', 'bezel', 'crown', 'bracelet_12', 'bracelet_6'))      # the parts that carry dirt: the chronograph, the compass and the console have their own (chrono.py, compass.py, console.py)
GLASS_R = getattr(paths.model(), 'GLASS_R', 16.62)                                                      # the glass's radius: grime at its edge
LAYERS = ('gunk', 'grease', 'dust')
RUST = paths.WATCH == 'chrono'                     # the chronograph rusts
TARNISH = paths.WATCH == 'compass'                 # the compass's brass tarnishes
CONSOLE = paths.WATCH == 'console'                 # the console: plastic, its own layer of sticky residue, a rectangular window
PX = dict(gunk=4096, grease=2048, dust=2048)       # metal; crystal — 2048


class G:
    def __init__(s, nt): s.nt = nt
    def n(s, t, **k):
        o = s.nt.nodes.new('ShaderNode' + t)
        for a, v in k.items(): setattr(o, a, v)
        return o
    def l(s, a, b): s.nt.links.new(a, b)
    def put(s, sock, v):
        if hasattr(v, 'links'): s.l(v, sock)
        else: sock.default_value = v
    def m(s, op, a, b=0., c=0., clamp=False):
        o = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)): s.put(o.inputs[i], v)
        return o.outputs[0]
    def step(s, x, a, b):
        o = s.n('MapRange', interpolation_type='SMOOTHSTEP'); s.put(o.inputs[0], x)
        o.inputs[1].default_value = a; o.inputs[2].default_value = b
        return o.outputs[0]
    def noise(s, scale, detail=5, off=0., rough=.55, dist=0.):
        if not hasattr(s, 'pos'): s.pos = s.n('NewGeometry')
        v = s.n('VectorMath', operation='ADD'); s.l(s.pos.outputs['Position'], v.inputs[0]); v.inputs[1].default_value = (off, off * 1.7, off * .3)
        o = s.n('TexNoise'); s.l(v.outputs[0], o.inputs['Vector'])
        o.inputs['Scale'].default_value = scale; o.inputs['Detail'].default_value = detail; o.inputs['Roughness'].default_value = rough
        o.inputs['Distortion'].default_value = dist
        return o.outputs[0]
    def ao(s, dist, inner=False):
        o = s.n('AmbientOcclusion', samples=24, inside=inner); o.inputs['Distance'].default_value = dist
        return s.m('SUBTRACT', 1, o.outputs['AO'])


class L(G):
    def xyz(s):
        if not hasattr(s, 'pos'): s.pos = s.n('NewGeometry')
        if not hasattr(s, '_xyz'): s._xyz = s.n('SeparateXYZ'); s.l(s.pos.outputs['Position'], s._xyz.inputs[0])
        return s._xyz.outputs
    def nz(s):
        s.xyz(); o = s.n('SeparateXYZ'); s.l(s.pos.outputs['Normal'], o.inputs[0]); return o.outputs[2]
    def vm(s, op, a, b=None, k=None, out=0):
        o = s.n('VectorMath', operation=op); s.put(o.inputs[0], a)
        if b is not None: s.put(o.inputs[1], b)
        if k is not None: s.put(o.inputs['Scale'], k)
        return o.outputs[out]
    def p(s): s.xyz(); return s.pos.outputs['Position']
    def flat(s): o = s.n('CombineXYZ'); x = s.xyz(); s.l(x[0], o.inputs[0]); s.l(x[1], o.inputs[1]); return o.outputs[0]
    def snoise(s, scale, rot=0., detail=5, rough=.55, off=0., dist=0.):      # noise stretched along a direction
        m = s.n('Mapping', vector_type='TEXTURE'); s.l(s.p(), m.inputs[0]); m.inputs['Location'].default_value = (off, off * 1.3, 0); m.inputs['Rotation'].default_value = (0, 0, rot); m.inputs['Scale'].default_value = tuple(1 / k for k in scale)
        o = s.n('TexNoise'); s.l(m.outputs[0], o.inputs['Vector']); o.inputs['Scale'].default_value = 1; o.inputs['Detail'].default_value = detail; o.inputs['Roughness'].default_value = rough; o.inputs['Distortion'].default_value = dist
        return o.outputs[0]
    def seg(s, a, b):                                                        # (distance to the segment, fraction along it) in the XY plane
        a, b = Vector((*a, 0)), Vector((*b, 0)); d = b - a; pa = s.vm('SUBTRACT', s.flat(), a)
        t = s.m('DIVIDE', s.vm('DOT_PRODUCT', pa, d, out=1), d.length_squared, clamp=True)
        return s.vm('LENGTH', s.vm('SUBTRACT', pa, s.vm('SCALE', d, k=t)), out=1), t
    def diffuse(s, col, rough=1., bump=None, dist=.05, strength=.8):
        b = s.n('BsdfPrincipled'); s.put(b.inputs['Base Color'], col); b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .25 if rough > .7 else .5
        if bump is not None: u = s.n('Bump'); u.inputs['Strength'].default_value = strength; u.inputs['Distance'].default_value = dist; s.l(bump, u.inputs['Height']); s.l(u.outputs[0], b.inputs['Normal'])
        return b.outputs[0]
    def ramp(s, x, a, b, p0=.3, p1=.7):
        r = s.n('ValToRGB'); e = r.color_ramp.elements; e[0].position, e[1].position = p0, p1; e[0].color = (*a, 1); e[1].color = (*b, 1); s.l(x, r.inputs[0]); return r.outputs[0]
    def mix(s, f, a, b): o = s.n('MixShader'); s.put(o.inputs[0], f); s.l(a, o.inputs[1]); s.l(b, o.inputs[2]); return o.outputs[0]
    def mul(s, *a):
        x = a[0]
        for b in a[1:]: x = s.m('MULTIPLY', x, b)
        return x
    def inv(s, x): return s.m('SUBTRACT', 1, x)
    def add(s, a, b, k=1.): return s.m('MULTIPLY_ADD', b, k, a)


def finger(g, c, rot, k=1.):
    """Fingerprint: an oval with a ridge pattern, line spacing 0.45 mm."""
    m = g.n('Mapping', vector_type='TEXTURE'); g.l(g.flat(), m.inputs[0]); m.inputs['Location'].default_value = (*c, 0); m.inputs['Rotation'].default_value = (0, 0, rot); q = m.outputs[0]
    oval = g.vm('LENGTH', g.vm('MULTIPLY', q, (1 / 6.2, 1 / 8.6, 0)), out=1)
    w = g.n('TexNoise'); g.l(q, w.inputs['Vector']); w.inputs['Scale'].default_value = .16; w.inputs['Detail'].default_value = 1.5
    r = g.add(g.vm('LENGTH', g.vm('MULTIPLY', g.vm('ADD', q, (0, 2.2, 0)), (1.25, .8, 0)), out=1), w.outputs[0], 4.5)
    ridge = g.step(g.m('SINE', g.m('MULTIPLY', r, 2 * math.pi / .46)), -.35, .55)
    br = g.mul(g.step(g.noise(1.6, 4, c[0] + 50), .36, .58), g.step(g.noise(.22, 4, c[1] + 20), .34, .58))
    return g.mul(g.inv(g.step(g.add(oval, g.noise(.5, 3, 11), .25), .80, 1.12)), g.m('MULTIPLY_ADD', g.mul(ridge, br), .8, .2), k)


# ── layers: how much dirt at each point, 0…1
def specks(g, scale, r, off):
    """Separate dust motes of various sizes: scale — how often, r — the largest one, mm."""
    v = g.n('TexVoronoi', feature='F1'); g.l(g.vm('ADD', g.p(), (off, off, off)), v.inputs['Vector']); v.inputs['Scale'].default_value = scale; c = g.n('SeparateColor'); g.l(v.outputs['Color'], c.inputs[0])
    size = g.m('MULTIPLY', g.m('POWER', c.outputs[0], 2.5), r * scale); return g.mul(g.m('SUBTRACT', 1, g.m('DIVIDE', v.outputs['Distance'], g.m('MAXIMUM', size, .001)), clamp=True), g.m('MULTIPLY_ADD', c.outputs[1], .5, .5))


def dust(g, glass):                                # even fine haze: thicker in corners and at the crystal's edge, dust motes on top
    up = g.step(g.add(g.nz(), g.m('SUBTRACT', g.noise(.5, 5, 5), .5), .25), .10, .85)
    d = g.mul(up, g.m('MULTIPLY_ADD', g.step(g.noise(.10, 3, 9), .25, .75), .20, .30)); d = g.add(d, g.mul(g.ao(1.6), up), .38); d = g.add(d, g.mul(g.m('SUBTRACT', g.noise(1.1, 5, 40, .6), .5), up), .16)
    if glass: d = g.add(d, g.inv(g.step(win_edge(g), 0., 6.)) if CONSOLE else g.step(g.vm('LENGTH', g.flat(), out=1), 9., 17.), .12)
    d = g.m('MULTIPLY', d, g.m('MULTIPLY_ADD', g.noise(17, 3, 2, .8), 1.5, .25))
    return g.add(g.add(d, g.mul(specks(g, 1.7, .17, 3.), up), .75), g.mul(specks(g, 3.6, .09, 8.), up), .6)


def bare(g):
    """1 on faces that aren't steel — the chronograph's leather strap and its thread (set in bake()): they don't rust and take less dust; the compass's paper card and steel needle: they don't tarnish."""
    return g.n('Attribute', attribute_type='GEOMETRY', attribute_name='bare').outputs['Fac']


def mask_metal(g):
    a, b, c = g.ao(.55), g.ao(1.7), g.ao(6)
    k = g.add(g.add(g.add(g.mul(a, .55), b, .70), c, .22), g.m('SUBTRACT', g.noise(1.5, 7, 3, .66), .5), .80)
    smear = g.mul(g.step(g.snoise((.10, .34, .2), .8, 6, .62, 21, .8), .40, .66), g.inv(g.step(g.ao(.5, True), .30, .62)))
    spots = g.mul(g.step(g.noise(.17, 6, 90, .6, .5), .42, .66), g.m('MULTIPLY_ADD', g.noise(3, 5, 12, .7), .9, .25)); wide = g.mul(g.step(c, .25, .8), g.step(g.noise(.5, 6, 70), .3, .7))
    d = g.mul(dust(g, False), g.m('MULTIPLY_ADD', bare(g), -.55, 1))          # thinner on leather, so the strap keeps its color
    p = g.m('MAXIMUM', g.mul(smear, .58), g.m('MAXIMUM', g.mul(spots, .95), g.mul(wide, .9)))
    if TARNISH:                                    # the compass lay in a drawer for decades: more grime in the crevices, a greasy film over most of it, thicker dust
        k = g.add(k, g.step(g.noise(.4, 6, 57, .62), .35, .7), .12)
        p = g.m('MAXIMUM', p, g.mul(g.step(g.noise(.09, 5, 47, .6), .2, .7), g.m('MULTIPLY_ADD', g.noise(4, 4, 19, .7), .3, .42)))
        d = g.mul(g.m('MULTIPLY_ADD', dust(g, False), 1.45, .07), g.m('MULTIPLY_ADD', bare(g), -.42, 1))      # the card and the needle under the glass (bare) thinner: the rose and the blue still show
        return g.m('DIVIDE', g.m('SUBTRACT', k, .03), .5, clamp=True), p, d
    if CONSOLE:
        import console as C
        p = g.mul(p, .55)                                                      # the steel's dull patches as a thin, even film: at full strength they read as crumpled paper on cream plastic
        p = g.m('MAXIMUM', p, g.mul(g.step(g.noise(6, 4, 63, .6), .25, .75), .42))     # and under them a fine, even film of hand grease all over
        for c, a, s_ in ((C.DPAD, .35, 1.), ((C.A_BTN[0] - 3, C.A_BTN[1] - 2), -.5, .95), ((-22, 9), 1.9, .55), ((C.PILLS[0][0] + 4, C.PILLS[0][1] + 1), .9, .5)):      # thumbs on the controls, a finger on the bezel
            p = g.m('MAXIMUM', p, finger(g, c, a, s_))
        gx, gy, gr = C.GRILLE; near = g.inv(g.step(g.vm('LENGTH', g.vm('SUBTRACT', g.flat(), (gx, gy, 0)), out=1), gr - 1.5, gr + 2.5))
        d = g.mul(d, g.m('MULTIPLY_ADD', near, 1.3, 1.35))                       # thicker all over than on the watch; the grille's holes hold more
        d = g.m('MAXIMUM', d, g.mul(specks(g, 1.1, .42, 17.), g.step(g.m('MAXIMUM', g.ao(1.7), g.mul(near, .6)), .18, .45), .95))       # crumbs: by the controls' gaps and in the grille
        d = g.m('MAXIMUM', d, lint(g))
        for jx, jz in C.JACKS:                                                 # the jacks are full of dust
            v = g.vm('MULTIPLY', g.vm('SUBTRACT', g.p(), (jx, 0, jz)), (1, 0, 1))
            d = g.m('MAXIMUM', d, g.mul(g.inv(g.step(g.vm('LENGTH', v, out=1), 1.1, 2.3)), g.m('LESS_THAN', g.xyz()[1], -C.H + 1.), g.m('MULTIPLY_ADD', g.noise(4, 4, jx), .6, .55)))
        return g.m('DIVIDE', g.m('SUBTRACT', k, .03), .48, clamp=True), p, d   # the gaps around the controls a little fuller of grime
    return g.m('DIVIDE', g.m('SUBTRACT', k, .08), .55, clamp=True), p, d


def lint(g):
    """A few fibers of lint, 0.2 mm thick: across the d-pad's gap, by the buttons, in the grille, along the bezel, by the pills. The brush's, like the dust."""
    F = (((-24, -9), (-20, -10.5), (-16.5, -9.6), (-13, -11.2)), ((15.5, -14), (17.5, -16.8), (16.2, -20.5), (18.8, -23)), ((16, -35), (19.5, -37.2), (22.6, -36.4)),
         ((-25, 7.5), (-18, 3.6), (-9, 3.2), (-4.5, 4.6)), ((-18, -30), (-13.8, -31.8), (-9.4, -29.8), (-6.4, -31.3)), ((27.6, 5), (28.9, -3), (27.4, -9)))
    out = None
    for f in F:
        for a, b in zip(f[:-1], f[1:]):
            l, _ = g.seg(a, b); v = g.inv(g.step(l, .06, .14)); out = v if out is None else g.m('MAXIMUM', out, v)
    return out


def in_bay(g):
    """1 inside the console's battery bay (its walls, the cells, the contacts), 0 elsewhere: the same box the page uses (dirt.js, BAY)."""
    import console as C
    x, y, z = g.xyz(); x0, y0, y1, z0, z1 = C.BAY
    return g.mul(g.m('GREATER_THAN', x, x0 - .5), g.m('LESS_THAN', x, C.W + .5), g.m('GREATER_THAN', y, y0 - .5), g.m('LESS_THAN', y, y1 + .5), g.m('LESS_THAN', z, z1 + .4))


def corrosion(g):
    """In the battery bay, 0…1 — how thick: the white-green crust of leaked cells, thick on the contacts at the bay's ends and on the cells' ends, crawling along the floor."""
    import console as C
    x0, y0, y1, z0, z1 = C.BAY; y = g.xyz()[1]
    e = g.m('MINIMUM', g.m('SUBTRACT', y, y0), g.m('SUBTRACT', y1, y))
    rag = g.m('SUBTRACT', g.noise(.7, 6, 83, .7, .4), .5)
    end = g.inv(g.step(g.add(e, rag, 4.), 2.5, 7.5))
    floor = g.mul(g.inv(g.step(g.xyz()[2], z0 + .6, z0 + 2.2)), g.inv(g.step(g.add(e, rag, 6.), 6., 14.)))
    blot = g.step(g.add(g.noise(.9, 6, 47, .68), rag, .4), .40, .56)
    c = g.m('MAXIMUM', g.mul(end, g.m('MULTIPLY_ADD', blot, .55, .5)), g.mul(floor, blot, .8))
    return g.m('MULTIPLY', g.mul(c, in_bay(g)), g.m('MULTIPLY_ADD', g.noise(3, 4, 7, .7), .5, .75), clamp=True)


def win_edge(g):
    """The console: how far a point is inside its window's opening, mm (0 at the bezel's edge)."""
    import console as C
    x0, y0, x1, y1 = C.WIN; x, y = g.xyz()[0], g.xyz()[1]
    ex = g.m('SUBTRACT', (x1 - x0) / 2, g.m('ABSOLUTE', g.m('SUBTRACT', x, (x0 + x1) / 2)))
    ey = g.m('SUBTRACT', (y1 - y0) / 2, g.m('ABSOLUTE', g.m('SUBTRACT', y, (y0 + y1) / 2)))
    return g.m('MINIMUM', ex, ey)


def mask_glass_console(g):
    """The console's window: grime along the bezel's edge, a sleeve's wipe across it, fingerprints and a broad greasy smudge where a thumb rests."""
    r = g.m('DIVIDE', g.add(g.m('SUBTRACT', 1.5, win_edge(g)), g.m('SUBTRACT', g.noise(.8, 6, 4), .5), 1.4), 1.4, clamp=True)
    p = g.m('MAXIMUM', g.mul(g.step(g.snoise((.12, .7, .1), .5, 6, .65, 3), .50, .78), .55), g.mul(g.step(g.noise(3, 4, 29, .6), .3, .7), .35))      # a sleeve's wipe over an even greasy haze
    p = g.m('MAXIMUM', p, g.mul(g.step(g.snoise((.25, .25, .2), 0, 5, .6, 17), .55, .75), g.inv(g.step(g.vm('LENGTH', g.vm('SUBTRACT', g.flat(), (13, 17, 0)), out=1), 3., 9.)), .55))
    for c, a, k in (((-8, 31), .5, 1.), ((9, 21), -.35, .9), ((2.5, 38), 1.2, .7), ((-13, 18), 2.1, .75), ((14, 35), -1.1, .6), ((-2, 22), .2, .6)): p = g.m('MAXIMUM', p, finger(g, c, a, k))
    return r, p, g.m('MULTIPLY', dust(g, True), 1.3)


def mask_glass(g):
    if CONSOLE: return mask_glass_console(g)
    r = g.add(g.vm('LENGTH', g.flat(), out=1), g.m('SUBTRACT', g.noise(.8, 6, 4), .5), 2.0); p = g.mul(g.step(g.snoise((.10, .9, .1), .6, 6, .65, 3), .50, .78), .42)      # wiped with a sleeve
    for c, a, k in (((-5.5, 4), .5, 1.), ((7, -3.5), -.35, .62), ((2.5, 10.5), 1.2, .45)): p = g.m('MAXIMUM', p, finger(g, c, a, k))
    if TARNISH:                                    # the compass's glass: fogged all over, a milky film in clouds (the cloth); dried water spots — pale rings — and a wide grimy rim (the toothpick); thick dust (the brush)
        p = g.m('MAXIMUM', p, g.mul(g.m('MULTIPLY_ADD', g.step(g.noise(.12, 5, 17, .6), .2, .75), .38, .62), g.m('MULTIPLY_ADD', g.noise(2.5, 4, 29, .6), .4, .8)))
        v = g.n('TexVoronoi', feature='F1'); g.l(g.vm('ADD', g.p(), (3., 7., 0)), v.inputs['Vector']); v.inputs['Scale'].default_value = .3; c = g.n('SeparateColor'); g.l(v.outputs['Color'], c.inputs[0])
        q = g.m('DIVIDE', v.outputs['Distance'], g.m('MULTIPLY_ADD', c.outputs[0], 1.4, .5))
        spots = g.mul(g.step(q, .62, .86), g.inv(g.step(q, .9, 1.02)), g.step(c.outputs[1], .35, .45), .42)       # a ring where a drop dried, in about two cells of three
        edge = g.m('DIVIDE', g.m('SUBTRACT', r, GLASS_R - 3.2), 3.0, clamp=True)
        return g.m('MAXIMUM', edge, spots), p, g.m('MULTIPLY_ADD', dust(g, True), 1.5, .12)
    return g.m('DIVIDE', g.m('SUBTRACT', r, GLASS_R - 1.42), 2.3, clamp=True), p, dust(g, True)


def rust(g):
    """Rust, 0…1 — how thick. It creeps out of crevices (between the links, around the crown and pushers, under the bezel), with a ragged edge; blotches where the plating
    wore off on open surfaces, more on the upward ones; round pits. Thick in the middle of a patch — takes the fiberglass pen several passes."""
    rag = g.m('SUBTRACT', g.noise(.75, 7, 61, .68, .3), .5)
    cre = g.step(g.add(g.add(g.mul(g.ao(.9), .9), g.ao(2.4), .55), rag, 1.2), .17, .48)
    up = g.step(g.nz(), -.3, .7)
    blot = g.mul(g.step(g.add(g.noise(.23, 7, 77, .72, .45), rag, .45), .50, .66), g.m('MULTIPLY_ADD', up, .55, .45))
    edge = g.mul(g.step(g.ao(.45, True), .18, .5), g.step(g.add(g.noise(.6, 5, 31, .7), rag, .6), .45, .62))     # worn plating on the edges
    pits = g.mul(specks(g, .8, .65, 91.), g.step(g.noise(.3, 4, 13), .35, .55))
    r = g.m('MAXIMUM', g.mul(cre, .95), g.m('MAXIMUM', g.m('MAXIMUM', blot, g.mul(edge, .8)), pits))
    return g.m('MULTIPLY', g.mul(r, g.inv(bare(g))), g.m('MULTIPLY_ADD', g.noise(2.2, 5, 5, .7), .7, .62), clamp=True)


def tarnish(g):
    """Tarnish on the compass's brass, 0…1: flat and fine-grained, everywhere — mottled in big soft clouds, darker in the hollows and the engraving,
    worn thin on the edges and the high spots a hand rubs."""
    cloud = g.step(g.noise(.16, 6, 101, .62), .30, .74)
    crev = g.step(g.add(g.mul(g.ao(1.2), .9), g.ao(3.2), .5), .08, .45)
    edge = g.step(g.ao(.5, True), .18, .55)
    t = g.add(g.add(g.add(g.m('MULTIPLY_ADD', cloud, .36, .34), crev, .28), edge, -.34), g.m('SUBTRACT', g.noise(3.4, 4, 7, .7), .5), .30)
    return g.m('MULTIPLY', g.mul(t, g.inv(bare(g))), 1, clamp=True)      # not on the paper and the steel of the needle
def sticky(g):
    """Sticky residue on the console, 0…1 — how thick: the glue of a price sticker torn off long ago, with shreds of its paper (lower left), dried soda in drops and a run
    by the buttons and the grille, and some that ran into the gap around the B button. Glossy, amber, a little raised (the page)."""
    m = g.n('Mapping', vector_type='TEXTURE'); g.l(g.flat(), m.inputs[0]); m.inputs['Location'].default_value = (-19.5, -42.5, 0); m.inputs['Rotation'].default_value = (0, 0, .2); q = m.outputs[0]
    sq = g.n('SeparateXYZ'); g.l(q, sq.inputs[0]); box = g.m('MAXIMUM', g.m('DIVIDE', g.m('ABSOLUTE', sq.outputs[0]), 6.5), g.m('DIVIDE', g.m('ABSOLUTE', sq.outputs[1]), 4.2))
    rag = g.m('SUBTRACT', g.noise(.9, 6, 37, .7, .3), .5)
    glue = g.inv(g.step(g.add(box, rag, .35), .86, 1.0))
    paper = g.step(g.noise(.55, 6, 71, .66), .48, .58)                              # shreds of the sticker's paper still stuck: thicker
    st = g.mul(glue, g.m('MULTIPLY_ADD', paper, .5, .45), g.m('MULTIPLY_ADD', g.noise(3.5, 4, 9, .7), .4, .8))
    def blob(c, r):
        return g.inv(g.step(g.add(g.vm('LENGTH', g.vm('SUBTRACT', g.flat(), (*c, 0)), out=1), rag, r * 1.1), r * .75, r * 1.05))
    run = g.mul(g.inv(g.step(g.vm('LENGTH', g.vm('MULTIPLY', g.vm('SUBTRACT', g.flat(), (17.5, -27, 0)), (1, .35, 0)), out=1), 1.2, 2.6)), .8)      # a run down from the buttons
    soda = g.m('MAXIMUM', g.m('MAXIMUM', blob((24.5, -21), 2.4), blob((14, -30.5), 1.7)), g.m('MAXIMUM', blob((8.5, -26.5), 1.1), run))
    drops = g.mul(specks(g, .9, .9, 55.), g.inv(g.step(g.vm('LENGTH', g.vm('SUBTRACT', g.flat(), (16, -26, 0)), out=1), 6., 13.)))
    gap = g.mul(g.step(g.ao(.8), .25, .6), g.inv(g.step(g.vm('LENGTH', g.vm('SUBTRACT', g.flat(), (12, -19, 0)), out=1), 5.4, 7.)))      # into the B button's gap
    s_ = g.m('MAXIMUM', g.m('MAXIMUM', st, g.mul(soda, g.m('MULTIPLY_ADD', g.noise(2.6, 4, 19, .7), .5, .55))), g.m('MAXIMUM', g.mul(drops, .8), g.mul(gap, .7)))
    return g.m('MULTIPLY', s_, 1., clamp=True)


def save(a, name, size):                           # grayscale image; resized by averaging blocks
    n = a.shape[0] // size; a = a.reshape(size, n, size, n).mean((1, 3)) if n > 1 else a; p = np.ones((size, size, 4), 'f'); p[..., :3] = np.clip(a, 0, 1)[..., None]
    im = bpy.data.images.new(name, size, size, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(p.ravel()); os.makedirs(paths.DIRT, exist_ok=True); im.filepath_raw = os.path.join(paths.DIRT, name + '.png'); im.file_format = 'PNG'; im.save(); print('RENDER', name, size)


def bake():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    watch = paths.model(); _, obs = watch.build(); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'METAL'
    sc.cycles.device = 'GPU'; sc.cycles.samples = 64; sc.render.bake.margin = 4
    from watch import TABLE
    for n in METAL:                                 # faces of the leather strap and its thread — before the bake materials replace theirs
        me = obs[n].data; a = me.attributes.new('bare', 'FLOAT', 'FACE')
        a.data.foreach_set('value', [float(me.materials[p.material_index].name.startswith(('leather', 'stitch') + (('compass_card', 'card_', 'print_', 'rose_', 'steel_') if TARNISH else ()))) for p in me.polygons])
    ao = lambda g: (g.inv(g.ao(7)),) * 3
    jobs = ((METAL, mask_metal, 'metal', watch.ATLAS), (METAL, ao, 'ao', 2048), (('crystal',), mask_glass, 'glass', 2048)) + (((METAL, lambda g: (rust(g),) * 3, 'rust', watch.ATLAS),) if RUST else ()) + (((METAL, lambda g: (tarnish(g),) * 3, 'tarnish', watch.ATLAS),) if TARNISH else ()) \
        + (((METAL, lambda g: (g.m('MAXIMUM', g.mul(sticky(g), g.inv(in_bay(g))), corrosion(g)),) * 3, 'sticky', watch.ATLAS),) if CONSOLE else ())
    only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []      # dirt.py rust --watch chrono — bake only these kinds (metal, ao, glass, rust, tarnish, sticky)
    for names, fn, kind, size in [j for j in jobs if not only or j[2] in only]:
        im = bpy.data.images.new('bake_' + kind, size, size, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
        m = bpy.data.materials.new(kind); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); g = L(nt)
        c = g.n('CombineColor'); [g.l(v, c.inputs[i]) for i, v in enumerate(fn(g))]
        e = g.n('Emission'); g.l(c.outputs[0], e.inputs[0]); o = g.n('OutputMaterial'); g.l(e.outputs[0], o.inputs[0])
        t = g.n('TexImage', image=im); nt.nodes.active = t; t.select = True
        bpy.ops.object.select_all(action='DESELECT')
        hide = [o for o in obs.values() if o.name == 'crystal' and 'crystal' not in names]
        for h in hide: h.hide_render = True
        for n in names:
            ob = obs[n]; me = ob.data
            mi = [0] * len(me.polygons); me.materials.clear(); me.materials.append(m); me.polygons.foreach_set('material_index', mi)
            me.uv_layers['UVDirt'].active = True; me.uv_layers['UVDirt'].active_render = True
            ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type='EMIT', use_clear=True)
        for h in hide: h.hide_render = False
        p = np.empty(size * size * 4, 'f'); im.pixels.foreach_get(p); p = p.reshape(size, size, 4)
        if kind == 'ao': save(p[..., 0], 'ao_metal', 2048)
        elif kind in ('rust', 'tarnish', 'sticky'): save(p[..., 0], kind + '_metal', 2048)
        else: [save(p[..., i], '%s_%s' % (l, kind), PX[l] if kind == 'metal' else 2048) for i, l in enumerate(LAYERS)]

    if only: return
    # watch shadow on the table: 400 × 400 mm
    me = bpy.data.meshes.new('table'); s = 200
    me.from_pydata([(-s, -s, TABLE), (s, -s, TABLE), (s, s, TABLE), (-s, s, TABLE)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    t = bpy.data.objects.new('table', me); sc.collection.objects.link(t)
    im = bpy.data.images.new('table_ao', 1024, 1024, alpha=False); im.colorspace_settings.name = 'Non-Color'
    m = bpy.data.materials.new('t'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); g = G(nt)
    ao = g.n('AmbientOcclusion', samples=32); ao.inputs['Distance'].default_value = 60
    e = g.n('Emission'); g.l(ao.outputs['AO'], e.inputs[0]); o = g.n('OutputMaterial'); g.l(e.outputs[0], o.inputs[0])
    x = g.n('TexImage', image=im); nt.nodes.active = x; me.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active = t
    sc.cycles.samples = 128; bpy.ops.object.bake(type='EMIT', use_clear=True)
    im.filepath_raw = os.path.join(paths.DIRT, 'table_ao.png'); im.file_format = 'PNG'; im.save(); print('RENDER table_ao')


# ── render in Blender: the same layers in the same colors as on the page
def coat(g, s, R, G_, D, glass):
    n = g.noise(1.4, 5, 33); fi = g.noise(6, 4, 8)
    if glass: s = g.mix(g.mul(G_, .22), s, g.diffuse((.60, .58, .54, 1)))
    else:
        gl = g.n('BsdfAnisotropic'); gl.inputs['Color'].default_value = (.42, .385, .34, 1); gl.inputs['Roughness'].default_value = .40
        s = g.mix(g.step(G_, .0, .55), s, gl.outputs[0]); s = g.mix(g.mul(g.step(G_, .50, 1.), .62), s, g.diffuse((.105, .082, .058, 1), .7))      # film: not a color but a dull sheen; darker where thicker
    s = g.mix(g.mul(g.step(R, .22, .50), .55 if glass else .85, g.step(n, .30, .56)), s, g.diffuse(g.ramp(fi, (.24, .20, .15), (.46, .42, .35)), .9, g.noise(9, 4, 5), .03))      # soap and skin along the edge
    s = g.mix(g.step(R, .46, .64), s, g.diffuse(g.ramp(g.noise(3, 5, 44), (.010, .008, .006), (.045, .032, .022)), .52, g.noise(4, 6, 51, .65), .07))
    return g.mix(g.m('MULTIPLY', D, .62 if glass else 1.25, clamp=True), s, g.diffuse(g.ramp(g.noise(.13, 4, 9), (.265, .243, .210), (.315, .292, .256)), 1., g.noise(17, 3, 2, .8), .03, .6))


def apply(obs, mode):
    done = {}
    for n in METAL + ('crystal',):
        kind = 'glass' if n == 'crystal' else 'metal'
        for sl in obs[n].material_slots:
            src = sl.material
            if src.name not in done:
                m = src.copy(); m.name = src.name + '_dirty'; g = L(m.node_tree); out_ = next(x for x in m.node_tree.nodes if x.type == 'OUTPUT_MATERIAL'); uv = g.n('UVMap', uv_map='UVDirt'); v = []
                for l in LAYERS:
                    t = g.n('TexImage', image=bpy.data.images.load(os.path.join(paths.DIRT, '%s_%s.png' % (l, kind)), check_existing=True)); t.image.colorspace_settings.name = 'Non-Color'; g.l(uv.outputs[0], t.inputs[0]); v.append(t.outputs[0])
                if mode == 'half':      # washed clean right of a wavy border
                    x = g.m('ADD', g.xyz()[0], g.m('MULTIPLY', g.xyz()[1], .12)); k = g.step(g.m('MULTIPLY_ADD', g.m('SUBTRACT', g.noise(.22, 5, 7), .5), 5., x), 1.4, .2); v = [g.mul(i, k) for i in v]
                g.l(coat(g, out_.inputs[0].links[0].from_socket, *v, n == 'crystal'), out_.inputs[0]); done[src.name] = m
            sl.material = done[src.name]


if __name__ == '__main__':
    bake()
