# -*- coding: utf-8 -*-
"""
gabung_kampung.py — Kampung Rumah Kaki Seribu: 6 rumah, 6 interior Papua, lingkungan kampung.

Dasar: rumah_kaki_seribu_final.blend (model + tekstur PBR + pencahayaan Akmal).
Yang dilakukan script ini:
  1. Lingkungan lama (halaman satu rumah) dihapus, diganti lingkungan kampung:
     halaman tanah di tengah + tungku bakar batu, jalan tanah dari tiap tangga,
     jalan masuk kampung, bangku kayu, kebun ubi berpagar, pisang, sagu, pohon,
     rumput, semak, bunga, bukit.
  2. Rumah asli = Rumah_1. Lima rumah lain = linked duplicate (mesh sama, posisi &
     arah berbeda) mengelilingi halaman, semua menghadap ke tengah.
  3. Tiap rumah diberi interior berbeda (tema Papua / Arfak):
       1 Perapian keluarga      4 Lumbung hasil kebun
       2 Ngimsi & ngimdi         5 Ruang adat & tifa
       3 Tempat gantung noken    6 Para-para & dapur sagu
  4. Pencahayaan Akmal diperluas: lampu pintu + api perapian di setiap rumah
     (scene Eksterior_Malam & Interior_Api), kamera kampung + kamera interior tiap rumah.

Hasil: kampung_kaki_seribu.blend + kampung_kaki_seribu.glb (folder proyek).
Jalankan: blender --background --python scripts/gabung_kampung.py
"""
import bpy
import bmesh
import math
import os
import random
from mathutils import Matrix, Vector

try:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    SCRIPT_DIR = os.getcwd()
PROYEK = os.path.dirname(SCRIPT_DIR) if os.path.basename(SCRIPT_DIR) == "scripts" else SCRIPT_DIR
import sys
sys.path.insert(0, SCRIPT_DIR if os.path.basename(SCRIPT_DIR) == "scripts" else os.path.join(SCRIPT_DIR, "scripts"))
import warga_adat as WA                      # figur manusia + pakaian adat Ewer
TEX_DIR = os.path.join(PROYEK, "textures")
SUMBER = os.path.join(PROYEK, "sumber", "rumah_kaki_seribu_final.blend")
if not os.path.exists(SUMBER):
    SUMBER = os.path.join(PROYEK, "rumah_kaki_seribu_final.blend")
BLEND_OUT = os.path.join(PROYEK, "kampung_kaki_seribu.blend")
GLB_OUT = os.path.join(PROYEK, "kampung_kaki_seribu.glb")
GLB_WARGA = os.path.join(PROYEK, "warga_malam.glb")

LANTAI = 2.63
FLOOR = 2.6
PINTU_BUKA = 0.55 * math.pi * 0.6
PUSAT = Vector((0.0, -26.0))        # tengah halaman kampung
R_KAMPUNG = 26.0                     # jarak rumah ke tengah halaman
R_HALAMAN = 10.5
R_DATAR = 50.0

TEMA = {
    1: ("Perapian Keluarga", "perapian"),
    2: ("Ngimsi & Ngimdi", "ngimsi_ngimdi"),
    3: ("Tempat Gantung Noken", "noken"),
    4: ("Lumbung Hasil Kebun", "lumbung"),
    5: ("Ruang Adat & Tifa", "tifa"),          # + pakaian adat Ewer pada manekin
    6: ("Para-para & Dapur Sagu", "dapur"),
}
SUDUT = {1: 90, 2: 150, 3: 210, 4: 270, 5: 330, 6: 30}      # posisi di lingkaran (derajat)

bpy.ops.wm.open_mainfile(filepath=SUMBER)
print("=" * 70)
print("Sumber:", SUMBER)

# ====================================================================
# 0) Hapus lingkungan lama
# ====================================================================
lama = bpy.data.collections.get("Lingkungan Rumah Kaki Seribu")
if lama:
    for ob in list(lama.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(lama)
for me in list(bpy.data.meshes):          # mesh lama dibuang, material tetap dipakai ulang
    if me.users == 0:
        bpy.data.meshes.remove(me)

master = bpy.data.collections["Rumah Kaki Seribu Final"]
master.name = "Kampung Rumah Kaki Seribu"

# ====================================================================
# 1) Rumah 1 = rumah asli (diberi akhiran _1)
# ====================================================================
akar1 = bpy.data.objects["Rumah_Root"]
akar1.name = "Rumah_1"


def keturunan(ob):
    for c in ob.children:
        yield c
        yield from keturunan(c)


for ob in list(keturunan(akar1)):
    ob.name = ob.name + "_1"

koleksi_rumah = {}
k1 = bpy.data.collections.new("Rumah 1 · " + TEMA[1][0])
master.children.link(k1)
for c in list(master.children):
    if c != k1 and (c.name.endswith("Kaki Seribu") or c.name == "Perlengkapan Rumah"):
        master.children.unlink(c)
        k1.children.link(c)
master.objects.unlink(akar1)
k1.objects.link(akar1)
koleksi_rumah[1] = k1


def transform_rumah(k):
    a = math.radians(SUDUT[k])
    t = PUSAT + R_KAMPUNG * Vector((math.cos(a), math.sin(a)))
    d = (PUSAT - t).normalized()
    theta = math.atan2(d.x, -d.y)
    return t, theta


def ke_dunia(k, x, y, z=0.0):
    t, th = transform_rumah(k)
    c, s = math.cos(th), math.sin(th)
    return Vector((t.x + c * x - s * y, t.y + s * x + c * y, z))


akar = {1: akar1}
for k in range(2, 7):
    t, th = transform_rumah(k)
    kol = bpy.data.collections.new(f"Rumah {k} · {TEMA[k][0]}")
    master.children.link(kol)
    koleksi_rumah[k] = kol
    ak = bpy.data.objects.new(f"Rumah_{k}", None)
    ak.empty_display_size = 3.0
    ak.location = (t.x, t.y, 0.0)
    ak.rotation_euler = (0, 0, th)
    kol.objects.link(ak)
    akar[k] = ak

    def salin(src, induk):
        baru = src.copy()                      # linked duplicate: data mesh dipakai bersama
        baru.name = src.name[:-2] + f"_{k}"
        kol.objects.link(baru)
        baru.parent = induk                    # catatan: set parent lewat Python me-reset parent inverse
        baru.matrix_parent_inverse = src.matrix_parent_inverse.copy()
        for c in src.children:
            salin(c, baru)

    for c in akar1.children:
        salin(c, ak)
print("  6 rumah:", [(k, tuple(round(v, 1) for v in akar[k].location), round(math.degrees(akar[k].rotation_euler.z)))
                     for k in akar])

# ====================================================================
# 2) Bantuan mesh & material
# ====================================================================


def lin(c):
    def f(x):
        x /= 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def pakai_node(idb):
    try:
        idb.use_nodes = True
    except Exception:
        pass
    return idb.node_tree


def gambar(nama, non_color=False):
    img = bpy.data.images.load(os.path.join(TEX_DIR, nama), check_existing=True)
    img.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    return img


def mat_pbr(nama, tex, rough, kuat=1.0, normal=True, metal=0.0):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    nt = pakai_node(m)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); out.location = (600, 0)
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.location = (280, 0)
    tw = nt.nodes.new("ShaderNodeTexImage"); tw.location = (-320, 180)
    tw.image = gambar(tex + "_warna.jpg")
    nt.links.new(tw.outputs["Color"], b.inputs["Base Color"])
    if normal:
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.location = (-320, -180)
        tn.image = gambar(tex + "_normal.png", True)
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (20, -180)
        nm.inputs["Strength"].default_value = kuat
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def mat_warna(nama, srgb, rough=0.8, emisi=None, kuat=0.0):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    nt = pakai_node(m)
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = lin(srgb)
    b.inputs["Roughness"].default_value = rough
    if emisi:
        b.inputs["Emission Color"].default_value = lin(emisi)
        b.inputs["Emission Strength"].default_value = kuat
    return m


def mat_vertex(nama, rough, dua_sisi=True):
    m = bpy.data.materials.get(nama)
    if m:
        return m
    m = bpy.data.materials.new(nama)
    nt = pakai_node(m)
    b = nt.nodes.get("Principled BSDF")
    b.inputs["Roughness"].default_value = rough
    ca = nt.nodes.new("ShaderNodeVertexColor")
    ca.layer_name = "Warna"
    nt.links.new(ca.outputs["Color"], b.inputs["Base Color"])
    m.use_backface_culling = not dua_sisi
    return m


M = {
    "tikar": mat_pbr("Tikar Pandan", "tikar_pandan", 0.85, 0.8),
    "noken": mat_pbr("Noken", "noken", 0.95, 0.8),
    "perisai": mat_pbr("Perisai Lukis", "perisai", 0.7, normal=False),
    "ukiran": mat_pbr("Ukiran Papan", "ukiran", 0.72, 1.0),
    "tanah": mat_pbr("Tanah Kampung", "tanah", 0.95, 0.8),
    "liat": mat_warna("Tanah Liat", (176, 104, 66), 0.85),
    "bambu": mat_warna("Bambu", (198, 172, 98), 0.55),
    "kulit": mat_warna("Kulit Tifa", (214, 192, 152), 0.7),
    "ubi": mat_warna("Ubi Jalar", (124, 58, 72), 0.75),
    "keladi": mat_warna("Keladi", (112, 84, 60), 0.85),
    "daun_kering": mat_warna("Daun Sagu Kering", (150, 118, 70), 0.9),
    "tali": mat_warna("Tali Serat", (172, 142, 96), 0.95),
    "mata": mat_warna("Mata Panah", (58, 50, 44), 0.5),
    "kayu": bpy.data.materials["Kayu Bangunan"],
    "kayu_kisi": bpy.data.materials["Kayu Kisi"],
    "papan": bpy.data.materials["Papan Lantai"],
    "papan_dinding": bpy.data.materials["Papan Dinding"],
    "beton": bpy.data.materials["Beton"],
    "rumput": bpy.data.materials["Tanah Rumput"],
    "tanaman": mat_vertex("Tanaman", 0.8, True),
    "pohon": mat_vertex("Pohon", 0.85, False),
    "bukit": mat_vertex("Bukit", 1.0, False),
    "batu": mat_vertex("Batu", 0.9, False),
    "kebun": mat_vertex("Tanah Kebun", 1.0, False),
}


class Rakit:
    """Kumpulan geometri bmesh dengan beberapa material (slot per material)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.mats = []

    def _slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _wajah_baru(self, sebelum, mat):
        idx = self._slot(mat)
        for f in self.bm.faces:
            if f not in sebelum:
                f.material_index = idx

    def kotak(self, mat, c, s, rotz=0.0, uvskala=None):
        sebelum = set(self.bm.faces)
        m = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rotz, 4, "Z") @ Matrix.Diagonal((s[0], s[1], s[2], 1))
        bmesh.ops.create_cube(self.bm, size=1.0, matrix=m, calc_uvs=True)
        if uvskala:
            for f in self.bm.faces:
                if f not in sebelum:
                    for lp in f.loops:
                        lp[self.uv].uv = (lp[self.uv].uv.x * uvskala[0], lp[self.uv].uv.y * uvskala[1])
        self._wajah_baru(sebelum, mat)

    def tabung(self, mat, p0, p1, r0, r1=None, seg=10, tutup=True):
        p0, p1 = Vector(p0), Vector(p1)
        r1 = r0 if r1 is None else r1
        arah = p1 - p0
        L = arah.length
        rot = arah.to_track_quat("Z", "Y").to_matrix().to_4x4()
        m = Matrix.Translation((p0 + p1) / 2) @ rot
        sebelum = set(self.bm.faces)
        bmesh.ops.create_cone(self.bm, cap_ends=tutup, segments=seg, radius1=r0, radius2=r1, depth=L,
                              matrix=m, calc_uvs=True)
        self._wajah_baru(sebelum, mat)

    def bola(self, mat, c, r, sub=2):
        sebelum = set(self.bm.faces)
        m = Matrix.Translation(Vector(c)) @ Matrix.Diagonal((r[0], r[1], r[2], 1))
        bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=1.0, matrix=m, calc_uvs=True)
        self._wajah_baru(sebelum, mat)

    def bubut(self, mat, profil, seg=20, c=(0, 0, 0), uvv=1.0, tutup_bawah=True):
        """Permukaan putar: profil = [(radius, z), ...] dari bawah ke atas."""
        sebelum = set(self.bm.faces)
        cx, cy, cz = c
        cincin = []
        for (r, z) in profil:
            baris = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                baris.append(self.bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), cz + z)))
            cincin.append(baris)
        n = len(profil)
        for j in range(n - 1):
            for i in range(seg):
                a, b = cincin[j][i], cincin[j][(i + 1) % seg]
                cc, d = cincin[j + 1][(i + 1) % seg], cincin[j + 1][i]
                f = self.bm.faces.new((a, b, cc, d))
                for lp, (uu, vv) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    lp[self.uv].uv = (uu / seg, vv / (n - 1) * uvv)
        if tutup_bawah and profil[0][0] > 0.001:
            f = self.bm.faces.new(list(reversed(cincin[0])))
            for lp in f.loops:
                lp[self.uv].uv = (0.5 + (lp.vert.co.x - cx) * 2, 0.5 + (lp.vert.co.y - cy) * 2)
        self._wajah_baru(sebelum, mat)

    def busur(self, mat, R, sudut, r, n=18, c=(0, 0, 0), rotz=0.0):
        """Batang melengkung (busur panah) di bidang lokal XZ, lalu diputar rotz."""
        a0 = -math.radians(sudut) / 2
        titik = []
        for i in range(n + 1):
            a = a0 + math.radians(sudut) * i / n
            titik.append(Vector((R * math.sin(a), 0, R * math.cos(a) - R)))
        rz = Matrix.Rotation(rotz, 3, "Z")
        for i in range(n):
            t = i / n
            rr = r * (0.55 + 0.45 * math.sin(math.pi * (i + 0.5) / n))
            self.tabung(mat, Vector(c) + rz @ titik[i], Vector(c) + rz @ titik[i + 1], rr, rr, seg=6, tutup=False)
        return [Vector(c) + rz @ titik[0], Vector(c) + rz @ titik[-1]]

    def jadi(self, nama):
        me = bpy.data.meshes.new(nama)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        for p in me.polygons:
            p.use_smooth = False
        return me


def taruh(nama, me, kol, induk=None, loc=(0, 0, 0), rotz=0.0, skala=1.0):
    ob = bpy.data.objects.new(nama, me)
    ob.location = loc
    ob.rotation_euler = (0, 0, rotz)
    ob.scale = (skala, skala, skala) if isinstance(skala, (int, float)) else skala
    kol.objects.link(ob)
    if induk:
        ob.parent = induk
    return ob


# ====================================================================
# 3) Prop interior (mesh dibuat sekali, dipakai ulang)
# ====================================================================
P = {}

r = Rakit(); r.kotak(M["tikar"], (0, 0, 0.006), (1.6, 0.9, 0.012), uvskala=(3.2, 1.8)); P["tikar"] = r.jadi("P_Tikar")
r = Rakit(); r.tabung(M["tikar"], (0, -0.45, 0.09), (0, 0.45, 0.09), 0.09, seg=14); P["tikar_gulung"] = r.jadi("P_Tikar_Gulung")

for i, geser in enumerate((0.0, 0.35, 0.7)):
    r = Rakit()
    r.bubut(M["noken"], [(0.02, -0.40), (0.12, -0.37), (0.19, -0.28), (0.21, -0.16), (0.19, -0.05), (0.16, 0.0)],
            seg=16, uvv=1.0)
    me_tas = r
    # tali gantung: dua tali tipis dari mulut tas ke pasak
    r.tabung(M["tali"], (-0.14, 0, -0.02), (0, 0, 0.16), 0.008, seg=5)
    r.tabung(M["tali"], (0.14, 0, -0.02), (0, 0, 0.16), 0.008, seg=5)
    me = r.jadi(f"P_Noken_{i}")
    uv = me.uv_layers.active.data
    for lp in uv:                                   # geser pita warna supaya tiap noken beda
        lp.uv = (lp.uv.x, lp.uv.y + geser)
    P[f"noken{i}"] = me
r = Rakit(); r.tabung(M["kayu"], (0, 0, 0), (0, -0.24, 0), 0.016, seg=6); P["pasak"] = r.jadi("P_Pasak")

r = Rakit()
ujung = r.busur(M["kayu"], 0.85, 110, 0.022)
r.tabung(M["tali"], ujung[0], ujung[1], 0.004, seg=4)
P["busur"] = r.jadi("P_Busur")

r = Rakit()
for i in range(5):
    dx = (i - 2) * 0.03
    r.tabung(M["bambu"], (dx, 0, 0), (dx * 1.6, 0, 1.25), 0.007, seg=5)
    r.tabung(M["mata"], (dx * 1.6, 0, 1.25), (dx * 1.65, 0, 1.38), 0.012, 0.0, seg=5)
r.tabung(M["tali"], (-0.09, 0, 0.35), (0.09, 0, 0.35), 0.012, seg=6)
P["panah"] = r.jadi("P_Panah_Ikat")

r = Rakit()
r.tabung(M["kayu"], (0, 0, 0), (0, 0, 2.05), 0.017, seg=6)
r.tabung(M["mata"], (0, 0, 2.05), (0, 0, 2.35), 0.035, 0.0, seg=4)
P["tombak"] = r.jadi("P_Tombak")

r = Rakit()
sebelum = None
r.tabung(M["perisai"], (0, 0, 0), (0, -0.04, 0), 1.0, seg=28)
me = r.jadi("P_Perisai")
for v in me.vertices:
    v.co.x *= 0.30
    v.co.z *= 0.50
uv = me.uv_layers.active.data
for p in me.polygons:                                # UV planar dari depan supaya motif utuh
    for li in p.loop_indices:
        co = me.vertices[me.loops[li].vertex_index].co
        uv[li].uv = (co.x / 0.6 + 0.5, co.z / 1.0 + 0.5)
P["perisai"] = me

r = Rakit(); r.kotak(M["ukiran"], (0, 0, 0.8), (0.7, 0.05, 1.6))
me = r.jadi("P_Ukiran")
uv = me.uv_layers.active.data
for p in me.polygons:
    for li in p.loop_indices:
        co = me.vertices[me.loops[li].vertex_index].co
        uv[li].uv = (co.x / 0.7 + 0.5, co.z / 1.6)
P["ukiran"] = me

r = Rakit()
r.bubut(M["kayu"], [(0.135, 0.0), (0.13, 0.08), (0.095, 0.25), (0.08, 0.4), (0.09, 0.55), (0.12, 0.7), (0.13, 0.76)], seg=18)
r.bubut(M["kulit"], [(0.13, 0.76), (0.0, 0.765)], seg=18, tutup_bawah=False)
r.kotak(M["kayu"], (0.105, 0, 0.42), (0.03, 0.05, 0.22))
for z in (0.07, 0.69):
    r.bubut(M["tali"], [(0.137, z), (0.137, z + 0.03)], seg=18, tutup_bawah=False)
P["tifa"] = r.jadi("P_Tifa")

r = Rakit(); r.bubut(M["liat"], [(0.07, 0.0), (0.14, 0.03), (0.18, 0.11), (0.18, 0.18), (0.14, 0.26), (0.11, 0.29), (0.125, 0.32)], seg=18)
P["periuk"] = r.jadi("P_Periuk")
r = Rakit(); r.bubut(M["liat"], [(0.05, 0.0), (0.12, 0.02), (0.16, 0.06), (0.17, 0.09)], seg=18)
P["sempe"] = r.jadi("P_Sempe")
r = Rakit(); r.bubut(M["tikar"], [(0.16, 0.0), (0.2, 0.12), (0.23, 0.3)], seg=16, uvv=0.6)
P["keranjang"] = r.jadi("P_Keranjang")


def tumpukan(nama, mat, n, ukuran, rad, tinggi, seed):
    rr = random.Random(seed)
    r = Rakit()
    for i in range(n):
        a = rr.uniform(0, 2 * math.pi)
        d = rad * math.sqrt(rr.random())
        z = tinggi * (1 - d / max(rad, 1e-3)) * rr.uniform(0.6, 1.0) + ukuran[2]
        rz = rr.uniform(0, math.pi)
        r.bola(mat, (d * math.cos(a), d * math.sin(a), z),
               (ukuran[0] * rr.uniform(0.8, 1.2), ukuran[1] * rr.uniform(0.8, 1.2), ukuran[2] * rr.uniform(0.8, 1.2)), sub=1)
    return r.jadi(nama)


P["ubi"] = tumpukan("P_Tumpuk_Ubi", M["ubi"], 18, (0.075, 0.04, 0.04), 0.3, 0.16, 3)
P["keladi"] = tumpukan("P_Tumpuk_Keladi", M["keladi"], 12, (0.07, 0.06, 0.06), 0.28, 0.14, 4)
P["ubi_kecil"] = tumpukan("P_Isi_Keranjang", M["ubi"], 8, (0.06, 0.035, 0.035), 0.13, 0.05, 5)

r = Rakit(); r.tabung(M["daun_kering"], (0, 0, 0), (0, 0, 0.38), 0.1, 0.085, seg=10)
r.tabung(M["tali"], (0, 0, 0.12), (0, 0, 0.14), 0.102, seg=10, tutup=False)
r.tabung(M["tali"], (0, 0, 0.26), (0, 0, 0.28), 0.098, seg=10, tutup=False)
P["sagu"] = r.jadi("P_Tumang_Sagu")

r = Rakit()
rr = random.Random(9)
for baris, n in enumerate((5, 4, 3)):
    for i in range(n):
        y = (i - (n - 1) / 2) * 0.11
        z = 0.055 + baris * 0.095
        r.tabung(M["kayu"], (-0.38, y, z), (0.38 + rr.uniform(-0.05, 0.05), y, z), 0.05 * rr.uniform(0.85, 1.1), seg=7)
P["kayu_bakar"] = r.jadi("P_Kayu_Bakar")

r = Rakit()
for x in (-0.6, 0.6):
    for y in (-0.18, 0.18):
        r.tabung(M["kayu"], (x, y, 0), (x, y, 1.25), 0.025, seg=6)
for z in (0.3, 0.75, 1.2):
    r.kotak(M["papan"], (0, 0, z), (1.3, 0.42, 0.025), uvskala=(2, 1))
P["rak"] = r.jadi("P_Rak")

r = Rakit()
for x in (-0.85, 0.85):
    for y in (-0.42, 0.42):
        r.tabung(M["kayu"], (x, y, 0), (x, y, 0.42), 0.04, seg=6)
for i in range(9):
    y = -0.44 + i * 0.11
    r.tabung(M["kayu_kisi"], (-0.95, y, 0.45), (0.95, y, 0.45), 0.045, seg=8)
r.kotak(M["tikar"], (0, 0, 0.5), (1.7, 0.85, 0.01), uvskala=(3.4, 1.7))
P["parapara"] = r.jadi("P_Para_Para")

r = Rakit()
for x in (-0.65, 0.65):
    r.tabung(M["kayu"], (x, 0, 0), (x, 0, 1.75), 0.03, seg=6)
r.tabung(M["kayu"], (-0.7, 0, 1.72), (0.7, 0, 1.72), 0.028, seg=6)
for i in range(5):
    y = -0.4 + i * 0.2
    r.tabung(M["bambu"], (-0.7, y, 1.62), (0.7, y, 1.62), 0.02, seg=6)
r.tabung(M["kayu"], (0, -0.45, 1.62), (0, 0.45, 1.62), 0.025, seg=6)
P["pengering"] = r.jadi("P_Rak_Pengering")

r = Rakit()
for i in range(3):
    x = (i - 1) * 0.1
    r.tabung(M["bambu"], (x, 0, 0), (x, 0, 0.95 - i * 0.07), 0.045, seg=8)
    for z in (0.3, 0.62):
        r.tabung(M["tali"], (x, 0, z), (x, 0, z + 0.015), 0.047, seg=8, tutup=False)
P["bambu_air"] = r.jadi("P_Bambu_Air")

r = Rakit()
r.kotak(M["papan_dinding"], (0, 0, 0.6), (0.05, 4.2, 1.2), uvskala=(1, 3))
P["sekat"] = r.jadi("P_Sekat")

r = Rakit(); r.tabung(M["kayu"], (-1.4, 0, 0), (1.4, 0, 0), 0.02, seg=6); P["galah"] = r.jadi("P_Galah")
r = Rakit(); r.kotak(M["papan"], (0, 0, 0.16), (1.2, 0.32, 0.05), uvskala=(2, 1))
for x in (-0.45, 0.45):
    r.kotak(M["kayu"], (x, 0, 0.07), (0.08, 0.28, 0.14))
P["bangku"] = r.jadi("P_Bangku")

# tungku perapian: pakai mesh dari rumah 1
ME_TUNGKU = {"alas": bpy.data.objects["Tungku_Alas_1"].data,
             "kayu": bpy.data.objects["Tungku_Kayu_1"].data,
             "bara": bpy.data.objects["Bara_Api_1"].data}

# ====================================================================
# 4) Isi interior tiap rumah (koordinat lokal rumah, lantai Z = 2.63)
#    Bebaskan jalur pintu: X -0.3..1.6, Y -3.45..-1.6
# ====================================================================
Z = LANTAI
api_lokal = {}           # k -> daftar posisi api (lokal)


akar_interior = {}
for k in range(1, 7):
    ai = bpy.data.objects.new(f"Interior_{k}", None)
    ai.empty_display_size = 1.0
    koleksi_rumah[k].objects.link(ai)
    ai.parent = akar[k]
    akar_interior[k] = ai
nomor = {}


def isi(k, item, x, y, z=Z, rotz=0.0, skala=1.0, nama=None):
    nama = nama or item.capitalize()
    nomor[(k, nama)] = nomor.get((k, nama), 0) + 1
    return taruh(f"{nama}_{k}_{nomor[(k, nama)]}", P[item], koleksi_rumah[k], akar_interior[k], (x, y, z), rotz, skala)


def pindah_tungku(k, x, y):
    for n in ("Tungku_Alas", "Tungku_Kayu", "Bara_Api"):
        ob = bpy.data.objects[f"{n}_{k}"]
        dx, dy = ob.location.x - 0.0, ob.location.y - (-0.5)
        ob.location.x, ob.location.y = x + dx, y + dy


def tungku_tambahan(k, x, y, tag):
    kol = koleksi_rumah[k]
    taruh(f"Tungku_Alas_{k}{tag}", ME_TUNGKU["alas"], kol, akar[k], (x, y, Z + 0.06))
    taruh(f"Tungku_Kayu_{k}{tag}", ME_TUNGKU["kayu"], kol, akar[k], (x, y, Z))
    taruh(f"Bara_Api_{k}{tag}", ME_TUNGKU["bara"], kol, akar[k], (x, y, FLOOR + 0.2))


def hapus_tungku(k):
    for n in ("Tungku_Alas", "Tungku_Kayu", "Bara_Api"):
        bpy.data.objects.remove(bpy.data.objects[f"{n}_{k}"], do_unlink=True)


def noken_di_dinding(k, sisi, ys, z=4.15, mulai=0):
    """sisi: 'kiri' (X -2.95), 'kanan' (X 2.95), 'belakang' (Y 3.45)"""
    for i, y in enumerate(ys):
        v = (mulai + i) % 3
        if sisi == "kiri":
            isi(k, "pasak", -2.95, y, z + 0.17, math.pi / 2, nama="Pasak")
            isi(k, f"noken{v}", -2.72, y, z, math.pi / 2, nama="Noken")
        elif sisi == "kanan":
            isi(k, "pasak", 2.95, y, z + 0.17, -math.pi / 2, nama="Pasak")
            isi(k, f"noken{v}", 2.72, y, z, -math.pi / 2, nama="Noken")
        else:
            isi(k, "pasak", y, 3.45, z + 0.17, 0.0, nama="Pasak")
            isi(k, f"noken{v}", y, 3.22, z, 0.0, nama="Noken")


# --- Rumah 1: perapian keluarga
k = 1
api_lokal[k] = [(0.0, -0.5)]
for (x, y, rz) in ((-1.35, -0.5, math.pi / 2), (1.35, -0.5, math.pi / 2), (0.0, 1.0, 0.0)):
    isi(k, "tikar", x, y, rotz=rz)
isi(k, "pengering", 0.0, -0.5, Z)
isi(k, "kayu_bakar", -2.35, 2.7, rotz=math.pi / 2)
isi(k, "kayu_bakar", -2.35, 1.8, rotz=math.pi / 2)
noken_di_dinding(k, "belakang", (-1.2, 0.0, 1.2))
isi(k, "bambu_air", 2.6, 2.9)
isi(k, "periuk", 0.75, 0.15)
isi(k, "sempe", -0.7, 0.2)
isi(k, "tikar_gulung", 2.6, 1.2)

# --- Rumah 2: ngimsi (kiri, perempuan) & ngimdi (kanan, laki-laki)
k = 2
pindah_tungku(k, -1.55, 1.0)
tungku_tambahan(k, 1.55, 1.0, "b")
api_lokal[k] = [(-1.55, 1.0), (1.55, 1.0)]
isi(k, "sekat", 0.0, 1.35)
isi(k, "tikar", -1.6, -0.6, rotz=0.0)
isi(k, "tikar", 1.6, -0.6, rotz=0.0)
noken_di_dinding(k, "kiri", (-1.6, -0.4, 0.8, 2.0))
isi(k, "periuk", -2.4, 2.8)
isi(k, "periuk", -2.0, 3.0, skala=0.8)
isi(k, "sempe", -1.0, 2.6)
isi(k, "busur", 2.9, -0.2, 4.3, -math.pi / 2, nama="Busur")
isi(k, "busur", 2.9, 1.9, 4.3, -math.pi / 2, nama="Busur")
isi(k, "panah", 2.82, 0.9, Z + 0.05, -math.pi / 2, nama="Panah")
isi(k, "panah", 2.82, 2.9, Z + 0.05, -math.pi / 2, nama="Panah")
for y in (-1.8, -1.2):
    ob = isi(k, "tombak", 2.6, y, Z, nama="Tombak")
    ob.rotation_euler = (0.0, 0.12, 0.0)
isi(k, "perisai", 2.92, 3.05, 3.9, -math.pi / 2, nama="Perisai")

# --- Rumah 3: tempat gantung noken & anyaman
k = 3
api_lokal[k] = [(0.0, -0.5)]
for x in (-2.82, 2.82):
    isi(k, "galah", x, 0.6, 4.45, math.pi / 2, nama="Galah")
for (sisi, ys, m0) in (("kiri", (-2.0, -1.1, -0.2, 0.7, 1.6, 2.5), 0), ("kanan", (-1.1, -0.2, 0.7, 1.6, 2.5), 1),
                        ("belakang", (-1.8, -0.6, 0.6, 1.8), 2)):
    noken_di_dinding(k, sisi, ys, 4.1, m0)
for i, (x, y) in enumerate(((-2.55, 3.05), (-2.25, 3.1), (-1.95, 3.05), (-2.6, 2.7))):
    ob = isi(k, "tikar_gulung", x, y, Z + 0.45, nama="Tikar_Gulung")
    ob.rotation_euler = (math.pi / 2, 0, 0.3 * i)
isi(k, "keranjang", 2.4, 2.9)
isi(k, "keranjang", 1.85, 3.0, skala=0.85)
isi(k, "keranjang", 2.5, -2.6, skala=0.9)
isi(k, "tikar", -1.3, -0.6, rotz=math.pi / 2)
isi(k, "tikar", 1.35, -0.5, rotz=math.pi / 2)
isi(k, "tikar", 0.0, 1.4)

# --- Rumah 4: lumbung hasil kebun (tanpa perapian)
k = 4
hapus_tungku(k)
api_lokal[k] = []
isi(k, "rak", -1.2, 3.0)
isi(k, "rak", 1.3, 3.0)
for (x, y) in ((-1.55, 3.0), (-0.85, 3.0), (0.95, 3.0), (1.65, 3.0)):
    for z in (Z + 0.3, Z + 0.75):
        isi(k, "keranjang", x, y, z, skala=0.75)
        isi(k, "ubi_kecil", x, y, z + 0.16, skala=0.9)
isi(k, "tikar", -1.6, 0.6, rotz=math.pi / 2)
isi(k, "ubi", -1.6, 0.2)
isi(k, "keladi", -1.6, 1.2)
isi(k, "tikar", 1.5, 0.4, rotz=math.pi / 2)
for i, (x, y) in enumerate(((1.25, -0.2), (1.55, -0.1), (1.85, -0.2), (1.3, 0.25), (1.6, 0.3), (1.9, 0.25), (1.45, 0.75), (1.75, 0.8))):
    isi(k, "sagu", x, y, rotz=i * 0.7)
isi(k, "kayu_bakar", -2.4, -1.4, rotz=math.pi / 2)
isi(k, "kayu_bakar", -2.4, -2.3, rotz=math.pi / 2)
isi(k, "kayu_bakar", 2.45, -2.2, rotz=math.pi / 2)
isi(k, "bambu_air", 2.65, 1.8)

# --- Rumah 5: ruang adat & tifa
k = 5
api_lokal[k] = [(0.0, -0.5)]
for i in range(6):
    a = math.pi * (0.05 + 0.18 * i) + math.pi
    x, y = 1.7 * math.cos(a), -0.5 - 1.7 * math.sin(a) * 0.9
    if y < -1.6 and x > -0.4:
        continue
    isi(k, "tikar", x, y, rotz=a + math.pi / 2, skala=(0.6, 0.8, 1.0))
for (x, y, s) in ((-1.9, 0.9, 1.0), (-1.2, 1.5, 0.85), (1.2, 1.5, 1.1), (1.9, 0.9, 0.9), (0.0, 1.9, 1.2)):
    isi(k, "tifa", x, y, skala=s, nama="Tifa")
for x in (-1.0, 1.0):
    isi(k, "ukiran", x, 3.38, Z + 0.5, nama="Ukiran")
isi(k, "perisai", -2.92, 0.5, 3.9, math.pi / 2, nama="Perisai")
isi(k, "perisai", 2.92, 0.5, 3.9, -math.pi / 2, nama="Perisai")
for (x, ry) in ((-0.15, 0.35), (0.15, -0.35)):
    ob = isi(k, "tombak", x, 3.35, Z + 0.2, nama="Tombak")
    ob.rotation_euler = (0.0, ry, 0.0)
# pakaian adat Ewer (Papua Barat) dipajang pada dua manekin kayu di sudut depan-kiri,
# menghadap ke tengah ruangan (acuan: foto referensi "Pakaian Adat Papua Barat")
WA.siapkan_bahan()
for nama, jenis, (x, y), seed in (("Pakaian_Ewer_Pria", "pria", (-2.3, -1.5), 21),
                                  ("Pakaian_Ewer_Wanita", "wanita", (-2.3, -2.55), 22)):
    me, _ = WA.figur(nama, jenis=jenis, pakaian="ewer", lengan="manekin", manekin=True, seed=seed)
    dx, dy = 0.0 - x, -0.5 - y
    taruh(f"{nama}_{k}", me, koleksi_rumah[k], akar_interior[k], (x, y, Z), math.atan2(dx, -dy))

# --- Rumah 6: para-para (tempat tidur panggung) & dapur sagu
k = 6
pindah_tungku(k, 0.0, -0.2)
api_lokal[k] = [(0.0, -0.2)]
isi(k, "parapara", -1.95, 2.2, rotz=math.pi / 2)
isi(k, "parapara", 1.95, 2.2, rotz=math.pi / 2)
isi(k, "pengering", 0.0, -0.2, Z)
for (x, y, s) in ((0.75, 0.3, 1.0), (-0.75, 0.35, 0.85)):
    isi(k, "periuk", x, y, skala=s)
for (x, y) in ((0.6, -0.95), (-0.65, -0.95), (-0.9, -0.2)):
    isi(k, "sempe", x, y)
isi(k, "bambu_air", 2.6, -0.8)
isi(k, "bambu_air", 2.6, -0.4)
for i, (x, y) in enumerate(((-2.5, -0.9), (-2.2, -0.8), (-2.5, -0.5))):
    isi(k, "sagu", x, y, rotz=i)
isi(k, "kayu_bakar", -2.35, 0.6, rotz=math.pi / 2)
isi(k, "tikar", 0.0, 1.5, rotz=0.0, skala=(0.9, 0.8, 1.0))
noken_di_dinding(k, "belakang", (-0.6, 0.6), 4.1, 1)

print("  interior:", {k: len(koleksi_rumah[k].objects) for k in koleksi_rumah})

# ====================================================================
# 5) Lingkungan kampung
# ====================================================================
RNG = random.Random(1234)
ling = bpy.data.collections.new("Lingkungan Kampung")
master.children.link(ling)
ling_root = bpy.data.objects.new("Lingkungan_Root", None)
ling_root.empty_display_size = 3.0
ling.objects.link(ling_root)


def objek(nama, me, loc=(0, 0, 0), rotz=0.0, skala=(1, 1, 1)):
    return taruh(nama, me, ling, ling_root, loc, rotz, skala)


def smoothstep(a, b, t):
    t = min(max((t - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def tinggi_tanah(x, y):
    rr = math.hypot(x - PUSAT.x, y - PUSAT.y)
    s = smoothstep(R_DATAR, R_DATAR + 32.0, rr)
    h = (0.9 * math.sin(x * 0.071) + 0.7 * math.cos(y * 0.083) + 0.5 * math.sin((x + y) * 0.047) + 0.6)
    return s * h * 1.4


# --- zona yang harus bebas tanaman
def lokal(k, x, y):
    t, th = transform_rumah(k)
    dx, dy = x - t.x, y - t.y
    c, s = math.cos(-th), math.sin(-th)
    return c * dx - s * dy, s * dx + c * dy


JALAN = []          # (x0, y0, x1, y1, lebar)
for k in range(1, 7):
    a = ke_dunia(k, 1.9, -8.9)
    arah = (Vector((a.x, a.y)) - PUSAT)
    b = PUSAT + arah.normalized() * (R_HALAMAN - 0.8)
    JALAN.append((a.x, a.y, b.x, b.y, 1.6))
JALAN.append((PUSAT.x + R_HALAMAN - 0.8, PUSAT.y, PUSAT.x + 70.0, PUSAT.y, 2.2))      # jalan masuk kampung
KEBUN = {2: None, 3: None, 5: None}                                                   # diisi di bawah
for k in KEBUN:
    c = ke_dunia(k, 0.0, 11.0)
    KEBUN[k] = (c, transform_rumah(k)[1], 9.0, 6.0)


def jarak_segmen(px, py, x0, y0, x1, y1):
    vx, vy = x1 - x0, y1 - y0
    t = max(0.0, min(1.0, ((px - x0) * vx + (py - y0) * vy) / (vx * vx + vy * vy)))
    return math.hypot(px - (x0 + t * vx), py - (y0 + t * vy))


def di_kebun(x, y, margin=0.0):
    for (c, th, w, h) in KEBUN.values():
        dx, dy = x - c.x, y - c.y
        cc, ss = math.cos(-th), math.sin(-th)
        lx, ly = cc * dx - ss * dy, ss * dx + cc * dy
        if abs(lx) < w / 2 + margin and abs(ly) < h / 2 + margin:
            return True
    return False


def bebas(x, y, margin=0.0):
    if math.hypot(x - PUSAT.x, y - PUSAT.y) < R_HALAMAN + margin:
        return False
    for k in range(1, 7):
        lx, ly = lokal(k, x, y)
        if -4.3 - margin < lx < 4.3 + margin and -9.3 - margin < ly < 4.6 + margin:
            return False
    for (x0, y0, x1, y1, w) in JALAN:
        if jarak_segmen(x, y, x0, y0, x1, y1) < w / 2 + margin:
            return False
    if di_kebun(x, y, margin + 0.4):
        return False
    return True


def warnai(bm, fungsi):
    lay = bm.loops.layers.color.new("Warna")
    for f in bm.faces:
        for lp in f.loops:
            lp[lay] = fungsi(lp.vert.co, f)
    return lay


def mesh_bm(nama, bm, mat):
    me = bpy.data.meshes.new(nama)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    return me


# --- 5a) tanah
NG, L = 150, 320.0
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
grid = []
for j in range(NG + 1):
    row = []
    for i in range(NG + 1):
        x = PUSAT.x - L / 2 + L * i / NG
        y = PUSAT.y - L / 2 + L * j / NG
        row.append(bm.verts.new((x, y, tinggi_tanah(x, y))))
    grid.append(row)
for j in range(NG):
    for i in range(NG):
        f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x / 4.0, lp.vert.co.y / 4.0)
bm.normal_update()
tanah = objek("Tanah", mesh_bm("Tanah", bm, M["rumput"]))
for p in tanah.data.polygons:
    p.use_smooth = True

# --- 5b) halaman tanah + jalan tanah (tinggi berbeda supaya tidak z-fighting)
bm = bmesh.new()
uvl = bm.loops.layers.uv.new("UVMap")
bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=R_HALAMAN, radius2=R_HALAMAN, depth=0.1,
                      matrix=Matrix.Translation((PUSAT.x, PUSAT.y, -0.02)))
for f in bm.faces:
    for lp in f.loops:
        lp[uvl].uv = (lp.vert.co.x / 6.0, lp.vert.co.y / 6.0)
objek("Halaman_Kampung", mesh_bm("Halaman_Kampung", bm, M["tanah"]))


def jalan_tanah(nama, x0, y0, x1, y1, w, ztop):
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    d = Vector((x1 - x0, y1 - y0))
    Ln = d.length
    th = math.atan2(d.y, d.x)
    m = (Matrix.Translation(((x0 + x1) / 2, (y0 + y1) / 2, ztop - 0.06)) @ Matrix.Rotation(th, 4, "Z")
         @ Matrix.Diagonal((Ln, w, 0.12, 1)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uvl].uv = (co.x / 6.0, co.y / 6.0) if abs(f.normal.z) > 0.5 else (co.x / 6.0 + co.y / 6.0, co.z / 6.0)
    return objek(nama, mesh_bm(nama, bm, M["tanah"]))


for i, (x0, y0, x1, y1, w) in enumerate(JALAN):
    jalan_tanah(f"Jalan_Tanah_{i + 1}", x0, y0, x1, y1, w, 0.045 if i < 6 else 0.04)

# --- 5c) tungku bakar batu (sisi barat halaman); tengah halaman = api unggun
BB = Vector((PUSAT.x - 4.8, PUSAT.y))
bm = bmesh.new()
rr = random.Random(77)
for i in range(16):
    a = 2 * math.pi * i / 16
    rad = rr.uniform(0.22, 0.32)
    res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad,
                                     matrix=Matrix.Translation((BB.x + 1.35 * math.cos(a), BB.y + 1.35 * math.sin(a), 0.05)))
for i in range(26):
    a = rr.uniform(0, 2 * math.pi)
    d = 0.75 * math.sqrt(rr.random())
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rr.uniform(0.11, 0.19),
                               matrix=Matrix.Translation((BB.x + d * math.cos(a), BB.y + d * math.sin(a),
                                                          0.12 + (0.75 - d) * 0.35)))
g1, g2 = lin((92, 88, 82)), lin((150, 144, 134))
warnai(bm, lambda co, f: tuple(g1[i] + (g2[i] - g1[i]) * rr.uniform(0.2, 1.0) for i in range(3)) + (1.0,))
objek("Bakar_Batu_Batu", mesh_bm("Bakar_Batu_Batu", bm, M["batu"]))
r = Rakit()
for i in range(4):
    a = i * math.pi / 4 + 0.2
    c, s = math.cos(a), math.sin(a)
    r.tabung(M["kayu"], (-1.1 * c, -1.1 * s, 0.12), (1.1 * c, 1.1 * s, 0.12 + 0.05 * i), 0.07, seg=7)
taruh("Bakar_Batu_Kayu", r.jadi("Bakar_Batu_Kayu"), ling, ling_root, (BB.x, BB.y, 0.03))
bm = bmesh.new()
for i in range(5):
    a = 2 * math.pi * i / 5 + 0.4
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
                               matrix=Matrix.Translation((BB.x + 0.55 * math.cos(a), BB.y + 0.55 * math.sin(a), 0.42))
                               @ Matrix.Rotation(a, 4, "Z") @ Matrix.Diagonal((0.9, 0.32, 0.05, 1)))
dg, dm = lin((46, 92, 38)), lin((84, 132, 56))
warnai(bm, lambda co, f: tuple(dg[i] + (dm[i] - dg[i]) * rr.uniform(0.3, 1.0) for i in range(3)) + (1.0,))
objek("Bakar_Batu_Daun", mesh_bm("Bakar_Batu_Daun", bm, M["tanaman"]))


# --- 5c') api unggun di tengah halaman: cincin batu, abu, kayu bakar tegak (tipi).
#          Nyala, bara, dan cahayanya hanya ada di scene malam (koleksi Api_Unggun_Malam, bagian 6).
M["arang"] = mat_warna("Arang", (30, 26, 24), 0.95)
M["abu"] = mat_warna("Abu Unggun", (88, 84, 80), 1.0)
ru = random.Random(91)
bm = bmesh.new()
for i in range(14):
    a = 2 * math.pi * i / 14 + ru.uniform(-0.08, 0.08)
    rad = ru.uniform(0.15, 0.21)
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rad,
                               matrix=Matrix.Translation((PUSAT.x + 0.98 * math.cos(a), PUSAT.y + 0.98 * math.sin(a), 0.07))
                               @ Matrix.Diagonal((1.0, 1.0, 0.8, 1)))
g1, g2 = lin((70, 66, 62)), lin((132, 126, 118))
warnai(bm, lambda co, f: tuple(g1[i] + (g2[i] - g1[i]) * ru.uniform(0.2, 1.0) for i in range(3)) + (1.0,))
objek("Api_Unggun_Batu", mesh_bm("Api_Unggun_Batu", bm, M["batu"]))
r = Rakit()
r.tabung(M["abu"], (0, 0, 0.0), (0, 0, 0.06), 0.82, 0.74, seg=28)
for i in range(16):                                       # potongan arang di atas abu
    a = ru.uniform(0, 2 * math.pi)
    d = 0.6 * math.sqrt(ru.random())
    r.kotak(M["arang"], (d * math.cos(a), d * math.sin(a), 0.075), (ru.uniform(0.07, 0.16), ru.uniform(0.04, 0.07), 0.035),
            rotz=ru.uniform(0, math.pi))
taruh("Api_Unggun_Abu", r.jadi("Api_Unggun_Abu"), ling, ling_root, (PUSAT.x, PUSAT.y, 0.0))
r = Rakit()
for i in range(8):                                        # kayu bakar disusun tegak seperti tipi
    a = 2 * math.pi * i / 8 + ru.uniform(-0.12, 0.12)
    rb = ru.uniform(0.5, 0.62)
    ra = ru.uniform(0.05, 0.11)
    r.tabung(M["kayu"], (rb * math.cos(a), rb * math.sin(a), 0.07),
             (ra * math.cos(a + 2.6), ra * math.sin(a + 2.6), ru.uniform(1.05, 1.22)), ru.uniform(0.045, 0.06), seg=7)
for a in (0.9, 2.3, 4.4):                                # kayu cadangan di luar cincin batu (2 bawah + 1 atas)
    c, s_ = math.cos(a), math.sin(a)
    for off, z in ((-0.06, 0.085), (0.06, 0.085), (0.0, 0.18)):
        rr_ = 1.45 + off
        r.tabung(M["kayu"], (rr_ * c - 0.55 * s_, rr_ * s_ + 0.55 * c, z),
                 (rr_ * c + 0.55 * s_, rr_ * s_ - 0.55 * c, z), 0.055, seg=7)
taruh("Api_Unggun_Kayu", r.jadi("Api_Unggun_Kayu"), ling, ling_root, (PUSAT.x, PUSAT.y, 0.0))
# batang kayu tempat duduk warga (jarak 2,5 m dari api, melintang searah lingkaran)
R_DUDUK, R_LOG = 2.5, 0.19
KAYU_DUDUK = ((104, 1.7), (200, 1.3), (24, 1.3))          # (sudut derajat, panjang)
me_log = {}
for i, (a_deg, pj) in enumerate(KAYU_DUDUK):
    if pj not in me_log:
        r = Rakit()
        r.tabung(M["kayu"], (-pj / 2, 0, 0), (pj / 2, 0, 0), R_LOG, R_LOG * 0.94, seg=14)
        me_log[pj] = r.jadi(f"Kayu_Duduk_{pj:.1f}")
    a = math.radians(a_deg)
    taruh(f"Kayu_Duduk_{i + 1}", me_log[pj], ling, ling_root,
          (PUSAT.x + R_DUDUK * math.cos(a), PUSAT.y + R_DUDUK * math.sin(a), 0.03 + R_LOG), a + math.pi / 2)

# bangku kayu di tepi halaman (hindari arah jalan)
sudut_jalan = [math.degrees(math.atan2(y1 - PUSAT.y, x1 - PUSAT.x)) % 360 for (x0, y0, x1, y1, w) in JALAN[:6]] + [0.0]
n = 0
for a_deg in range(0, 360, 36):
    a_deg = a_deg + 18
    if any(min(abs(a_deg - s), 360 - abs(a_deg - s)) < 14 for s in sudut_jalan):
        continue
    a = math.radians(a_deg)
    x, y = PUSAT.x + 8.0 * math.cos(a), PUSAT.y + 8.0 * math.sin(a)
    taruh(f"Bangku_Halaman_{n}", P["bangku"], ling, ling_root, (x, y, 0.03), a + math.pi / 2, 1.4)
    n += 1

# --- 5d) kebun ubi berpagar di belakang rumah 2, 3, 5
for k, (c, th, w, h) in KEBUN.items():
    bm = bmesh.new()
    m = Matrix.Translation((c.x, c.y, 0.02)) @ Matrix.Rotation(th, 4, "Z")
    bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Diagonal((w, h, 0.06, 1)))
    for i in range(6):
        y = -h / 2 + 0.6 + i * (h - 1.2) / 5
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0,
                                   matrix=m @ Matrix.Translation((0, y, 0.05)) @ Matrix.Diagonal((w / 2 - 0.5, 0.32, 0.18, 1)))
    s1, s2 = lin((78, 52, 34)), lin((104, 72, 46))
    warnai(bm, lambda co, f: tuple(s1[i] + (s2[i] - s1[i]) * rr.uniform(0.0, 1.0) for i in range(3)) + (1.0,))
    objek(f"Kebun_Ubi_{k}", mesh_bm(f"Kebun_Ubi_{k}", bm, M["kebun"]))
    # tanaman ubi
    bm = bmesh.new()
    for i in range(6):
        y = -h / 2 + 0.6 + i * (h - 1.2) / 5
        x = -w / 2 + 0.9
        while x < w / 2 - 0.8:
            for _ in range(3):
                q = m @ Vector((x + rr.uniform(-0.15, 0.15), y + rr.uniform(-0.12, 0.12), 0.2))
                bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0,
                                           matrix=Matrix.Translation(q) @ Matrix.Rotation(rr.uniform(0, 6.28), 4, "Z")
                                           @ Matrix.Diagonal((0.16, 0.12, 0.07, 1)))
            x += 0.55
    u1, u2 = lin((40, 86, 34), ), lin((86, 138, 58))
    warnai(bm, lambda co, f: tuple(u1[i] + (u2[i] - u1[i]) * rr.uniform(0.2, 1.0) for i in range(3)) + (1.0,))
    objek(f"Tanaman_Ubi_{k}", mesh_bm(f"Tanaman_Ubi_{k}", bm, M["tanaman"]))
    # pagar kayu
    r = Rakit()
    keliling = [(-w / 2 - 0.3, -h / 2 - 0.3), (w / 2 + 0.3, -h / 2 - 0.3), (w / 2 + 0.3, h / 2 + 0.3), (-w / 2 - 0.3, h / 2 + 0.3)]
    for i in range(4):
        p0, p1 = Vector(keliling[i]), Vector(keliling[(i + 1) % 4])
        Ls = (p1 - p0).length
        nn = int(Ls / 0.7)
        for j in range(nn + 1):
            if i == 0 and abs((p0 + (p1 - p0) * j / nn).x) < 0.7:
                continue                      # pintu kebun di sisi depan
            q = p0 + (p1 - p0) * j / nn
            r.tabung(M["kayu_kisi"], (q.x, q.y, 0), (q.x, q.y, 1.1 + rr.uniform(-0.1, 0.1)), 0.045, seg=6)
        for z in (0.45, 0.9):
            if i == 0:
                r.tabung(M["kayu_kisi"], (p0.x, p0.y, z), (-0.7, p0.y, z), 0.03, seg=5)
                r.tabung(M["kayu_kisi"], (0.7, p0.y, z), (p1.x, p1.y, z), 0.03, seg=5)
            else:
                r.tabung(M["kayu_kisi"], (p0.x, p0.y, z), (p1.x, p1.y, z), 0.03, seg=5)
    ob = taruh(f"Pagar_Kebun_{k}", r.jadi(f"Pagar_Kebun_{k}"), ling, ling_root, (c.x, c.y, 0.0), th)

# --- 5e) vegetasi
def rumpun(nama, n_helai, tinggi, warna_ujung, seed, bunga=None):
    r = random.Random(seed)
    bm = bmesh.new()
    for _ in range(n_helai):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(0, 0.16)
        bx, by = d * math.cos(a), d * math.sin(a)
        rot = r.uniform(0, math.pi)
        w = r.uniform(0.014, 0.024)
        h = tinggi * r.uniform(0.6, 1.0)
        lean = r.uniform(0.02, 0.09)
        la = r.uniform(0, 2 * math.pi)
        dx, dy = math.cos(rot) * w, math.sin(rot) * w
        v0 = bm.verts.new((bx - dx, by - dy, 0))
        v1 = bm.verts.new((bx + dx, by + dy, 0))
        v2 = bm.verts.new((bx + dx * 0.6 + math.cos(la) * lean * 0.5, by + dy * 0.6 + math.sin(la) * lean * 0.5, h * 0.55))
        v3 = bm.verts.new((bx - dx * 0.6 + math.cos(la) * lean * 0.5, by - dy * 0.6 + math.sin(la) * lean * 0.5, h * 0.55))
        v4 = bm.verts.new((bx + math.cos(la) * lean, by + math.sin(la) * lean, h))
        bm.faces.new((v0, v1, v2, v3))
        bm.faces.new((v3, v2, v4))
    if bunga:
        for _ in range(3):
            a = r.uniform(0, 2 * math.pi)
            d = r.uniform(0.0, 0.07)
            cx, cy = d * math.cos(a), d * math.sin(a)
            h = tinggi * r.uniform(1.0, 1.3)
            res = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.035)
            for v in res['verts']:
                v.co.x += cx
                v.co.y += cy
                v.co.z = v.co.z * 0.6 + h
            s0 = bm.verts.new((cx - 0.006, cy, 0))
            s1 = bm.verts.new((cx + 0.006, cy, 0))
            s2 = bm.verts.new((cx, cy, h))
            bm.faces.new((s0, s1, s2))
    dasar = lin((62, 96, 38))
    ujung = lin(warna_ujung)
    wb = lin(bunga) if bunga else None

    def fw(co, face):
        if bunga and co.z > tinggi * 0.95 and len(face.verts) == 3 and face.calc_area() < 0.003:
            return wb
        t = min(co.z / max(tinggi, 1e-6), 1.0)
        return tuple(dasar[i] + (ujung[i] - dasar[i]) * t for i in range(3)) + (1.0,)

    warnai(bm, fw)
    return mesh_bm(nama, bm, M["tanaman"])


def bola_acak(bm, cx, cy, cz, rad, sz, subdiv, r):
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=rad)
    for v in res['verts']:
        kk = r.uniform(0.82, 1.15)
        v.co.x = cx + v.co.x * kk
        v.co.y = cy + v.co.y * kk
        v.co.z = cz + v.co.z * kk * sz


def semak(nama, seed):
    r = random.Random(seed)
    bm = bmesh.new()
    for _ in range(3):
        bola_acak(bm, r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.25), r.uniform(0.25, 0.4), r.uniform(0.35, 0.5), 0.75, 1, r)
    a1, a2 = lin((66, 108, 44)), lin((112, 152, 64))
    warnai(bm, lambda co, f: tuple(a1[i] + (a2[i] - a1[i]) * min(max(co.z / 0.8, 0), 1) * r.uniform(0.7, 1.0) for i in range(3)) + (1.0,))
    return mesh_bm(nama, bm, M["pohon"])


def pohon(nama, seed, tinggi, r_batang, tajuk):
    r = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=r_batang, radius2=r_batang * 0.55, depth=tinggi)
    for v in bm.verts:
        v.co.z += tinggi / 2
    batang = set(bm.verts)
    for (zr, rad, pipih) in tajuk:
        ox, oy = r.uniform(-0.25, 0.25) * rad, r.uniform(-0.25, 0.25) * rad
        bola_acak(bm, ox, oy, tinggi * zr, rad, pipih, 1, r)
    coklat = lin((92, 66, 44))
    d1, d2 = lin((42, 82, 32)), lin((96, 140, 56))

    def fw(co, face):
        if all(v in batang for v in face.verts):
            return coklat
        t = min(max((co.z - tinggi * 0.4) / (tinggi * 0.8), 0), 1)
        kk = r.uniform(0.8, 1.0)
        return tuple((d1[i] + (d2[i] - d1[i]) * t) * kk for i in range(3)) + (1.0,)

    warnai(bm, fw)
    return mesh_bm(nama, bm, M["pohon"])


def palem(nama, seed, tinggi, n_pelepah, pj, lebar, warna_daun, pisang=False):
    """Pisang (pisang=True: batang pendek, daun lebar) atau sagu (batang tinggi, pelepah menyirip)."""
    r = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.16 if pisang else 0.22,
                          radius2=0.11 if pisang else 0.17, depth=tinggi)
    for v in bm.verts:
        v.co.z += tinggi / 2
    batang = set(bm.verts)
    for i in range(n_pelepah):
        a = 2 * math.pi * i / n_pelepah + r.uniform(-0.2, 0.2)
        naik = r.uniform(0.35, 0.8)
        c, s = math.cos(a), math.sin(a)
        n_seg = 6
        kiri, kanan = [], []
        for j in range(n_seg + 1):
            t = j / n_seg
            d = pj * t
            z = tinggi + math.sin(t * math.pi * 0.9) * pj * naik * 0.5 - t * t * pj * 0.45
            wj = lebar * math.sin(math.pi * min(t * 1.1, 1.0)) * (1.0 if pisang else 0.8) + 0.01
            px, py = c * d, s * d
            kiri.append(bm.verts.new((px - s * wj, py + c * wj, z - (0.0 if pisang else wj * 0.3))))
            kanan.append(bm.verts.new((px + s * wj, py - c * wj, z - (0.0 if pisang else wj * 0.3))))
        tengah = [bm.verts.new((c * pj * j / n_seg, s * pj * j / n_seg,
                                tinggi + math.sin(j / n_seg * math.pi * 0.9) * pj * naik * 0.5 - (j / n_seg) ** 2 * pj * 0.45 + 0.02))
                  for j in range(n_seg + 1)]
        for j in range(n_seg):
            bm.faces.new((tengah[j], tengah[j + 1], kiri[j + 1], kiri[j]))
            bm.faces.new((tengah[j + 1], tengah[j], kanan[j], kanan[j + 1]))
    b1 = lin((96, 88, 56) if pisang else (98, 76, 52))
    d1, d2 = lin(warna_daun[0]), lin(warna_daun[1])

    def fw(co, face):
        if all(v in batang for v in face.verts):
            return b1
        kk = r.uniform(0.0, 1.0)
        return tuple(d1[i] + (d2[i] - d1[i]) * kk for i in range(3)) + (1.0,)

    warnai(bm, fw)
    return mesh_bm(nama, bm, M["tanaman"])


ME_RUMPUT = [rumpun("Rumput_A", 14, 0.16, (100, 145, 55), 1), rumpun("Rumput_B", 12, 0.12, (118, 155, 62), 2),
             rumpun("Rumput_C", 12, 0.19, (132, 155, 70), 3)]
ME_BUNGA = [rumpun("Bunga_Kuning", 6, 0.28, (90, 130, 50), 4, bunga=(240, 200, 40)),
            rumpun("Bunga_Merah", 6, 0.26, (90, 130, 50), 5, bunga=(220, 70, 110))]
ME_SEMAK = [semak("Semak_A", 7), semak("Semak_B", 8), semak("Semak_C", 9)]
ME_POHON_MUDA = [pohon("Pohon_Muda_A", 21, 3.4, 0.08, [(0.55, 0.65, 0.45), (0.75, 0.55, 0.45), (0.92, 0.45, 0.5), (1.05, 0.3, 0.6)]),
                 pohon("Pohon_Muda_B", 22, 3.0, 0.07, [(0.6, 0.7, 0.5), (0.85, 0.5, 0.5), (1.02, 0.35, 0.6)])]
ME_POHON_BESAR = [pohon("Pohon_Besar_A", 31, 5.5, 0.28, [(0.85, 2.4, 0.8), (1.05, 2.0, 0.8), (0.95, 1.8, 0.75), (1.2, 1.5, 0.8)]),
                  pohon("Pohon_Besar_B", 32, 7.0, 0.32, [(0.8, 2.8, 0.75), (1.0, 2.4, 0.8), (1.15, 1.9, 0.8)]),
                  pohon("Pohon_Besar_C", 33, 4.5, 0.24, [(0.9, 2.1, 0.85), (1.1, 1.7, 0.8), (0.8, 1.6, 0.7)])]
ME_PISANG = [palem("Pisang_A", 41, 2.1, 7, 1.7, 0.34, ((58, 112, 40), (112, 160, 62)), pisang=True),
             palem("Pisang_B", 42, 1.8, 6, 1.5, 0.3, ((64, 118, 44), (120, 166, 70)), pisang=True)]
ME_SAGU = [palem("Sagu_A", 51, 7.5, 12, 3.6, 0.42, ((44, 90, 36), (92, 134, 54))),
           palem("Sagu_B", 52, 6.2, 11, 3.2, 0.4, ((48, 96, 40), (100, 140, 60)))]

titik = []


def jauh(x, y, d):
    return all(math.hypot(x - a, y - b) > d for (a, b) in titik)


def di_dalam_kampung(x, y):
    return math.hypot(x - PUSAT.x, y - PUSAT.y)


# pisang di samping rumah
n = 0
for k in range(1, 7):
    for (lx, ly) in ((-6.2, 1.5), (6.3, -1.0), (-6.0, -4.5)):
        if (k + int(lx)) % 4 == 0:
            continue
        p = ke_dunia(k, lx + RNG.uniform(-0.8, 0.8), ly + RNG.uniform(-0.8, 0.8))
        if not bebas(p.x, p.y, 0.6):
            continue
        s = RNG.uniform(0.85, 1.2)
        objek(f"Pisang_{n:02d}", ME_PISANG[n % 2], (p.x, p.y, tinggi_tanah(p.x, p.y)), RNG.uniform(0, 6.28), (s, s, s))
        titik.append((p.x, p.y))
        n += 1
# sagu berkelompok di luar lingkar rumah
n = 0
coba = 0
while n < 16 and coba < 4000:
    coba += 1
    a = RNG.uniform(0, 2 * math.pi)
    rr2 = RNG.uniform(40, 56)
    x, y = PUSAT.x + rr2 * math.cos(a), PUSAT.y + rr2 * math.sin(a)
    if not bebas(x, y, 2.0) or not jauh(x, y, 4.5):
        continue
    s = RNG.uniform(0.85, 1.15)
    objek(f"Sagu_{n:02d}", ME_SAGU[n % 2], (x, y, tinggi_tanah(x, y) - 0.05), RNG.uniform(0, 6.28), (s, s, s))
    titik.append((x, y))
    n += 1
# pohon muda di sela rumah
n = 0
coba = 0
while n < 14 and coba < 5000:
    coba += 1
    a = RNG.uniform(0, 2 * math.pi)
    rr2 = RNG.uniform(15, 38)
    x, y = PUSAT.x + rr2 * math.cos(a), PUSAT.y + rr2 * math.sin(a)
    if not bebas(x, y, 2.2) or not jauh(x, y, 5.0):
        continue
    s = RNG.uniform(0.85, 1.3)
    objek(f"Pohon_Muda_{n:02d}", ME_POHON_MUDA[n % 2], (x, y, tinggi_tanah(x, y)), RNG.uniform(0, 6.28), (s, s, s))
    titik.append((x, y))
    n += 1
# pohon besar melingkari kampung
n = 0
coba = 0
while n < 80 and coba < 30000:
    coba += 1
    a = RNG.uniform(0, 2 * math.pi)
    rr2 = RNG.uniform(50, 85)
    x, y = PUSAT.x + rr2 * math.cos(a), PUSAT.y + rr2 * math.sin(a)
    if not bebas(x, y, 3.0) or not jauh(x, y, 6.0):
        continue
    s = RNG.uniform(0.85, 1.5)
    objek(f"Pohon_Besar_{n:02d}", ME_POHON_BESAR[n % 3], (x, y, tinggi_tanah(x, y) - 0.1), RNG.uniform(0, 6.28), (s, s, s))
    titik.append((x, y))
    n += 1
# semak
n = 0
coba = 0
while n < 70 and coba < 12000:
    coba += 1
    if titik and RNG.random() < 0.5:
        bx, by = RNG.choice(titik)
        x, y = bx + RNG.uniform(-3, 3), by + RNG.uniform(-3, 3)
    else:
        a = RNG.uniform(0, 2 * math.pi)
        rr2 = RNG.uniform(12, 46)
        x, y = PUSAT.x + rr2 * math.cos(a), PUSAT.y + rr2 * math.sin(a)
    if not bebas(x, y, 0.9):
        continue
    s = RNG.uniform(0.7, 1.35)
    objek(f"Semak_{n:02d}", ME_SEMAK[n % 3], (x, y, tinggi_tanah(x, y) - 0.05), RNG.uniform(0, 6.28), (s, s, s * RNG.uniform(0.8, 1.1)))
    n += 1
# rumput
n = 0
coba = 0
while n < 10000 and coba < 200000:
    coba += 1
    x = PUSAT.x + RNG.uniform(-54, 54)
    y = PUSAT.y + RNG.uniform(-54, 54)
    rr2 = math.hypot(x - PUSAT.x, y - PUSAT.y)
    p = 1.0 if rr2 < 36 else max(0.12, 1.0 - (rr2 - 36) / 22.0)
    if RNG.random() > p or not bebas(x, y, 0.15):
        continue
    s = RNG.uniform(0.75, 1.45)
    objek(f"Rumput_{n:05d}", ME_RUMPUT[RNG.randrange(3)], (x, y, tinggi_tanah(x, y)), RNG.uniform(0, 6.28),
          (s, s, s * RNG.uniform(0.85, 1.25)))
    n += 1
# bunga di tepi jalan & dekat rumah
n = 0
coba = 0
while n < 170 and coba < 40000:
    coba += 1
    x = PUSAT.x + RNG.uniform(-42, 42)
    y = PUSAT.y + RNG.uniform(-42, 42)
    dj = min(jarak_segmen(x, y, *j[:4]) - j[4] / 2 for j in JALAN)
    if not bebas(x, y, 0.2) or not (0.15 < dj < 1.2):
        continue
    s = RNG.uniform(0.9, 1.3)
    objek(f"Bunga_{n:03d}", ME_BUNGA[RNG.randrange(2)], (x, y, tinggi_tanah(x, y)), RNG.uniform(0, 6.28), (s, s, s))
    n += 1
# tumpukan kayu bakar di samping beberapa rumah
for k in (1, 3, 5, 6):
    p = ke_dunia(k, 4.7, 1.2)
    th = transform_rumah(k)[1]
    taruh(f"Kayu_Bakar_Luar_{k}", P["kayu_bakar"], ling, ling_root, (p.x, p.y, 0.0), th + math.pi / 2, 1.3)


# --- 5f) bukit
def bukit(nama, seed, rad):
    r = random.Random(seed)
    bm = bmesh.new()
    res = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=rad)
    for v in res['verts']:
        kk = 1 + 0.08 * math.sin(v.co.x * 0.2 + seed) + 0.06 * math.cos(v.co.y * 0.17 + seed)
        v.co *= kk
    b1, b2 = lin((52, 78, 58)), lin((78, 104, 72))
    warnai(bm, lambda co, f: tuple(b1[i] + (b2[i] - b1[i]) * r.uniform(0.3, 1.0) for i in range(3)) + (1.0,))
    for f in bm.faces:
        f.smooth = True
    return mesh_bm(nama, bm, M["bukit"])


for i, (a_deg, dist, rad, tg) in enumerate([(70, 125, 34, 18), (100, 140, 42, 24), (130, 122, 30, 15), (40, 135, 36, 17),
                                             (160, 130, 32, 14), (15, 150, 40, 20), (200, 145, 32, 13), (-20, 140, 38, 16),
                                             (240, 135, 34, 15), (285, 150, 40, 19), (320, 128, 30, 12)]):
    a = math.radians(a_deg)
    x, y = PUSAT.x + dist * math.cos(a), PUSAT.y + dist * math.sin(a)
    objek(f"Bukit_{i}", bukit(f"Bukit_{i}", 50 + i, rad), (x, y, -rad * 0.55), RNG.uniform(0, 6.28), (1.0, 1.0, tg / (rad * 0.45)))

print("  lingkungan:", len(ling.objects), "objek")

# ====================================================================
# 6) Pencahayaan per rumah (perluasan preset Akmal) + kamera
# ====================================================================
lampu1 = bpy.data.objects["Lampu_Pintu"]
bohlam1 = bpy.data.objects["Bohlam"]
api1 = bpy.data.objects["Cahaya_Api"]
kol_malam = bpy.data.collections["Cahaya_Eksterior_Malam"]
kol_api = bpy.data.collections["Api_Perapian"]
lampu1.parent = akar[1]
bohlam1.parent = akar[1]
api1.parent = akar[1]
for k in range(2, 7):
    for src, kol in ((lampu1, kol_malam), (bohlam1, kol_malam)):
        ob = src.copy()                     # data lampu dipakai bersama
        ob.name = f"{src.name}_{k}"
        kol.objects.link(ob)
        ob.parent = akar[k]
for k in range(1, 7):
    for i, (x, y) in enumerate(api_lokal[k]):
        if k == 1 and i == 0:
            continue
        ob = api1.copy()                    # data cahaya api (dengan animasi kedip) dipakai bersama
        ob.name = f"Cahaya_Api_{k}" + ("" if i == 0 else "b")
        kol_api.objects.link(ob)
        ob.parent = akar[k]
        ob.location = (x, y, FLOOR + 0.55)
# rumah tanpa tungku (rumah 4, lumbung) diberi pelita gantung agar ruangnya terlihat
# di scene Interior_Api dan Eksterior_Malam
for k in range(1, 7):
    if api_lokal[k]:
        continue
    d = bpy.data.lights.new(f"Pelita_{k}", "POINT")
    d.energy = 120.0
    d.color = (1.0, 0.6, 0.3)
    d.shadow_soft_size = 0.12
    ob = bpy.data.objects.new(f"Pelita_{k}", d)
    kol_api.objects.link(ob)
    ob.parent = akar[k]
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.location = (0.0, 0.3, FLOOR + 2.0)


# api unggun malam: koleksi terpisah, hanya di-link ke scene Eksterior_Malam & Interior_Api
def mat_nyala():
    """Emisi jingga bergradasi sepanjang tinggi; tepi dan ujung atas memudar (transparan)."""
    m = bpy.data.materials.new("Nyala Unggun")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    warna = nt.nodes.new("ShaderNodeValToRGB")          # warna sepanjang tinggi nyala
    el = warna.color_ramp.elements
    el[0].position, el[0].color = 0.0, (1.0, 0.42, 0.07, 1.0)
    el[1].position, el[1].color = 1.0, (0.55, 0.035, 0.0, 1.0)
    e = el.new(0.35)
    e.color = (1.0, 0.2, 0.02, 1.0)
    alfa = nt.nodes.new("ShaderNodeValToRGB")           # ujung atas memudar
    ea = alfa.color_ramp.elements
    ea[0].position, ea[0].color = 0.45, (1.0, 1.0, 1.0, 1.0)
    ea[1].position, ea[1].color = 1.0, (0.0, 0.0, 0.0, 1.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")          # tepi memudar
    lw.inputs["Blend"].default_value = 0.35
    tepi = nt.nodes.new("ShaderNodeMath")
    tepi.operation = "SUBTRACT"
    tepi.inputs[0].default_value = 1.0
    kali = nt.nodes.new("ShaderNodeMath")
    kali.operation = "MULTIPLY"
    kali.use_clamp = True
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.5   # AgX memutihkan emisi yang terlalu terang
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    L = nt.links.new
    L(tc.outputs["Generated"], sep.inputs["Vector"])
    L(sep.outputs["Z"], warna.inputs["Fac"])
    L(sep.outputs["Z"], alfa.inputs["Fac"])
    L(lw.outputs["Facing"], tepi.inputs[1])
    L(alfa.outputs["Color"], kali.inputs[0])
    L(tepi.outputs["Value"], kali.inputs[1])
    L(warna.outputs["Color"], em.inputs["Color"])
    L(kali.outputs["Value"], mix.inputs["Fac"])
    L(tr.outputs["BSDF"], mix.inputs[1])
    L(em.outputs["Emission"], mix.inputs[2])
    L(mix.outputs["Shader"], out.inputs["Surface"])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        pass
    return m


def mat_emisi(nama, warna, kuat):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = lin(warna)
    em.inputs["Strength"].default_value = kuat
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


kol_unggun = bpy.data.collections.new("Api_Unggun_Malam")
for nama_scene in ("Eksterior_Malam", "Interior_Api"):
    bpy.data.scenes[nama_scene].collection.children.link(kol_unggun)
ru = random.Random(92)


def lidah(rk, mat, x, y, tinggi, rad, miring, arah):
    """Lidah api: permukaan putar berbentuk tetes, ujungnya condong."""
    profil = [(rad * 2.4 * (t ** 0.55) * ((1 - t) ** 1.15), tinggi * t) for t in [i / 10 for i in range(11)]]
    profil[0] = (0.01, 0.0)
    profil[-1] = (0.004, tinggi)
    sebelum = set(rk.bm.verts)
    rk.bubut(mat, profil, seg=9, c=(x, y, 0.0), tutup_bawah=False)
    for v in rk.bm.verts:
        if v not in sebelum:
            h = v.co.z / tinggi
            v.co.x += miring * h * h * math.cos(arah)
            v.co.y += miring * h * h * math.sin(arah)


r = Rakit()
m_nyala = mat_nyala()
for i in range(7):
    a = ru.uniform(0, 2 * math.pi)
    d = 0.22 * math.sqrt(ru.random())
    lidah(r, m_nyala, d * math.cos(a), d * math.sin(a), ru.uniform(0.75, 1.35), ru.uniform(0.17, 0.26),
          ru.uniform(0.06, 0.18), ru.uniform(0, 2 * math.pi))
nyala = bpy.data.objects.new("Api_Unggun_Nyala", r.jadi("Api_Unggun_Nyala"))
r = Rakit()
m_inti = mat_emisi("Inti Api Unggun", (255, 176, 88), 2.0)
for i in range(3):
    a = 2 * math.pi * i / 3 + 0.4
    lidah(r, m_inti, 0.08 * math.cos(a), 0.08 * math.sin(a), ru.uniform(0.38, 0.52), ru.uniform(0.11, 0.14),
          0.04, ru.uniform(0, 2 * math.pi))
inti = bpy.data.objects.new("Api_Unggun_Inti", r.jadi("Api_Unggun_Inti"))
r = Rakit()
m_bara = mat_emisi("Bara Unggun", (255, 92, 24), 6.0)
for i in range(26):
    a = ru.uniform(0, 2 * math.pi)
    d = 0.6 * math.sqrt(ru.random())
    sz = ru.uniform(0.03, 0.06)
    r.bola(m_bara, (d * math.cos(a), d * math.sin(a), 0.012), (sz, sz * 0.8, sz * 0.6), sub=1)
bara = bpy.data.objects.new("Api_Unggun_Bara", r.jadi("Api_Unggun_Bara"))
for p_ in list(nyala.data.polygons) + list(inti.data.polygons):
    p_.use_smooth = True
for ob in (nyala, inti, bara):
    ob.location = (PUSAT.x, PUSAT.y, 0.06)
    ob.visible_shadow = False                           # cahaya unggun ada di dalam nyala
    kol_unggun.objects.link(ob)

d = bpy.data.lights.new("Cahaya_Unggun", "POINT")
d.energy = 1400.0
d.color = (1.0, 0.5, 0.2)
d.shadow_soft_size = 0.3
cu = bpy.data.objects.new("Cahaya_Unggun", d)
cu.location = (PUSAT.x, PUSAT.y, 0.8)
kol_unggun.objects.link(cu)
for f in range(1, 122, 3):                               # kedip, sama panjang dengan api perapian (1-120)
    d.energy = 1400.0 * (0.78 + 0.22 * ru.random())
    d.keyframe_insert("energy", frame=f)

# warga berkumpul di api unggun: koleksi terpisah, hanya di scene malam (sama seperti nyala api)
kol_warga = bpy.data.collections.new("Warga_Api_Unggun_Malam")
for nama_scene in ("Eksterior_Malam", "Interior_Api"):
    bpy.data.scenes[nama_scene].collection.children.link(kol_warga)
akar_warga = bpy.data.objects.new("Warga_Malam", None)
akar_warga.empty_display_size = 1.5
kol_warga.objects.link(akar_warga)
WARGA = (
    # nama, sudut (derajat), jarak, parameter figur
    ("Warga_Penabuh_Tifa", 158, 2.45, dict(jenis="pria", pakaian="ewer", lengan="tifa", seed=31)),
    ("Warga_Penari_Ewer", 62, 2.35, dict(jenis="wanita", pakaian="ewer", lengan="salam", seed=32)),
    ("Warga_Bapak", 97, R_DUDUK, dict(jenis="pria", pakaian="kaos", pose="duduk", lengan="lutut",
                                      warna_atas="kaos_biru", seed=33)),
    ("Warga_Anak", 113, R_DUDUK, dict(jenis="pria", pakaian="kaos", pose="duduk", lengan="lutut", skala=0.74,
                                      warna_atas="kaos_hijau", warna_bawah="celana_biru", seed=34)),
    ("Warga_Mama", 200, R_DUDUK, dict(jenis="wanita", pakaian="kain", pose="duduk", lengan="hangat",
                                      warna_atas="kaos_kuning", warna_bawah="sarung", seed=35)),
    ("Warga_Pemuda", 24, R_DUDUK, dict(jenis="pria", pakaian="kaos", pose="duduk", lengan="hangat",
                                       warna_atas="kaos_putih", warna_bawah="celana_biru", kulit="kulit_gelap", seed=36)),
)
for nama, a_deg, jarak, kw in WARGA:
    kw.setdefault("tinggi_duduk", 2 * R_LOG)               # puncak batang kayu dari permukaan halaman
    me, Kr = WA.figur(nama, **kw)
    a = math.radians(a_deg)
    ob = bpy.data.objects.new(nama, me)
    ob.location = (PUSAT.x + jarak * math.cos(a), PUSAT.y + jarak * math.sin(a), 0.03)
    ob.rotation_euler = (0, 0, a - math.pi / 2)            # sumbu -Y lokal menghadap api
    kol_warga.objects.link(ob)
    ob.parent = akar_warga
    if kw.get("lengan") == "tifa":
        t = bpy.data.objects.new(nama + "_Tifa", P["tifa"])
        kol_warga.objects.link(t)
        t.parent = ob
        t.matrix_basis = WA.matriks_tifa(Kr, kw.get("skala", 1.0))
print("  warga malam:", [w[0] for w in WARGA])


def look(ob, target):
    ob.rotation_euler = (Vector(target) - ob.matrix_world.translation).to_track_quat("-Z", "Y").to_euler()


kam_c = bpy.data.collections["Kamera_Sudut"]


def kamera(nama, loc, target, lens, induk=None):
    cd = bpy.data.cameras.new(nama)
    cd.lens = lens
    cd.clip_start = 0.05
    cd.clip_end = 1500
    ob = bpy.data.objects.new(nama, cd)
    kam_c.objects.link(ob)
    if induk:
        ob.parent = induk
        ob.location = loc
        bpy.context.view_layer.update()
        mw = induk.matrix_world
        ob.rotation_euler = (mw.to_quaternion().inverted() @ ((mw @ Vector(target)) - (mw @ Vector(loc))).to_track_quat("-Z", "Y")).to_euler()
    else:
        ob.location = loc
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


kam_kampung = kamera("Kam_Kampung", (PUSAT.x + 34, PUSAT.y - 40, 26), (PUSAT.x, PUSAT.y + 2, 2.0), 28)
kamera("Kam_Unggun", (PUSAT.x + 4.6, PUSAT.y - 6.4, 1.75), (PUSAT.x - 0.4, PUSAT.y + 1.2, 0.95), 26)
for k in range(1, 7):
    kamera(f"Kam_Dalam_{k}", (2.45, 3.05, FLOOR + 1.75), (-0.4, -1.2, FLOOR + 0.6), 18, akar[k])
# close-up pakaian adat Ewer (manekin di sudut depan rumah 5)
kamera("Kam_Ewer", (0.75, -1.73, FLOOR + 1.35), (-2.3, -2.03, FLOOR + 1.0), 26, akar[5])
atas = bpy.data.objects.get("Kam_Atas")
if atas:
    atas.location = (PUSAT.x + 0.1, PUSAT.y - 0.1, 95)
    atas.rotation_euler = (0, 0, 0)

# kamera kampung jadi kamera scene siang (Kam_Siang Akmal tetap ada di koleksi cahayanya)
bpy.data.scenes["Eksterior_Siang"].camera = kam_kampung

teks = bpy.data.texts.get("BACA_SAYA") or bpy.data.texts.new("BACA_SAYA")
teks.clear()
teks.write("""Kampung Rumah Kaki Seribu (Mod Aki Aksa) - FP Grafika Komputer

6 rumah mengelilingi halaman kampung (rumah 1 = rumah asli, rumah 2-6 = linked duplicate),
masing-masing dengan interior berbeda:
  1 Perapian Keluarga        tungku di tengah, tikar, rak pengering, noken, kayu bakar
  2 Ngimsi & Ngimdi          sekat: kiri ruang perempuan (noken, periuk), kanan ruang laki-laki
                             (busur, panah, tombak, perisai); tungku di tiap sisi
  3 Tempat Gantung Noken     noken di galah & pasak dinding, tikar gulung, keranjang
  4 Lumbung Hasil Kebun      rak, keranjang ubi, keladi, tumang sagu, kayu bakar (tanpa tungku)
  5 Ruang Adat & Tifa        tifa melingkari tungku, papan ukiran, perisai, tombak,
                             pakaian adat Ewer pria & wanita pada manekin kayu
  6 Para-para & Dapur Sagu   para-para tidur, periuk & sempe, bambu air, sagu

Lingkungan: halaman tanah + api unggun di tengah (menyala di scene Eksterior_Malam dan
Interior_Api: koleksi Api_Unggun_Malam) dengan batang kayu tempat duduk; saat malam 6 warga
berkumpul di sekelilingnya (koleksi Warga_Api_Unggun_Malam: penabuh tifa & penari berpakaian
adat Ewer, bapak, anak, mama, pemuda), tungku bakar batu, jalan tanah dari tiap tangga,
jalan masuk, bangku kayu, kebun ubi berpagar, pisang, sagu, pohon, rumput, bukit.

Preset cahaya (menu Scene kanan atas): Eksterior_Siang (kamera kampung), Eksterior_Sore,
Eksterior_Malam (lampu pintu + api di semua rumah), Interior_Api.
Kamera: koleksi Kamera_Sudut -> Kam_Kampung, Kam_Unggun, Kam_Dalam_1..6, Kam_Ewer (pakaian adat
rumah 5), dll (klik, Ctrl + Numpad 0).
Pencahayaan dasar: lighting_dinding.py (Muhammad Hilbran Akmal Abrar, 5025241052).
""")

# ====================================================================
# 7) Viewport, bersih-bersih, export
# ====================================================================
mata = Vector((PUSAT.x + 30, PUSAT.y - 34, 24))
sasaran = Vector((PUSAT.x, PUSAT.y + 2, 2.5))
rot_view = (mata - sasaran).to_track_quat("Z", "Y")
for layar in bpy.data.screens:
    for area in layar.areas:
        if area.type != "VIEW_3D":
            continue
        for sp in area.spaces:
            if sp.type == "VIEW_3D" and layar.name in ("Layout", "Shading"):
                r3d = sp.region_3d
                r3d.view_location = sasaran
                r3d.view_rotation = rot_view
                r3d.view_distance = (mata - sasaran).length

for s in bpy.data.scenes:
    for vl in s.view_layers:
        for ob in s.objects:
            try:
                ob.select_set(False, view_layer=vl)
            except Exception:
                pass
        vl.objects.active = None

bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
scn = bpy.data.scenes["Eksterior_Siang"]
if bpy.context.window:
    bpy.context.window.scene = scn

for k in range(1, 7):
    bpy.data.objects[f"Pintu_Pivot_{k}"].rotation_euler.z = 0.0
bpy.context.view_layer.update()

n_mesh = sum(1 for o in bpy.data.objects if o.type == "MESH")
print(f"Total: {n_mesh} mesh, {len(bpy.data.meshes)} data mesh, {len(bpy.data.materials)} material, {len(bpy.data.images)} gambar")
bpy.ops.export_scene.gltf(filepath=GLB_OUT, export_format="GLB", use_active_scene=True,
                          export_gpu_instances=True, export_lights=False, export_cameras=False,
                          export_animations=False, export_image_format="AUTO", export_image_quality=90)
print("[OK] GLB   :", GLB_OUT)

# warga malam -> warga_malam.glb: koleksi di-link sementara ke scene aktif, hanya objeknya yang dipilih
scn.collection.children.link(kol_warga)
bpy.context.view_layer.update()
vl = scn.view_layers[0]
for ob in scn.objects:
    ob.select_set(False, view_layer=vl)
for ob in kol_warga.objects:
    ob.select_set(True, view_layer=vl)
with bpy.context.temp_override(scene=scn, view_layer=vl):
    bpy.ops.export_scene.gltf(filepath=GLB_WARGA, export_format="GLB", use_active_scene=True, use_selection=True,
                              export_lights=False, export_cameras=False, export_animations=False)
for ob in kol_warga.objects:
    ob.select_set(False, view_layer=vl)
scn.collection.children.unlink(kol_warga)
print("[OK] GLB   :", GLB_WARGA)

for k in range(1, 7):
    bpy.data.objects[f"Pintu_Pivot_{k}"].rotation_euler.z = PINTU_BUKA
for img in bpy.data.images:
    if img.source == "FILE" and not img.packed_file:
        img.pack()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT, compress=True)
print("[OK] Blend :", BLEND_OUT)
