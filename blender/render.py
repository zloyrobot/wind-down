"""tools/blender.sh render.py <view> [--size 1400x1050] [--spp 160] [--out file]"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
sys.dont_write_bytecode = True
import argparse
import bpy
from mathutils import Vector

VIEWS = {  # camera, target, focal length, f-stop (None — no blur), focus point
    'top': ((0, -2, 420), (0, 0, 0), 85, None, None),
    'hero': ((62, -118, 118), (3.5, -1.5, 0), 85, 20, (2, -6, 4)),
    'dial': ((22, -62, 92), (.5, -1, 2.5), 100, 22, (0, -2, 2.6)),
    'crown': ((118, -46, 36), (12, 0, 0), 100, 20, (21, -2, 2)),
    'room': ((600, -960, 620), (-170, 420, 167), 21, None, None),
    'back': ((-1200, 1900, 500), (700, -900, 0), 22, None, None),
    'bench': ((290, -560, 420), (-40, 60, -10), 40, None, None),
    'tools': ((-330, -250, 190), (-110, 70, 0), 50, 20, (-90, 60, 0)),
    'corner': ((-40, -330, 170), (-140, -118, 0), 50, 18, (-140, -115, 6)),
    'right': ((420, -260, 210), (150, 110, 0), 50, 20, (150, 90, 10)),
    'beam': ((-385, -470, 196), (-62, 62, 150), 32, 16, (-6, -4, 6)),
    'door': ((1450, -1080, 690), (-420, 900, -235), 20, None, None),
    'grandfather': ((-900, 700, 420), (-1480, 2600, 330), 30, None, None),
    'father': ((-230, 820, 420), (-230, 2600, 330), 26, None, None),
    'grandson': ((700, 700, 420), (1250, 2600, 200), 24, None, None),
    'wall': ((-100, -450, 500), (2150, -420, 480), 22, None, None),
    'tea': ((470, -420, 190), (600, -40, 25), 50, 18, (600, -80, 40)),
    'left': ((-480, -420, 260), (-680, 120, 40), 30, 14, (-640, 60, 60)),
    'strap': ((-58, 152, 74), (0, 38, -2), 85, 18, (0, 30, -2)),
    'lid': ((40, -170, 130), (4, 14, 12), 70, 22, (0, 10, 8)),
    'card': ((6, -48, 70), (0, 3, 0), 85, 30, (0, 2, .5)),
}


def area(name, loc, target, sx, sy, power, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy
    l.energy = power * sx * sy; l.color = color
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def setup(size, spp):
    sc = bpy.context.scene
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'METAL'
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'GPU'; c.samples = spp; c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 10; c.diffuse_bounces = 5; c.glossy_bounces = 6; c.transmission_bounces = 8
    c.transparent_max_bounces = 12; c.sample_clamp_indirect = 6; c.caustics_reflective = False; c.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    return sc


def best():
    """Maximum quality: long light paths, caustics, stop by noise level rather than by sample count."""
    c = bpy.context.scene.cycles; c.use_adaptive_sampling = True; c.adaptive_threshold = .003; c.adaptive_min_samples = 256
    c.max_bounces = 32; c.diffuse_bounces = 12; c.glossy_bounces = 16; c.transmission_bounces = 24; c.transparent_max_bounces = 32
    c.sample_clamp_indirect = 30; c.caustics_reflective = c.caustics_refractive = True; c.blur_glossy = .3
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.denoising_prefilter = 'ACCURATE'; c.denoising_quality = 'HIGH'


def camera(view):
    sc = bpy.context.scene; loc, tgt, lens, f, foc = VIEWS[view]
    cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    co.location = loc; co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.lens = lens; cam.clip_end = 20000; cam.clip_start = 1
    st = bpy.data.objects.get('steam')
    if st: st.rotation_euler = (0, 0, math.atan2(loc[1] - st.location[1], loc[0] - st.location[0]) + math.pi / 2)
    if f:
        cam.dof.use_dof = True; d = Vector(tgt) - Vector(loc)
        cam.dof.focus_distance = (Vector(foc) - Vector(loc)).dot(d.normalized()); cam.dof.aperture_fstop = f / 1000


WINDOW, SKYLIGHT, EXPOSURE = 2.6, (.46, .64, 1.0), .55


def workshop(air=False):
    """The whole workshop: objects and lights. → (near, glass, bulb, far)"""
    import shop, room, geo
    sc = bpy.context.scene; geo.SPLIT = 700.; t = time.time()
    mats = shop.materials(); n, gl, b = shop.near(); f = room.far(); geo.SPLIT = 80.
    print('BUILD near %.2f far %.2f px/mm' % (geo.pack([n], 4096, 3), geo.pack([f], 4096, 3)))
    obs = [m.build(mats) for m in (n, gl, b, f)]; print('BUILD workshop %.1fs' % (time.time() - t), [len(o.data.polygons) for o in obs])
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0
    y, z = 950, shop.FL + 1550; a, h = 1560, 1360
    l = area('window', (shop.X0 - 130, y, z), (0, y, z - 250), h, a, WINDOW * math.pi, SKYLIGHT); l.visible_camera = l.visible_glossy = False
    l.rotation_euler = (Vector((0, y, z)) - Vector((shop.X0 - 130, y, z))).to_track_quat('-Z', 'Y').to_euler(); l.data.shape = 'RECTANGLE'; l.data.size, l.data.size_y = a, h
    sc.view_settings.exposure = EXPOSURE
    if air:
        shop.haze(); shop.steam(); d = shop.dust().build(mats); d.visible_shadow = False; sc.cycles.volume_bounces = 0
    return obs


def scene(view, size, spp, scale=1.):
    sc = bpy.context.scene
    pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'METAL'
    sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'GPU'; c.samples = spp; c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 10; c.glossy_bounces = 6; c.transmission_bounces = 8
    c.transparent_max_bounces = 12; c.sample_clamp_indirect = 6; c.caustics_reflective = False; c.caustics_refractive = False
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; env = nt.nodes.new('ShaderNodeTexEnvironment')
    env.image = bpy.data.images.load(os.path.join(bpy.utils.resource_path('LOCAL'), 'datafiles/studiolights/world/interior.exr'))
    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .22
    nt.links.new(env.outputs[0], hs.inputs['Color']); nt.links.new(hs.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .42
    K = 9.0
    area('key', (-270, 10, 230), (0, 0, 0), 190, 190, K * 2.4, (1, .98, .95))
    area('strip_r', (260, 30, 120), (0, 0, 0), 60, 260, K * 2.6, (1, .95, .88))
    area('strip_l', (-280, -60, 70), (0, 0, 0), 40, 240, K * 2.0, (.85, .93, 1))
    area('back', (60, 340, 90), (0, 0, 0), 280, 70, K * 1.7, (.95, .97, 1))
    # table
    from watch import TABLE
    me = bpy.data.meshes.new('table'); s = 900
    me.from_pydata([(-s, -s, TABLE), (s, -s, TABLE), (s, s, TABLE), (-s, s, TABLE)], [], [(0, 1, 2, 3)])
    t = bpy.data.objects.new('table', me); sc.collection.objects.link(t)
    m = bpy.data.materials.new('table'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    # watchmaker's mat: dark leather — fine grain and soft blotches
    N = nt.nodes.new; co = N('ShaderNodeTexCoord')
    vo = N('ShaderNodeTexVoronoi'); vo.feature = 'SMOOTH_F1'; vo.inputs['Scale'].default_value = .95; vo.inputs['Smoothness'].default_value = .35
    wr = N('ShaderNodeTexNoise'); wr.inputs['Scale'].default_value = .5; wr.inputs['Detail'].default_value = 3
    mx = N('ShaderNodeMix'); mx.data_type = 'VECTOR'; mx.inputs[0].default_value = .18
    n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 4; n1.inputs['Detail'].default_value = 6
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = .02; n2.inputs['Detail'].default_value = 4
    ma = N('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; ma.inputs[1].default_value = .12
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (.011, .008, .006, 1); cr.color_ramp.elements[1].color = (.030, .021, .015, 1)
    cr.color_ramp.elements[0].position = .3; cr.color_ramp.elements[1].position = .7
    bu = N('ShaderNodeBump'); bu.inputs['Strength'].default_value = .42; bu.inputs['Distance'].default_value = .22; bu.invert = True
    L = nt.links.new
    for n in (wr, n1, n2): L(co.outputs['Object'], n.inputs['Vector'])
    L(co.outputs['Object'], mx.inputs[4]); L(wr.outputs['Color'], mx.inputs[5]); L(mx.outputs[1], vo.inputs['Vector'])
    L(n1.outputs[0], ma.inputs[0]); L(vo.outputs['Distance'], ma.inputs[2]); L(ma.outputs[0], bu.inputs['Height'])
    L(n2.outputs[0], cr.inputs[0]); L(cr.outputs[0], b.inputs['Base Color']); L(bu.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = .58; b.inputs['Specular IOR Level'].default_value = .3
    me.materials.append(m)
    # camera
    loc, tgt, lens, f, foc = VIEWS[view]
    cam = bpy.data.cameras.new('cam'); co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
    co.location = loc; co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.lens = lens; cam.clip_end = 5000; cam.clip_start = 1
    if f:
        cam.dof.use_dof = True
        d = Vector(tgt) - Vector(loc); cam.dof.focus_distance = (Vector(foc) - Vector(loc)).dot(d.normalized())
        cam.dof.aperture_fstop = f / 1000 * 1.0
        if abs(cam.dof.aperture_fstop - f / 1000) > 1e-4: print('!! fstop clamped', cam.dof.aperture_fstop)


if __name__ == '__main__':
    a = argparse.ArgumentParser(); a.add_argument('view'); a.add_argument('--size', default='1280x720'); a.add_argument('--spp', type=int, default=128)
    a.add_argument('--out'); a.add_argument('--save'); a.add_argument('--dirt', default='', help='full — all the dirt, half — half cleaned off')
    a.add_argument('--clear', action='store_true', help='no dust or lamp beam'); a.add_argument('--max', action='store_true', help='maximum quality (minutes per frame)'); a.add_argument('--tag', default='')
    a.add_argument('--crop', help='test render of part of the frame: x0,y0,x1,y1 as fractions, y from the bottom')
    a.add_argument('--studio', action='store_true', help='watch on leather, studio lighting')
    a = a.parse_args(sys.argv[sys.argv.index('--') + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    W, H = map(int, a.size.split('x')); setup((W, H), a.spp) if not a.studio else None
    t = time.time(); mats, obs = paths.model().build()
    print('BUILD %.1fs' % (time.time() - t), {k: len(o.data.polygons) for k, o in obs.items()})
    if not a.studio: workshop(not a.clear)
    if a.max: best()
    if a.crop:
        r = bpy.context.scene.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_min_y, r.border_max_x, r.border_max_y = map(float, a.crop.split(','))
    if a.dirt:
        import dirt; dirt.apply(obs, a.dirt)
    for v in a.view.split(','):
        if a.studio:
            for o in [o for o in bpy.context.scene.objects if o.type in ('CAMERA', 'LIGHT') or o.name.startswith('table')]: bpy.data.objects.remove(o)
            scene(v, (W, H), a.spp)
        else: camera(v)
        bpy.context.scene.render.filepath = a.out or os.path.join(paths.OUT, v + (('_' + a.dirt) if a.dirt else '') + a.tag + '.png')
        t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER %s %.1fs' % (v, time.time() - t))
    if a.save: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save))
