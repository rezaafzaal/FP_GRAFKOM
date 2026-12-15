# -*- coding: utf-8 -*-
"""
buat_tekstur_papua.py — tekstur tambahan untuk interior & kampung Papua.

  tikar_pandan : anyaman tikar daun pandan (warna + normal), tile 0,5 m
  noken        : tas jaring simpul dengan pita warna (warna + normal)
  perisai      : lukisan motif geometris pada perisai kayu (warna)
  ukiran       : panel ukiran motif spiral & zigzag, alur dicat kapur (warna + normal)
  tanah        : tanah halaman/jalan kampung yang dipadatkan (warna + normal), tile 6 m

Semua prosedural (numpy). Motif terinspirasi ukiran Papua secara umum, bukan
salinan motif suku tertentu. Memakai fungsi bantu dari buat_tekstur.py.
Jalankan dari folder proyek:  blender --background --python scripts/buat_tekstur_papua.py
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from buat_tekstur import noise, normal_dari_tinggi, simpan, campur, smooth01  # noqa: E402

N = 1024
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)


def tikar_pandan(seed=201):
    w = 32                       # lebar satu bilah (px) -> 32 bilah per ubin
    rng = np.random.default_rng(seed)
    i = (xx // w).astype(int)    # indeks bilah vertikal
    j = (yy // w).astype(int)    # indeks bilah horizontal
    fx = (xx % w) / w
    fy = (yy % w) / w
    atas_vertikal = ((i + j) % 2) == 0
    var_v = rng.uniform(-1, 1, 64)
    var_h = rng.uniform(-1, 1, 64)
    serat_v = noise(seed + 1, 300, 8)
    serat_h = noise(seed + 2, 8, 300)
    # bilah vertikal sesekali dicat gelap / merah (motif garis)
    warna_bilah = {7: (70, 42, 28), 15: (150, 52, 36), 23: (70, 42, 28), 31: (150, 52, 36)}
    dasar = np.array([206, 178, 124], np.float32) / 255
    warna = np.zeros((N, N, 3), np.float32)
    tinggi = np.zeros((N, N), np.float32)
    for vert in (True, False):
        m = atas_vertikal if vert else ~atas_vertikal
        idx = i if vert else j
        var = var_v[idx % 64] if vert else var_h[idx % 64]
        serat = serat_v if vert else serat_h
        lintang = fx if vert else fy         # posisi melintang bilah 0..1
        sepanjang = fy if vert else fx       # posisi sepanjang sel 0..1
        c = dasar * (1 + 0.07 * var)[..., None] * (1 + 0.06 * serat)[..., None]
        if vert:
            for k, col in warna_bilah.items():
                sel = (idx % 32) == k
                c[sel] = np.array(col, np.float32) / 255 * (1 + 0.05 * serat[sel])[..., None]
        tepi = np.clip(1 - np.minimum(lintang, 1 - lintang) * 7, 0, 1)
        lengkung = np.sin(np.pi * sepanjang)          # bilah melengkung naik-turun
        c = c * (1 - 0.35 * tepi)[..., None] * (0.82 + 0.18 * lengkung)[..., None]
        h = 0.6 + 0.4 * lengkung - 0.5 * tepi
        warna[m] = c[m]
        tinggi[m] = h[m]
    simpan(warna, "tikar_pandan_warna.jpg", True)
    simpan(normal_dari_tinggi(tinggi * 0.5, 2.0), "tikar_pandan_normal.png", False, kecil=True)


def noken(seed=211):
    # jaring belah ketupat: garis diagonal u+v dan u-v, simpul di persilangan
    p = 1024 / 48.0
    a = ((xx + yy) / p) % 1.0
    b = ((xx - yy) / p) % 1.0
    tali_a = np.clip(1 - np.abs(a - 0.5) * 2 / 0.38, 0, 1)
    tali_b = np.clip(1 - np.abs(b - 0.5) * 2 / 0.38, 0, 1)
    tali = np.maximum(tali_a, tali_b)
    simpul = np.clip(1 - np.hypot(a - 0.5, b - 0.5) / 0.22, 0, 1)
    # pita warna horizontal (mengelilingi tas)
    pita = [(178, 148, 102), (178, 148, 102), (160, 40, 34), (222, 182, 54), (40, 30, 26),
            (178, 148, 102), (210, 200, 182), (160, 40, 34), (178, 148, 102), (40, 30, 26)]
    n_pita = len(pita)
    k = ((yy / N) * n_pita * 2).astype(int) % n_pita
    tabel = np.array(pita, np.float32) / 255
    c = tabel[k]
    serat = noise(seed, 200, 200)
    c = c * (0.85 + 0.15 * tali)[..., None] * (1 + 0.05 * serat)[..., None]
    lubang = 1 - np.clip(tali * 1.6 + simpul, 0, 1)
    gelap = np.array([0.12, 0.09, 0.07], np.float32)
    c = c * (1 - lubang[..., None]) + gelap * lubang[..., None]
    tinggi = tali + 0.8 * simpul
    simpan(c, "noken_warna.jpg", True)
    simpan(normal_dari_tinggi(tinggi * 0.35, 2.0), "noken_normal.png", False, kecil=True)


def perisai(seed=221):
    u = xx / N * 2 - 1        # -1..1
    v = yy / N * 2 - 1
    r = np.sqrt((u / 0.98) ** 2 + (v / 0.98) ** 2)
    merah = np.array([150, 52, 34], np.float32) / 255
    putih = np.array([232, 224, 206], np.float32) / 255
    hitam = np.array([32, 24, 20], np.float32) / 255
    c = np.broadcast_to(merah, (N, N, 3)).copy()
    # bingkai putih + garis hitam
    c[(r > 0.86) & (r < 0.94)] = putih
    c[(r > 0.80) & (r <= 0.86)] = hitam
    # pita zigzag horizontal
    for v0 in (-0.42, 0.42):
        zig = v0 + 0.07 * (2 * np.abs(((u * 6) % 2) - 1) - 1)
        c[(np.abs(v - zig) < 0.035) & (r < 0.8)] = putih
        c[(np.abs(v - zig - 0.07) < 0.018) & (r < 0.8)] = hitam
    # lingkaran tengah: spiral sederhana putih di atas hitam
    rr = np.hypot(u, v)
    th = np.arctan2(v, u)
    c[rr < 0.28] = hitam
    spiral = np.abs(((rr * 18 - th / np.pi * 1.0) % 2) - 1) < 0.35
    c[(rr < 0.26) & spiral] = putih
    # mata kecil putih di kiri-kanan
    for cx in (-0.5, 0.5):
        d = np.hypot(u - cx, v)
        c[d < 0.1] = putih
        c[d < 0.05] = hitam
    c *= (1 + 0.06 * noise(seed, 60, 60))[..., None]
    simpan(c, "perisai_warna.jpg", True)


def ukiran(seed=231):
    """Papan kayu gelap; motif (spiral ganda, zigzag, garis) dipahat sebagai alur dan diisi kapur putih."""
    W, H = 512, 1024
    y2, x2 = np.mgrid[0:H, 0:W].astype(np.float32)
    u = x2 / W
    v = y2 / H
    kayu = campur((52, 30, 17), (92, 56, 32), smooth01(noise(seed, 3, 60)[:H, :W] * 0.6))
    alur = np.zeros((H, W), bool)
    pusat = []
    for k in range(4):
        cy = (k + 0.5) / 4
        for cx, arah in ((0.29, 1), (0.71, -1)):
            du = (u - cx) * W / H * 10.0
            dv = (v - cy) * 10.0
            rr = np.hypot(du, dv)
            th = np.arctan2(dv, du) * arah
            f = (rr * 3.2 - th / (2 * np.pi)) % 1.0          # spiral Archimedes 3 lilitan
            alur |= (np.abs(f - 0.5) < 0.16) & (rr < 0.95) & (rr > 0.08)
            pusat.append((cx, cy))
    for x0 in (0.07, 0.93):
        zig = x0 + 0.035 * (2 * np.abs(((v * 24) % 2) - 1) - 1)
        alur |= np.abs(u - zig) < 0.012
    for k in range(0, 5):
        alur |= np.abs(v - k / 4) < 0.007
    alur |= (u < 0.012) | (u > 0.988)
    c = kayu.copy()
    cat = np.array([228, 218, 198], np.float32) / 255     # kapur putih
    oker = np.array([168, 66, 40], np.float32) / 255      # merah oker
    c[alur] = cat
    for (cx, cy) in pusat:
        d = np.hypot((u - cx) * W / H * 10.0, (v - cy) * 10.0)
        c[d < 0.08] = oker
    c *= (1 + 0.05 * noise(seed + 1, 120, 120)[:H, :W])[..., None]
    tinggi = np.where(alur, 0.0, 1.0).astype(np.float32)
    simpan(c, "ukiran_warna.jpg", True)
    simpan(normal_dari_tinggi(tinggi * 0.6, 3.0), "ukiran_normal.png", False)


def tanah(seed=241):
    besar = noise(seed, 3, 3)
    sedang = noise(seed + 1, 14, 14)
    halus = noise(seed + 2, 220, 220)
    kerikil = np.clip(noise(seed + 3, 260, 260) - 2.0, 0, 1)
    jejak = np.clip(noise(seed + 4, 30, 6) - 1.2, 0, 1)
    t = smooth01(0.6 * besar + 0.4 * sedang)
    c = campur((122, 78, 48), (168, 116, 74), t)
    c *= (1 + 0.08 * halus)[..., None]
    c *= (1 - 0.10 * jejak)[..., None]
    batu = np.array([188, 176, 160], np.float32) / 255
    k = (kerikil * 0.9)[..., None]
    c = c * (1 - k) + batu * k
    tinggi = 0.3 * sedang + 0.2 * halus + 1.5 * kerikil
    simpan(c, "tanah_warna.jpg", True)
    simpan(normal_dari_tinggi(tinggi * 0.12, 2.5), "tanah_normal.png", False, kecil=True)


if __name__ == "__main__":
    tikar_pandan()
    noken()
    perisai()
    ukiran()
    tanah()
    print("Selesai: tekstur Papua")
