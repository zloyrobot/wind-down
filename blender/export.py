"""tools/blender.sh export.py [--watch chrono|compass|console] → web/assets/watch.glb (meters, Y up), dirt layers *.webp next to it; the chronograph — into web/assets/chrono/, the compass — web/assets/compass/, the console — web/assets/console/ (paths.py)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import paths
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
mats, obs = paths.model().build()
g = bpy.data.materials.new('crystal_glass'); g.use_nodes = True; b = g.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = 0
b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.24
obs['crystal'].data.materials[0] = g
root = bpy.data.objects.new('watch', None); bpy.context.scene.collection.objects.link(root); root.scale = (.001,) * 3
for o in obs.values(): o.parent = root
D = paths.WATCH_ASSETS; os.makedirs(D, exist_ok=True)
# Texture quality 80 (watch maps and dirt layers): in game frames it looks the same as 90–95.
# Draco: raw geometry is most of the file, and the server doesn't gzip .glb. Quantization: positions 16 bits (~2 µm on the bracelet), normals 14 (polished
# surfaces show banding in reflections first), UVs 15 (1/8 texel of the 4096 dirt mask)
bpy.ops.export_scene.gltf(filepath=os.path.join(D, 'watch.glb'), export_format='GLB', export_yup=True, export_tangents=False, export_image_format='WEBP', export_image_quality=80,
                          export_draco_mesh_compression_enable=True, export_draco_position_quantization=16, export_draco_normal_quantization=14, export_draco_texcoord_quantization=15)
import dirt
for f in [l + '_' + k for k in ('metal', 'glass') for l in ('gunk', 'grease', 'dust')] + ['ao_metal'] + ['rust_metal'] * dirt.RUST + ['tarnish_metal'] * dirt.TARNISH + ['sticky_metal'] * dirt.CONSOLE:      # each layer as its own grayscale image: in a color one, compression would mix up neighboring layers
    im = bpy.data.images.load(os.path.join(paths.DIRT, f + '.png')); im.colorspace_settings.name = 'Non-Color'
    im.pixels[0]; im.file_format = 'WEBP'; im.filepath_raw = os.path.join(D, f + '.webp'); im.save(quality=80)
