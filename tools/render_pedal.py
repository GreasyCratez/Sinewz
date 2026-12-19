"""Optional art bake (Blender 5.x), after python tools/face_paint.py and python tools/desk_wood.py --out tools/chassis:

    blender -b -P tools/render_pedal.py -- --desk        tools/chassis/desk.png  (the butcher-block desk alone)
    blender -b -P tools/render_pedal.py                  tools/chassis/pedal.png, the patches and anchors.json
    blender -b -P tools/render_pedal.py -- --parts       the deck's knob and key (deck_*.png, deck.json)
    add --draft for 24 samples, --dry to print where the box lands and render nothing, --cpu when the GPU is full

The normal MPC build uses the checked-in results in tools/chassis/: pedal.png (the pedal plate, 1280 x 628, RGBA on a
transparent film with its own shadow; make_skin.py lays it over the desk), anchors.json (where every live part sits),
wave_<0..3>.png (the blue chickenhead parked on each of its four waves) and stomp_<name>_<up|down>.png (each
footswitch), all border renders of whole screen pixels that lie back into the plate.

The box: a portrait die-cast box in black hammertone, a brushed silver plate (face.png) standing a little proud of it,
four glossy red knobs with a knurled skirt and a rimmed top (the white pointer is a live film strip in the skin), a red
lamp in a chrome bezel, the blue chickenhead with its long tail, two round chrome footswitches, two signal jacks and a
power socket. All geometry, materials and lighting are original. Positions are in inches (face_geom.py). Same route as
Prismz 0.1.1 / Howlz 0.2.0 (handbook pedal-3d-process.md, desk-and-margins.md).
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import face_geom as G  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
DESK = "--desk" in ARGS
DRY = "--dry" in ARGS
PARTS = "--parts" in ARGS
OUT = TOOLS / "chassis"
OUT.mkdir(exist_ok=True)
SW, SH = 1280, 628
PART_RES = 300


def arg(name, default):
    return float(next((a.split("=")[1] for a in ARGS if a.startswith("--%s=" % name)), default))


TILT = math.radians(arg("tilt", 12.0))
DIST = arg("dist", 21.3)
LENS = arg("lens", 70.0)
CAMX = arg("camx", 3.45)
CAMY = arg("camy", 0.0)
KEY = arg("key", 1.0)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 24 if DRAFT else 220
scene.cycles.use_denoising = True
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in (() if "--cpu" in ARGS else ("OPTIX", "CUDA", "HIP", "METAL")):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        if any(dev.type == backend for dev in prefs.devices):
            for dev in prefs.devices:
                dev.use = dev.type == backend
            scene.cycles.device = "GPU"
            break
    except (TypeError, RuntimeError):
        continue
scene.render.resolution_x, scene.render.resolution_y = (PART_RES, PART_RES) if PARTS else (SW, SH)
scene.render.resolution_percentage = 100
scene.render.film_transparent = not DESK
scene.render.image_settings.color_mode = "RGB" if DESK else "RGBA"
scene.world = bpy.data.worlds.new("Soft studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.36, 0.36, 0.38, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.40
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"


def srgb(c):
    return tuple(((v / 255.0) / 12.92) if v / 255.0 <= 0.04045 else (((v / 255.0) + 0.055) / 1.055) ** 2.4 for v in c)


def material(name, color, metal=0.0, rough=0.4, coat=0.0, spec=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.07
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    return m


chrome = material("Chrome", (0.84, 0.84, 0.83), 1.0, 0.10)
nickel = material("Satin nickel", (0.56, 0.56, 0.55), 1.0, 0.30)
rubber = material("Black plastic", (0.008, 0.008, 0.009), 0.0, 0.5, spec=0.3)
red = material("Red knob", srgb((214, 16, 24)), 0.0, 0.24, 0.6, spec=0.35)
red_top = material("Red knob centre", srgb((202, 14, 22)), 0.0, 0.46, 0.15, spec=0.25)
blue = material("Blue knob", srgb((18, 134, 214)), 0.0, 0.26, 0.6, spec=0.35)
blue_top = material("Blue knob centre", srgb((24, 140, 214)), 0.0, 0.48, 0.1, spec=0.25)
white = material("White inlay", srgb((236, 238, 238)), 0.0, 0.35)
charcoal = material("Charcoal knob", srgb((44, 44, 50)), 0.0, 0.30, 0.45, spec=0.4)
charcoal_top = material("Charcoal centre", srgb((34, 34, 40)), 0.0, 0.50, 0.1, spec=0.3)
led_red = material("LED lens", srgb((110, 6, 10)), 0.0, 0.08, 0.9)


def finish(obj, name, mat, bevel=0.0, segments=4):
    obj.name = name
    obj.data.materials.append(mat)
    if bevel:
        mod = obj.modifiers.new("Rolled edge", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(34)
        normal = obj.modifiers.new("Machined normals", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return obj


def cyl(name, loc, r, h, mat, rot=(0, 0, 0), bevel=0.012, n=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.object
    for f in o.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    return finish(o, name, mat, bevel)


def mesh_object(name, bm, mats, smooth=True, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    o.location = loc
    scene.collection.objects.link(o)
    for m in mats:
        me.materials.append(m)
    return o


def lathe(name, x, y, z0, profile, mats, knurl=0, depth=0.0, seg=276):
    """A turned part from rings (z, r, knurl weight, material index of the band below the ring), closed on the axis.
    knurl > 0 cuts that many fine ribs where the weight is 1."""
    bm = bmesh.new()
    loops = []
    for zf, rf, kw, _ in profile:
        loop = []
        for i in range(seg):
            a = i * math.tau / seg
            rib = 1.0 - depth * kw * (0.5 - 0.5 * math.cos(knurl * a)) if knurl else 1.0
            loop.append(bm.verts.new((rf * rib * math.cos(a), rf * rib * math.sin(a), zf)))
        loops.append(loop)
    for k, (la, lb) in enumerate(zip(loops, loops[1:])):
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((la[i], la[j], lb[j], lb[i]))
            f.material_index = profile[k + 1][3]
    cap = bm.verts.new((0, 0, profile[-1][0]))
    for i in range(seg):
        f = bm.faces.new((loops[-1][i], loops[-1][(i + 1) % seg], cap))
        f.material_index = profile[-1][3]
    bm.faces.new(list(reversed(loops[0])))
    o = mesh_object(name, bm, mats, True, (x, y, z0))
    mod = o.modifiers.new("Crisp", "EDGE_SPLIT")
    mod.split_angle = math.radians(40)
    return o


def rounded_outline(w, l, r, n=12):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, l / 2 - r, 0), (-w / 2 + r, l / 2 - r, 90), (-w / 2 + r, -l / 2 + r, 180),
                       (w / 2 - r, -l / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def slab(name, w, l, r, z0, z1, mat, bevel, loc=(0, 0), segments=8):
    """A rounded rectangle extruded from z0 to z1, its top edge rolled. The object's origin stays at x, y = loc."""
    bm = bmesh.new()
    pts = rounded_outline(w, l, r)
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]
    hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_object(name, bm, [], True, (loc[0], loc[1], 0))
    return finish(o, name, mat, bevel, segments)


def prism(name, outline, z0, tops, mat, bevel, loc, ang):
    """A flat part cut to `outline` [(u along, v across)], from z0 up to the height in `tops` per point, turned to
    `ang` round the knob's axis."""
    bm = bmesh.new()
    lo = [bm.verts.new((u, v, z0)) for u, v in outline]
    hi = [bm.verts.new((u, v, z)) for (u, v), z in zip(outline, tops)]
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bm.faces.new(list(reversed(lo)))
    bm.faces.new(hi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_object(name, bm, [], False, loc)
    o.rotation_euler = (0, 0, ang)
    return finish(o, name, mat, bevel, 3)


# ---------------------------------------------------------------------------------------------- the knobs
TOP_Z = 0.420                   # the red knob's rim, above the plate
TOP_R = 0.76                    # its raised top, as a share of the skirt radius


def red_knob(x, y, z0, R, body, centre, tag):
    """The photo's knob: a knurled skirt, a shoulder, a raised top with a rounded rim round a slightly dished centre."""
    rt = TOP_R * R
    prof = [(0.000, 0.985 * R, 1.0, 0), (0.020, R, 1.0, 0), (0.228, 0.985 * R, 1.0, 0), (0.256, 0.93 * R, 0.5, 0),
            (0.262, rt * 1.04, 0.0, 0), (0.288, rt, 0.0, 0), (TOP_Z - 0.022, rt * 0.975, 0.0, 0),
            (TOP_Z - 0.004, rt * 0.945, 0.0, 0), (TOP_Z, rt * 0.90, 0.0, 0), (TOP_Z, rt * 0.79, 0.0, 0),
            (TOP_Z - 0.016, rt * 0.74, 0.0, 0), (TOP_Z - 0.018, rt * 0.40, 0.0, 1), (TOP_Z - 0.015, 0.001, 0.0, 1)]
    lathe("Knob " + tag, x, y, z0, prof, [body, centre], knurl=46, depth=0.075)


def wave_knob(x, y, z0, ang):
    """The blue chickenhead as on the photo: a knurled round skirt, a cupped hub, a short beak with a white line that
    points at the wave, and a long flat tail with an angled end. `ang` is where the beak points (radians)."""
    Rs = 0.265
    skirt = [(0.000, 0.98 * Rs, 1.0, 0), (0.018, Rs, 1.0, 0), (0.135, 0.985 * Rs, 1.0, 0), (0.155, 0.92 * Rs, 0.3, 0),
             (0.160, 0.19, 0.0, 0)]
    lathe("Wave skirt", x, y, z0, skirt, [blue], knurl=40, depth=0.085)
    hub = [(0.140, 0.200, 0.0, 0), (0.300, 0.190, 0.0, 0), (0.322, 0.172, 0.0, 0), (0.320, 0.145, 0.0, 0),
           (0.292, 0.130, 0.0, 0), (0.290, 0.001, 0.0, 1)]
    lathe("Wave hub", x, y, z0, hub, [blue, blue_top], seg=96)
    beak = [(0.10, -0.118), (0.350, -0.062), (0.382, -0.030), (0.382, 0.030), (0.350, 0.062), (0.10, 0.118)]
    tops = [0.285, 0.232, 0.222, 0.222, 0.232, 0.285]
    prism("Wave beak", beak, z0 + 0.10, tops, blue, 0.018, (x, y, z0 * 0), ang)
    line = [(0.165, -0.016), (0.352, -0.012), (0.352, 0.012), (0.165, 0.016)]
    zl = lambda u: 0.285 + (0.232 - 0.285) * (u - 0.10) / 0.25 + 0.006  # noqa: E731
    bm = bmesh.new()
    top = [bm.verts.new((u, v, z0 + zl(u))) for u, v in line]
    bm.faces.new(top)
    o = mesh_object("Wave line", bm, [white], False, (x, y, 0))
    o.rotation_euler = (0, 0, ang)
    tail = [(-0.140, -0.105), (-0.140, 0.105), (-0.375, 0.102), (-0.410, 0.030), (-0.338, -0.096)]
    prism("Wave tail", tail, z0 + 0.075, [z0 + 0.150] * len(tail), blue, 0.012, (x, y, 0), ang)


def footswitch(x, y, z0, down, tag):
    """A round chrome footswitch: a washer, a finely knurled round nut, the threaded bushing, a domed plunger."""
    objs = []
    objs.append(cyl("Switch washer " + tag, (x, y, z0 + 0.012), 0.272, 0.024, nickel, bevel=0.006))
    ring = [(0.000, 0.228, 1.0, 0), (0.014, 0.236, 1.0, 0), (0.060, 0.236, 1.0, 0), (0.078, 0.215, 0.0, 0),
            (0.082, 0.175, 0.0, 0), (0.070, 0.001, 0.0, 0)]
    objs.append(lathe("Switch nut " + tag, x, y, z0 + 0.022, ring, [chrome], knurl=64, depth=0.03))
    objs.append(cyl("Switch bushing " + tag, (x, y, z0 + 0.14), 0.152, 0.11, nickel, bevel=0.014))
    for k in range(3):
        objs.append(cyl("Thread " + tag, (x, y, z0 + 0.112 + 0.026 * k), 0.157, 0.008, chrome, bevel=0.003))
    drop = 0.075 if down else 0.0
    cap = [(0.000, 0.122, 0.0, 0), (0.150, 0.122, 0.0, 0), (0.172, 0.112, 0.0, 0), (0.192, 0.080, 0.0, 0),
           (0.202, 0.040, 0.0, 0), (0.205, 0.001, 0.0, 0)]
    objs.append(lathe("Switch plunger " + tag, x, y, z0 + 0.19 - drop, cap, [chrome]))
    return objs


def area(name, loc, power, color, size, height, aim=(0, 0, 1.0)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.rotation_euler = (Vector(aim) - ob.location).to_track_quat("-Z", "Y").to_euler()
    ob.data.energy = power
    ob.data.color = color
    ob.data.shape = "RECTANGLE"
    ob.data.size = size
    ob.data.size_y = height


def lights():
    area("Key softbox", (-6.5, 3.0, 9.5), 1050 * KEY, (1.0, 0.97, 0.93), 6, 4.5)
    area("Front fill", (1.5, -9, 6), 280 * KEY, (1.0, 0.98, 0.96), 8, 3)
    area("Right edge", (8.5, 1, 4.5), 340 * KEY, (0.84, 0.91, 1.0), 3.5, 6)
    area("Back strip", (0, 9, 6), 300 * KEY, (1.0, 0.92, 0.82), 9, 1.2)


def camera(target, dist, lens, ortho=None):
    bpy.ops.object.camera_add(location=target + Vector((0, -math.sin(TILT) * dist, math.cos(TILT) * dist)))
    cam = bpy.context.object
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.lens = lens
    scene.camera = cam
    bpy.context.view_layer.update()
    return cam


def pixel(pos, w=SW, h=SH):
    v = world_to_camera_view(scene, scene.camera, Vector(pos))
    return [round(w * v.x, 2), round(h * (1 - v.y), 2)]


def knob_anchor(x, y, z, r):
    return dict(c=(x, y, z), ex=(x + r, y, z), ey=(x, y + r, z), ez=(x, y, z - r))


def render(name):
    scene.render.filepath = str(OUT / name)
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------------------------- the deck's parts
def render_parts():
    """The deck's knob (the pedal's, moulded in charcoal) and its push key, each alone, seen at the pedal's tilt."""
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    bpy.context.object.is_shadow_catcher = True
    lights()
    R = G.KNOB_R * G.UNIT
    scale = 2 * R * 1.34
    camera(Vector((0, 0, 0.19)), 20.0, 70.0, ortho=scale)
    red_knob(0, 0, 0.0, R, charcoal, charcoal_top, "deck")
    a = knob_anchor(0, 0, TOP_Z, TOP_R * R)
    out = {"res": PART_RES, "knob": {k: pixel(p, PART_RES, PART_RES) for k, p in a.items()}}
    render("deck_knob.png")
    for o in [o for o in scene.objects if o.name.startswith("Knob ")]:
        bpy.data.objects.remove(o, do_unlink=True)
    r = 0.30
    for down in (0, 1):
        objs = [cyl("Key bezel", (0, 0, 0.022), r, 0.044, chrome, bevel=0.016),
                cyl("Key well", (0, 0, 0.047), r * 0.84, 0.010, rubber, bevel=0.002)]
        z = 0.050 - (0.040 if down else 0.0)
        dome = [(0.000, r * 0.76, 0, 0), (0.110, r * 0.76, 0, 0), (0.135, r * 0.71, 0, 0), (0.158, r * 0.52, 0, 0),
                (0.168, r * 0.28, 0, 0), (0.171, 0.001, 0, 0)]
        objs.append(lathe("Key cap", 0, 0, z, dome, [charcoal]))
        out["key_%d" % down] = dict(c=pixel((0, 0, z + 0.171), PART_RES, PART_RES),
                                    rim=pixel((r, 0, 0.044), PART_RES, PART_RES),
                                    mid=pixel((0, 0, 0.044), PART_RES, PART_RES))
        render("deck_key_%d.png" % down)
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
    (OUT / "deck.json").write_text(json.dumps(out, indent=1) + "\n")


if PARTS:
    render_parts()
    sys.exit(0)


# ---------------------------------------------------------------------------------------------- the desk
TABLE_W, TABLE_H = 13.5, 7.5                  # the 18 x 10 in texture at 3/4 size: the pedal is nearer than Prismz's
wood = bpy.data.materials.new("Butcher block")
wood.use_nodes = True
wn = wood.node_tree
wb = wn.nodes["Principled BSDF"]
wtc = wn.nodes.new("ShaderNodeTexCoord")
wmp = wn.nodes.new("ShaderNodeMapping")
wmp.inputs["Location"].default_value = (0.5 - CAMX / TABLE_W, 0.5, 0)
wmp.inputs["Scale"].default_value = (1.0 / TABLE_W, 1.0 / TABLE_H, 1)
wcol = wn.nodes.new("ShaderNodeTexImage")
wcol.image = bpy.data.images.load(str(OUT / "desk_albedo.png"))
wcol.interpolation = "Cubic"
whgt = wn.nodes.new("ShaderNodeTexImage")
whgt.image = bpy.data.images.load(str(OUT / "desk_height.png"))
whgt.image.colorspace_settings.name = "Non-Color"
wbump = wn.nodes.new("ShaderNodeBump")
wbump.inputs["Strength"].default_value = 0.22
wbump.inputs["Distance"].default_value = 0.012
wrough = wn.nodes.new("ShaderNodeMapRange")
wrough.inputs["To Min"].default_value = 0.68
wrough.inputs["To Max"].default_value = 0.50
wn.links.new(wtc.outputs["Object"], wmp.inputs["Vector"])
wn.links.new(wmp.outputs["Vector"], wcol.inputs["Vector"])
wn.links.new(wmp.outputs["Vector"], whgt.inputs["Vector"])
wn.links.new(wcol.outputs["Color"], wb.inputs["Base Color"])
wn.links.new(whgt.outputs["Color"], wbump.inputs["Height"])
wn.links.new(wbump.outputs["Normal"], wb.inputs["Normal"])
wn.links.new(whgt.outputs["Color"], wrough.inputs["Value"])
wn.links.new(wrough.outputs["Result"], wb.inputs["Roughness"])
wb.inputs["Coat Weight"].default_value = 0.10
wb.inputs["Coat Roughness"].default_value = 0.34

bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0))
catcher = bpy.context.object
catcher.name = "Desk"
catcher.data.materials.append(wood)
catcher.is_shadow_catcher = not DESK


# ---------------------------------------------------------------------------------------------- the box
def face_map(nt, tc):
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    mp.inputs["Scale"].default_value = (1.0 / G.PED_W, 1.0 / G.PED_L, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp


def hammertone():
    """Black hammertone: small dimples in the paint (a bump from cells), silver-grey flecks, the white print on top."""
    m = bpy.data.materials.new("Hammertone")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.feature = "SMOOTH_F1"
    vor.inputs["Scale"].default_value = 19.0
    vor.inputs["Smoothness"].default_value = 0.55
    nse = nt.nodes.new("ShaderNodeTexNoise")
    nse.inputs["Scale"].default_value = 34.0
    nse.inputs["Detail"].default_value = 2.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.47, (*srgb((22, 22, 25)), 1)
    e[1].position, e[1].color = 0.68, (*srgb((104, 105, 112)), 1)
    mid = ramp.color_ramp.elements.new(0.56)
    mid.color = (*srgb((36, 36, 40)), 1)
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.75
    bump.inputs["Distance"].default_value = 0.028
    mp = face_map(nt, tc)
    ink = nt.nodes.new("ShaderNodeTexImage")
    ink.image = bpy.data.images.load(str(OUT / "face_box.png"))
    ink.image.colorspace_settings.name = "Non-Color"
    ink.extension = "CLIP"
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    top = nt.nodes.new("ShaderNodeMapRange")
    top.inputs["From Min"].default_value = 0.55
    top.inputs["From Max"].default_value = 0.90
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mixc = nt.nodes.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    mixc.inputs["B"].default_value = (*srgb((236, 234, 228)), 1)
    mixm = nt.nodes.new("ShaderNodeMapRange")
    mixm.inputs["To Min"].default_value = 0.45
    mixm.inputs["To Max"].default_value = 0.0
    mixr = nt.nodes.new("ShaderNodeMapRange")
    mixr.inputs["To Min"].default_value = 0.36
    mixr.inputs["To Max"].default_value = 0.55
    for n_ in (vor, nse):
        nt.links.new(tc.outputs["Object"], n_.inputs["Vector"])
    nt.links.new(nse.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(vor.outputs["Distance"], bump.inputs["Height"])
    nt.links.new(mp.outputs["Vector"], ink.inputs["Vector"])
    nt.links.new(geo.outputs["Normal"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], top.inputs["Value"])
    nt.links.new(ink.outputs["Color"], mul.inputs[0])
    nt.links.new(top.outputs["Result"], mul.inputs[1])
    nt.links.new(mul.outputs["Value"], mixc.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mixc.inputs["A"])
    nt.links.new(mixc.outputs["Result"], p.inputs["Base Color"])
    nt.links.new(mul.outputs["Value"], mixm.inputs["Value"])
    nt.links.new(mixm.outputs["Result"], p.inputs["Metallic"])
    nt.links.new(mul.outputs["Value"], mixr.inputs["Value"])
    nt.links.new(mixr.outputs["Result"], p.inputs["Roughness"])
    nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Coat Weight"].default_value = 0.25
    p.inputs["Coat Roughness"].default_value = 0.22
    return m


def plate_metal():
    """The brushed silver plate with its black print: bare metal is metallic, the ink is not."""
    m = bpy.data.materials.new("Brushed plate")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Anisotropic"].default_value = 0.45
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = face_map(nt, tc)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / "face.png"))
    tex.extension = "EXTEND"
    tex.interpolation = "Cubic"
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    inkm = nt.nodes.new("ShaderNodeMapRange")           # luminance -> 1 on the ink, 0 on the metal
    inkm.inputs["From Min"].default_value = 0.22
    inkm.inputs["From Max"].default_value = 0.06
    metal = nt.nodes.new("ShaderNodeMapRange")
    metal.inputs["To Min"].default_value = 0.82
    metal.inputs["To Max"].default_value = 0.0
    rough = nt.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.36
    rough.inputs["To Max"].default_value = 0.70
    spec = nt.nodes.new("ShaderNodeMapRange")
    spec.inputs["To Min"].default_value = 0.5
    spec.inputs["To Max"].default_value = 0.10
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], p.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], bw.inputs["Color"])
    nt.links.new(bw.outputs["Val"], inkm.inputs["Value"])
    for node, sock in ((metal, "Metallic"), (rough, "Roughness"), (spec, "Specular IOR Level")):
        nt.links.new(inkm.outputs["Result"], node.inputs["Value"])
        nt.links.new(node.outputs["Result"], p.inputs[sock])
    return m


H = G.H
U = G.UNIT
slab("Die-cast box", G.PED_W, G.PED_L, G.CORNER * U, 0.03, H, hammertone(), 0.11)
slab("Base plate", G.PED_W - 0.06, G.PED_L - 0.06, G.CORNER * U, 0.004, 0.05, rubber, 0.008)

px0, py0, px1, py1 = G.PLATE
cx_, cy_ = G.model_xy((px0 + px1) / 2, (py0 + py1) / 2)
# the plate's origin stays at 0, 0 so that its object coordinates are the face's
pl = slab("Plate", (px1 - px0) * U, (py1 - py0) * U, G.PLATE_R * U, H - 0.004, H + G.PLATE_T, plate_metal(), 0.006, (cx_, cy_), 3)
pl.data.transform(__import__("mathutils").Matrix.Translation((cx_, cy_, 0)))
pl.location = (0, 0, 0)
ZP = H + G.PLATE_T

# ---- four red knobs ----
R = G.KNOB_R * U
knobs = {}
for name, (u, v) in G.KNOBS.items():
    x, y = G.model_xy(u, v)
    cyl("Pot nut", (x, y, ZP + 0.008), R * 0.62, 0.016, nickel, bevel=0.004, n=6)
    red_knob(x, y, ZP + 0.012, R, red, red_top, name)
    knobs[name] = knob_anchor(x, y, ZP + 0.012 + TOP_Z, TOP_R * R)

# ---- the lamp: a red dome in a chrome bezel ----
lx, ly = G.model_xy(*G.LED)
lr = G.LED_R * U
lathe("Lamp bezel", lx, ly, ZP, [(0.0, lr * 1.75, 0, 0), (0.022, lr * 1.70, 0, 0), (0.040, lr * 1.40, 0, 0),
                                  (0.036, lr * 1.08, 0, 0), (0.012, lr, 0, 0)], [chrome], seg=96)
lathe("Lamp dome", lx, ly, ZP, [(0.012, lr, 0, 0), (0.050, lr * 0.96, 0, 0), (0.085, lr * 0.72, 0, 0),
                                (0.104, lr * 0.38, 0, 0), (0.110, 0.001, 0, 0)], [led_red], seg=96)

# ---- footswitches and the wave knob's pot nut ----
FS = {}
for name, (u, v) in G.STOMPS.items():
    FS[name] = G.model_xy(u, v)
stomps = {name: footswitch(x, y, H, False, name) for name, (x, y) in FS.items()}
wx, wy = G.model_xy(*G.WAVE)
cyl("Wave pot nut", (wx, wy, ZP + 0.008), 0.15, 0.016, nickel, bevel=0.004, n=6)

# ---- signal jacks in both side walls, the power socket in the left one ----
for side in (-1, 1):
    _, jy = G.model_xy(0, G.JACK_V)
    jx = side * G.PED_W / 2
    rot = (0, side * math.pi / 2, 0)
    cyl("Jack washer", (jx + side * 0.008, jy, 0.72), 0.25, 0.016, nickel, rot, bevel=0.004)
    cyl("Jack nut", (jx + side * 0.047, jy, 0.72), 0.215, 0.062, chrome, rot, bevel=0.012, n=6)
    cyl("Jack sleeve", (jx + side * 0.112, jy, 0.72), 0.155, 0.075, nickel, rot, bevel=0.012)
    cyl("Jack bore", (jx + side * 0.150, jy, 0.72), 0.10, 0.004, rubber, rot, bevel=0)
_, dy_ = G.model_xy(0, G.DC_V)
cyl("Power socket", (-G.PED_W / 2 - 0.035, dy_, 0.70), 0.175, 0.07, rubber, (0, -math.pi / 2, 0), bevel=0.014)
cyl("Power lip", (-G.PED_W / 2 - 0.085, dy_, 0.70), 0.125, 0.04, rubber, (0, -math.pi / 2, 0), bevel=0.012)

lights()
# the big soft reflector the plate mirrors toward the camera: it is what makes the silver read bright
area("Overhead reflector", (CAMX * 0.4, 6.5, 17.0), 470 * KEY, (1.0, 1.0, 1.0), 16, 12, aim=(0, 0, 0))

target = Vector((CAMX, CAMY, H * 0.55))
camera(target, DIST, LENS)

corners = [pixel((sx * G.PED_W / 2, sy * G.PED_L / 2, z)) for sx in (-1, 1) for sy in (-1, 1) for z in (0, H)]
layout = {"box": [min(c[0] for c in corners), min(c[1] for c in corners), max(c[0] for c in corners),
                  max(c[1] for c in corners)]}
print("BOX", layout["box"])
if DRY:
    sys.exit(0)

layout["knobs"] = {k: {n: pixel(p) for n, p in d.items()} for k, d in knobs.items()}
lc = pixel((lx, ly, ZP + 0.085))
layout["led"] = dict(c=lc, r=round(pixel((lx + lr, ly, ZP + 0.085))[0] - lc[0], 2))
c = pixel((wx, wy, ZP + 0.14))
layout["wave"] = dict(c=c, patch=[int(round(c[0])) - 64, int(round(c[1])) - 62, 128, 126])
layout["stomps"] = {}
for name, (x, y) in FS.items():
    c = pixel((x, y, H + 0.18))
    layout["stomps"][name] = dict(c=c, patch=[int(round(c[0])) - 43, int(round(c[1])) - 40, 86, 86])

if DESK:
    for ob in scene.objects:
        if ob.type == "MESH" and ob is not catcher:
            ob.hide_render = True
    render("desk_draft.png" if DRAFT else "desk.png")
    sys.exit(0)

(OUT / "anchors.json").write_text(json.dumps(layout, indent=1) + "\n")
render("pedal_draft.png" if DRAFT else "pedal.png")


def border(patch, name):
    x0, y0, w, h = patch
    scene.render.border_min_x = (x0 + 0.01) / SW
    scene.render.border_max_x = (x0 + w + 0.01) / SW
    scene.render.border_min_y = (SH - y0 - h + 0.01) / SH
    scene.render.border_max_y = (SH - y0 + 0.01) / SH
    render(name)


scene.render.use_border = True
scene.render.use_crop_to_border = True
# the chickenhead on each of its four waves (model y runs up the face, the offsets run down it)
for k, (du, dv) in enumerate(G.ICON_OFF):
    before = set(scene.objects)
    wave_knob(wx, wy, ZP + 0.012, math.atan2(-dv, du))
    bpy.context.view_layer.update()
    border(layout["wave"]["patch"], "wave_%d.png" % k)
    for o in [o for o in scene.objects if o not in before]:
        bpy.data.objects.remove(o, do_unlink=True)
# each footswitch up (as on the plate) and pushed down
for name, (x, y) in FS.items():
    border(layout["stomps"][name]["patch"], "stomp_%s_up.png" % name.lower())
    for o in stomps[name]:
        bpy.data.objects.remove(o, do_unlink=True)
    stomps[name] = footswitch(x, y, H, True, name + " down")
    bpy.context.view_layer.update()
    border(layout["stomps"][name]["patch"], "stomp_%s_down.png" % name.lower())
