"""Trusted worker for blender_gate.py. Do not substitute imported scripts."""
from __future__ import annotations

import argparse
import array
import json
import math
from pathlib import Path
import sys
import time

import bpy
from mathutils import Vector


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--width", required=True, type=int)
    p.add_argument("--height", required=True, type=int)
    p.add_argument("--samples", required=True, type=int)
    p.add_argument("--size-min", type=float)
    p.add_argument("--size-max", type=float)
    p.add_argument("--cleanup-exact-duplicates", action="store_true")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def finite(x):
    return all(math.isfinite(v) for v in x)


def cleanup_exact(scene):
    """GLB only: collapse *shared data* exact overlapping static mesh objects.

    Objects with extras, names that differ semantically, relationships, children,
    distinct materials, collection membership, or other data users are not removed.
    """
    groups = {}
    users = bpy.data.user_map()
    for obj in scene.objects:
        if (obj.type != "MESH" or obj.parent or obj.children or obj.animation_data or
                obj.modifiers or obj.constraints or len(obj.keys()) or obj.library or
                obj.data.shape_keys or obj.hide_render or obj.hide_viewport or
                obj.vertex_groups or len(obj.users_collection) != 1):
            continue
        if any(not isinstance(user, bpy.types.Collection) and user != scene for user in users.get(obj, set())):
            continue
        # Shared transparent layers can be visually meaningful; don't merge them.
        opaque = True
        for slot in obj.material_slots:
            mat = slot.material
            if mat and mat.use_nodes:
                nodes = list(mat.node_tree.nodes)
                principals = [n for n in nodes if n.type == "BSDF_PRINCIPLED"]
                if len(principals) != 1 or any(n.type in {"BSDF_TRANSPARENT", "BSDF_GLASS", "MIX_SHADER", "ADD_SHADER"} for n in nodes):
                    opaque = False
                elif principals[0].inputs["Alpha"].is_linked or principals[0].inputs["Alpha"].default_value < .999:
                    opaque = False
            elif mat and mat.diffuse_color[3] < .999:
                opaque = False
        if not opaque:
            continue
        # Require Blender's numeric naming suffix: no semantic-label merge.
        base, sep, suffix = obj.name.rpartition(".")
        candidate_name = base if sep and len(suffix) == 3 and suffix.isdigit() else obj.name
        key = (candidate_name, obj.data.as_pointer(),
               tuple(v for row in obj.matrix_world for v in row),
               tuple((s.link, s.material.as_pointer() if s.material else 0) for s in obj.material_slots),
               tuple(c.as_pointer() for c in obj.users_collection),
               tuple(obj.color), obj.display_type, obj.visible_camera, obj.visible_shadow,
               obj.visible_diffuse, obj.visible_glossy, obj.visible_transmission,
               obj.visible_volume_scatter, obj.is_holdout, obj.is_shadow_catcher)
        groups.setdefault(key, []).append(obj)
    removed = []
    for group in groups.values():
        group.sort(key=lambda obj: (len(obj.name), obj.name))
        for obj in group[1:]:
            removed.append({"removed": obj.name, "retained": group[0].name})
            bpy.data.objects.remove(obj, do_unlink=True)
    return removed


def check_asset(scene, a):
    failures, warnings = [], []
    counts = dict(mesh_objects=0, vertices=0, polygons=0, triangles=0,
                  degenerate_polygons=0, empty_meshes=0, missing_material_objects=0,
                  missing_face_materials=0, hidden_mesh_objects=0)
    seen = set()
    mins, maxs = [math.inf] * 3, [-math.inf] * 3
    scale = float(scene.unit_settings.scale_length)
    if scene.unit_settings.system == "NONE":
        scale = 1.0
        warnings.append("Unspecified Blender units: assumed 1 unit = 1 metre.")
    if not math.isfinite(scale) or scale <= 0:
        failures.append("invalid scene unit scale")
        scale = 1.0
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        counts["mesh_objects"] += 1
        if obj.hide_render:
            counts["hidden_mesh_objects"] += 1
        fallback = obj.data
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            if mesh is None:
                failures.append("evaluated mesh missing: " + obj.name)
                continue
            counts["vertices"] += len(mesh.vertices)
            counts["polygons"] += len(mesh.polygons)
            counts["triangles"] += sum(max(0, len(p.vertices) - 2) for p in mesh.polygons)
            if len(mesh.vertices) == 0 or len(mesh.polygons) == 0:
                counts["empty_meshes"] += 1
                failures.append("empty mesh geometry: " + obj.name)
            if not obj.material_slots or not any(s.material for s in obj.material_slots):
                counts["missing_material_objects"] += 1
            for p in mesh.polygons:
                if not math.isfinite(p.area) or p.area <= 0:
                    counts["degenerate_polygons"] += 1
                if p.material_index >= len(obj.material_slots) or not obj.material_slots[p.material_index].material:
                    counts["missing_face_materials"] += 1
            key = fallback.as_pointer()
            if key not in seen:
                seen.add(key)
                buf = array.array("f", [0.0]) * (3 * len(fallback.vertices))
                fallback.vertices.foreach_get("co", buf)
                if not finite(buf):
                    failures.append("nonfinite source vertex coordinates: " + obj.name)
            buf = array.array("f", [0.0]) * (3 * len(mesh.vertices))
            mesh.vertices.foreach_get("co", buf)
            if not finite(buf):
                failures.append("nonfinite evaluated vertex coordinates: " + obj.name)
            matrix = evaluated.matrix_world
            if not finite(v for row in matrix for v in row) or not math.isfinite(matrix.determinant()) or abs(matrix.determinant()) < 1e-30:
                failures.append("singular or nonfinite object transform: " + obj.name)
                continue
            if not obj.hide_render and len(mesh.vertices):
                # Blender's evaluated bbox encloses the evaluated mesh; corner transform
                # is conservative, including rotated objects, and cheap for dense geometry.
                for corner in evaluated.bound_box:
                    point = matrix @ Vector(corner)
                    if not finite(point):
                        failures.append("nonfinite evaluated bounds: " + obj.name)
                        break
                    for axis in range(3):
                        mins[axis] = min(mins[axis], point[axis])
                        maxs[axis] = max(maxs[axis], point[axis])
        finally:
            if mesh is not None:
                evaluated.to_mesh_clear()
    if counts["mesh_objects"] == 0 or counts["triangles"] == 0 or not finite(mins + maxs):
        failures.append("no visible finite renderable mesh geometry")
        mins, maxs = [-1.0] * 3, [1.0] * 3
    if counts["degenerate_polygons"]:
        failures.append("zero-area/nonfinite polygons require review")
    if counts["missing_face_materials"]:
        warnings.append("Some faces have no assigned material; intentional geometry-only assets may pass.")
    images = {"packed": 0, "procedural": 0, "external_existing": 0, "external_missing": 0}
    for im in bpy.data.images:
        if im.users == 0:
            continue
        if im.packed_file or len(im.packed_files):
            images["packed"] += 1
        elif im.source in {"GENERATED", "VIEWER"}:
            images["procedural"] += 1
        elif im.source == "FILE" and im.filepath:
            path = Path(bpy.path.abspath(im.filepath, library=im.library))
            images["external_existing" if path.is_file() else "external_missing"] += 1
        else:
            warnings.append("Image has non-file/sequence/UDIM source; explicit dependency review needed: " + im.name)
    if images["external_missing"]:
        failures.append("missing external material image dependencies")
    if bpy.data.libraries:
        warnings.append("Linked libraries present; independently verify the authorized dependencies before distribution.")
    dimensions = [(maxs[i] - mins[i]) * scale for i in range(3)]
    longest = max(dimensions)
    if not math.isfinite(longest) or longest <= 0:
        failures.append("invalid visible spatial extent")
    if a.size_min is not None and longest < a.size_min:
        failures.append("longest dimension below requested physical size")
    if a.size_max is not None and longest > a.size_max:
        failures.append("longest dimension above requested physical size")
    if a.size_min is None and a.size_max is None:
        warnings.append("Physical bounds reported, not matched against a supplied specification.")
    return {"status": "HOLD" if failures else "PASS", "failures": failures, "warnings": warnings,
            "blender_version": bpy.app.version_string, "counts": counts, "images": images,
            "scene_unit_scale_metres": scale, "conservative_world_aabb_dimensions_metres": dimensions,
            "longest_dimension_metres": longest, "linked_library_count": len(bpy.data.libraries)}, mins, maxs


def point_at(ob, target):
    ob.rotation_euler = (target - ob.location).to_track_quat("-Z", "Y").to_euler()


def render_proof(scene, a, mins, maxs):
    # Isolate neutral test lighting. This is not the authored cinematic render.
    for ob in scene.objects:
        if ob.type == "LIGHT":
            ob.hide_render = True
    scene.use_nodes = False
    if hasattr(scene.render, "use_compositing"):
        scene.render.use_compositing = False
    if hasattr(scene.render, "use_sequencer"):
        scene.render.use_sequencer = False
    scene.world = bpy.data.worlds.new("FORGE_GATE_NEUTRAL_WORLD")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (.22, .25, .31, 1)
    bg.inputs["Strength"].default_value = .55
    lo, hi = Vector(mins), Vector(maxs)
    center = (lo + hi) * .5
    extent = max((hi - lo).length, .001)
    cam = bpy.data.cameras.new("FORGE_GATE_CAMERA")
    ob = bpy.data.objects.new("FORGE_GATE_CAMERA", cam)
    scene.collection.objects.link(ob)
    ob.location = center + Vector((1.1, -1.6, 1.05)).normalized() * (extent * 2.4)
    point_at(ob, center)
    cam.type = "ORTHO"
    cam.ortho_scale = extent * 1.18 * max(1.0, a.width / a.height)
    cam.clip_start = max(extent / 10000, .00001)
    cam.clip_end = max(extent * 10, 10)
    scene.camera = ob
    for name, offset, energy, color in (
            ("KEY", (1.7, -2, 2.7), 70, (1, .86, .72)),
            ("FILL", (-2, -.9, 1.2), 40, (.72, .84, 1)),
            ("RIM", (.3, 2.2, 1.7), 60, (1, .96, .89))):
        light = bpy.data.lights.new("FORGE_GATE_" + name, "AREA")
        l = bpy.data.objects.new("FORGE_GATE_" + name, light)
        scene.collection.objects.link(l)
        l.location = center + Vector(offset) * extent
        point_at(l, center)
        light.energy = energy * extent ** 2
        light.shape = "DISK"
        light.size = max(.001, extent * 1.1)
        light.color = color
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    if hasattr(scene.cycles, "shading_system"):
        scene.cycles.shading_system = False
    scene.cycles.samples = a.samples
    scene.cycles.use_denoising = False
    scene.render.resolution_x = a.width
    scene.render.resolution_y = a.height
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1.0
    scene.render.use_border = False
    scene.render.use_crop_to_border = False
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.filepath = str(a.out / "proof.png")
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0
    bpy.ops.render.render(write_still=True)
    preview = bpy.data.images.load(str(a.out / "proof.png"), check_existing=False)
    try:
        preview.scale(32, 32)
        pixels = array.array("f", [0.0]) * len(preview.pixels)
        preview.pixels.foreach_get(pixels)
        luminances = [sum(pixels[i:i+3]) / 3 for i in range(0, len(pixels), 4)]
        if not luminances or not finite(luminances):
            raise RuntimeError("nonfinite proof image pixels")
        span = max(luminances) - min(luminances)
        if span < .002:
            raise RuntimeError("proof image near-uniform; no demonstrated visible content")
        return {"downsample_grid": [32, 32], "mean_rgb_channel_span": span}
    finally:
        bpy.data.images.remove(preview)


def main():
    a = args()
    start = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a.input.suffix.lower() == ".glb":
        bpy.ops.import_scene.gltf(filepath=str(a.input))
        bpy.context.scene.unit_settings.system = "METRIC"
        bpy.context.scene.unit_settings.scale_length = 1
    else:
        bpy.ops.wm.open_mainfile(filepath=str(a.input), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    audit, mins, maxs = check_asset(scene, a)
    audit["import_audit_seconds"] = time.perf_counter() - start
    audit["cleanup"] = {"requested": a.cleanup_exact_duplicates, "removed": []}
    if a.cleanup_exact_duplicates and audit["status"] == "PASS":
        removed = cleanup_exact(scene)
        bpy.context.view_layer.update()
        audit2, mins2, maxs2 = check_asset(scene, a)
        audit["cleanup"]["removed"] = removed
        audit["cleanup"]["post_cleanup"] = audit2
        if audit2["status"] != "PASS" or mins != mins2 or maxs != maxs2:
            audit["failures"].append("cleanup caused validation or conservative bounds change")
            audit["status"] = "HOLD"
        else:
            bpy.ops.wm.save_as_mainfile(filepath=str(a.out / "cleaned.blend"),
                                        relative_remap=False)
    if audit["status"] == "PASS":
        start = time.perf_counter()
        try:
            audit["pixel_smoke"] = render_proof(scene, a, mins, maxs)
        except Exception as exc:
            audit["status"] = "HOLD"
            audit["failures"].append("CPU render proof failed: " + str(exc))
        audit["cpu_render_seconds"] = time.perf_counter() - start
    (a.out / "audit.json").write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n")
    if audit["status"] != "PASS":
        raise RuntimeError("Geometry or dependency gate HOLD; read audit.json")


if __name__ == "__main__":
    main()
