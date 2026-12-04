# RoboRougelike six-style library, series 2 - QA hook of the style layer (exec'd at the end of a COPY of r4qa.py).
# The original r4qa.run (topology, palette, contract, pivots, aim sweep, own-cell, line of fire, animation clash, manifests,
# colliders, renders, FBX/GLB re-import per frame, LOD1) runs unchanged; this hook only
#   * adds the style-05 contour objects (<node>_Outline, child of their node, exported, NOT part of the collision / palette checks),
#   * writes the style label into the root and the QA notes.
import math as _m7

_run_r41 = run


def run(S):
    st = getattr(L, "S7", "6"); lab = getattr(L, "S7LABEL", "")
    S.setdefault("notes", [])
    S["notes"] = list(S["notes"]) + ["S7 style library variant: " + lab + " (style layer s7layer.py over the unchanged builder; contract identical to the source part)"]
    try: S["root"]["style"] = lab; S["root"]["s7_style"] = st
    except Exception: pass
    if st == "5" and getattr(L, "S7OUTLINE", 0) > 0:
        made = []
        for o in list(S["parts"]):
            ol = L.s7_outline(o, parent_to_self=True)
            if ol is not None: made.append(ol)
        S["export"] = list(S["export"]) + made
        S["notes"].append("05 contour: %d *_Outline objects (inverted hull %.0f mm, material S5_outline, back-face culling); excluded from collision / palette checks"
                          % (len(made), L.S7OUTLINE*1000))
    return _run_r41(S)


# ---- lighter QA renders for the style variants: workbench views, collider/sweep view, clip poses and ONE EEVEE hero are kept;
#      wireframe copies, the second hero and the movement timeline video are skipped (every numerical check is unchanged).
def renders(S, scn, rd):
    os.makedirs(rd, exist_ok=True); done = []; FXHIDE[:] = list(S["fx"])
    setup_workbench(scn)
    hide = [o for o in bpy.data.objects if o.name.startswith("COL_") or o.name.startswith("SWEEP_")]
    for o in hide: o.hide_render = True
    c, r = bounds_center_radius(S["parts"]); tag = f'{S["id"]} | {S["kind"]} | {getattr(L, "S7LABEL", "")}'
    v = view_set(c, r)
    for n, (loc, tgt, orth) in v.items():
        done.append(shoot(scn, os.path.join(rd, f'{S["id"]}_{n}.png'), loc, tgt, orth, f"{tag} | {n} | Blender {bpy.app.version_string}"))
    for o in hide: o.hide_render = False
    done.append(shoot(scn, os.path.join(rd, f'{S["id"]}_colliders_sweep.png'), v["34front"][0], c, None, tag + " | colliders (yellow) + sweep volumes"))
    for o in hide: o.hide_render = True
    pd = os.path.join(rd, "poses"); os.makedirs(pd, exist_ok=True)
    for cl in S["clips"]:
        for fr in cl.get("render_frames", [(cl["start"] + cl["end"])//2]):
            scn.frame_set(fr)
            loc = S.get("pose_cam", v["34front"][0])
            done.append("poses/" + shoot(scn, os.path.join(pd, f'{S["id"]}_{cl["name"]}_f{fr:03d}.png'), loc, c, None, f'{tag} | clip {cl["name"]} | frame {fr}', 900, 680))
    scn.frame_set(1)
    try:
        scn.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
        try: scn.eevee.taa_render_samples = 16
        except Exception: pass
        scn.world.use_nodes = True; bg = scn.world.node_tree.nodes.get("Background")
        if bg: bg.inputs[0].default_value = (0.01, 0.012, 0.02, 1); bg.inputs[1].default_value = 1.0
        lights = []
        for nm, loc_, en, col_ in (("Key", (-1.2, -1.4, 1.6), 110, (1.0, 0.95, 0.9)), ("Rim", (1.0, 1.3, 0.9), 160, (0.4, 0.8, 1.0)), ("Fill", (1.6, -1.0, 0.2), 30, (1.0, 0.5, 0.4))):
            ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.color = col_; ld.size = 0.8
            lo = bpy.data.objects.new(nm, ld); scn.collection.objects.link(lo); lo.location = loc_
            lo.rotation_euler = (Vector((0, -0.15, 0.1)) - Vector(loc_)).to_track_quat('-Z', 'Y').to_euler(); lights.append(lo)
        fm = bpy.data.materials.new("_Floor"); fm.use_nodes = True
        fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.03, 0.035, 0.04, 1)
        fl = L.box("_floor", -9, 9, -9, 9, -0.27, -0.2601, fm, scn.collection, _raw=True) if getattr(L, "S7", "6") != "6" else L.box("_floor", -9, 9, -9, 9, -0.27, -0.2601, fm, scn.collection)
        scn.frame_set(S.get("hero_frame", 1))
        hl = Vector(c) + (Vector(v["34front"][0]) - Vector(c))*1.05
        done.append(shoot(scn, os.path.join(rd, f'{S["id"]}_HERO_eevee.png'), hl, c, None, "", 900, 675))
        scn.frame_set(1)
        for lo in lights: bpy.data.objects.remove(lo, do_unlink=True)
        bpy.data.objects.remove(fl, do_unlink=True)
    except Exception:
        L.log("EEVEE ERROR\n" + traceback.format_exc())
    scn.render.engine = "BLENDER_WORKBENCH"
    return done


try:
    import r4mqa as _MQ7
    _MQ7.video = lambda S, scn, out: "SKIPPED in the style library (timeline video not rendered; clips verified by animation_clash / movement_report)"
except Exception:
    pass
