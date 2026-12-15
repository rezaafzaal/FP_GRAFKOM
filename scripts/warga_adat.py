# -*- coding: utf-8 -*-
"""
warga_adat.py — figur manusia low-poly + pakaian adat Ewer (Papua Barat).

Dipakai gabung_kampung.py untuk:
  - dua manekin kayu berpakaian adat Ewer (pria & wanita) di rumah 5 (Ruang Adat & Tifa)
  - warga yang berkumpul di api unggun tengah halaman (hanya scene malam)

Acuan pakaian (foto referensi kelompok "Pakaian Adat Papua Barat"):
  pria   : kaos hitam, rompi beludru merah bertepi bulu, kalung manik, bawahan beludru merah
           bertepi emas, mahkota bulu hitam dengan ikat kepala emas
  wanita : baju kurung beludru marun bertepi bulu, kalung manik, sabuk, rok rumbai jerami,
           mahkota hitam dengan ikat bulu kuning

Semua figur dibangun menghadap -Y (depan), titik asal di tanah di antara kaki.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

V = Vector


def lin(c):
    def f(x):
        x /= 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


def _mat(nama, srgb, rough=0.8, metal=0.0, sheen=0.0):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = lin(srgb)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if sheen:
        b.inputs["Sheen Weight"].default_value = sheen
        b.inputs["Sheen Roughness"].default_value = 0.35
    m.diffuse_color = lin(srgb)
    return m


B = {}


def siapkan_bahan():
    if B:
        return B
    B.update({
        "kulit": _mat("Kulit Warga", (96, 60, 42), 0.55),
        "kulit_gelap": _mat("Kulit Warga Gelap", (74, 46, 32), 0.55),
        "rambut": _mat("Rambut Keriting", (20, 16, 14), 0.95),
        "manekin": _mat("Kayu Manekin", (104, 66, 40), 0.38),
        "alas": _mat("Kayu Alas Manekin", (58, 38, 26), 0.5),
        "beludru_merah": _mat("Beludru Merah", (150, 16, 24), 0.85, sheen=0.9),
        "beludru_marun": _mat("Beludru Marun", (92, 20, 28), 0.85, sheen=0.9),
        "emas": _mat("Renda Emas", (214, 170, 72), 0.35, metal=0.75),
        "bulu_hitam": _mat("Bulu Hitam", (30, 24, 20), 1.0, sheen=0.6),
        "bulu_coklat": _mat("Bulu Coklat", (102, 70, 42), 1.0, sheen=0.4),
        "bulu_putih": _mat("Bulu Putih", (232, 226, 214), 0.9),
        "bulu_kuning": _mat("Bulu Kuning", (240, 196, 36), 0.95, sheen=0.6),
        "jerami": _mat("Jerami", (204, 164, 96), 0.9),
        "jerami_tua": _mat("Jerami Tua", (166, 124, 70), 0.9),
        "manik_merah": _mat("Manik Merah", (196, 32, 28), 0.3),
        "manik_putih": _mat("Manik Putih", (238, 234, 224), 0.3),
        "manik_hitam": _mat("Manik Hitam", (22, 20, 20), 0.3),
        "manik_kuning": _mat("Manik Kuning", (232, 172, 40), 0.3),
        "sabuk": _mat("Sabuk Kulit", (112, 66, 38), 0.6),
        "kaos_hitam": _mat("Kaos Hitam", (34, 34, 36), 0.9),
        "kaos_putih": _mat("Kaos Putih", (222, 218, 206), 0.9),
        "kaos_biru": _mat("Kaos Biru", (48, 84, 140), 0.9),
        "kaos_hijau": _mat("Kaos Hijau", (62, 108, 66), 0.9),
        "kaos_kuning": _mat("Kaos Kuning", (214, 160, 44), 0.9),
        "celana": _mat("Celana Kain", (58, 52, 46), 0.9),
        "celana_biru": _mat("Celana Biru", (40, 50, 72), 0.9),
        "sarung": _mat("Kain Sarung", (128, 52, 40), 0.85),
        "sarung_ungu": _mat("Kain Sarung Ungu", (88, 52, 96), 0.85),
    })
    return B


# ====================================================================
# Pembangun geometri
# ====================================================================
class Bentuk:
    """Kumpulan geometri bmesh multi-material. Material & smooth ditandai lewat vertex yang baru
    dibuat (bukan rentang indeks: bmesh bisa mengisi slot kosong setelah ada penghapusan)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.mats = []

    def _slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def _tandai(self, verts, mat, U=None, halus=True):
        idx = self._slot(mat)
        wajah = set()
        for v in verts:
            wajah.update(v.link_faces)
        for f in wajah:
            f.material_index = idx
            f.smooth = halus
        if U is not None:
            for v in verts:
                v.co = U @ v.co
        return verts

    def tabung(self, mat, p0, p1, r0, r1=None, seg=10, tutup=True, U=None):
        p0, p1 = V(p0), V(p1)
        r1 = r0 if r1 is None else r1
        arah = p1 - p0
        L = max(arah.length, 1e-5)
        rot = arah.to_track_quat("Z", "Y").to_matrix().to_4x4()
        m = Matrix.Translation((p0 + p1) / 2) @ rot
        res = bmesh.ops.create_cone(self.bm, cap_ends=tutup, segments=seg, radius1=r0, radius2=r1, depth=L,
                                    matrix=m, calc_uvs=True)
        return self._tandai(res["verts"], mat, U)

    def bola(self, mat, c, r, sub=2, rot=None, U=None, halus=True, acak=0.0, rr=None):
        r = (r, r, r) if isinstance(r, (int, float)) else r
        m = Matrix.Translation(V(c))
        if rot is not None:
            m = m @ rot
        m = m @ Matrix.Diagonal((r[0], r[1], r[2], 1))
        res = bmesh.ops.create_icosphere(self.bm, subdivisions=sub, radius=1.0, matrix=m, calc_uvs=True)
        if acak and rr:
            cc = V(c)
            for v in res["verts"]:
                v.co += (v.co - cc).normalized() * rr.uniform(-acak, acak)
        return self._tandai(res["verts"], mat, U, halus)

    def kotak(self, mat, c, s, rot=None, U=None):
        m = Matrix.Translation(V(c))
        if rot is not None:
            m = m @ rot
        m = m @ Matrix.Diagonal((s[0], s[1], s[2], 1))
        res = bmesh.ops.create_cube(self.bm, size=1.0, matrix=m, calc_uvs=True)
        return self._tandai(res["verts"], mat, U, halus=False)

    def bubut(self, mat, profil, seg=16, ys=1.0, a0=0.0, a1=360.0, c=(0, 0, 0), U=None,
              tutup_bawah=False, tutup_atas=False, cy=0.0):
        """Permukaan putar terhadap sumbu Z. profil = [(r, z), ...]; ys = skala kedalaman (sumbu Y).
        a0..a1 = rentang sudut (derajat, 0 = +X, 270 = depan -Y); rentang < 360 = permukaan terbuka."""
        tutup = abs(a1 - a0) >= 359.9
        n_titik = seg if tutup else seg + 1
        cx, cy0, cz = c
        cincin, semua = [], []
        for (r, z) in profil:
            baris = []
            for i in range(n_titik):
                a = math.radians(a0 + (a1 - a0) * i / seg)
                baris.append(self.bm.verts.new((cx + r * math.cos(a), cy0 + cy + r * ys * math.sin(a), cz + z)))
            cincin.append(baris)
            semua += baris
        n = len(profil)
        for j in range(n - 1):
            for i in range(seg):
                a, b = cincin[j][i], cincin[j][(i + 1) % n_titik]
                cc, d = cincin[j + 1][(i + 1) % n_titik], cincin[j + 1][i]
                f = self.bm.faces.new((a, b, cc, d))
                for lp, (uu, vv) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    lp[self.uv].uv = (uu / seg, vv / max(n - 1, 1))
        if tutup and tutup_bawah and profil[0][0] > 1e-3:
            self.bm.faces.new(list(reversed(cincin[0])))
        if tutup and tutup_atas and profil[-1][0] > 1e-3:
            self.bm.faces.new(cincin[-1])
        return self._tandai(semua, mat, U)

    def helai(self, mat, titik, lebar, sisi, U=None, halus=False):
        """Pita datar sepanjang polyline (bulu mahkota, helai jerami). sisi = vektor arah lebar."""
        sisi = V(sisi).normalized()
        kiri, kanan = [], []
        for p, w in zip(titik, lebar):
            p = V(p)
            kiri.append(self.bm.verts.new(p - sisi * w / 2))
            kanan.append(self.bm.verts.new(p + sisi * w / 2))
        for i in range(len(titik) - 1):
            if lebar[i + 1] < 1e-5:
                self.bm.faces.new((kiri[i], kanan[i], kanan[i + 1]))
            else:
                self.bm.faces.new((kiri[i], kanan[i], kanan[i + 1], kiri[i + 1]))
        return self._tandai(kiri + kanan, mat, U, halus)

    def manik(self, mats, titik, r, U=None):
        """Rangkaian manik: bola kecil bergantian warna."""
        for i, p in enumerate(titik):
            self.bola(mats[i % len(mats)], p, r, sub=1, U=U, halus=True)

    def jadi(self, nama, skala=1.0):
        me = bpy.data.meshes.new(nama)
        if skala != 1.0:
            for v in self.bm.verts:
                v.co *= skala
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        return me


# ====================================================================
# Kerangka tubuh
# ====================================================================
PINGGUL0 = V((0.0, 0.0, 0.92))       # pusat panggul saat berdiri


def ik(S, T, a, b, kutub):
    """IK dua tulang: S pangkal, T target ujung, a & b panjang, kutub = arah tekuk."""
    S, T = V(S), V(T)
    d = T - S
    L = min(max(d.length, abs(a - b) + 1e-3), (a + b) * 0.999)
    arah = d.normalized()
    cos_a = (a * a + L * L - b * b) / (2 * a * L)
    sin_a = math.sqrt(max(0.0, 1 - cos_a * cos_a))
    p = V(kutub) - arah * V(kutub).dot(arah)
    if p.length < 1e-6:
        p = V((0, 0, -1)) - arah * arah.z
    p.normalize()
    E = S + arah * (a * cos_a) + p * (a * sin_a)
    return E, S + arah * L


class Kerangka:
    """Posisi sendi untuk satu pose. Badan atas didefinisikan pada koordinat berdiri lalu
    dipindah dengan matriks U (duduk = turun + condong ke depan)."""

    def __init__(self, pose="berdiri", wanita=False, tinggi_duduk=0.38, condong=8.0, lengan="samping"):
        self.wanita = wanita
        self.pose = pose
        if pose == "duduk":
            pel = V((0.0, 0.02, tinggi_duduk + 0.11))
            self.U = (Matrix.Translation(pel) @ Matrix.Rotation(math.radians(-condong), 4, "X")
                      @ Matrix.Translation(-PINGGUL0))
            self.pinggul = [V((s * 0.09, 0.02, tinggi_duduk + 0.09)) for s in (-1, 1)]
            self.lutut = [V((s * 0.115, -0.41, tinggi_duduk + 0.085)) for s in (-1, 1)]
            self.mata_kaki = [V((s * 0.125, -0.47, 0.085)) for s in (-1, 1)]
        else:
            self.U = Matrix.Identity(4)
            self.pinggul = [V((s * 0.088, 0.0, 0.905)) for s in (-1, 1)]
            self.lutut = [V((s * 0.095, -0.012, 0.49)) for s in (-1, 1)]
            self.mata_kaki = [V((s * 0.10, 0.0, 0.085)) for s in (-1, 1)]
        lb = 0.175 if wanita else 0.188
        self.bahu = [self.U @ V((s * lb, 0.0, 1.385)) for s in (-1, 1)]
        self.leher0 = self.U @ V((0.0, 0.0, 1.40))
        self.leher1 = self.U @ V((0.0, -0.008, 1.50))
        self.kepala = self.U @ V((0.0, -0.012, 1.585))
        self.lengan_atas, self.lengan_bawah = (0.285, 0.255) if not wanita else (0.27, 0.24)
        self.atur_lengan(lengan)

    def atur_lengan(self, gaya):
        U = self.U
        if gaya == "manekin":
            tgt = [V((s * 0.37, 0.02, 0.97)) for s in (-1, 1)]
            kut = [V((s * 0.2, 1.0, -0.2)) for s in (-1, 1)]
        elif gaya == "salam":                       # telapak bertemu di depan dada
            tgt = [U @ V((s * 0.018, -0.2, 1.21)) for s in (-1, 1)]
            kut = [V((s * 1.0, 0.2, -0.7)) for s in (-1, 1)]
        elif gaya == "lutut":                       # tangan di atas lutut
            tgt = [self.lutut[i] + V((0.0, 0.06, 0.07)) for i in range(2)]
            kut = [V((s * 0.6, 0.8, 0.0)) for s in (-1, 1)]
        elif gaya == "hangat":                      # tangan menghadap api
            tgt = [U @ V((s * 0.15, -0.5, 1.12)) + V((0, 0, -0.06)) for s in (-1, 1)]
            kut = [V((s * 0.5, 0.0, -1.0)) for s in (-1, 1)]
        elif gaya == "tifa":                        # kiri memeluk tifa, kanan menabuh
            tgt = [V((-0.11, -0.4, 1.17)), V((0.19, -0.2, 1.0))]
            kut = [V((-0.8, 0.3, -0.6)), V((0.9, 0.3, -0.4))]
        else:                                       # santai di samping
            tgt = [V((s * 0.25, -0.03, 0.88)) for s in (-1, 1)]
            kut = [V((s * 0.3, 0.6, 0.0)) for s in (-1, 1)]
        self.siku, self.pergelangan = [], []
        for i in range(2):
            E, W = ik(self.bahu[i], tgt[i], self.lengan_atas, self.lengan_bawah, kut[i])
            self.siku.append(E)
            self.pergelangan.append(W)


# ====================================================================
# Badan
# ====================================================================
def profil_badan(wanita):
    if wanita:
        return [(0.148, 0.84), (0.172, 0.91), (0.158, 0.98), (0.128, 1.04), (0.14, 1.12), (0.158, 1.2),
                (0.165, 1.27), (0.16, 1.33), (0.142, 1.375), (0.09, 1.41), (0.05, 1.43)]
    return [(0.135, 0.84), (0.156, 0.9), (0.15, 0.97), (0.142, 1.03), (0.152, 1.11), (0.168, 1.2),
            (0.176, 1.28), (0.172, 1.34), (0.155, 1.385), (0.1, 1.42), (0.055, 1.44)]


def potong_profil(prof, z0, z1, tambah=0.0):
    """Bagian profil antara z0..z1 (dengan interpolasi di batas), radius + tambah."""
    out = []
    for i in range(len(prof) - 1):
        (r0, za), (r1, zb) = prof[i], prof[i + 1]
        for z in (za, zb):
            pass
    zs = sorted({z for _, z in prof if z0 < z < z1} | {z0, z1})

    def r_di(z):
        for i in range(len(prof) - 1):
            (ra, za), (rb, zb) = prof[i], prof[i + 1]
            if za <= z <= zb:
                t = (z - za) / (zb - za) if zb > za else 0.0
                return ra + (rb - ra) * t
        return prof[0][0] if z < prof[0][1] else prof[-1][0]
    for z in zs:
        out.append((r_di(z) + tambah, z))
    return out


def bangun_badan(Bt, K, bahan_kulit, atas, bawah, lengan_baju=0.5, lengan_mat=None,
                 paha_mat=None, paha_panjang=0.45, rambut=None, rr=None, kepala_polos=False):
    """Tubuh: panggul (bawah), dada (atas), leher, kepala, lengan, kaki.
    atas/bawah = material baju atas & panggul. lengan_baju = proporsi lengan atas tertutup (0..1, >1 sampai lengan bawah)."""
    U = K.U
    prof = profil_badan(K.wanita)
    ys = 0.64 if not K.wanita else 0.66
    Bt.bubut(bawah, potong_profil(prof, 0.84, 0.985), seg=18, ys=ys, U=U, tutup_bawah=True)
    Bt.bubut(atas, potong_profil(prof, 0.985, 1.43 if K.wanita else 1.44), seg=18, ys=ys, U=U)
    Bt.tabung(bahan_kulit, K.leher0, K.leher1, 0.046, 0.042, seg=10, tutup=False)
    # kepala: elips, dagu sedikit maju
    Bt.bola(bahan_kulit, K.kepala, (0.088, 0.1, 0.112), sub=3, rot=U.to_3x3().to_4x4())
    if not kepala_polos:
        Bt.bola(bahan_kulit, K.kepala + U.to_3x3() @ V((0.0, -0.088, -0.005)), (0.016, 0.02, 0.026), sub=1,
                rot=U.to_3x3().to_4x4())                            # hidung
        for s in (-1, 1):
            Bt.bola(bahan_kulit, K.kepala + U.to_3x3() @ V((s * 0.087, 0.0, 0.0)), (0.012, 0.022, 0.03), sub=1)
    if rambut is not None:
        if K.wanita:     # rambut keriting mengembang
            besar, geser, potong_muka, potong_bawah, acak = (0.128, 0.138, 0.126), V((0.0, 0.026, 0.034)), 0.055, -0.075, 0.011
        else:            # rambut keriting pendek mengikuti kepala
            besar, geser, potong_muka, potong_bawah, acak = (0.101, 0.114, 0.118), V((0.0, 0.008, 0.012)), 0.048, -0.03, 0.006
        vs = Bt.bola(rambut, V((0, 0, 0)), besar, sub=3, acak=acak, rr=rr)
        buang = [v for v in vs if (v.co.y < -0.03 and v.co.z < potong_muka) or v.co.z < potong_bawah]
        bmesh.ops.delete(Bt.bm, geom=buang, context="VERTS")
        T = Matrix.Translation(K.kepala) @ U.to_3x3().to_4x4() @ Matrix.Translation(geser)
        for v in vs:
            if v.is_valid:
                v.co = T @ v.co
    # lengan
    la_r = (0.047, 0.039) if not K.wanita else (0.042, 0.035)
    lb_r = (0.037, 0.029) if not K.wanita else (0.033, 0.026)
    lengan_mat = lengan_mat or atas
    for i in range(2):
        S, E, W = K.bahu[i], K.siku[i], K.pergelangan[i]
        Bt.bola(lengan_mat if lengan_baju > 0 else bahan_kulit, S, 0.056 if not K.wanita else 0.05, sub=2)
        Bt.tabung(bahan_kulit, S, E, la_r[0], la_r[1], seg=10, tutup=False)
        Bt.bola(bahan_kulit, E, la_r[1], sub=2)
        Bt.tabung(bahan_kulit, E, W, lb_r[0], lb_r[1], seg=10, tutup=False)
        if lengan_baju > 0:
            t1 = min(lengan_baju, 1.0)
            Bt.tabung(lengan_mat, S, S.lerp(E, t1), la_r[0] + 0.014, la_r[1] + 0.014 + (la_r[0] - la_r[1]) * (1 - t1),
                      seg=12, tutup=False)
            if lengan_baju > 1.0:
                t2 = lengan_baju - 1.0
                Bt.bola(lengan_mat, E, la_r[1] + 0.012, sub=2)
                Bt.tabung(lengan_mat, E, E.lerp(W, t2), lb_r[0] + 0.013, lb_r[0] + 0.013 - (lb_r[0] - lb_r[1]) * t2,
                          seg=12, tutup=False)
        # telapak tangan: elips searah lengan bawah
        arah = (W - E).normalized()
        rot = arah.to_track_quat("Z", "Y").to_matrix().to_4x4()
        Bt.bola(bahan_kulit, W + arah * 0.06, (0.034, 0.02, 0.07), sub=2, rot=rot)
    # kaki
    paha_r = (0.08, 0.057) if not K.wanita else (0.084, 0.056)
    betis_r = (0.054, 0.036)
    for i in range(2):
        H, Kn, A = K.pinggul[i], K.lutut[i], K.mata_kaki[i]
        Bt.bola(bawah, H, paha_r[0] * 0.98, sub=2)
        Bt.tabung(bahan_kulit, H, Kn, paha_r[0], paha_r[1], seg=12, tutup=False)
        Bt.bola(bahan_kulit, Kn, paha_r[1] * 0.98, sub=2)
        Bt.tabung(bahan_kulit, Kn, A, betis_r[0], betis_r[1], seg=10, tutup=False)
        if paha_mat is not None and paha_panjang > 0:
            Bt.tabung(paha_mat, H, H.lerp(Kn, paha_panjang), paha_r[0] + 0.014,
                      paha_r[0] + 0.014 - (paha_r[0] - paha_r[1]) * paha_panjang, seg=12, tutup=False)
        # telapak kaki
        Bt.bola(bahan_kulit, A + V((0, -0.065, -0.045)), (0.045, 0.115, 0.04), sub=2)


# ====================================================================
# Pakaian adat Ewer
# ====================================================================
def kalung(Bt, K, rr, lapis=3, mulai=0):
    """Kalung manik bergantungan di dada (koordinat berdiri, ikut U)."""
    m = siapkan_bahan()
    warna = [(m["manik_merah"], m["manik_putih"]), (m["manik_hitam"], m["manik_kuning"]),
             (m["manik_merah"], m["manik_hitam"])]
    for j in range(lapis):
        turun = 0.07 + 0.055 * j
        titik = []
        n = 22 + 5 * j
        for i in range(n + 1):
            t = i / n
            th = math.pi * (t - 0.5)                      # -90° (kanan) .. +90° (kiri)
            x = (0.075 + 0.012 * j) * math.sin(th)
            y = -(0.098 + 0.01 * j) * math.cos(th) - 0.012
            z = 1.425 - turun * math.cos(th) ** 1.4
            # dorong keluar permukaan dada
            y -= 0.02 * math.cos(th) ** 2
            titik.append(K.U @ V((x, y, z)))
        Bt.manik(warna[(j + mulai) % 3], titik, 0.0105 + 0.0015 * (j == 0))


def rantai_bulu(Bt, mat, titik, r, rr):
    for p in titik:
        Bt.bola(mat, p, (r * rr.uniform(0.8, 1.2), r * rr.uniform(0.8, 1.2), r * rr.uniform(0.8, 1.2)), sub=1)


def garis(p0, p1, n):
    return [V(p0).lerp(V(p1), i / n) for i in range(n + 1)]


def rompi_ewer(Bt, K, rr):
    """Rompi beludru merah terbuka di depan, tepi bulu hitam & renda emas."""
    m = siapkan_bahan()
    prof = profil_badan(False)
    lp = potong_profil(prof, 0.96, 1.395, 0.022)
    celah = 26.0
    a0, a1 = 270 + celah, 270 - celah + 360
    Bt.bubut(m["beludru_merah"], lp, seg=26, ys=0.66, a0=a0, a1=a1, U=K.U)
    # tepi depan (dua garis) + tepi bawah
    for a in (a0, a1):
        ar = math.radians(a)
        titik = []
        for (r, z) in lp[::1]:
            titik.append(K.U @ V(((r + 0.004) * math.cos(ar), (r + 0.004) * 0.66 * math.sin(ar), z)))
        halus = []
        for i in range(len(titik) - 1):
            halus += garis(titik[i], titik[i + 1], 3)[:-1]
        halus.append(titik[-1])
        rantai_bulu(Bt, m["bulu_hitam"], halus, 0.019, rr)
        for i in range(len(titik) - 1):
            Bt.tabung(m["emas"], titik[i] + K.U.to_3x3() @ V((0, -0.004, 0)), titik[i + 1], 0.006, seg=5, tutup=False)
    r0, z0 = lp[0]
    bawah = []
    for i in range(29):
        a = math.radians(a0 + (a1 - a0) * i / 28)
        bawah.append(K.U @ V(((r0 + 0.006) * math.cos(a), (r0 + 0.006) * 0.66 * math.sin(a), z0)))
    rantai_bulu(Bt, m["bulu_hitam"], bawah, 0.02, rr)
    # bulu di bahu (lubang lengan)
    for i in range(2):
        S = K.bahu[i]
        for j in range(8):
            a = 2 * math.pi * j / 8
            Bt.bola(m["bulu_hitam"], S + V((math.cos(a) * 0.02 * (1 if i else -1), math.sin(a) * 0.05, 0.035 + 0.015 * math.cos(a))),
                    0.022, sub=1)


def bawahan_ewer_pria(Bt, K, rr):
    m = siapkan_bahan()
    prof = [(0.152, 1.0), (0.166, 0.94), (0.178, 0.86), (0.196, 0.72), (0.212, 0.6), (0.222, 0.52)]
    Bt.bubut(m["beludru_merah"], prof, seg=22, ys=0.8, U=K.U)
    Bt.bubut(m["emas"], [(0.224, 0.52), (0.226, 0.545), (0.215, 0.555)], seg=22, ys=0.8, U=K.U)   # renda bawah
    Bt.bubut(m["emas"], [(0.153, 0.975), (0.156, 1.005), (0.152, 1.025)], seg=22, ys=0.8, U=K.U)  # ikat pinggang
    # renda emas tegak di depan (belahan kain)
    for (r, z), (r2, z2) in zip(prof[:-1], prof[1:]):
        Bt.tabung(m["emas"], V((0.02, -r * 0.8 - 0.003, z)), V((0.02, -r2 * 0.8 - 0.003, z2)), 0.0065, seg=5, tutup=False)
    rantai_bulu(Bt, m["bulu_hitam"], [V(((0.222) * math.cos(a), 0.222 * 0.8 * math.sin(a), 0.5))
                                     for a in [2 * math.pi * i / 34 for i in range(34)]], 0.017, rr)


def mahkota_pria(Bt, K, rr):
    """Ikat kepala emas + mahkota bulu hitam/coklat berujung putih."""
    m = siapkan_bahan()
    U3 = K.U.to_3x3()
    c = K.kepala
    zb = 0.045
    ring = [c + U3 @ V((0.098 * math.cos(a), 0.11 * math.sin(a) - 0.004, zb)) for a in [2 * math.pi * i / 30 for i in range(30)]]
    for i in range(30):
        Bt.tabung(m["emas"], ring[i], ring[(i + 1) % 30], 0.013, seg=6, tutup=False)
    Bt.manik((m["manik_merah"], m["manik_putih"]), [c + U3 @ V((0.106 * math.cos(a), 0.118 * math.sin(a) - 0.004, zb))
                                                    for a in [math.radians(200 + 7 * i) for i in range(21)]], 0.009)
    n = 17
    for i in range(n):
        a = math.radians(-20 + 220 * i / (n - 1))          # sisi kanan -> belakang -> kiri (depan dibiarkan)
        a = math.radians(160) + (a - math.radians(160))
        ca, sa = math.cos(a + math.pi), math.sin(a + math.pi)
        pang = c + U3 @ V((0.095 * ca, 0.108 * sa, zb + 0.01))
        keluar = U3 @ V((ca * 0.45, sa * 0.45, 1.0)).normalized()
        L = rr.uniform(0.17, 0.25) * (1.0 if abs(sa) < 0.9 else 0.9)
        sisi = U3 @ V((-sa, ca, 0.0))
        tt = [pang + keluar * L * t + U3 @ V((0, 0, -0.03 * t * t)) for t in (0.0, 0.35, 0.7, 1.0)]
        mat = m["bulu_hitam"] if i % 3 else m["bulu_coklat"]
        Bt.helai(mat, tt[:3], [0.018, 0.034, 0.03], sisi)
        Bt.helai(m["bulu_putih"] if i % 2 == 0 else mat, tt[2:], [0.03, 0.0], sisi)


def atasan_ewer_wanita(Bt, K, rr):
    """Baju kurung beludru marun: bulu di leher, ujung lengan, dan tepi bawah."""
    m = siapkan_bahan()
    for i in range(2):
        S, E, W = K.bahu[i], K.siku[i], K.pergelangan[i]
        ujung = E.lerp(W, 0.55)
        rantai_bulu(Bt, m["bulu_hitam"], [ujung + V((0.03 * math.cos(a), 0.03 * math.sin(a), 0.0))
                                         for a in [2 * math.pi * j / 9 for j in range(9)]], 0.016, rr)
    leher = [K.U @ V((0.07 * math.cos(a), 0.06 * math.sin(a) - 0.004, 1.415)) for a in [2 * math.pi * j / 16 for j in range(16)]]
    rantai_bulu(Bt, m["bulu_hitam"], leher, 0.016, rr)
    prof = profil_badan(True)
    r0 = [r for r, z in prof if abs(z - 0.98) < 0.03][0] + 0.012
    tepi = [K.U @ V((r0 * math.cos(a), r0 * 0.66 * math.sin(a), 1.0)) for a in [2 * math.pi * j / 26 for j in range(26)]]
    rantai_bulu(Bt, m["bulu_hitam"], tepi, 0.016, rr)


def rok_jerami(Bt, K, rr):
    """Rok rumbai jerami dua lapis + sabuk manik."""
    m = siapkan_bahan()
    dasar = [(0.156, 1.0), (0.172, 0.92), (0.19, 0.8), (0.208, 0.66), (0.222, 0.5)]
    Bt.bubut(m["jerami_tua"], dasar, seg=22, ys=0.8, U=K.U)

    def r_dasar(z):
        for (ra, za), (rb, zb) in zip(dasar[:-1], dasar[1:]):
            if zb <= z <= za:
                return rb + (ra - rb) * (z - zb) / (za - zb)
        return dasar[-1][0]
    for lapis, (n, z_ujung, tambah) in enumerate(((70, 0.44, 0.008), (56, 0.66, 0.02))):
        for i in range(n):
            a = 2 * math.pi * (i + rr.uniform(-0.3, 0.3)) / n
            ca, sa = math.cos(a), math.sin(a)
            z0 = 1.0
            z1 = z_ujung + rr.uniform(-0.035, 0.03)
            titik = []
            for t in (0.0, 0.35, 0.7, 1.0):
                z = z0 + (z1 - z0) * t
                r = r_dasar(z) + tambah + 0.012 * t * t
                titik.append(K.U @ V((r * ca, r * 0.8 * sa, z)))
            sisi = K.U.to_3x3() @ V((-sa, ca * 0.8, 0.0))
            mat = m["jerami"] if rr.random() < 0.62 else m["jerami_tua"]
            w = rr.uniform(0.024, 0.032)
            Bt.helai(mat, titik, [w, w * 0.92, w * 0.8, w * 0.55], sisi)
    # sabuk: pita coklat + manik merah-hitam
    Bt.bubut(m["sabuk"], [(0.162, 0.97), (0.166, 1.0), (0.162, 1.03)], seg=22, ys=0.78, U=K.U)
    Bt.manik((m["manik_merah"], m["manik_hitam"], m["manik_kuning"]),
             [K.U @ V((0.17 * math.cos(a), 0.17 * 0.78 * math.sin(a), 1.0)) for a in [2 * math.pi * i / 40 for i in range(40)]],
             0.0085)


def mahkota_wanita(Bt, K, rr):
    """Ikat bulu kuning + mahkota hitam tegak."""
    m = siapkan_bahan()
    U3 = K.U.to_3x3()
    c = K.kepala
    for i in range(30):
        a = 2 * math.pi * i / 30
        p = c + U3 @ V((0.118 * math.cos(a), 0.128 * math.sin(a) + 0.01, 0.055))
        Bt.bola(m["bulu_kuning"], p, (0.03 * rr.uniform(0.85, 1.15), 0.03 * rr.uniform(0.85, 1.15), 0.026), sub=1)
    prof = [(0.108, 0.05), (0.116, 0.095), (0.114, 0.145), (0.1, 0.19), (0.066, 0.218), (0.0, 0.226)]
    T = Matrix.Translation(c) @ U3.to_4x4() @ Matrix.Translation(V((0, 0.012, 0)))
    vs = Bt.bubut(m["bulu_hitam"], prof, seg=20, ys=1.06)
    for v in vs:
        v.co = T @ (v.co + V((rr.uniform(-0.007, 0.007), rr.uniform(-0.007, 0.007), rr.uniform(-0.005, 0.005))))
    # beberapa bulu tegak di puncak
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.3
        p = c + U3 @ V((0.05 * math.cos(a), 0.05 * math.sin(a) + 0.012, 0.215))
        arah = U3 @ V((0.25 * math.cos(a), 0.25 * math.sin(a), 1.0)).normalized()
        sisi = U3 @ V((-math.sin(a), math.cos(a), 0))
        Bt.helai(m["bulu_hitam"], [p, p + arah * 0.08, p + arah * 0.15], [0.026, 0.024, 0.0], sisi)


# ====================================================================
# Pakaian sehari-hari
# ====================================================================
def sarung_berdiri(Bt, K, mat):
    prof = [(0.156, 1.0), (0.17, 0.92), (0.182, 0.7), (0.178, 0.4), (0.17, 0.16)]
    Bt.bubut(mat, prof, seg=20, ys=0.82, U=K.U)


def sarung_duduk(Bt, K, mat):
    """Kain menutup paha, pangkuan, dan menjuntai di depan lutut."""
    for i in range(2):
        H, Kn = K.pinggul[i], K.lutut[i]
        Bt.tabung(mat, H, Kn + (Kn - H).normalized() * 0.03, 0.098, 0.072, seg=12, tutup=False)
    z = (K.pinggul[0].z + K.lutut[0].z) / 2
    Bt.kotak(mat, ((K.pinggul[0].x + K.pinggul[1].x) / 2, (K.pinggul[0].y + K.lutut[0].y) / 2 - 0.02, z + 0.035),
             (0.2, abs(K.lutut[0].y - K.pinggul[0].y) + 0.04, 0.05))
    yk = K.lutut[0].y - 0.075
    zk = K.lutut[0].z + 0.02
    Bt.kotak(mat, (0.0, yk + 0.01, zk - 0.11), (0.27, 0.025, 0.22))


# ====================================================================
# Fungsi utama
# ====================================================================
def figur(nama, jenis="pria", pakaian="kaos", pose="berdiri", lengan="samping", skala=1.0,
          tinggi_duduk=0.38, warna_atas="kaos_putih", warna_bawah="celana", kulit="kulit", seed=1,
          manekin=False):
    """Bangun satu figur sebagai mesh. jenis: 'pria' / 'wanita'.
    pakaian: 'ewer' (adat), 'kaos' (kaos + celana pendek), 'kain' (baju + sarung)."""
    m = siapkan_bahan()
    rr = random.Random(seed)
    wanita = jenis == "wanita"
    K = Kerangka(pose, wanita, tinggi_duduk / skala, lengan=lengan)
    Bt = Bentuk()
    mk = m["manekin"] if manekin else m[kulit]
    rambut = None if manekin else m["rambut"]
    if pakaian == "ewer" and not wanita:
        bangun_badan(Bt, K, mk, m["kaos_hitam"], m["beludru_merah"], lengan_baju=0.45, rambut=rambut, rr=rr,
                     kepala_polos=manekin)
        rompi_ewer(Bt, K, rr)
        kalung(Bt, K, rr, 3)
        if pose != "duduk":
            bawahan_ewer_pria(Bt, K, rr)
        mahkota_pria(Bt, K, rr)
    elif pakaian == "ewer":
        bangun_badan(Bt, K, mk, m["beludru_marun"], m["jerami_tua"], lengan_baju=1.55, rambut=rambut, rr=rr,
                     kepala_polos=manekin)
        atasan_ewer_wanita(Bt, K, rr)
        kalung(Bt, K, rr, 2, mulai=1)
        if pose != "duduk":
            rok_jerami(Bt, K, rr)
        mahkota_wanita(Bt, K, rr)
    elif pakaian == "kain":
        bangun_badan(Bt, K, mk, m[warna_atas], m[warna_bawah], lengan_baju=0.6, rambut=rambut, rr=rr)
        if pose == "duduk":
            sarung_duduk(Bt, K, m[warna_bawah])
        else:
            sarung_berdiri(Bt, K, m[warna_bawah])
    else:
        bangun_badan(Bt, K, mk, m[warna_atas], m[warna_bawah], lengan_baju=0.5, paha_mat=m[warna_bawah],
                     paha_panjang=0.55, rambut=rambut, rr=rr)
    if manekin:
        Bt.bubut(m["alas"], [(0.27, 0.0), (0.275, 0.035), (0.25, 0.05), (0.0, 0.052)], seg=28, tutup_bawah=True)
    me = Bt.jadi(nama, skala)
    return me, K


def matriks_tifa(K, skala=1.0):
    """Posisi tifa di pelukan lengan kiri figur bergaya 'tifa' (koordinat figur)."""
    bawah = V((0.27, 0.06, 0.93)) * skala
    atas = V((-0.02, -0.33, 1.09)) * skala
    arah = (atas - bawah).normalized()
    rot = arah.to_track_quat("Z", "X").to_matrix().to_4x4()
    return Matrix.Translation(bawah) @ rot @ Matrix.Diagonal((0.85 * skala, 0.85 * skala, 0.52 / 0.765 * skala, 1))
