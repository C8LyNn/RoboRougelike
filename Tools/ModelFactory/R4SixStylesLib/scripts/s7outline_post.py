# RoboRougelike six-style library, series 2 - 05 Comic contour for parts built by builders that have no style hook (the modules):
# opens <ID>.blend, adds one *_Outline object per visible mesh node (inverted hull 10 mm, material S5_outline, back-face culled,
# child of its node so it follows the preview clip), re-exports FBX / GLB with the source module export settings, re-imports both
# and records the result in <ID>_QA.json ("s7_outline"). The body meshes, nodes, empties and clips are not touched.
# usage: blender -b --factory-startup --python s7outline_post.py -- MODULES_DIR [ID,ID,...]
import sys, os, json, glob, math
import bpy, bmesh
from mathutils import Matrix
a = sys.argv[sys.argv.index("--") + 1:]; ROOT = a[0]
IDS = a[1].split(",") if len(a) > 1 else sorted(os.path.basename(p) for p in glob.glob(os.path.join(ROOT, "R4*")) if os.path.isdir(p))
W = 0.010; res = {}


def outline(o, mat):
    src = bmesh.new(); src.from_mesh(o.data); bmesh.ops.remove_doubles(src, verts=src.verts, dist=1e-5); src.normal_update()
    nrm = {tuple(round(c, 5) for c in v.co): v.normal.copy() for v in src.verts}; src.free()
    bm = bmesh.new(); bm.from_mesh(o.data)
    for v in bm.verts: v.co += nrm.get(tuple(round(c, 5) for c in v.co), v.normal)*W
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    for f in bm.faces: f.material_index = 0; f.smooth = True
    me = bpy.data.meshes.new(o.name + "_Outline"); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    ol = bpy.data.objects.new(o.name + "_Outline", me)
    for c in o.users_collection: c.objects.link(ol)
    ol.parent = o; ol.matrix_parent_inverse = Matrix.Identity(4); ol.matrix_basis = Matrix.Identity(4)
    ol["s7_role"] = "outline (render-only inverted hull, back-face culled; optional in Unity if a shader outline is used)"
    return ol


def export(path_base, objs, root, anim):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = root
    bpy.ops.export_scene.fbx(filepath=path_base + ".fbx", use_selection=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Z', axis_up='Y',
                             bake_space_transform=False, object_types={'MESH', 'EMPTY'}, mesh_smooth_type='FACE', add_leaf_bones=False, use_mesh_modifiers=True,
                             bake_anim=anim, bake_anim_use_all_actions=False, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0.0)
    kw = dict(filepath=path_base + ".glb", export_format='GLB', use_selection=True, export_yup=True, export_apply=not anim, export_extras=True, export_animations=anim)
    if anim:
        try: bpy.ops.export_scene.gltf(export_animation_mode='SCENE', export_frame_range=True, **kw); return
        except TypeError: pass
    bpy.ops.export_scene.gltf(**kw)


for ID in IDS:
    d = os.path.join(ROOT, ID); base = os.path.join(d, ID); qp = base + "_QA.json"
    if not os.path.exists(base + ".blend") or not os.path.exists(qp): res[ID] = "missing"; continue
    bpy.ops.wm.open_mainfile(filepath=base + ".blend"); scn = bpy.context.scene; scn.frame_set(1)
    root = bpy.data.objects.get(ID + "_ROOT")
    nodes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == root and not o.name.endswith("_LOD1") and "_Outline" not in o.name]
    if any(o.name.endswith("_Outline") for o in bpy.data.objects): res[ID] = "already"; continue
    mat = bpy.data.materials.get("S5_outline") or bpy.data.materials.new("S5_outline")
    mat.use_backface_culling = True; mat.use_nodes = True; b = mat.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (0.006, 0.006, 0.012, 1); b.inputs["Roughness"].default_value = 1.0; mat.diffuse_color = (0.006, 0.006, 0.012, 1)
    made = [outline(o, mat) for o in nodes]; made_names = [o.name for o in made]     # names kept: the re-import below empties the file
    anim = bool(bpy.data.actions)
    empties = [o for o in bpy.data.objects if o.type == 'EMPTY' and o != root and (o.parent == root)]
    export(base, [root] + nodes + made + empties, root, anim)
    tris = sum(len(p.vertices) - 2 for o in made for p in o.data.polygons)
    bpy.ops.wm.save_as_mainfile(filepath=base + ".blend", compress=True)
    re_ = {}
    for ext, op in ((".fbx", lambda p: bpy.ops.import_scene.fbx(filepath=p)), (".glb", lambda p: bpy.ops.import_scene.gltf(filepath=p))):
        bpy.ops.wm.read_factory_settings(use_empty=True); op(base + ext); bpy.context.scene.frame_set(1)
        ms = [o.name.split(".")[0] for o in bpy.data.objects if o.type == 'MESH']
        re_[ext] = dict(meshes=len(ms), outlines=sum(1 for n in ms if n.endswith("_Outline")), PASS=sum(1 for n in ms if n.endswith("_Outline")) == len(made) and len(ms) == len(made)*2)
    q = json.load(open(qp, encoding="utf-8"))
    q["s7_outline"] = dict(objects=made_names, width_m=W, material="S5_outline (back-face culled)", triangles=tris, reimport=re_,
                           note="render-only contour shells, children of their nodes; not part of the envelope / contact / topology checks of the body")
    if not all(v["PASS"] for v in re_.values()): q.setdefault("failures", []).append("outline reimport"); q["status"] = "HOLD"
    json.dump(q, open(qp, "w", encoding="utf-8"), indent=1)
    res[ID] = dict(outlines=len(made), tris=tris, reimport={k: v["PASS"] for k, v in re_.items()})
    print("S7OUTLINE", ID, res[ID], flush=True)
json.dump(res, open(os.path.join(ROOT, "_s7_outline_%s.json" % (IDS[0] if IDS else "none")), "w"), indent=1)
print("S7OUTLINE_DONE", len(res))
