# RoboRougelike six-style library, series 2 - ONE neutral render rig for every board (identical camera, light, background, scale).
# Same lights / view transform as the approved block renders (R4Blocks build_blocks.setup_render), plus a neutral ground plane.
import bpy, math
from mathutils import Vector


def engine():
    ids = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    return 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in ids else 'BLENDER_EEVEE_NEXT'


def setup(scn, w=1200, h=900, ground_z=None, bg=(0.20, 0.21, 0.23), scale=1.0):
    """scale: multiplies light distances / ground size (assemblies are bigger than one block, the light ANGLES stay the same)"""
    scn.render.engine = engine(); scn.render.resolution_x, scn.render.resolution_y = w, h; scn.render.film_transparent = False
    scn.render.image_settings.file_format = 'JPEG'; scn.render.image_settings.quality = 92
    wd = scn.world or bpy.data.worlds.new("S7W"); scn.world = wd; wd.use_nodes = True
    b = wd.node_tree.nodes.get("Background"); b.inputs[0].default_value = (*bg, 1); b.inputs[1].default_value = 0.9
    vt = [i.identifier for i in scn.view_settings.bl_rna.properties['view_transform'].enum_items]
    scn.view_settings.view_transform = 'AgX' if 'AgX' in vt else 'Filmic'
    for o in [o for o in scn.objects if o.name.startswith("S7RIG_")]: bpy.data.objects.remove(o, do_unlink=True)
    for (nm, typ, en, loc, rot) in (("Key", 'SUN', 3.2, (2, -2, 3), (math.radians(50), 0, math.radians(35))),
                                    ("Fill", 'AREA', 220.0, (-3, -1.5, 1.5), (math.radians(70), 0, math.radians(-65))),
                                    ("Rim", 'AREA', 260.0, (0.5, 3.5, 2.2), (math.radians(-60), 0, math.radians(180)))):
        ld = bpy.data.lights.new("S7RIG_" + nm, typ); ld.energy = en*(scale**1.5 if typ == 'AREA' else 1.0)
        if typ == 'AREA': ld.size = 2.5*scale
        lo = bpy.data.objects.new("S7RIG_" + nm, ld); scn.collection.objects.link(lo); lo.location = Vector(loc)*scale; lo.rotation_euler = rot
    if ground_z is not None:
        me = bpy.data.meshes.new("S7RIG_Ground"); s = 40.0*scale
        me.from_pydata([(-s, -s, ground_z), (s, -s, ground_z), (s, s, ground_z), (-s, s, ground_z)], [], [(0, 1, 2, 3)])
        g = bpy.data.objects.new("S7RIG_Ground", me); scn.collection.objects.link(g)
        m = bpy.data.materials.new("S7RIG_GroundMat"); m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.11, 0.115, 0.12, 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9; me.materials.append(m)
    cam = bpy.data.objects.new("S7RIG_Cam", bpy.data.cameras.new("S7RIG_Cam")); scn.collection.objects.link(cam); scn.camera = cam
    return cam


def shoot(scn, cam, target, d, dist, path, lens=60, ortho=None):
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho: cam.data.ortho_scale = ortho
    else: cam.data.lens = lens
    cam.location = Vector(target) + Vector(d).normalized()*dist
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.clip_end = max(200.0, dist*4)
    scn.render.filepath = path; bpy.ops.render.render(write_still=True); return path


# standard views (direction from the target to the camera)
V34F = (1.0, -1.25, 0.85); V34R = (-1.0, 1.25, 0.85); VSIDE = (1.0, 0.0, 0.10); VFRONT = (0.0, -1.0, 0.10)
VGAME = (0.55, -1.0, 1.05)          # gameplay camera: 3rd-person chase, ~45 deg down, 10-14 m away
