# -*- coding: utf-8 -*-
"""
gabung_final.py — Rumah Kaki Seribu (Mod Aki Aksa), versi FINAL dalam satu file.

Yang digabung:
  1. Bagian rumah (folder fp_v1_dinding_reza): atap, dinding + kisi kayu bulat + pintu,
     lantai, kaki seribu, tangga, pagar
  2. Lingkungan: tanah, jalan, rumput, bunga, semak, pohon, bukit (lingkungan_rumah.blend)
  3. Tekstur PBR baru (warna + normal map) dari textures/  (scripts/buat_tekstur.py)
  4. Pencahayaan Akmal — lighting_dinding.py (Muhammad Hilbran Akmal Abrar, 5025241052):
     preset Eksterior_Siang, Eksterior_Malam, Interior_Api, lampu pintu, api perapian
     berkedip. Di sini diterapkan ke model lengkap (bukan hanya dinding), arah langit
     diselaraskan dengan arah matahari, dan ditambah preset Eksterior_Sore.
  5. Perapian (tungku) dan kamera sudut dari prototipe three.js rumah.html

Hasil (folder fp_final):
  rumah_kaki_seribu_final.blend  -> buka di Blender 5.3+
  rumah_kaki_seribu_final.glb    -> dipakai index.html (viewer three.js)

Jalankan dari command line (JANGAN dari tab Scripting):
  blender --background --python scripts/gabung_final.py
"""
import bpy
import bmesh
import math
import os
from mathutils import Matrix, Vector

# ====================================================================
# 0) Lokasi folder
# ====================================================================
try:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    SCRIPT_DIR = os.getcwd()
FINAL_DIR = os.path.dirname(SCRIPT_DIR) if os.path.basename(SCRIPT_DIR) == "scripts" else SCRIPT_DIR
TEX_DIR = os.path.join(FINAL_DIR, "textures")


def cari_folder_bagian():
    kandidat = [os.path.join(os.path.dirname(FINAL_DIR), "fp_v1_dinding_reza"), FINAL_DIR]
    for k in kandidat:
        if all(os.path.exists(os.path.join(k, f)) for f in ("dinding_rumah.blend", "lingkungan_rumah.blend")):
            return k
    raise RuntimeError("Folder bagian (fp_v1_dinding_reza) tidak ditemukan: " + str(kandidat))


PART_DIR = cari_folder_bagian()
BLEND_OUT = os.path.join(FINAL_DIR, "rumah_kaki_seribu_final.blend")
GLB_OUT = os.path.join(FINAL_DIR, "rumah_kaki_seribu_final.glb")

BAGIAN = [
    ("atap_rumah.blend",       "Atap Rumah Kaki Seribu",       "Atap_Root"),
    ("dinding_rumah.blend",    "Dinding Rumah Kaki Seribu",    "Dinding_Root"),
    ("lantai_rumah.blend",     "Lantai Rumah Kaki Seribu",     "Lantai_Root"),
    ("kaki_rumah.blend",       "Penyangga Bawah Kaki Seribu",  "Kaki_Root"),
    ("tangga_rumah.blend",     "Tangga Rumah Kaki Seribu",     "Tangga_Root"),
    ("pagar_rumah.blend",      "Pagar Rumah Kaki Seribu",      "Pagar_Root"),
    ("lingkungan_rumah.blend", "Lingkungan Rumah Kaki Seribu", "Lingkungan_Root"),
]

LANTAI = 2.63          # permukaan lantai teras/dalam rumah
FLOOR = 2.6            # dasar dinding (konstanta FLOOR di script Akmal)
PINTU_BUKA = 0.55 * math.pi * 0.6   # pintu setengah terbuka seperti file Akmal (59,4 derajat)

print("=" * 70)
print("Folder bagian :", PART_DIR)
print("Folder final  :", FINAL_DIR)

# ====================================================================
# 1) Scene kosong
# ====================================================================
scn = bpy.context.scene
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for c in list(bpy.data.collections):
    bpy.data.collections.remove(c)
for blok in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.lights,
             bpy.data.cameras, bpy.data.curves, bpy.data.worlds):
    for item in list(blok):
        if item.users == 0:
            blok.remove(item)
for s in list(bpy.data.scenes):
    if s != scn:
        bpy.data.scenes.remove(s)
scn.name = "Eksterior_Siang"

master = bpy.data.collections.new("Rumah Kaki Seribu Final")
scn.collection.children.link(master)

# ====================================================================
# 2) Append semua bagian + lingkungan
# ====================================================================
for fname, colname, _ in BAGIAN:
    src = os.path.join(PART_DIR, fname)
    bpy.ops.wm.append(directory=os.path.join(src, "Collection"), filename=colname, link=False)
    c = bpy.data.collections.get(colname)
    if c is None:
        raise RuntimeError(f"Koleksi '{colname}' tidak ada di {fname}")
    if c.name in [x.name for x in scn.collection.children]:
        scn.collection.children.unlink(c)
    if c.name not in [x.name for x in master.children]:
        master.children.link(c)
    print(f"  [append] {fname:24s} -> {c.name}")


def dedupe(daftar, ganti):
    lihat, hapus = {}, []
    for item in daftar:
        dasar = item.name.split(".")[0]
        if dasar in lihat:
            ganti(item, lihat[dasar])
            hapus.append(item)
        else:
            lihat[dasar] = item
    for item in hapus:
        daftar.remove(item)
    return len(hapus)


def ganti_material(lama, baru):
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            for slot in ob.material_slots:
                if slot.material == lama:
                    slot.material = baru


def ganti_gambar(lama, baru):
    for m in bpy.data.materials:
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE" and n.image == lama:
                    n.image = baru


import shutil
for img in bpy.data.images:
    if img.name in ("tex_rumput.png", "tex_jalan.png"):
        tujuan = os.path.join(TEX_DIR, img.name)
        asal = os.path.join(PART_DIR, img.name)
        if os.path.exists(asal) and not os.path.exists(tujuan):
            shutil.copy(asal, tujuan)
        if os.path.exists(tujuan):
            img.filepath = tujuan

print(f"  [dedupe] {dedupe(bpy.data.materials, ganti_material)} material, "
      f"{dedupe(bpy.data.images, ganti_gambar)} gambar")

rumah_root = bpy.data.objects.new("Rumah_Root", None)
rumah_root.empty_display_size = 3.0
master.objects.link(rumah_root)
for _, _, rootname in BAGIAN:
    sub = bpy.data.objects[rootname]
    sub.parent = rumah_root

# ====================================================================
# 3) Material PBR baru (warna + normal map)
# ====================================================================
MATERIAL_PBR = {
    # material lama        : (tekstur,        roughness, metallic, kuat normal)
    "Kayu Bangunan":        ("kayu_bangunan", 0.78, 0.0, 1.0),
    "Kayu Oranye":          ("kayu_oranye",   0.62, 0.0, 1.0),
    "Kayu Kisi":            ("kayu_kisi",     0.70, 0.0, 1.0),
    "Papan Dinding":        ("papan_dinding", 0.80, 0.0, 1.0),
    "Papan Lantai":         ("papan_lantai",  0.75, 0.0, 1.0),
    "Kayu Pintu":           ("kayu_pintu",    0.70, 0.0, 1.0),
    "Seng Gelap":           ("seng_atap",     0.42, 0.55, 1.0),
    "Kayu Soffit":          ("soffit",        0.80, 0.0, 0.8),
    "Beton":                ("beton",         0.92, 0.0, 0.8),
    "Bata Anak Tangga":     ("bata",          0.90, 0.0, 0.8),
}


def gambar(nama, non_color=False):
    path = os.path.join(TEX_DIR, nama)
    if not os.path.exists(path):
        raise RuntimeError("Tekstur tidak ada: " + path + " (jalankan scripts/buat_tekstur.py)")
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    return img


def pasang_pbr(mat, tex, rough, metal, kuat):
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (620, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (280, 0)
    tw = nt.nodes.new("ShaderNodeTexImage"); tw.location = (-320, 180)
    tw.image = gambar(tex + "_warna.jpg"); tw.label = "Warna"
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.location = (-320, -180)
    tn.image = gambar(tex + "_normal.png", True); tn.label = "Normal map"
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (20, -180)
    nm.inputs["Strength"].default_value = kuat
    nt.links.new(tw.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal


for nama, (tex, r, m, k) in MATERIAL_PBR.items():
    mat = bpy.data.materials.get(nama)
    if mat is None:
        print("  [!] material tidak ditemukan:", nama)
        continue
    pasang_pbr(mat, tex, r, m, k)
    print(f"  [tekstur] {nama:18s} <- {tex}")


def pakai_node(idblok):
    try:
        idblok.use_nodes = True
    except Exception:
        pass
    return idblok.node_tree


def material_polos(nama, warna, rough=0.6, metal=0.0, emisi=None, kuat=0.0):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    nt = pakai_node(m)
    b = nt.nodes.get("Principled BSDF")
    if b is None:
        nt.nodes.clear()
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(b.outputs["BSDF"], o.inputs["Surface"])
    b.inputs["Base Color"].default_value = (*warna, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emisi:
        b.inputs["Emission Color"].default_value = (*emisi, 1)
        b.inputs["Emission Strength"].default_value = kuat
    return m


# ====================================================================
# 4) Perlengkapan: tungku perapian (dalam rumah) + lampu pintu
# ====================================================================
perl = bpy.data.collections.new("Perlengkapan Rumah")
master.children.link(perl)
perl_root = bpy.data.objects.new("Perlengkapan_Root", None)
perl.objects.link(perl_root)
perl_root.parent = rumah_root


def objek(nama, bm, mat, lokasi=(0, 0, 0)):
    me = bpy.data.meshes.new(nama)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(mat)
    ob = bpy.data.objects.new(nama, me)
    ob.location = lokasi
    perl.objects.link(ob)
    ob.parent = perl_root
    return ob


def bm_baru():
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    return bm


def kotak(sx, sy, sz, bm=None, mat=None):
    bm = bm or bm_baru()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((sx, sy, sz, 1)), calc_uvs=True)
    return bm


# alas tungku (tanah liat / beton) 1 x 1 m, tinggi 12 cm — dari prototipe rumah.html
objek("Tungku_Alas", kotak(1.0, 1.0, 0.12), bpy.data.materials["Beton"], (0, -0.5, LANTAI + 0.06))

# 5 kayu bakar menyebar dari tengah, ujung dalam sedikit terangkat
bm = bm_baru()
for i in range(5):
    sudut = i * 2 * math.pi / 5 + 0.3
    arah = Vector((math.cos(sudut), math.sin(sudut), 0))
    tengah = arah * 0.24 + Vector((0, 0, 0.21))
    rot = Matrix.Rotation(sudut, 4, "Z") @ Matrix.Rotation(math.radians(90 - 14), 4, "Y")
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.045, radius2=0.04, depth=0.55,
                          matrix=Matrix.Translation(tengah) @ rot, calc_uvs=True)
objek("Tungku_Kayu", bm, bpy.data.materials["Kayu Bangunan"], (0, -0.5, LANTAI))

# bara api (bola emisi dari script Akmal: "Bara_Api", r 0.15 di FLOOR + 0.2)
bara_mat = material_polos("Bara_Emisi", (0.2, 0.05, 0.0), 0.9, emisi=(1.0, 0.38, 0.08), kuat=35)
bm = bm_baru()
bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.15, calc_uvs=True)
objek("Bara_Api", bm, bara_mat, (0, -0.5, FLOOR + 0.2))

# lampu pintu: bohlam siang (tidak menyala) + dudukan; bohlam menyala ada di preset malam
kaca = material_polos("Kaca Bohlam", (0.95, 0.92, 0.82), 0.25)
bm = bm_baru()
bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.06, calc_uvs=True)
objek("Bohlam_Pintu", bm, kaca, (-0.35, -3.72, FLOOR + 2.35))
objek("Dudukan_Lampu", kotak(0.035, 0.22, 0.035), bpy.data.materials["Logam Gelap Handle"],
      (-0.35, -3.61, FLOOR + 2.35 + 0.075))

# ====================================================================
# 5) Pencahayaan — port dari lighting_dinding.py (Akmal)
# ====================================================================


def look(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def sun_rot(elev, azim):
    e, a = math.radians(elev), math.radians(azim)
    to_sun = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    return (-to_sun).to_track_quat("-Z", "Y").to_euler()


def light(coll, name, kind, energy, color, loc=(0, 0, 0), rot=None, size=None, angle=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy, ld.color = energy, color
    if size is not None:
        ld.shadow_soft_size = size
    if angle is not None:
        ld.angle = math.radians(angle)
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    if rot is not None:
        ob.rotation_euler = rot
    coll.objects.link(ob)
    return ob


def world_sky(name, elev, azim, strength):
    """Sky Texture Multiple Scattering. sun_rotation = pi - azimut supaya bagian langit
    paling terang searah dengan lampu matahari (sudah diuji render)."""
    w = bpy.data.worlds.new(name)
    nt = pakai_node(w)
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(elev)
    sky.sun_rotation = math.pi - math.radians(azim)
    bg = nt.nodes["Background"]
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    return w


def world_flat(name, color, strength=1.0):
    w = bpy.data.worlds.new(name)
    bg = pakai_node(w).nodes["Background"]
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength
    return w


def cam(coll, name, loc, target, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 1500
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    look(ob, target)
    coll.objects.link(ob)
    return ob


def settings(sc, samples):
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    try:
        sc.view_settings.view_transform = "AgX"
    except Exception:
        pass
    sc.frame_start, sc.frame_end = 1, 120
    sc.render.fps = 24
    sc.eevee.use_shadows = True


# api perapian: cahaya titik berkedip (rumus kedip sama dengan rumah.html), dipakai malam & interior
api_c = bpy.data.collections.new("Api_Perapian")
api = light(api_c, "Cahaya_Api", "POINT", 400, (1.0, 0.45, 0.15), loc=(0, -0.5, FLOOR + 0.55), size=0.25)
for f in range(1, 121, 3):
    t = f / 24
    k = 0.75 + 0.25 * math.sin(t * 13) * math.sin(t * 7.3 + 1) + 0.1 * math.sin(t * 31)
    api.data.energy = 400 * k
    api.data.keyframe_insert("energy", frame=f)

# kamera sudut dari prototipe rumah.html (koordinat three.js dikonversi ke Blender)
kam_c = bpy.data.collections.new("Kamera_Sudut")
cam(kam_c, "Kam_Foto",    (13.0, -15.0, 5.5), (0, 0, 3.2), 28)
cam(kam_c, "Kam_Depan",   (1.9, -21.0, 3.2), (1.0, 0, 4.2), 30)
cam(kam_c, "Kam_Samping", (-19.0, -4.0, 4.6), (0, -0.5, 3.6), 30)
cam(kam_c, "Kam_Kolong",  (2.8, -9.5, 1.0), (-1, 0, 1.6), 22)
cam(kam_c, "Kam_Atas",    (0.1, -0.1, 34.0), (0, 0, 0), 30)

scenes = {}


def scene(name):
    sc = scn if name == scn.name else bpy.data.scenes.new(name)
    for c in (master, kam_c):
        if c.name not in sc.collection.children:
            sc.collection.children.link(c)
    lc = bpy.data.collections.new(f"Cahaya_{name}")
    sc.collection.children.link(lc)
    scenes[name] = sc
    return sc, lc


# 1) Eksterior siang (Akmal)
sc, lc = scene("Eksterior_Siang")
light(lc, "Matahari", "SUN", 5.0, (1.0, 0.97, 0.92), rot=sun_rot(50, -40), angle=0.6)
sc.world = world_sky("Langit_Siang", 50, -40, 0.1)
# kamera Akmal (10.5, -13.5, 7.5) dibuat untuk dinding saja; dimundurkan agar seluruh rumah masuk
sc.camera = cam(lc, "Kam_Siang", (13.0, -17.0, 6.6), (0.2, -1.2, 3.4), 30)
settings(sc, 64)

# 2) Eksterior sore (tambahan: matahari rendah dari kanan depan, cahaya jingga)
sc, lc = scene("Eksterior_Sore")
light(lc, "Matahari_Sore", "SUN", 4.6, (1.0, 0.56, 0.30), rot=sun_rot(11, 75), angle=0.8)
sc.world = world_sky("Langit_Sore", 11, 75, 0.16)
sc.camera = cam(lc, "Kam_Sore", (11.0, -14.5, 3.4), (0, -1.0, 4.3), 28)
settings(sc, 64)

# 3) Eksterior malam (Akmal): bulan redup + lampu pintu + api dari dalam
sc, lc = scene("Eksterior_Malam")
sc.collection.children.link(api_c)
light(lc, "Bulan", "SUN", 0.3, (0.6, 0.7, 1.0), rot=sun_rot(40, 40), angle=1.0)
lamp = light(lc, "Lampu_Pintu", "POINT", 100, (1.0, 0.76, 0.45), loc=(-0.35, -3.72, FLOOR + 2.35), size=0.08)
bm = bm_baru()
bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.07, calc_uvs=True)
me = bpy.data.meshes.new("Bohlam")
bm.to_mesh(me); bm.free()
me.materials.append(material_polos("Bohlam_Emisi", (1, 1, 1), 0.4, emisi=(1.0, 0.8, 0.5), kuat=40))
bohlam = bpy.data.objects.new("Bohlam", me)
bohlam.location = lamp.location
lc.objects.link(bohlam)
sc.world = world_flat("Langit_Malam", (0.012, 0.018, 0.045))
sc.camera = cam(lc, "Kam_Malam", (6.5, -12.5, 5.6), (0.3, -3.5, 4.4), 30)
settings(sc, 128)

# 4) Interior api perapian (Akmal)
sc, lc = scene("Interior_Api")
sc.collection.children.link(api_c)
light(lc, "Cahaya_Luar_Pintu", "SUN", 1.2, (1.0, 0.9, 0.75), rot=sun_rot(25, -10), angle=1.0)
sc.world = world_flat("Langit_Senja", (0.05, 0.06, 0.09))
sc.camera = cam(lc, "Kam_Interior", (2.5, 3.1, FLOOR + 1.7), (-0.3, -1.5, FLOOR + 0.9), 18)
settings(sc, 128)

for s in scenes.values():
    s.frame_set(1)

# ====================================================================
# 6) Catatan di dalam file
# ====================================================================
teks = bpy.data.texts.new("BACA_SAYA")
teks.write("""Rumah Kaki Seribu (Mod Aki Aksa) - FP Grafika Komputer - versi final

Ganti preset cahaya : menu Scene di kanan atas
                      Eksterior_Siang / Eksterior_Sore / Eksterior_Malam / Interior_Api
Lihat lewat kamera  : Numpad 0 (kamera preset scene aktif)
Kamera lain         : koleksi Kamera_Sudut (klik kamera, lalu Ctrl + Numpad 0)
Viewport            : Material Preview + lampu & langit scene (Z untuk ganti mode)
Render (F12)        : Cycles. Api perapian berkedip di frame 1-120.

Isi file:
- Rumah : atap, dinding papan + kisi kayu bulat + pintu, lantai, kaki seribu, tangga, pagar
- Lingkungan : tanah, jalan beton, rumput, bunga, semak, pohon, bukit
- Tekstur PBR : warna + normal map (folder textures, scripts/buat_tekstur.py)
- Pencahayaan : preset Siang, Malam, Interior_Api, lampu pintu, api perapian berkedip
  dari lighting_dinding.py (Muhammad Hilbran Akmal Abrar, 5025241052),
  diterapkan ke model lengkap (Kam_Siang dimundurkan agar seluruh rumah masuk,
  arah langit diselaraskan dengan matahari) + preset Eksterior_Sore
- Perapian (tungku) dan kamera sudut dari prototipe rumah.html
""")

# ====================================================================
# 7) Viewport: langsung tampil dengan tekstur + cahaya saat file dibuka
# ====================================================================
mata = Vector((12.5, -16.0, 7.2))
sasaran = Vector((0.4, -1.0, 4.0))
rot_view = (mata - sasaran).to_track_quat("Z", "Y")
for layar in bpy.data.screens:
    for area in layar.areas:
        if area.type != "VIEW_3D":
            continue
        for sp in area.spaces:
            if sp.type != "VIEW_3D":
                continue
            sp.clip_start = 0.05
            sp.clip_end = 2000
            if layar.name in ("Layout", "Shading"):
                sp.shading.type = "MATERIAL"
                sp.shading.use_scene_lights = True
                sp.shading.use_scene_world = True
                sp.lens = 35
                r3d = sp.region_3d
                r3d.view_perspective = "PERSP"
                r3d.view_location = sasaran
                r3d.view_rotation = rot_view
                r3d.view_distance = (mata - sasaran).length

# ====================================================================
# 8) Bersih-bersih, export GLB (pintu tertutup), simpan .blend (pintu setengah terbuka)
# ====================================================================
for s in bpy.data.scenes:
    for vl in s.view_layers:
        for ob in s.objects:
            try:
                ob.select_set(False, view_layer=vl)
            except Exception:
                pass
        vl.objects.active = None

bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

win = bpy.context.window
if win:
    win.scene = scn

pivot = bpy.data.objects.get("Pintu_Pivot")
if pivot:
    pivot.rotation_euler.z = 0.0
bpy.context.view_layer.update()

n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
print(f"Total: {n_mesh} mesh, {len(bpy.data.materials)} material, {len(bpy.data.images)} gambar, "
      f"{len(bpy.data.scenes)} scene")

try:
    bpy.ops.export_scene.gltf(
        filepath=GLB_OUT, export_format="GLB", use_active_scene=True,
        export_gpu_instances=True, export_lights=False, export_cameras=False,
        export_animations=False, export_image_format="AUTO", export_image_quality=90)
    print("[OK] GLB   :", GLB_OUT)
except Exception as e:
    print("[GAGAL] GLB :", e)

if pivot:
    pivot.rotation_euler.z = PINTU_BUKA

for img in bpy.data.images:
    if img.source == "FILE" and not img.packed_file:
        try:
            img.pack()
        except Exception as e:
            print("  [!] gagal pack", img.name, e)

bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, compress=True)
print("[OK] Blend :", BLEND_OUT)
