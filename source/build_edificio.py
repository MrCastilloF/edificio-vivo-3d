# -*- coding: utf-8 -*-
"""Maqueta 3D del edificio conectado — Blender 4.5 LTS / headless.

Genera una torre conceptual de seis niveles, con interiores, azotea y un
FortiGate-100F estilizado. Exporta GLB para el visor Three.js y guarda el
.blend de origen. No usa assets externos ni operadores de modelado frágiles.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets" / "modelo"
ASSETS.mkdir(parents=True, exist_ok=True)
GLB = ASSETS / "edificio.glb"
BLEND = ASSETS / "edificio_fuente.blend"
META = ASSETS / "edificio.json"

W, D, H = 15.6, 9.6, 3.38
BASE_Z = 0.18
FLOOR_TOP = 0.24
FLOOR_NAMES = [
    "Acceso y recepción",
    "Administración",
    "Consultorios",
    "Laboratorio clínico",
    "Educación y bienestar",
    "Centro de datos",
]
FLOOR_SLUGS = ["acceso", "administracion", "consultorios", "laboratorio", "educacion", "datos"]

# ---------------------------------------------------------------------------
# LIMPIEZA Y UTILIDADES
# ---------------------------------------------------------------------------

def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h: str, alpha: float = 1.0):
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i+2], 16) / 255.0) for i in (0, 2, 4)) + (alpha,)


for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for co in list(bpy.data.collections):
    bpy.data.collections.remove(co)
for blk in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.materials):
    for x in list(blk):
        if x.users == 0:
            blk.remove(x)

scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
col = bpy.data.collections.new("EDIFICIO_CONECTADO")
scene.collection.children.link(col)
light_col = bpy.data.collections.new("ILUMINACION_PREVIEW")
scene.collection.children.link(light_col)

# ---------------------------------------------------------------------------
# MATERIALES PBR PORTABLES A glTF
# ---------------------------------------------------------------------------

def make_mat(name, base, metallic=0.0, roughness=0.5, emission=None, strength=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.diffuse_color = hex_lin(base, alpha)
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = hex_lin(base, alpha)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = roughness
    if emission:
        b.inputs["Emission Color"].default_value = hex_lin(emission, 1.0)
        b.inputs["Emission Strength"].default_value = strength
    b.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        try:
            m.surface_render_method = "DITHERED"
        except Exception:
            pass
        try:
            m.use_transparency_overlap = False
        except Exception:
            pass
    return m


MAT = {
    "slab": make_mat("MAT_Slab_Azul", "#172B3B", 0.42, 0.3),
    "slab_edge": make_mat("MAT_Borde_Estructura", "#223B4F", 0.55, 0.25),
    "wall": make_mat("MAT_Muro_Azul", "#102633", 0.18, 0.52),
    "wall_light": make_mat("MAT_Muro_Luz", "#B6CCD1", 0.06, 0.58),
    "metal": make_mat("MAT_Acero_Cepillado", "#9AB7C7", 0.82, 0.25),
    "darkmetal": make_mat("MAT_Metal_Oscuro", "#314A5D", 0.68, 0.3),
    "wood": make_mat("MAT_Madera_Calida", "#C99B6D", 0.0, 0.43),
    "wood_dark": make_mat("MAT_Madera_Oscura", "#8F664B", 0.0, 0.48),
    "ivory": make_mat("MAT_Ivory", "#D2DEE0", 0.0, 0.46),
    "charcoal": make_mat("MAT_Carbon", "#283D4D", 0.05, 0.62),
    "teal": make_mat("MAT_Turquesa", "#31B8B2", 0.0, 0.38),
    "teal_dark": make_mat("MAT_Turquesa_Oscuro", "#14636E", 0.18, 0.46),
    "coral": make_mat("MAT_Coral", "#F65A6A", 0.0, 0.37),
    "green": make_mat("MAT_Follaje", "#3D9679", 0.0, 0.6),
    "green_light": make_mat("MAT_Follaje_Luz", "#7BCFA9", 0.0, 0.58),
    "green_dark": make_mat("MAT_Follaje_Oscuro", "#1F6653", 0.0, 0.63),
    "soil": make_mat("MAT_Tierra", "#5E483C", 0.0, 0.8),
    "solar": make_mat("MAT_Panel_Solar", "#0F2D48", 0.48, 0.22, "#157BB7", 0.38),
    "glow_cyan": make_mat("MAT_Glow_Cian", "#11BDE4", 0.0, 0.28, "#16D9FF", 4.2),
    "glow_coral": make_mat("MAT_Glow_Coral", "#FF405B", 0.0, 0.27, "#FF3D59", 4.5),
    "glow_warm": make_mat("MAT_Glow_Ambar", "#FFD594", 0.0, 0.32, "#FFD18A", 2.5),
    "glow_white": make_mat("MAT_Glow_Hielo", "#B6F2FF", 0.0, 0.3, "#A9EEFF", 3.2),
    "glow_green": make_mat("MAT_Glow_Menta", "#45E7B1", 0.0, 0.3, "#49F2BD", 3.4),
    "screen": make_mat("MAT_Pantalla", "#115B8A", 0.0, 0.22, "#19BFFF", 2.1),
    "screen_amber": make_mat("MAT_Pantalla_Ambar", "#7B4E22", 0.0, 0.26, "#FFB55A", 1.9),
    "glass": make_mat("MAT_Vidrio_Aqua", "#85E0EA", 0.0, 0.16, "#5AC9DE", 0.45, 0.23),
    "glass_coral": make_mat("MAT_Vidrio_Coral", "#FF8C9B", 0.0, 0.18, "#FF6F86", 0.42, 0.22),
    "glass_clear": make_mat("MAT_Vidrio_Fachada_BL", "#5BA4C0", 0.0, 0.10, "#4FA1C6", 0.18, 0.14),
    "black": make_mat("MAT_Negro_Panel", "#071019", 0.12, 0.36),
}

# ---------------------------------------------------------------------------
# PRIMITIVAS
# ---------------------------------------------------------------------------
COUNTS = {"objects": 0}


def _finish(name, bm, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), smooth=False):
    me = bpy.data.meshes.new(name + "_m")
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    if mat is not None:
        me.materials.append(mat)
    if parent is not None:
        ob.parent = parent
    COUNTS["objects"] += 1
    return ob


def box(name, size, loc, mat, parent, rot=(0, 0, 0), bevel=0.0, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=list(bm.verts))
    if bevel > 0:
        try:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, affect="EDGES", clamp_overlap=True)
        except TypeError:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, clamp_overlap=True)
    return _finish(name, bm, mat, parent, loc, rot)


def cyl(name, radius, depth, loc, mat, parent, segments=20, radius2=None, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius if radius2 is None else radius2, depth=depth)
    return _finish(name, bm, mat, parent, loc, rot, smooth)


def ico(name, radius, loc, mat, parent, scale=(1, 1, 1), subdiv=2, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=list(bm.verts))
    return _finish(name, bm, mat, parent, loc, (0, 0, 0), smooth)


def empty(name, loc=(0, 0, 0)):
    ob = bpy.data.objects.new(name, None)
    col.objects.link(ob)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 0.35
    ob.location = loc
    return ob


def rot_xy(x, y, cx, cy, angle):
    c, s = math.cos(angle), math.sin(angle)
    return (cx + x * c - y * s, cy + x * s + y * c)


def plant(prefix, x, y, z, parent, v=0, s=1.0):
    pot_col = MAT["charcoal"] if v % 2 == 0 else MAT["ivory"]
    cyl(prefix + "_maceta", 0.23 * s, 0.38 * s, (x, y, z + 0.19 * s), pot_col, parent, segments=18, radius2=0.29 * s)
    cyl(prefix + "_tallo", 0.035 * s, 0.45 * s, (x, y, z + 0.55 * s), MAT["wood_dark"], parent, segments=10)
    ico(prefix + "_follajeA", 0.38 * s, (x, y, z + 1.02 * s), MAT["green"], parent, scale=(0.92, 0.9, 1.15), subdiv=2)
    ico(prefix + "_follajeB", 0.27 * s, (x + 0.22 * s, y - 0.06 * s, z + 1.22 * s), MAT["green_light"], parent, scale=(1, 0.9, 1.06), subdiv=2)
    ico(prefix + "_follajeC", 0.23 * s, (x - 0.20 * s, y + 0.05 * s, z + 0.91 * s), MAT["green_dark"], parent, scale=(1, 1, 0.9), subdiv=1)


def chair(prefix, x, y, z, parent, angle=0.0, color="teal", s=1.0):
    def at(px, py, pz):
        xx, yy = rot_xy(px * s, py * s, x, y, angle)
        return (xx, yy, z + pz * s)
    cmat = MAT[color]
    cyl(prefix + "_eje", 0.055 * s, 0.42 * s, at(0, 0, 0.21), MAT["darkmetal"], parent, segments=10)
    cyl(prefix + "_base", 0.24 * s, 0.045 * s, at(0, 0, 0.025), MAT["charcoal"], parent, segments=18)
    box(prefix + "_asiento", (0.48 * s, 0.46 * s, 0.13 * s), at(0, 0, 0.50), cmat, parent, rot=(0, 0, angle), bevel=0.055 * s, seg=2)
    box(prefix + "_espaldar", (0.48 * s, 0.10 * s, 0.48 * s), at(0, -0.21, 0.78), cmat, parent, rot=(0, 0, angle), bevel=0.055 * s, seg=2)


def stool(prefix, x, y, z, parent, color="teal"):
    cyl(prefix + "_base", 0.21, 0.045, (x, y, z + 0.022), MAT["charcoal"], parent, segments=18)
    cyl(prefix + "_eje", 0.036, 0.50, (x, y, z + 0.27), MAT["metal"], parent, segments=10)
    cyl(prefix + "_asiento", 0.24, 0.13, (x, y, z + 0.575), MAT[color], parent, segments=24)


def monitor(prefix, x, y, zbase, parent, w=0.62, h=0.38, color="cyan", angle=0.0):
    # La pantalla mira hacia -Y (cámara); se admite rotación opcional.
    def at(px, py, pz):
        xx, yy = rot_xy(px, py, x, y, angle)
        return (xx, yy, zbase + pz)
    mat = MAT["screen"] if color == "cyan" else MAT["screen_amber"]
    box(prefix + "_pie", (0.25, 0.17, 0.035), at(0, 0, 0.02), MAT["darkmetal"], parent, rot=(0, 0, angle), bevel=0.015)
    box(prefix + "_cuello", (0.055, 0.045, 0.19), at(0, 0.025, 0.125), MAT["darkmetal"], parent, rot=(0, 0, angle))
    box(prefix + "_marco", (w + 0.075, 0.055, h + 0.075), at(0, 0, 0.30 + h / 2), MAT["black"], parent, rot=(0, 0, angle), bevel=0.04, seg=2)
    box(prefix + "_pantalla", (w, 0.035, h), at(0, -0.035, 0.30 + h / 2), mat, parent, rot=(0, 0, angle), bevel=0.025, seg=2)


def desk(prefix, x, y, z, parent, w=1.65, d=0.76, angle=0.0, top="wood", monitor_on=True, monitor_color="cyan"):
    c, s = math.cos(angle), math.sin(angle)
    def at(px, py, pz):
        xx, yy = rot_xy(px, py, x, y, angle)
        return (xx, yy, z + pz)
    box(prefix + "_tablero", (w, d, 0.085), at(0, 0, 0.77), MAT[top], parent, rot=(0, 0, angle), bevel=0.045, seg=2)
    for j, sx in enumerate((-1, 1)):
        box(prefix + f"_lateral{j}", (0.075, d * 0.78, 0.70), at(sx * (w / 2 - 0.07), 0, 0.39), MAT["darkmetal"], parent, rot=(0, 0, angle), bevel=0.025)
    if monitor_on:
        monitor(prefix + "_pantalla", at(-w * 0.11, 0.10, 0)[0], at(-w * 0.11, 0.10, 0)[1], z + 0.815, parent, color=monitor_color, angle=angle)
    box(prefix + "_teclado", (w * 0.33, 0.18, 0.025), at(0.18 * w, -0.10, 0.826), MAT["ivory"], parent, rot=(0, 0, angle), bevel=0.012)


def rack(prefix, x, y, z, parent, accent="cyan", h=2.1, w=0.63, d=0.8):
    box(prefix + "_cuerpo", (w, d, h), (x, y, z + h / 2), MAT["darkmetal"], parent, bevel=0.055, seg=2)
    # Frente del rack hacia -Y. Tiras emisivas y rejillas estilizadas.
    front = y - d / 2 - 0.005
    box(prefix + "_panel", (w - 0.12, 0.035, h - 0.20), (x, front, z + h / 2), MAT["black"], parent, bevel=0.025)
    lmat = MAT["glow_" + accent]
    for k in range(5):
        zz = z + 0.42 + k * 0.30
        box(prefix + f"_luz{k}", (w * 0.46, 0.025, 0.035), (x - w * 0.10, front - 0.027, zz), lmat, parent)
    for k in range(4):
        zz = z + 0.42 + k * 0.36
        box(prefix + f"_linea{k}", (w * 0.24, 0.025, 0.022), (x + w * 0.18, front - 0.025, zz), MAT["metal"], parent)
    box(prefix + "_tapa", (w + 0.04, d + 0.04, 0.08), (x, y, z + h + 0.04), MAT["metal"], parent, bevel=0.035)


def slab_and_shell(i, root, accent="cyan"):
    p = f"N{i:02d}"
    box(p + "_Losa", (W, D, FLOOR_TOP), (0, 0, FLOOR_TOP / 2), MAT["slab"], root, bevel=0.10, seg=3)
    # Superficie de piso ligeramente elevada para captar luz.
    box(p + "_Piso", (W - 0.30, D - 0.30, 0.022), (0, 0, FLOOR_TOP + 0.011), MAT["slab_edge"], root, bevel=0.035, seg=1)
    zline = 0.145
    t = 0.065
    box(p + "_PerfilFrontal", (W + 0.06, t, t), (0, -D / 2 - 0.009, zline), MAT["glow_" + accent], root)
    box(p + "_PerfilIzq", (t, D, t), (-W / 2 - 0.009, 0, zline), MAT["glow_" + accent], root)
    box(p + "_PerfilDer", (t, D, t), (W / 2 + 0.009, 0, zline), MAT["glow_" + accent], root)
    # Muro posterior con ventilas de luz cálida.
    box(p + "_MuroPosterior", (W - 0.45, 0.18, H - 0.34), (0, D / 2 - 0.16, FLOOR_TOP + (H - 0.34) / 2 - 0.005), MAT["wall"], root, bevel=0.035)
    box(p + "_MuroLateralIzq", (0.18, D - 0.4, H - 0.34), (-W / 2 + 0.16, 0, FLOOR_TOP + (H - 0.34) / 2 - 0.005), MAT["wall"], root, bevel=0.035)
    # Ventanales iluminados en el muro del fondo.
    for k, xpos in enumerate((-5.45, -3.25, -1.05, 1.15, 3.35, 5.55)):
        box(p + f"_Ventanal{k}", (1.42, 0.045, 1.32), (xpos, D / 2 - 0.265, 1.86), MAT["glow_warm"] if k % 3 else MAT["screen"], root, bevel=0.035)
        box(p + f"_Parteluz{k}", (0.045, 0.07, 1.48), (xpos + 0.81, D / 2 - 0.275, 1.86), MAT["darkmetal"], root)
    # Columnas del frente y del costado derecho; el vidrio se añade en Three.js.
    for k, xx in enumerate((-W / 2 + 0.08, -3.9, 0.0, 3.9, W / 2 - 0.08)):
        box(p + f"_ColumnaFrente{k}", (0.11, 0.14, H - 0.10), (xx, -D / 2 + 0.04, FLOOR_TOP + (H - 0.26) / 2), MAT["darkmetal"], root, bevel=0.03)
    for k, yy in enumerate((-D / 2 + 0.04, 0.0, D / 2 - 0.08)):
        box(p + f"_ColumnaDer{k}", (0.13, 0.11, H - 0.10), (W / 2 - 0.04, yy, FLOOR_TOP + (H - 0.26) / 2), MAT["darkmetal"], root, bevel=0.03)
    # Luminarias lineales cálidas bajo el techo.
    for k, xpos in enumerate((-4.5, 0.0, 4.5)):
        box(p + f"_Luminaria{k}", (2.2, 0.075, 0.045), (xpos, 0.15, H - 0.14), MAT["glow_warm"], root, bevel=0.025)


# ---------------------------------------------------------------------------
# PISO 01 — ACCESO Y RECEPCIÓN + SALA TÉCNICA
# ---------------------------------------------------------------------------
r1 = empty("NIVEL_01", (0, 0, BASE_Z))
r1["piso"] = 1; r1["nombre"] = FLOOR_NAMES[0]; r1["slug"] = FLOOR_SLUGS[0]
slab_and_shell(1, r1, "coral")
# Alfombra circular de recepción
cyl("N1_Alfombra", 2.55, 0.014, (-3.55, -2.55, FLOOR_TOP + 0.018), MAT["teal_dark"], r1, segments=64)
cyl("N1_AlfombraAro", 2.15, 0.016, (-3.55, -2.55, FLOOR_TOP + 0.026), MAT["charcoal"], r1, segments=64)
# Mostrador de recepción
box("N1_RecepcionCuerpo", (4.25, 0.72, 0.92), (-3.55, -2.35, FLOOR_TOP + 0.46), MAT["wood_dark"], r1, bevel=0.11, seg=3)
box("N1_RecepcionTapa", (4.45, 0.88, 0.10), (-3.55, -2.35, FLOOR_TOP + 0.969), MAT["ivory"], r1, bevel=0.065, seg=3)
box("N1_RecepcionLuz", (3.8, 0.035, 0.065), (-3.55, -2.735, FLOOR_TOP + 0.30), MAT["glow_coral"], r1)
monitor("N1_RecepcionPantalla", -3.9, -2.33, FLOOR_TOP + 1.02, r1, w=0.72, h=0.40)
# Sillas de espera: dos filas de tres, frente a la cámara
for row, yy in enumerate((-2.35, -1.15)):
    for k, xx in enumerate((1.1, 2.1, 3.1)):
        chair(f"N1_Espera_{row}_{k}", xx, yy, FLOOR_TOP, r1, angle=math.pi, color="teal" if (row + k) % 2 == 0 else "coral", s=0.94)
# Mesa auxiliar y plantas de recepción
cyl("N1_MesitaBase", 0.07, 0.64, (2.1, -1.75, FLOOR_TOP + 0.32), MAT["darkmetal"], r1, segments=14)
cyl("N1_MesitaTapa", 0.48, 0.06, (2.1, -1.75, FLOOR_TOP + 0.67), MAT["wood"], r1, segments=28)
plant("N1_PlantaAcceso", -6.55, -3.75, FLOOR_TOP, r1, v=1, s=1.06)
plant("N1_PlantaEspera", 6.55, -3.55, FLOOR_TOP, r1, v=0, s=0.94)
plant("N1_PlantaRecepcion", -6.6, -0.55, FLOOR_TOP, r1, v=0, s=0.85)
# Sala técnica: base oscura, borde luminoso, rack y fortigate estilizado
box("N1_SalaTecnicaPiso", (4.75, 3.42, 0.028), (4.98, 2.45, FLOOR_TOP + 0.025), MAT["black"], r1, bevel=0.035)
for k, (sx, sz, lx, lz) in enumerate(((4.68, 0.04, 4.98, 0.79), (4.68, 0.04, 4.98, 4.08), (0.04, 3.30, 2.64, 2.46), (0.04, 3.30, 7.32, 2.46))):
    box(f"N1_SalaTecnicaBorde{k}", (sx, sz, 0.035), (lx, lz, FLOOR_TOP + 0.055), MAT["glow_cyan"], r1)
rack("N1_RackA", 6.38, 3.66, FLOOR_TOP, r1, accent="cyan", h=2.05, w=0.58, d=0.72)
rack("N1_RackB", 7.04, 3.66, FLOOR_TOP, r1, accent="coral", h=2.05, w=0.54, d=0.72)
# Banco técnico y equipo de borde FortiGate-100F estilizado
box("N1_BancoTecnico", (3.45, 0.92, 0.105), (4.62, 1.58, FLOOR_TOP + 0.72), MAT["darkmetal"], r1, bevel=0.055, seg=2)
for k, xx in enumerate((3.10, 6.14)):
    box(f"N1_BancoPata{k}", (0.11, 0.72, 0.67), (xx, 1.58, FLOOR_TOP + 0.34), MAT["metal"], r1, bevel=0.025)
box("N1_FORTIGATE_100F", (1.22, 0.54, 0.125), (4.36, 1.53, FLOOR_TOP + 0.838), MAT["charcoal"], r1, bevel=0.055, seg=3)
box("N1_FG_BordeRojo", (1.10, 0.032, 0.036), (4.36, 1.242, FLOOR_TOP + 0.864), MAT["glow_coral"], r1, bevel=0.015)
for k, xx in enumerate((3.97, 4.15, 4.33, 4.55, 4.73, 4.84)):
    box(f"N1_FG_LED{k}", (0.045, 0.03, 0.029), (xx, 1.249, FLOOR_TOP + 0.816), MAT["glow_cyan"] if k % 3 else MAT["glow_green"], r1)
for k, xx in enumerate((3.82, 4.02, 4.22, 4.42, 4.62, 4.82)):
    box(f"N1_FG_Vent{k}", (0.09, 0.02, 0.020), (xx, 1.247, FLOOR_TOP + 0.887), MAT["metal"], r1)
# Halo de anclaje para el hotspot del equipo (también sirve de baliza).
cyl("N1_ANCLA_FORTIGATE", 0.34, 0.018, (4.36, 1.52, FLOOR_TOP + 0.908), MAT["glow_coral"], r1, segments=40)
box("N1_FG_EtiquetaBase", (1.42, 0.6, 0.035), (4.36, 1.53, FLOOR_TOP + 0.758), MAT["teal_dark"], r1, bevel=0.04)
monitor("N1_NOC_PantallaA", 5.72, 1.76, FLOOR_TOP + 0.78, r1, w=1.02, h=0.60, color="cyan")
# Sillas técnicas y mesa auxiliar
chair("N1_SillaNOC", 4.55, 2.30, FLOOR_TOP, r1, angle=0.0, color="teal")
stool("N1_TabureteTecnico", 5.92, 2.22, FLOOR_TOP, r1, color="coral")

# ---------------------------------------------------------------------------
# PISO 02 — ADMINISTRACIÓN
# ---------------------------------------------------------------------------
r2 = empty("NIVEL_02", (0, 0, BASE_Z + H))
r2["piso"] = 2; r2["nombre"] = FLOOR_NAMES[1]; r2["slug"] = FLOOR_SLUGS[1]
slab_and_shell(2, r2, "cyan")
# Puestos de trabajo
for row, yy in enumerate((-2.05, -0.10)):
    for k, xx in enumerate((-5.0, -2.72, -0.44)):
        desk(f"N2_Puesto_{row}_{k}", xx, yy, FLOOR_TOP, r2, w=1.66, d=0.76, monitor_color="cyan" if (row + k) % 3 else "amber")
        chair(f"N2_Silla_{row}_{k}", xx + 0.02, yy + 0.68, FLOOR_TOP, r2, angle=0.0, color="teal" if (row + k) % 2 == 0 else "coral", s=0.92)
# Mueble bajo con frentes iluminados al fondo
for k, xx in enumerate((-4.5, -2.6, -0.7)):
    box(f"N2_Mueble_{k}", (1.72, 0.55, 1.15), (xx, 4.12, FLOOR_TOP + 0.575), MAT["wall_light"], r2, bevel=0.055)
    box(f"N2_MuebleLuz_{k}", (1.38, 0.035, 0.055), (xx, 3.825, FLOOR_TOP + 0.86), MAT["glow_warm"], r2)
# Zona de reunion a la derecha
cyl("N2_MesaReunion", 1.24, 0.095, (4.55, 0.35, FLOOR_TOP + 0.775), MAT["wood"], r2, segments=48)
cyl("N2_MesaReunionPie", 0.18, 0.70, (4.55, 0.35, FLOOR_TOP + 0.37), MAT["darkmetal"], r2, segments=20)
for k, ang in enumerate((-45, 45, 135, 225)):
    a = math.radians(ang)
    chair(f"N2_SillaReunion{k}", 4.55 + 1.9 * math.cos(a), 0.35 + 1.9 * math.sin(a), FLOOR_TOP, r2, angle=a + math.pi / 2, color="teal" if k % 2 == 0 else "coral", s=0.94)
plant("N2_PlantaFondo", 6.55, 3.65, FLOOR_TOP, r2, v=1, s=0.96)
plant("N2_PlantaFrente", -6.55, -3.72, FLOOR_TOP, r2, v=0, s=0.86)
plant("N2_PlantaReunion", 6.65, -3.35, FLOOR_TOP, r2, v=1, s=0.76)
# Lampara colgante sobre mesa de reunión
cyl("N2_LamparaCable", 0.022, 0.80, (4.55, 0.35, H - 0.54), MAT["darkmetal"], r2, segments=8)
ico("N2_LamparaFoco", 0.24, (4.55, 0.35, H - 0.98), MAT["glow_warm"], r2, scale=(1, 1, 0.62), subdiv=2)

# ---------------------------------------------------------------------------
# PISO 03 — CONSULTORIOS
# ---------------------------------------------------------------------------
r3 = empty("NIVEL_03", (0, 0, BASE_Z + 2 * H))
r3["piso"] = 3; r3["nombre"] = FLOOR_NAMES[2]; r3["slug"] = FLOOR_SLUGS[2]
slab_and_shell(3, r3, "coral")
centers = [-5.68, -1.92, 1.84, 5.56]
for k, xc in enumerate(centers):
    # División acogedora en vidrio traslúcido y zócalo claro.
    if k < 3:
        xb = (xc + centers[k + 1]) / 2
        box(f"N3_Divisor_{k}", (0.075, 5.9, 1.12), (xb, 0.25, FLOOR_TOP + 0.56), MAT["glass"], r3, bevel=0.035)
        box(f"N3_Zocalo_{k}", (0.11, 5.9, 0.11), (xb, 0.25, FLOOR_TOP + 0.065), MAT["wall_light"], r3, bevel=0.03)
    # Camilla clínica
    xb = xc + 0.90; yb = 0.53
    box(f"N3_CamillaBase{k}", (0.98, 2.12, 0.25), (xb, yb, FLOOR_TOP + 0.37), MAT["teal_dark"], r3, bevel=0.075, seg=3)
    box(f"N3_Colchon{k}", (0.93, 2.04, 0.19), (xb, yb, FLOOR_TOP + 0.60), MAT["ivory"], r3, bevel=0.095, seg=3)
    box(f"N3_Almohada{k}", (0.58, 0.34, 0.105), (xb, yb + 0.78, FLOOR_TOP + 0.735), MAT["wall_light"], r3, bevel=0.08, seg=3)
    box(f"N3_Manta{k}", (0.92, 0.72, 0.032), (xb, yb - 0.50, FLOOR_TOP + 0.708), MAT["teal"] if k % 2 else MAT["coral"], r3, bevel=0.025)
    # Escritorio clínico, monitor y silla
    desk(f"N3_Escritorio{k}", xc - 0.72, -1.88, FLOOR_TOP, r3, w=1.34, d=0.64, monitor_color="cyan" if k % 2 else "amber")
    chair(f"N3_Silla{k}", xc - 0.70, -2.48, FLOOR_TOP, r3, angle=math.pi, color="teal" if k % 2 else "coral", s=0.88)
    # Gabinete auxiliar y detalle verde
    box(f"N3_Gabinete{k}", (0.72, 0.46, 1.16), (xc - 1.02, 3.42, FLOOR_TOP + 0.58), MAT["wall_light"], r3, bevel=0.055)
    box(f"N3_GabineteLuz{k}", (0.50, 0.035, 0.035), (xc - 1.02, 3.185, FLOOR_TOP + 0.88), MAT["glow_cyan"], r3)
    if k in (0, 3):
        plant(f"N3_Planta{k}", xc - 1.02, 1.24, FLOOR_TOP, r3, v=1, s=0.60)

# ---------------------------------------------------------------------------
# PISO 04 — LABORATORIO CLÍNICO
# ---------------------------------------------------------------------------
r4 = empty("NIVEL_04", (0, 0, BASE_Z + 3 * H))
r4["piso"] = 4; r4["nombre"] = FLOOR_NAMES[3]; r4["slug"] = FLOOR_SLUGS[3]
slab_and_shell(4, r4, "cyan")
# Mueble bajo continuo al fondo con mesón claro
for k, xx in enumerate((-5.62, -3.48, -1.34, 0.80, 2.94, 5.08)):
    box(f"N4_MuebleFondo{k}", (2.02, 0.78, 0.84), (xx, 4.03, FLOOR_TOP + 0.42), MAT["teal_dark"] if k % 2 else MAT["charcoal"], r4, bevel=0.055)
box("N4_MesonFondo", (13.05, 0.88, 0.095), (0, 3.99, FLOOR_TOP + 0.89), MAT["ivory"], r4, bevel=0.055, seg=2)
# Analizadores estilizados
analyzers = [(-5.1, 3.78, 0.92, 0.62, 0.90, "cyan"), (-3.85, 3.86, 0.58, 0.48, 0.68, "amber"), (-.55, 3.83, 1.02, 0.64, 1.08, "cyan"), (1.34, 3.82, 0.98, 0.62, 0.94, "cyan"), (4.02, 3.84, 0.78, 0.52, 0.82, "amber")]
for k, (xx, yy, ww, dd, hh, colr) in enumerate(analyzers):
    zz = FLOOR_TOP + 0.94 + hh / 2
    box(f"N4_Analizador{k}", (ww, dd, hh), (xx, yy, zz), MAT["wall_light"], r4, bevel=0.07, seg=3)
    box(f"N4_AnalizadorVentana{k}", (ww * 0.63, 0.03, hh * 0.40), (xx, yy - dd / 2 - 0.018, zz + hh * 0.12), MAT["screen"] if colr == "cyan" else MAT["screen_amber"], r4, bevel=0.03)
    box(f"N4_AnalizadorLuz{k}", (ww * 0.55, 0.03, 0.035), (xx, yy - dd / 2 - 0.021, zz - hh * 0.24), MAT["glow_coral"] if k % 2 else MAT["glow_cyan"], r4)
# Dos islas centrales
for k, (xx, ww) in enumerate(((-2.42, 5.35), (3.37, 4.45))):
    yy = -0.55
    box(f"N4_IslaBase{k}", (ww, 1.11, 0.82), (xx, yy, FLOOR_TOP + 0.42), MAT["charcoal"], r4, bevel=0.055, seg=2)
    box(f"N4_IslaMeson{k}", (ww + 0.10, 1.20, 0.10), (xx, yy, FLOOR_TOP + 0.89), MAT["ivory"], r4, bevel=0.06, seg=2)
    # Cajoneras con líneas turquesa
    for j in (-1, 0, 1):
        box(f"N4_Cajonera_{k}_{j}", (ww * 0.22, 0.045, 0.055), (xx + j * ww * 0.27, yy - 0.566, FLOOR_TOP + 0.58), MAT["glow_cyan"] if j == 0 else MAT["teal"], r4)
# Gradillas con tubos de muestra sobre las islas
for g, (gx, gy) in enumerate(((-4.0, -0.54), (-1.95, -0.54), (0.18, -0.54), (2.4, -0.54), (4.35, -0.54))):
    box(f"N4_Gradilla{g}", (0.72, 0.30, 0.055), (gx, gy, FLOOR_TOP + 0.97), MAT["darkmetal"], r4, bevel=0.025)
    for t in range(5):
        colr = ("coral", "cyan", "amber", "green", "cyan")[(g + t) % 5]
        tc = MAT["glow_" + ("warm" if colr == "amber" else colr)] if colr in ("cyan", "coral", "green") else MAT["screen_amber"]
        cyl(f"N4_Tubo_{g}_{t}", 0.036, 0.24, (gx - 0.24 + t * 0.12, gy, FLOOR_TOP + 1.11), tc, r4, segments=10)
# Taburetes
for k, xx in enumerate((-3.5, -1.4, 2.28, 4.2)):
    stool(f"N4_Taburete{k}", xx, -1.62, FLOOR_TOP, r4, color="teal" if k % 2 else "coral")
plant("N4_PlantaA", -6.5, -3.72, FLOOR_TOP, r4, v=0, s=0.90)
plant("N4_PlantaB", 6.48, -3.65, FLOOR_TOP, r4, v=1, s=0.86)

# ---------------------------------------------------------------------------
# PISO 05 — EDUCACIÓN Y BIENESTAR / AUDITORIO
# ---------------------------------------------------------------------------
r5 = empty("NIVEL_05", (0, 0, BASE_Z + 4 * H))
r5["piso"] = 5; r5["nombre"] = FLOOR_NAMES[4]; r5["slug"] = FLOOR_SLUGS[4]
slab_and_shell(5, r5, "warm")
# Escenario y gran pantalla
box("N5_Escenario", (8.8, 2.18, 0.26), (-1.35, 3.35, FLOOR_TOP + 0.13), MAT["wood_dark"], r5, bevel=0.085, seg=3)
box("N5_EscenarioFrente", (8.4, 0.035, 0.065), (-1.35, 2.25, FLOOR_TOP + 0.145), MAT["glow_coral"], r5)
box("N5_PantallaMarco", (5.65, 0.11, 2.13), (-1.35, D / 2 - 0.305, FLOOR_TOP + 1.88), MAT["black"], r5, bevel=0.07, seg=2)
box("N5_PantallaPrincipal", (5.25, 0.04, 1.73), (-1.35, D / 2 - 0.372, FLOOR_TOP + 1.88), MAT["screen"], r5, bevel=0.035, seg=2)
box("N5_PantallaDetalle", (2.15, 0.035, 0.27), (-2.78, D / 2 - 0.398, FLOOR_TOP + 1.27), MAT["glow_coral"], r5, bevel=0.035)
box("N5_PantallaLineaA", (2.2, 0.035, 0.075), (0.10, D / 2 - 0.398, FLOOR_TOP + 2.36), MAT["glow_white"], r5, bevel=0.02)
box("N5_PantallaLineaB", (1.45, 0.035, 0.06), (-0.55, D / 2 - 0.398, FLOOR_TOP + 2.13), MAT["glow_warm"], r5, bevel=0.02)
# Podio y atril
cyl("N5_AtrilBase", 0.29, 0.075, (-4.08, 3.12, FLOOR_TOP + 0.30), MAT["darkmetal"], r5, segments=24)
cyl("N5_AtrilFuste", 0.075, 0.84, (-4.08, 3.12, FLOOR_TOP + 0.70), MAT["metal"], r5, segments=14)
box("N5_AtrilTapa", (0.68, 0.44, 0.075), (-4.08, 3.12, FLOOR_TOP + 1.15), MAT["wood"], r5, rot=(math.radians(-20), 0, 0), bevel=0.05)
# Filas de sillas frente al escenario
for row, yy in enumerate((-2.72, -1.50, -0.28)):
    for k, xx in enumerate((-5.0, -3.78, -2.56, -1.34, -0.12, 1.10)):
        chair(f"N5_Butaca_{row}_{k}", xx, yy, FLOOR_TOP, r5, angle=0.0, color="coral" if row == 0 else ("teal" if row == 1 else "coral"), s=0.87)
# Puestos de café al costado derecho
for k, (cx, cy) in enumerate(((5.20, -2.15), (5.20, 0.25))):
    cyl(f"N5_MesaCafe{k}", 0.72, 0.075, (cx, cy, FLOOR_TOP + 0.74), MAT["wood"], r5, segments=36)
    cyl(f"N5_MesaCafePie{k}", 0.085, 0.70, (cx, cy, FLOOR_TOP + 0.36), MAT["metal"], r5, segments=14)
    for j, ang in enumerate((45, 135, 225, 315)):
        a = math.radians(ang)
        stool(f"N5_Taburete_{k}_{j}", cx + 0.92 * math.cos(a), cy + 0.92 * math.sin(a), FLOOR_TOP, r5, color="teal" if j % 2 == 0 else "coral")
plant("N5_PlantaLuz", -6.5, -3.62, FLOOR_TOP, r5, v=0, s=0.84)
plant("N5_PlantaFondo", 6.52, 3.55, FLOOR_TOP, r5, v=1, s=0.90)
# Lamparas colgantes sobre el escenario
for k, xx in enumerate((-3.6, -1.35, 0.9)):
    cyl(f"N5_LamparaCable{k}", 0.018, 0.86, (xx, 2.85, H - 0.54), MAT["darkmetal"], r5, segments=8)
    ico(f"N5_LamparaFoco{k}", 0.18, (xx, 2.85, H - 0.99), MAT["glow_warm"], r5, scale=(1, 1, 0.64), subdiv=2)

# ---------------------------------------------------------------------------
# PISO 06 — CENTRO DE DATOS + AZOTEA
# ---------------------------------------------------------------------------
r6 = empty("NIVEL_06", (0, 0, BASE_Z + 5 * H))
r6["piso"] = 6; r6["nombre"] = FLOOR_NAMES[5]; r6["slug"] = FLOOR_SLUGS[5]
slab_and_shell(6, r6, "cyan")
rack_xs = [-6.18, -5.34, -4.50, 3.72, 4.56, 5.40, 6.24]
for k, xx in enumerate(rack_xs):
    rack(f"N6_Rack{k}", xx, 3.0, FLOOR_TOP, r6, accent="cyan" if k % 3 else "coral", h=2.18, w=0.67, d=0.82)
# Isla de operación NOC en la zona frontal
box("N6_ConsolaCuerpo", (5.9, 1.05, 0.84), (-0.95, -1.62, FLOOR_TOP + 0.42), MAT["darkmetal"], r6, bevel=0.10, seg=3)
box("N6_ConsolaTapa", (6.1, 1.15, 0.095), (-0.95, -1.62, FLOOR_TOP + 0.885), MAT["black"], r6, bevel=0.065, seg=2)
box("N6_ConsolaLuz", (5.3, 0.035, 0.055), (-0.95, -2.165, FLOOR_TOP + 0.57), MAT["glow_cyan"], r6)
# Videowall de tres pantallas sobre la consola, orientadas hacia cámara
for k, (xx, colr, ww, hh) in enumerate(((-2.70, "cyan", 1.48, 0.73), (-1.02, "cyan", 1.48, 0.73), (0.66, "amber", 1.48, 0.73))):
    box(f"N6_VideoMarco{k}", (ww + 0.10, 0.08, hh + 0.10), (xx, -1.11, FLOOR_TOP + 1.52), MAT["black"], r6, bevel=0.055, seg=2)
    box(f"N6_VideoPantalla{k}", (ww, 0.04, hh), (xx, -1.17, FLOOR_TOP + 1.52), MAT["screen"] if colr == "cyan" else MAT["screen_amber"], r6, bevel=0.035)
    # Barras gráficas abstractas en la pantalla
    for j in range(4):
        box(f"N6_VideoBarra_{k}_{j}", (0.11, 0.028, 0.10 + 0.055 * ((j + k) % 4)), (xx - 0.46 + j * 0.28, -1.205, FLOOR_TOP + 1.29 + 0.025 * j), MAT["glow_white"] if k != 1 else MAT["glow_coral"], r6)
# Dos sillas de operador
chair("N6_OperadorA", -1.68, -2.43, FLOOR_TOP, r6, angle=0.0, color="teal", s=0.95)
chair("N6_OperadorB", -0.20, -2.43, FLOOR_TOP, r6, angle=0.0, color="teal", s=0.95)
# Mesa lateral de diagnostico
desk("N6_MesaDiagnostico", 5.42, -0.62, FLOOR_TOP, r6, w=2.05, d=0.84, monitor_color="cyan")
chair("N6_SillaDiagnostico", 5.44, 0.12, FLOOR_TOP, r6, angle=0.0, color="coral", s=0.9)
plant("N6_PlantaNOC", 6.68, -3.68, FLOOR_TOP, r6, v=1, s=0.74)
# --- Azotea, mismo nodo móvil del último nivel
zr = H + FLOOR_TOP
box("N6_AzoteaLosa", (W + 0.32, D + 0.32, 0.24), (0, 0, H + 0.12), MAT["slab"], r6, bevel=0.12, seg=3)
box("N6_AzoteaPiso", (W - 0.28, D - 0.28, 0.026), (0, 0, zr + 0.013), MAT["teal_dark"], r6, bevel=0.03)
for k, (sx, sy, x, y) in enumerate(((W + .36, .07, 0, -D / 2 - .16), (.07, D + .32, W / 2 + .16, 0), (.07, D + .32, -W / 2 - .16, 0))):
    box(f"N6_AzoteaBorde{k}", (sx, sy, 0.06), (x, y, H + 0.155), MAT["glow_cyan"], r6)
# Pérgola de madera
px0, px1, py0, py1 = -6.05, -1.55, -2.15, 1.15
for k, (xx, yy) in enumerate(((px0, py0), (px1, py0), (px0, py1), (px1, py1))):
    box(f"N6_PergolaPoste{k}", (0.12, 0.12, 1.74), (xx, yy, zr + 0.87), MAT["wood_dark"], r6, bevel=0.025)
for k, yy in enumerate((py0, py1)):
    box(f"N6_PergolaVigaY{k}", (px1 - px0 + 0.42, 0.10, 0.12), ((px0 + px1) / 2, yy, zr + 1.78), MAT["wood_dark"], r6, bevel=0.03)
for k, xx in enumerate((px0, px1)):
    box(f"N6_PergolaVigaX{k}", (0.10, py1 - py0 + 0.25, 0.12), (xx, (py0 + py1) / 2, zr + 1.78), MAT["wood_dark"], r6, bevel=0.03)
for k in range(7):
    yy = py0 + 0.24 + k * (py1 - py0 - 0.48) / 6
    box(f"N6_PergolaListon{k}", (px1 - px0 + 0.56, 0.075, 0.065), ((px0 + px1) / 2, yy, zr + 1.88), MAT["wood"], r6, bevel=0.022)
# Muebles lounge bajo pérgola
for k, xx in enumerate((-4.85, -3.35)):
    box(f"N6_LoungeBase{k}", (1.12, 0.76, 0.34), (xx, -0.55, zr + 0.20), MAT["charcoal"], r6, bevel=0.11, seg=3)
    box(f"N6_LoungeCojin{k}", (1.02, 0.68, 0.15), (xx, -0.55, zr + 0.43), MAT["coral"] if k == 0 else MAT["teal"], r6, bevel=0.10, seg=3)
    box(f"N6_LoungeRespaldo{k}", (1.02, 0.17, 0.48), (xx, -0.93, zr + 0.61), MAT["charcoal"], r6, bevel=0.07, seg=2)
cyl("N6_LoungeMesita", 0.40, 0.055, (-4.10, 0.18, zr + 0.43), MAT["ivory"], r6, segments=28)
cyl("N6_LoungeMesitaPie", 0.065, 0.40, (-4.10, 0.18, zr + 0.22), MAT["darkmetal"], r6, segments=12)
# Huerto / jardineras en la azotea
for k, (xx, yy, ww, dd) in enumerate(((5.45, 2.96, 4.15, 0.66), (-1.45, 3.00, 3.35, 0.66))):
    box(f"N6_Jardinera{k}", (ww, dd, 0.42), (xx, yy, zr + 0.21), MAT["charcoal"], r6, bevel=0.075, seg=2)
    box(f"N6_JardineraTierra{k}", (ww - 0.16, dd - 0.12, 0.055), (xx, yy, zr + 0.435), MAT["soil"], r6, bevel=0.025)
    n = 6 if k == 0 else 4
    for j in range(n):
        fx = xx - ww * 0.36 + j * ww * 0.72 / max(n - 1, 1)
        ico(f"N6_Arbusto_{k}_{j}", 0.24 + 0.035 * (j % 2), (fx, yy + 0.05 * (-1) ** j, zr + 0.62), MAT["green"] if j % 2 else MAT["green_light"], r6, scale=(1, 1, 0.84), subdiv=2)
# Arreglo solar inclinado
for row, yy in enumerate((-1.55, 0.02)):
    for colidx, xx in enumerate((2.38, 3.78, 5.18, 6.58)):
        box(f"N6_PanelSolar_{row}_{colidx}", (1.22, 0.72, 0.055), (xx, yy, zr + 0.36 + row * 0.04), MAT["solar"], r6, rot=(math.radians(-22), 0, 0), bevel=0.045, seg=2)
        box(f"N6_PanelSolarMarco_{row}_{colidx}", (1.16, 0.035, 0.028), (xx, yy - 0.23, zr + 0.405 + row * 0.04), MAT["glow_cyan"], r6, rot=(math.radians(-22), 0, 0))
# Másta de comunicaciones en la azotea
cyl("N6_AntenaMastil", 0.055, 2.35, (7.0, 3.72, zr + 1.175), MAT["metal"], r6, segments=12)
for j, zz in enumerate((zr + 1.55, zr + 2.02)):
    cyl(f"N6_AntenaBrazo{j}", 0.025, 0.80, (7.0, 3.72, zz), MAT["metal"], r6, segments=8, rot=(math.radians(90), 0, 0))
ico("N6_AntenaBaliza", 0.10, (7.0, 3.72, zr + 2.43), MAT["glow_coral"], r6, subdiv=2)
plant("N6_AzoteaPlantaA", -6.55, -3.38, zr, r6, v=0, s=0.70)
plant("N6_AzoteaPlantaB", 1.06, -3.25, zr, r6, v=1, s=0.78)

# ---------------------------------------------------------------------------
# ESCENARIO: plaza, podio, árboles y tachones de luz
# ---------------------------------------------------------------------------
esc = empty("ESCENARIO")
box("ESCENARIO_Plaza", (27.0, 19.5, 0.38), (0, 0, -0.19), MAT["slab"], esc, bevel=0.38, seg=3)
box("ESCENARIO_Podio", (18.2, 12.1, 0.18), (0, 0, 0.09), MAT["wall"], esc, bevel=0.20, seg=3)
for k, (sx, sy, xx, yy) in enumerate(((18.8, 0.055, 0, -6.12), (18.8, 0.055, 0, 6.12), (0.055, 12.3, -9.42, 0), (0.055, 12.3, 9.42, 0))):
    box(f"ESCENARIO_Anillo{k}", (sx, sy, 0.038), (xx, yy, 0.008), MAT["glow_cyan"], esc)
# Arboles perimetrales (silueta)
def tree(prefix, x, y, h=2.1, s=1.0):
    cyl(prefix + "_tronco", 0.11 * s, h * 0.52, (x, y, h * 0.26), MAT["wood_dark"], esc, segments=12)
    ico(prefix + "_copaA", 0.80 * s, (x, y, h * 0.79), MAT["green"], esc, scale=(1.0, 0.92, 0.92), subdiv=2)
    ico(prefix + "_copaB", 0.55 * s, (x - 0.42 * s, y - 0.12 * s, h * 0.64), MAT["green_dark"], esc, scale=(1, 0.95, 0.95), subdiv=2)
    ico(prefix + "_copaC", 0.49 * s, (x + 0.48 * s, y + 0.10 * s, h * 0.66), MAT["green_light"], esc, scale=(1, 0.9, 0.9), subdiv=2)
for k, (xx, yy, hh, ss) in enumerate(((-11.3, -7.05, 2.25, 1.02), (11.55, -7.0, 2.05, 0.95), (-11.5, 7.1, 2.10, 0.98), (11.35, 7.15, 2.30, 1.0))):
    tree(f"ESCENARIO_Arbol{k}", xx, yy, hh, ss)
# Balizas de acogida alrededor del podio
for k, (xx, yy) in enumerate(((-8.35, -5.35), (8.35, -5.35), (-8.35, 5.35), (8.35, 5.35), (0, -5.62), (0, 5.62))):
    cyl(f"ESCENARIO_Baliza{k}", 0.075, 0.08, (xx, yy, 0.06), MAT["glow_coral"] if k % 2 == 0 else MAT["glow_cyan"], esc, segments=12)

# ---------------------------------------------------------------------------
# CÁMARA, LUCES Y RENDER DE PREVIEW EN EL .BLEND
# ---------------------------------------------------------------------------
def look_at(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def add_area(name, loc, target, energy, color, size):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.color = color
    ld.shape = "DISK"
    ld.size = size
    ob = bpy.data.objects.new(name, ld)
    light_col.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


kcam = bpy.data.cameras.new("CAM_Main")
kcam.lens = 48
cam = bpy.data.objects.new("CAM_Main", kcam)
light_col.objects.link(cam)
cam.location = (27.5, -35.0, 29.0)
look_at(cam, (0, 0, 10.0))
scene.camera = cam
add_area("LGT_Key", (15, -24, 31), (0, 0, 10), 5800, (0.76, 0.88, 1.0), 13)
add_area("LGT_Fill", (-20, -9, 20), (0, 0, 9), 3100, (1.0, 0.60, 0.41), 11)
add_area("LGT_Rim", (5, 18, 29), (0, 0, 11), 4200, (0.26, 0.75, 1.0), 10)
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.006, 0.012, 0.022, 1.0)
bg.inputs[1].default_value = 0.34
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.eevee.taa_render_samples = 32
scene.render.resolution_x = 1200
scene.render.resolution_y = 1350
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass

# Estadisticas y exportacion
bpy.context.view_layer.update()

# Optimización web: fusionar por nivel y material. Se preservan los objetos
# ancla que el visor necesita localizar por nombre después de cargar el GLB.
ANCLAS = ("N1_FORTIGATE_100F", "N1_ANCLA_FORTIGATE")
for root in (r1, r2, r3, r4, r5, r6, esc):
    grupos = {}
    for child in list(root.children):
        if child.type != "MESH" or child.name in ANCLAS:
            continue
        mat_name = child.data.materials[0].name if child.data.materials else "(sin material)"
        grupos.setdefault(mat_name, []).append(child)
    for mat_name, obs in grupos.items():
        if len(obs) < 2:
            continue
        for ob in bpy.context.view_layer.objects:
            ob.select_set(False)
        for ob in obs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.join()
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
bpy.context.view_layer.update()
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
tri = sum(max(0, len(o.data.polygons) * 2 - 4) for o in meshes)  # cota aproximada para mallas de cajas
META.write_text(json.dumps({
    "nombre": "Edificio conectado — maqueta conceptual",
    "niveles": [{"id": i + 1, "nombre": FLOOR_NAMES[i], "slug": FLOOR_SLUGS[i]} for i in range(6)],
    "unidades": "metros (1 blender unit = 1 m)",
    "geometria": {"ancho": W, "fondo": D, "altura_entre_pisos": H, "base_z": BASE_Z, "objetos_malla": len(meshes), "poligonos_aproximados": tri},
    "nota": "Maqueta conceptual e ilustrativa. La distribucion, ambientacion y flujos no corresponden a planos reales del cliente.",
    "exportado": "glTF 2.0 binario Y-up, materiales PBR y emisivos; sin luces ni camaras.",
}, ensure_ascii=False, indent=2), encoding="utf-8")

bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
bpy.ops.export_scene.gltf(
    filepath=str(GLB),
    export_format="GLB",
    export_apply=True,
    export_yup=True,
    export_materials="EXPORT",
    export_cameras=False,
    export_lights=False,
    export_extras=True,
    use_selection=False,
)
print("BUILD_OK", json.dumps({"glb": str(GLB), "glb_bytes": GLB.stat().st_size, "blend_bytes": BLEND.stat().st_size, "objects": COUNTS["objects"], "meshes": len(meshes), "poly_aprox": tri}))
