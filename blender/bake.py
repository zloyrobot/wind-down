"""Bake the workshop for the browser → web/assets/:
  near_light.webp  light on the workbench and tools (daylight + lamp + shadows, including the watch's shadow), second UV map
  far.webp         the whole room, light included
  env.exr          panorama of the room from the watch's spot — environment map
  shop.glb         geometry: near — with materials, in four pieces; far — thinned, in eight; glass
  tools/blender.sh bake.py [near,far,env,glb] [--spp 512]
  tools/blender.sh bake.py near --watch compass|console  — its own light on the bench (the compass's open lid throws a shadow of its own; the console
  lies where the watch and its bracelet don't: the watch's shadow on the mat would show around it) → web/assets/<watch>/near_light.webp.
  The console's is without its battery door's shadow: the page draws that one. The chronograph shares the diver's"""
import os, sys, time, math, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import paths
import bpy, numpy as np
import render

a = argparse.ArgumentParser(); a.add_argument('what', nargs='?', default='near,far,env,glb'); a.add_argument('--spp', type=int, default=512); a.add_argument('--size', type=int, default=4096)
a = a.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
FAR_KEEP, NEAR_SPLIT, FAR_SPLIT, THIN_DEG = .39, (250., 3), 3000., 5.      # the room: share of triangles kept (below .28 details in the background change), flat stretches merged up to this angle, degrees. Pieces: the bench — what is within 25 cm of the watch (the mat) and three sectors around it, which are out of the frame while cleaning; the room — eight, by a 3 m grid around the watch
OUT = paths.ASSETS; t0 = time.time(); what = a.what.split(',')
if paths.WATCH == 'console':
    if what != ['near']: raise SystemExit('!! --watch console: only near (the rest of the workshop is shared)')
    OUT = paths.WATCH_ASSETS
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = render.setup((2048, 1024), a.spp); mats, obs = paths.model().build()
if paths.WATCH == 'console': bpy.data.objects.remove(obs.pop('case_door'))      # the battery door gets picked up off the mat (hands.js): its baked shadow would stay there, so the page draws it
near, glass, bulb, far = render.workshop(); sc.view_settings.exposure = 0


def mats_of(ob): return [s.material for s in ob.material_slots]


def swap(ob, fn):
    old = [s.material for s in ob.material_slots]
    for s in ob.material_slots: s.material = fn(s.material)
    return lambda: [setattr(s, 'material', m) for s, m in zip(ob.material_slots, old)]


def bake(ob, name, kind, **kw):
    im = bpy.data.images.new(name, a.size, a.size, alpha=True, float_buffer=True); im.generated_color = (0, 0, 0, 0)
    for s in ob.material_slots:
        nt = s.material.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
        for n in nt.nodes: n.select = False
        nt.nodes.active = t; t.select = True
    me = ob.data; me.uv_layers['UVDirt'].active = True; me.uv_layers['UVDirt'].active_render = False; me.uv_layers['UVMap'].active_render = True
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    sc.render.bake.margin = 3; sc.render.bake.use_clear = True; t = time.time(); bpy.ops.object.bake(type=kind, **kw)
    px = np.empty(a.size * a.size * 4, 'f'); im.pixels.foreach_get(px); px = px.reshape(a.size, a.size, 4)
    me.uv_layers['UVMap'].active = True
    for s in ob.material_slots:
        nt = s.material.node_tree
        for n in [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image == im]: nt.nodes.remove(n)
    print('RENDER bake %s %.0fs' % (name, time.time() - t)); return px


def thin(ob, ratio):
    """Fewer triangles. Flat stretches first (Decimate, planar), within UV islands — the baked light stays where it was; then collapse down to `ratio` of the
    original triangle count, if it's still above that"""
    tri = lambda: sum(len(p.vertices) - 2 for p in ob.data.polygons); n0 = tri(); m = ob.modifiers.new('p', 'DECIMATE'); m.decimate_type = 'DISSOLVE'; m.angle_limit = math.radians(THIN_DEG); m.delimit = {'UV', 'MATERIAL', 'SEAM'}
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); old = ob.data; ob.data = me; bpy.data.meshes.remove(old)
    if ratio >= 1 or tri() <= ratio * n0: return
    m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = ratio * n0 / tri()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); old = ob.data; ob.data = me; bpy.data.meshes.remove(old)


def chunks(ob, split):
    """Pieces (by face centers): three.js skips a piece outside the frame, while one whole mesh it always draws. split — a grid cell, mm, or (radius, n):
    what is within the radius of the watch, then n sectors around it"""
    if not split: return [ob]
    import bmesh
    c = np.empty(len(ob.data.polygons) * 3, 'f'); ob.data.polygons.foreach_get('center', c); c = c.reshape(-1, 3)
    if isinstance(split, tuple): r, n = split; key = np.where(np.hypot(c[:, 0], c[:, 1]) < r, 0, 1 + (np.arctan2(c[:, 1], c[:, 0]) / (2 * np.pi) * n + n).astype(int) % n)
    else: key = np.floor(c / split).astype(int)
    ids = np.unique(key.reshape(len(c), -1), axis=0, return_inverse=True)[1].ravel(); out = []
    # bmesh drops the shading normals (the bench's sharp edges are custom normals): each piece gets its corners' normals back, in the same order
    d = ob.data; cn = np.empty(len(d.loops) * 3, 'f'); d.corner_normals.foreach_get('vector', cn); lt = np.empty(len(d.polygons), 'i'); d.polygons.foreach_get('loop_total', lt)
    face = np.repeat(np.arange(len(lt)), lt); cn = cn.reshape(-1, 3)
    for i in range(ids.max() + 1):
        me = ob.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f, k in zip(bm.faces, ids) if k != i], context='FACES'); bm.to_mesh(me); bm.free(); me.normals_split_custom_set(cn[ids[face] == i])
        o = bpy.data.objects.new(ob.name + '_%d' % i, me); o.matrix_world = ob.matrix_world; ob.users_collection[0].objects.link(o); out.append(o)
    bpy.data.objects.remove(ob); return out


def denoise(px, name):
    """Bake noise is removed by OIDN — through a compositor node."""
    tmp = os.path.join(bpy.app.tempdir, name + '_dn'); s2 = bpy.data.scenes.new('dn'); s2.render.resolution_x = s2.render.resolution_y = a.size; s2.render.resolution_percentage = 100
    im = bpy.data.images.new(name + '_in', a.size, a.size, alpha=True, float_buffer=True); q = px.copy(); q[..., 3] = 1; im.pixels.foreach_set(q.ravel()); im.update()
    im.filepath_raw = tmp + '_in.exr'; im.file_format = 'OPEN_EXR'; im.save(); im = bpy.data.images.load(tmp + '_in.exr')
    g = bpy.data.node_groups.new('dn', 'CompositorNodeTree'); g.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); s2.compositing_node_group = g
    i, d, o = g.nodes.new('CompositorNodeImage'), g.nodes.new('CompositorNodeDenoise'), g.nodes.new('NodeGroupOutput'); i.image = im
    g.links.new(i.outputs[0], d.inputs[0]); g.links.new(d.outputs[0], o.inputs[0])
    cd = bpy.data.objects.new('c', bpy.data.cameras.new('c')); s2.collection.objects.link(cd); s2.camera = cd; s2.render.engine = 'CYCLES'; s2.cycles.samples = 1
    s2.render.image_settings.file_format = 'OPEN_EXR'; s2.render.image_settings.color_depth = '32'; s2.render.filepath = tmp + '.exr'; bpy.ops.render.render(write_still=True, scene=s2.name)
    r = bpy.data.images.load(tmp + '.exr'); out = np.empty(a.size * a.size * 4, 'f'); r.pixels.foreach_get(out); out = out.reshape(px.shape)
    e = float(np.abs(out[..., :3] - px[..., :3]).mean() / max(px[..., :3].mean(), 1e-6)); print('RENDER denoise %s: mean difference %.1f%%' % (name, e * 100)); assert e < .6, 'denoiser returned the wrong thing'
    return np.dstack([out[..., :3], px[..., 3]])


def save(name, px, scale, q=85, out=None):          # quality 85: in game frames it differs from 95–97 by under 1/255 on average and is 60% smaller. 4th root: sRGB has too few steps in the shadows, and compression leaves blocks
    v = np.clip(px[..., :3] / scale, 0, 1) ** .25
    im = bpy.data.images.new(name, px.shape[1], px.shape[0], alpha=False); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.dstack([v, np.ones(v.shape[:2])]).astype('f').ravel()); im.filepath_raw = os.path.join(out or OUT, name + '.webp'); os.makedirs(out or OUT, exist_ok=True); im.file_format = 'WEBP'; im.save(quality=q)
    print('RENDER %s.webp scale %.3f, %.1f MB' % (name, scale, os.path.getsize(im.filepath_raw) / 1e6))


def fill(px):
    """Empty spots of the map get the neighbors' color: otherwise black bleeds onto part edges in the downscaled copies."""
    c = px[..., :3] * (px[..., 3:] > .5); w = (px[..., 3:] > .5).astype('f'); lv = []
    while c.shape[0] > 1: lv.append((c, w)); s = c.shape[0] // 2; c = c.reshape(s, 2, s, 2, 3).sum((1, 3)); w = w.reshape(s, 2, s, 2, 1).sum((1, 3)); k = np.maximum(w, 1e-9); c, w = np.where(w > 0, c / k, 0) , (w > 0).astype('f')
    up = c
    for c, w in reversed(lv): up = np.where(w > 0, c, up.repeat(2, 0).repeat(2, 1))
    return np.dstack([up, np.ones(up.shape[:2], 'f')])


if 'near' in what:
    def diffuse(m):                        # metal has no diffuse light of its own — for the light map treat it as matte
        b = m.node_tree.nodes.get('Principled BSDF')
        if not b: return m
        c = m.copy(); b = c.node_tree.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = 0
        for l in list(b.inputs['Normal'].links): c.node_tree.links.remove(l)        # the shader adds the bump; in the light map it only ripples
        return c
    back = swap(near, diffuse); px = bake(near, 'near_light', 'DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}); back(); px = denoise(px, 'near')
    lit = px[px[..., 3] > .5][:, :3].max(1); print('RENDER near light percentiles', np.percentile(lit, [50, 90, 99, 99.9])); save('near_light', fill(px), 4.0, 85, paths.WATCH_ASSETS if paths.WATCH == 'compass' else OUT)
if 'far' in what:
    render.VIEWS['bakecam'] = ((150, -250, 260), (0, 1000, 100), 24, None, None); render.camera('bakecam'); sc.render.bake.view_from = 'ACTIVE_CAMERA'
    px = bake(far, 'far', 'COMBINED', pass_filter={'DIRECT', 'INDIRECT', 'DIFFUSE', 'GLOSSY', 'TRANSMISSION', 'EMIT'}); px = denoise(px, 'far'); lit = px[px[..., 3] > .5][:, :3].max(1); print('RENDER far percentiles', np.percentile(lit, [50, 90, 99, 99.9])); save('far', fill(px), 4.0, 85)
if 'env' in what:
    for o in obs.values(): o.hide_render = True
    cam = bpy.data.cameras.new('pano'); co = bpy.data.objects.new('pano', cam); sc.collection.objects.link(co); sc.camera = co
    cam.type = 'PANO'; cam.panorama_type = 'EQUIRECTANGULAR'; cam.clip_end = 20000; co.location = (0, 0, 22); co.rotation_euler = (np.pi / 2, 0, -np.pi / 2)     # looks along +X — as three.js expects
    sc.render.image_settings.file_format = 'OPEN_EXR'; sc.render.image_settings.color_depth = '16'; sc.render.image_settings.exr_codec = 'DWAA'; sc.render.image_settings.color_mode = 'RGB'
    sc.render.filepath = os.path.join(OUT, 'env.exr'); t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER env %.0fs' % (time.time() - t))
    for o in obs.values(): o.hide_render = False
if 'glb' in what:
    g = bpy.data.materials.new('lens_glass'); g.use_nodes = True; glass.data.materials[0] = g
    for m in mats_of(near):                # glTF knows no color with procedural unevenness — keep it plain
        b = m.node_tree.nodes.get('Principled BSDF')
        for l in list(b.inputs['Base Color'].links) if b else []:
            if l.from_node.type == 'VECT_MATH': m.node_tree.links.remove(l)
    for im in bpy.data.images:             # smaller maps are enough in the browser: phone GPU memory and download. These sizes and quality 70 look the same in
        # game frames as 2048 / 3072 at quality 88, at half the download
        n = {'bench_c': 1024, 'bench_n': 1024, 'bench_r': 1024, 'wood_c': 1024, 'wood_n': 1024, 'wood_r': 1024, 'leather_n': 2048, 'leather_r': 1024}.get(im.name.split('.')[0])
        if n and im.size[0] > n: im.pixels[0]; im.scale(n, n); im.pack()
    flat = bpy.data.materials.new('far'); flat.use_nodes = True; far.data.materials.clear(); far.data.materials.append(flat); far.data.polygons.foreach_set('material_index', [0] * len(far.data.polygons))
    far.data.uv_layers.remove(far.data.uv_layers['UVMap']); root = bpy.data.objects.new('shop', None); sc.collection.objects.link(root); root.scale = (.001,) * 3
    # the camera stays within 63 cm of the watch (views.js): the room is always a blurred background, a fraction of its triangles is enough. The bench and the
    # room go in pieces, so that what is out of the frame isn't drawn
    t = time.time(); n0 = sum(len(p.vertices) - 2 for p in far.data.polygons); thin(far, FAR_KEEP); print('RENDER room %d → %d triangles' % (n0, sum(len(p.vertices) - 2 for p in far.data.polygons)))
    for o, n in ((near, 'near'), (glass, 'glass'), (bulb, 'bulb'), (far, 'far')): o.name = n
    parts = chunks(near, NEAR_SPLIT) + [glass, bulb] + chunks(far, FAR_SPLIT); print('RENDER %d pieces, %.0fs' % (len(parts), time.time() - t))
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.parent = root; o.select_set(True)
    root.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'shop.glb'), export_format='GLB', use_selection=True, export_yup=True, export_tangents=False, export_image_format='WEBP', export_image_quality=70,
                              export_draco_mesh_compression_enable=True, export_draco_position_quantization=16, export_draco_normal_quantization=12, export_draco_texcoord_quantization=15)
    print('RENDER shop.glb %.1f MB' % (os.path.getsize(os.path.join(OUT, 'shop.glb')) / 1e6))
print('RENDER done in %.0f s' % (time.time() - t0))
