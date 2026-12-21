"""Workshop materials, mm: wood, leather, paint, stone, light sources; the sky, haze in the lamp beam, steam over the cup, worn floor paths."""
from layout import *

TILE.update({k: 500. for k in ('walnut', 'walnut2', 'beech', 'oak', 'oak2', 'bench', 'oakd', 'fumed')}, mahog=760., mahog2=640., honey=330., honey2=360., birch=820.)
GRAIN.update(('walnut', 'walnut2', 'beech', 'mahog', 'mahog2', 'honey', 'honey2', 'fumed', 'oakd', 'birch'))
TILE.update(leather=104., leather2=104., cloth=12., steel=9., cognac=160., cognac2=160.)


def procedural(name, color, rough=.6, var=.25, scale=.004, spec=.4, metal=0.):
    """For the baked room: color with unevenness, no texture files."""
    return mottle(material(name, color, metal, rough, spec=spec), color, var, scale)


def mottle(m, color, var, scale):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new
    g, n, mx = N('ShaderNodeNewGeometry'), N('ShaderNodeTexNoise'), N('ShaderNodeMapRange')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 7; n.inputs['Roughness'].default_value = .62
    mx.inputs[1].default_value = .3; mx.inputs[2].default_value = .7; mx.inputs[3].default_value = 1 - var; mx.inputs[4].default_value = 1 + var
    h = N('ShaderNodeVectorMath'); h.operation = 'SCALE'; h.inputs[0].default_value = color
    L = nt.links.new; L(g.outputs['Position'], n.inputs['Vector']); L(n.outputs[0], mx.inputs[0]); L(mx.outputs[0], h.inputs['Scale']); L(h.outputs[0], b.inputs['Base Color'])
    return m


def chipped(name, paint, under, rough=.38, k=1.):
    """Old paint on metal: chipped along edges and in patches, rust underneath."""
    m = material(name, paint, 0, rough); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    g, bv, dt, n1, n2 = N('ShaderNodeNewGeometry'), N('ShaderNodeBevel'), N('ShaderNodeVectorMath'), N('ShaderNodeTexNoise'), N('ShaderNodeTexNoise'); bv.samples = 4; bv.inputs['Radius'].default_value = 7; dt.operation = 'DOT_PRODUCT'
    n1.inputs['Scale'].default_value = .022; n1.inputs['Detail'].default_value = 9; n1.inputs['Roughness'].default_value = .68; n2.inputs['Scale'].default_value = .0035; n2.inputs['Detail'].default_value = 5
    L(bv.outputs[0], dt.inputs[0]); L(g.outputs['Normal'], dt.inputs[1]); L(g.outputs['Position'], n1.inputs['Vector']); L(g.outputs['Position'], n2.inputs['Vector'])
    e = N('ShaderNodeMath'); e.operation = 'MULTIPLY_ADD'; e.inputs[1].default_value = -1.5 * k; e.inputs[2].default_value = 1.5 * k; L(dt.outputs['Value'], e.inputs[0])       # edge: 1.5·(1 − cos)
    a = N('ShaderNodeMath'); a.operation = 'ADD'; L(e.outputs[0], a.inputs[0]); L(n1.outputs[0], a.inputs[1]); r = N('ShaderNodeMapRange'); r.inputs[1].default_value = .645; r.inputs[2].default_value = .660; L(a.outputs[0], r.inputs[0])
    d = N('ShaderNodeMapRange'); d.inputs[1].default_value = .35; d.inputs[2].default_value = .72; d.inputs[3].default_value = 1.06; d.inputs[4].default_value = .74; L(n2.outputs[0], d.inputs[0])
    sc = N('ShaderNodeVectorMath'); sc.operation = 'SCALE'; sc.inputs[0].default_value = paint; L(d.outputs[0], sc.inputs['Scale']); x = N('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[7].default_value = (*under, 1); L(sc.outputs[0], x.inputs[6]); L(r.outputs[0], x.inputs[0]); L(x.outputs[2], b.inputs['Base Color'])
    q = N('ShaderNodeMapRange'); q.inputs[3].default_value = rough; q.inputs[4].default_value = .85; L(r.outputs[0], q.inputs[0]); L(q.outputs[0], b.inputs['Roughness']); return m


def trodden(name, color, worn, spots):
    """Floor: dark varnish, worn through to light wood where people walk. spots — (x, y, rx, ry)."""
    m = material(name, color, 0, .5, rmap='wood_r', nmap='wood_n', cmap='wood_c', nstr=.34); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    old = b.inputs['Base Color'].links[0].from_node; img = old.inputs[6].links[0].from_socket; w = N('ShaderNodeMix'); w.data_type = 'RGBA'; w.blend_type = 'MULTIPLY'; w.inputs[0].default_value = 1; w.inputs[7].default_value = (*worn, 1); L(img, w.inputs[6])
    g, n, f = N('ShaderNodeNewGeometry'), N('ShaderNodeTexNoise'), None; n.inputs['Scale'].default_value = .006; n.inputs['Detail'].default_value = 7; n.inputs['Roughness'].default_value = .66; L(g.outputs['Position'], n.inputs['Vector'])
    for x, y, rx, ry in spots:
        a, s, l, v = N('ShaderNodeVectorMath'), N('ShaderNodeVectorMath'), N('ShaderNodeVectorMath'), N('ShaderNodeMapRange'); a.inputs[1].default_value = (-x, -y, 0); s.operation = 'MULTIPLY'; s.inputs[1].default_value = (1 / rx, 1 / ry, 0); l.operation = 'LENGTH'; v.interpolation_type = 'SMOOTHSTEP'; v.inputs[1].default_value = 1.; v.inputs[2].default_value = .25
        L(g.outputs['Position'], a.inputs[0]); L(a.outputs[0], s.inputs[0]); L(s.outputs[0], l.inputs[0]); L(l.outputs['Value'], v.inputs[0])
        if f is None: f = v.outputs[0]
        else: q = N('ShaderNodeMath'); q.operation = 'MAXIMUM'; L(f, q.inputs[0]); L(v.outputs[0], q.inputs[1]); f = q.outputs[0]
    k, r = N('ShaderNodeMath'), N('ShaderNodeMapRange'); k.operation = 'MULTIPLY_ADD'; k.inputs[1].default_value = 1.; L(f, k.inputs[0]); L(n.outputs[0], k.inputs[2]); r.inputs[1].default_value = .62; r.inputs[2].default_value = 1.35; L(k.outputs[0], r.inputs[0])
    x = N('ShaderNodeMix'); x.data_type = 'RGBA'; L(r.outputs[0], x.inputs[0]); L(old.outputs[2], x.inputs[6]); L(w.outputs[2], x.inputs[7]); L(x.outputs[2], b.inputs['Base Color']); return m


def veined(name, color, vein, rough=.12, scale=.012):
    m = material(name, color, 0, rough); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new; g, n, r = N('ShaderNodeNewGeometry'), N('ShaderNodeTexNoise'), N('ShaderNodeValToRGB')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = 6; n.inputs['Distortion'].default_value = 1.6; c = r.color_ramp; c.elements[0].position = .485; c.elements[0].color = (*color, 1); c.elements[1].position = .515; c.elements[1].color = (*color, 1); e = c.elements.new(.5); e.color = (*vein, 1)
    L(g.outputs['Position'], n.inputs['Vector']); L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs['Base Color']); return m


def emit(name, color, k):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e, o = nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeOutputMaterial')
    e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = k; nt.links.new(e.outputs[0], o.inputs[0]); return m


def sky():
    """Outside the window: a blurred yard — bright sky, greenery below."""
    m = emit('sky', (1, 1, 1), 1); nt = m.node_tree; e = nt.nodes['Emission']; N = nt.nodes.new; L = nt.links.new
    g, s, r, n, a = N('ShaderNodeNewGeometry'), N('ShaderNodeSeparateXYZ'), N('ShaderNodeValToRGB'), N('ShaderNodeTexNoise'), N('ShaderNodeMath')
    n.inputs['Scale'].default_value = .0028; n.inputs['Detail'].default_value = 2; a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = 1 / 1500
    k = N('ShaderNodeMath'); k.operation = 'MULTIPLY_ADD'; k.inputs[1].default_value = .55; k.inputs[2].default_value = -.28
    L(g.outputs['Position'], s.inputs[0]); L(g.outputs['Position'], n.inputs['Vector']); L(s.outputs[2], a.inputs[0]); L(n.outputs[0], k.inputs[0]); L(k.outputs[0], a.inputs[2]); L(a.outputs[0], r.inputs[0])
    c = r.color_ramp; c.elements[0].position = .0; c.elements[0].color = (.02, .04, .06, 1); c.elements[1].position = .70; c.elements[1].color = (.16, .36, 1.0, 1)
    for p, q in ((.22, (.05, .09, .14, 1)), (.36, (.42, .46, .70, 1))):
        x = c.elements.new(p); x.color = q
    L(r.outputs[0], e.inputs[0]); e.inputs[1].default_value = SKY; return m


def speck():
    """A dust mote glows, also when backlit."""
    m = bpy.data.materials.new('dust'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new
    a, b, x, o = N('ShaderNodeBsdfDiffuse'), N('ShaderNodeBsdfTranslucent'), N('ShaderNodeMixShader'), N('ShaderNodeOutputMaterial')
    for q in (a, b): q.inputs['Color'].default_value = (.92, .88, .80, 1)
    nt.links.new(a.outputs[0], x.inputs[1]); nt.links.new(b.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], o.inputs[0]); return m


def haze(density=1.8e-4):
    """Air above the workbench scatters light slightly — the lamp beam shows."""
    m = bpy.data.materials.new('haze'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    v, o = nt.nodes.new('ShaderNodeVolumeScatter'), nt.nodes.new('ShaderNodeOutputMaterial'); v.inputs['Color'].default_value = (1, .97, .92, 1); v.inputs['Density'].default_value = density; v.inputs['Anisotropy'].default_value = .35
    nt.links.new(v.outputs[0], o.inputs['Volume'])
    x0, x1, y0, y1, z0, z1 = -1300., 1100., -900., 900., BT - 60., BT + 900.; me = bpy.data.meshes.new('haze')
    me.from_pydata([(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); me.materials.append(m)
    ob = bpy.data.objects.new('haze', me); bpy.context.scene.collection.objects.link(ob); return ob


def steam(w=96., h=170., o=(612., -62., 44.)):
    """Steam above the cup: a sheet with fading wisps, render.camera turns it to face the camera."""
    m = bpy.data.materials.new('steam'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    def mth(op, a, b, c=None):
        q = N('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L(v, q.inputs[i])
        return q.outputs[0]
    uv, s = N('ShaderNodeUVMap'), N('ShaderNodeSeparateXYZ'); L(uv.outputs[0], s.inputs[0]); x, y = s.outputs[0], s.outputs[1]
    def noise(kx, ky, z, d, dist=0.): c, n = N('ShaderNodeCombineXYZ'), N('ShaderNodeTexNoise'); L(mth('MULTIPLY', x, kx), c.inputs[0]); L(mth('MULTIPLY', y, ky), c.inputs[1]); c.inputs[2].default_value = z; n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = d; n.inputs['Distortion'].default_value = dist; L(c.outputs[0], n.inputs['Vector']); return n.outputs[0]
    wob = mth('MULTIPLY', mth('SUBTRACT', noise(.01, 2.6, 4., 1), .5), mth('MULTIPLY_ADD', y, .9, .10)); dx = mth('ABSOLUTE', mth('ADD', mth('SUBTRACT', x, .5), wob), 0); wide = mth('MULTIPLY_ADD', y, .22, .13)
    core = mth('MAXIMUM', mth('SUBTRACT', 1., mth('DIVIDE', dx, wide)), 0.); ridge = mth('MAXIMUM', mth('SUBTRACT', 1., mth('MULTIPLY', mth('ABSOLUTE', mth('SUBTRACT', noise(5.2, 2.1, 1.3, 3, 1.1), .5), 0), 7.)), 0.)
    fade = mth('MULTIPLY', mth('MINIMUM', mth('MULTIPLY', y, 9.), 1.), mth('POWER', mth('SUBTRACT', 1., y), 1.2)); a = mth('MULTIPLY', mth('MULTIPLY', mth('POWER', core, 1.3), fade), mth('MULTIPLY_ADD', ridge, .62, .08))
    t, d, b, e, o_ = N('ShaderNodeBsdfTransparent'), N('ShaderNodeBsdfDiffuse'), N('ShaderNodeBsdfTranslucent'), N('ShaderNodeMixShader'), N('ShaderNodeMixShader'); out = N('ShaderNodeOutputMaterial'); L(d.outputs[0], e.inputs[1]); L(b.outputs[0], e.inputs[2])
    for q in (d, b): q.inputs['Color'].default_value = (.95, .95, .95, 1)
    L(a, o_.inputs[0]); L(t.outputs[0], o_.inputs[1]); L(e.outputs[0], o_.inputs[2]); L(o_.outputs[0], out.inputs[0])
    me = bpy.data.meshes.new('steam'); me.from_pydata([(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', (0, 0, 1, 0, 1, 1, 0, 1)); me.materials.append(m)
    ob = bpy.data.objects.new('steam', me); ob.location = o; ob.visible_shadow = False; bpy.context.scene.collection.objects.link(ob); return ob


SKY, BULB, GLOBE, STRIP, TUBE = .75, 260., 9.0, 30., 120.         # evening: dusk outside the window, the workbench lamp and the green one on the chest are on

# where people walk: at the workbench, to the chest, to the door and to the armchair
PATHS = [(-100, -640, 900, 420), (-60, 1500, 520, 900), (-500, 1980, 1100, 420), (-900, -1150, 520, 600), (900, 1950, 900, 380)]


def materials():
    W = lambda n, c, r=None: material(n, c, 0, .5, rmap='wood_r', nmap='wood_n', cmap='wood_c', nstr=.34)
    P = procedural
    return {
        'bench': material('bench_wood', (.97, .70, .48), 0, .5, rmap='bench_r', nmap='bench_n', cmap='bench_c', nstr=.40), 'walnut': W('walnut', (.36, .205, .125)), 'walnut2': W('walnut_light', (.50, .30, .18)), 'beech': W('beech', (.95, .66, .42)),
        'oak': trodden('floor_oak', (.30, .185, .120), (.78, .56, .39), PATHS), 'oak2': trodden('floor_oak2', (.235, .145, .095), (.70, .49, .33), PATHS),
        'mahog': W('mahogany', (.56, .155, .078)), 'mahog2': W('mahogany2', (.72, .235, .120)), 'honey': W('oak_honey', (1.42, .80, .30)), 'honey2': W('oak_honey2', (1.12, .60, .21)), 'fumed': W('oak_fumed', (.150, .092, .062)), 'oakd': W('oak_dark', (.30, .18, .105)), 'birch': W('birch', (1.12, .90, .64)),
        'enamel_w': material('dial_enamel', (.80, .79, .75), 0, .16), 'inkf': material('ink_black', (.012, .012, .014), 0, .45), 'ivory': material('ivory', (.76, .67, .48), 0, .34), 'cream_d': material('dial_cream', (.74, .65, .46), 0, .40), 'silver': material('dial_silver', (.72, .70, .65), 1, .42),
        'night': material('dial_night', (.012, .035, .14), 0, .30), 'teal': material('dial_teal', (.015, .085, .095), 0, .30), 'faience': material('faience', (.36, .48, .50), 0, .14), 'orange': material('plastic_orange', (.62, .15, .02), 0, .28),
        'marble': veined('marble_black', (.012, .012, .013), (.46, .42, .34)), 'onyx': veined('onyx_green', (.030, .135, .075), (.22, .42, .26), .12, .02), 'sand': material('sand', (.74, .56, .34), 0, .9), 'pine': P('pine_cone', (.15, .075, .035), .6, .3, .03),
        'porcelain': material('porcelain', (.80, .79, .755), 0, .09), 'cobalt': material('cobalt', (.012, .035, .20), 0, .12), 'tea': material('tea', (.20, .052, .010), 0, .03), 'ring': material('tea_ring', (.045, .018, .007), 0, .45, Alpha=.42),
        'leather': mottle(material('leather', (.060, .034, .020), 0, rmap='leather_r', nmap='leather_n', nstr=.42, spec=.35), (.060, .034, .020), .16, .011),
        'leather2': material('leather_book', (.085, .020, .016), 0, rmap='leather_r', nmap='leather_n', nstr=.6, spec=.4),
        'thread': material('thread', (.50, .33, .17), 0, .8), 'cloth': material('cloth', (.055, .105, .150), 0, .9, nmap='cloth_n', nstr=.8, spec=.2),
        'steel': material('tool_steel', STEEL, 1, rmap='brushed_r', nmap='brushed_n', nstr=.25),
        'chrome': material('tool_chrome', (.68, .67, .65), 1, rmap='polish_r', nmap='polish_n', nstr=.2),
        'brass': material('brass', (.78, .53, .23), 1, .24), 'brass_old': material('brass_old', (.50, .33, .14), 1, .38), 'black': material('black_plastic', (.014, .014, .015), 0, .34),
        'matte': material('black_matte', (.020, .020, .021), 0, .62), 'rubber': material('rubber', (.30, .035, .022), 0, .55, spec=.35), 'enamel': material('enamel', (.010, .050, .042), 0, .18, spec=.6),
        'white': material('enamel_white', (.80, .78, .73), 0, .30), 'ceramic': material('ceramic', (.72, .66, .56), 0, .22), 'paper': material('paper', (.76, .70, .58), 0, .85, spec=.2),
        'kraft_s': material('slip', (.62, .46, .34), 0, .85, spec=.2), 'page': material('page', (.83, .79, .70), 0, .85, spec=.2), 'ink': material('ink', (.035, .045, .075), 0, .7), 'amber': material('amber', (.075, .022, .005), 0, .07, spec=.6),
        'bristle': material('bristle', (.58, .42, .25), 0, .7), 'c_red': material('c_red', (.42, .025, .02), 0, .35), 'c_yel': material('c_yellow', (.62, .38, .03), 0, .35), 'c_grn': material('c_green', (.03, .20, .07), 0, .35),
        'c_blu': material('c_blue', (.025, .08, .34), 0, .35), 'c_org': material('c_orange', (.60, .16, .02), 0, .35), 'graphite': material('graphite', (.04, .04, .045), .3, .4),
        'gold': material('gear_gold', (.86, .58, .26), 1, .2), 'blue': material('screw_blue', (.018, .042, .20), 1, .18), 'applied': material('pin_steel', (.8, .785, .76), 1, .12), 'polish': material('part_steel', (.67, .655, .635), 1, .12),
        'dark': material('part_dark', (.03, .03, .03), .5, .5), 'ruby': material('part_ruby', (.55, .012, .05), 0, .06), 'plate': material('part_perlage', (.62, .60, .56), 1, .26, nmap='perlage_n', nstr=.8),
        'stripes': material('part_bridge', (.68, .66, .62), 1, rmap='brushed_r', nmap='brushed_n', nstr=.18), 'engrave': material('part_engrave', (.02, .02, .02), 0, .6),
        'lens': glass(), 'dust': speck(), 'bulb': emit('bulb', (1, .80, .56), BULB),
        # room
        'wall': P('wall', (.56, .375, .170), .88, .13, .0022), 'wallnew': P('wall_unfaded', (.66, .50, .29), .88, .05), 'soot': P('wall_soot', (.36, .25, .125), .9, .12), 'ceil': P('ceiling', (.62, .58, .50), .9, .06), 'beam': W('beam', (.16, .095, .062)), 'paint': P('paint_white', (.64, .60, .50), .5, .06),
        'sage': P('panel_sage', (.105, .135, .105), .48, .14, .005), 'cream': chipped('paint_cream', (.66, .54, .30), (.17, .070, .030)), 'kraft': P('kraft', (.40, .255, .140), .88, .10, .01),
        'cognac': mottle(material('leather_cognac', (.23, .075, .026), 0, .42, nmap='leather_n', nstr=.5, spec=.45), (.23, .075, .026), .32, .009), 'cognac2': mottle(material('leather_cognac2', (.105, .038, .018), 0, .46, nmap='leather_n', nstr=.5, spec=.4), (.105, .038, .018), .25, .012), 'cloth_r': P('speaker_cloth', (.30, .20, .09), .9, .2, .3),
        'ply': P('plywood', (.46, .235, .095), .7, .22, .02), 'glow': emit('radio_dial', (1, .50, .15), 1.5), 'tube': emit('tube', (1, .74, .44), TUBE), 'shade': material('glass_green', (.006, .135, .050), 0, .07, spec=.7, Emission_Color=(.010, .30, .085, 1), Emission_Strength=.28),
        'green': P('cabinet_green', (.040, .075, .062), .42, .12, .006), 'pot': P('terracotta', (.42, .17, .09), .8, .2, .03), 'soil': P('soil', (.03, .02, .012), .95, .3, .05), 'leaf': P('leaf', (.045, .16, .035), .42, .4, .02),
        'sky': sky(), 'globe': emit('globe', (1, .84, .64), GLOBE), 'strip': emit('strip', (1, .70, .38), STRIP), 'dialw': P('dial_white', (.74, .70, .60), .4, .05), 'iron': P('iron', (.03, .03, .032), .4, .1),
        **{'book%d' % i: P('book%d' % i, c, .6, .12, .02) for i, c in enumerate([(.20, .03, .025), (.03, .07, .13), (.05, .10, .05), (.34, .22, .08), (.10, .06, .04), (.42, .36, .26), (.02, .02, .025), (.22, .09, .03)])},
    }
