# -*- coding: utf-8 -*-
"""
buat_tekstur.py — Tekstur PBR prosedural untuk Rumah Kaki Seribu (versi final).

Semua tekstur tileable (bisa diulang tanpa sambungan), 1024 x 1024, dibuat dari
noise yang difilter di domain frekuensi (FFT), jadi tidak perlu foto/lisensi.
Tiap material dapat 2 peta: warna (JPG, sRGB) dan normal (PNG, OpenGL / +Y).

Orientasi mengikuti UV model yang sudah ada:
  - kayu batang (tiang, balok, pagar, kisi): serat searah sumbu V (vertikal di gambar)
  - papan dinding / lantai / soffit: papan = baris di gambar, serat searah U
  - pintu: papan = kolom, serat searah V
  - seng atap: gelombang = baris (48 gelombang per ubin = jarak 8,3 cm)

Jalankan di Blender (numpy sudah ada di Blender), dari folder fp_final:
  blender --background --python scripts/buat_tekstur.py
Atau Python biasa dengan numpy + Pillow.
"""
import os
import numpy as np

N = 1024
try:
    _DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _DIR = os.getcwd()
if os.path.basename(_DIR) == "scripts":      # fp_final/scripts -> fp_final/textures
    _DIR = os.path.dirname(_DIR)
OUT = os.path.join(_DIR, "textures")
os.makedirs(OUT, exist_ok=True)

FX = np.fft.fftfreq(N, 1.0 / N)[None, :]   # siklus per ubin, sumbu x (U)
FY = np.fft.fftfreq(N, 1.0 / N)[:, None]   # siklus per ubin, sumbu y (V)


def noise(seed, sx, sy, n=N):
    """Noise periodik: white noise -> filter Gauss anisotropik (sx, sy = siklus per ubin)."""
    rng = np.random.default_rng(seed)
    if n == N:
        fx, fy = FX, FY
    else:
        fx = np.fft.fftfreq(n, 1.0 / n)[None, :]
        fy = np.fft.fftfreq(n, 1.0 / n)[:, None]
    w = rng.standard_normal((n, n))
    f = np.exp(-((fx / sx) ** 2 + (fy / sy) ** 2))
    out = np.real(np.fft.ifft2(np.fft.fft2(w) * f))
    out -= out.mean()
    return out / (out.std() + 1e-9)


def smooth01(x):
    return 0.5 + 0.5 * np.tanh(x)


def campur(a, b, t):
    a = np.asarray(a, np.float32) / 255.0
    b = np.asarray(b, np.float32) / 255.0
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + b * t


def normal_dari_tinggi(h, kuat):
    """Peta normal OpenGL (+Y ke atas). Baris gambar 0 = atas, jadi dh/dv = -dh/drow."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dr = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    nx = -dx * kuat
    ny = dr * kuat
    nz = np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / l, ny / l, nz / l], -1) * 0.5 + 0.5


def simpan(arr, nama, jpg, kecil=False):
    arr = np.clip(arr, 0, 1)
    if kecil:                      # peta normal beton/bata cukup 512 px (lebih ringan)
        arr = arr.reshape(arr.shape[0] // 2, 2, arr.shape[1] // 2, 2, 3).mean((1, 3))
    path = os.path.join(OUT, nama)
    try:
        from PIL import Image
        img = Image.fromarray((arr * 255 + 0.5).astype(np.uint8), "RGB")
        if jpg:
            img.save(path, quality=90, optimize=True, subsampling=0)
        else:
            img.save(path, optimize=True)
    except ImportError:            # di dalam Blender: simpan lewat bpy
        import bpy
        h, w = arr.shape[:2]
        im = bpy.data.images.new(nama, w, h, alpha=False)
        rgba = np.concatenate([arr[::-1], np.ones((h, w, 1))], -1).astype(np.float32)
        im.pixels.foreach_set(rgba.ravel())
        im.filepath_raw = path
        im.file_format = 'JPEG' if jpg else 'PNG'
        im.save(quality=90)
        bpy.data.images.remove(im)
    print("  tekstur", nama)


# ----------------------------------------------------------------------------
# Kayu batang: serat memanjang searah V (kolom di gambar)
# ----------------------------------------------------------------------------
def kayu_batang(nama, seed, gelap, terang, kuat_normal=3.0, mata_kayu=6):
    halus = noise(seed, 220, 2.5)            # serat halus
    sedang = noise(seed + 1, 45, 1.6)         # pita serat
    lebar = noise(seed + 2, 7, 1.2)           # belang besar
    pori = noise(seed + 3, 420, 30)           # pori / goresan
    # variasi lembut sepanjang batang (terlihat setelah UV meregang)
    panjang = noise(seed + 4, 3, 6)
    g = 0.55 * halus + 0.75 * sedang + 0.55 * lebar + 0.25 * panjang
    t = smooth01(g * 0.55)
    warna = campur(gelap, terang, t)
    # garis serat gelap tipis
    garis = np.clip((halus - 1.1) * 0.9, 0, 1)
    warna *= (1 - 0.22 * garis)[..., None]
    warna *= (1 - 0.06 * pori)[..., None]
    # mata kayu kecil (lonjong searah serat)
    rng = np.random.default_rng(seed + 9)
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    tinggi_mata = np.zeros((N, N), np.float32)
    for _ in range(mata_kayu):
        cx, cy = rng.uniform(0, N), rng.uniform(0, N)
        rx, ry = rng.uniform(10, 22), rng.uniform(30, 70)
        dxw = (xx - cx + N / 2) % N - N / 2
        dyw = (yy - cy + N / 2) % N - N / 2
        d = np.sqrt((dxw / rx) ** 2 + (dyw / ry) ** 2)
        m = np.clip(1.0 - d, 0, 1) ** 1.5
        cincin = 0.5 + 0.5 * np.cos(d * 14)
        warna *= (1 - 0.35 * m * (0.6 + 0.4 * cincin))[..., None]
        tinggi_mata += m * 0.6
    tinggi = 0.5 * halus + 0.3 * sedang + 0.15 * pori - tinggi_mata
    simpan(warna, nama + "_warna.jpg", True)
    simpan(normal_dari_tinggi(tinggi * 0.13, kuat_normal), nama + "_normal.png", False)


# ----------------------------------------------------------------------------
# Papan: n papan per ubin, sambungan = garis gelap + alur di peta normal
# arah='baris' -> papan memanjang searah U (x), arah='kolom' -> searah V (y)
# ----------------------------------------------------------------------------
def papan(nama, seed, n_papan, gelap, terang, arah="baris", celah=3, kuat_normal=4.0,
          variasi=0.16, paku=True):
    rng = np.random.default_rng(seed)
    lebar_px = N // n_papan
    # serat sepanjang papan
    if arah == "baris":
        serat_h = noise(seed, 1.5, 160)
        serat_s = noise(seed + 1, 1.2, 40)
        pori = noise(seed + 2, 30, 420)
    else:
        serat_h = noise(seed, 160, 1.5)
        serat_s = noise(seed + 1, 40, 1.2)
        pori = noise(seed + 2, 420, 30)
    belang = noise(seed + 3, 5, 5)
    warna = np.zeros((N, N, 3), np.float32)
    tinggi = np.zeros((N, N), np.float32)
    idx = np.arange(N)
    for i in range(n_papan):
        a, b = i * lebar_px, (i + 1) * lebar_px if i < n_papan - 1 else N
        geser = rng.integers(0, N)
        off = rng.uniform(-variasi, variasi)
        if arah == "baris":
            sh = np.roll(serat_h[a:b], geser, 1)
            ss = np.roll(serat_s[a:b], geser, 1)
            bl = np.roll(belang[a:b], geser, 1)
        else:
            sh = np.roll(serat_h[:, a:b], geser, 0)
            ss = np.roll(serat_s[:, a:b], geser, 0)
            bl = np.roll(belang[:, a:b], geser, 0)
        g = 0.55 * sh + 0.8 * ss + 0.5 * bl
        t = smooth01(g * 0.55 + off * 4)
        c = campur(gelap, terang, t)
        c *= (1 - 0.18 * np.clip((sh - 1.1), 0, 1))[..., None]
        # tepi papan sedikit lebih gelap (aus)
        pos = (idx[a:b] - a) / max(1, (b - a - 1))
        tepi = np.clip(1 - np.minimum(pos, 1 - pos) * 12, 0, 1)
        if arah == "baris":
            c *= (1 - 0.18 * tepi)[:, None, None]
            h = 0.35 * sh + 0.2 * ss - 0.6 * tepi[:, None] ** 2
            warna[a:b] = c
            tinggi[a:b] = h
        else:
            c *= (1 - 0.18 * tepi)[None, :, None]
            h = 0.35 * sh + 0.2 * ss - 0.6 * tepi[None, :] ** 2
            warna[:, a:b] = c
            tinggi[:, a:b] = h
    warna *= (1 - 0.05 * pori)[..., None]
    # celah antar papan
    for i in range(n_papan):
        s = i * lebar_px
        rentang = [(s + k) % N for k in range(-celah // 2, celah - celah // 2)]
        if arah == "baris":
            warna[rentang] *= 0.32
            tinggi[rentang] -= 2.6
        else:
            warna[:, rentang] *= 0.32
            tinggi[:, rentang] -= 2.6
    # paku di ujung papan (2 per papan per ubin)
    if paku:
        yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
        for i in range(n_papan):
            tengah = i * lebar_px + lebar_px / 2
            for frac in (0.12, 0.62):
                for sisi in (-0.28, 0.28):
                    if arah == "baris":
                        cx, cy = frac * N, tengah + sisi * lebar_px
                    else:
                        cx, cy = tengah + sisi * lebar_px, frac * N
                    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
                    m = np.clip(1 - d / 4.0, 0, 1)
                    warna *= (1 - 0.55 * m)[..., None]
                    tinggi += m * 0.4
    simpan(warna, nama + "_warna.jpg", True)
    simpan(normal_dari_tinggi(tinggi * 0.12, kuat_normal), nama + "_normal.png", False)


# ----------------------------------------------------------------------------
# Seng gelombang: gelombang = baris, 48 per ubin
# ----------------------------------------------------------------------------
def seng(nama, seed):
    y = np.arange(N, dtype=np.float32)[:, None] * np.ones((1, N), np.float32)
    gel = np.sin(2 * np.pi * 48 * y / N)
    profil = np.sign(gel) * np.abs(gel) ** 0.8
    noda = noise(seed, 6, 3)
    karat = np.clip(noise(seed + 1, 14, 10) - 1.6, 0, 1)
    gores = noise(seed + 2, 3, 400)  # goresan searah kemiringan (memanjang ke x)
    # warna: abu-abu kebiruan, lebih terang di puncak gelombang, rembesan karat tipis
    dasar = campur((96, 100, 106), (150, 154, 160), smooth01(noda * 0.5 + profil * 0.35))
    dasar *= (1 - 0.05 * gores)[..., None]
    karat_warna = np.array([120, 74, 48], np.float32) / 255.0
    k = (karat * 0.4)[..., None]
    warna = dasar * (1 - k) + karat_warna * k
    tinggi = profil * 1.0 + 0.02 * gores
    simpan(warna, nama + "_warna.jpg", True)
    simpan(normal_dari_tinggi(tinggi, 2.6), nama + "_normal.png", False)


# ----------------------------------------------------------------------------
# Beton & plester bata
# ----------------------------------------------------------------------------
def beton(nama, seed, gelap, terang, bintik=0.10, kuat_normal=2.5):
    besar = noise(seed, 3, 3)
    sedang = noise(seed + 1, 18, 18)
    halus = noise(seed + 2, 260, 260)
    lubang = np.clip(noise(seed + 3, 300, 300) - 2.2, 0, 1)
    t = smooth01(0.6 * besar + 0.35 * sedang)
    warna = campur(gelap, terang, t)
    warna *= (1 + bintik * halus * 0.5)[..., None]
    warna *= (1 - 0.45 * lubang)[..., None]
    tinggi = 0.25 * sedang + 0.25 * halus - 1.2 * lubang
    simpan(warna, nama + "_warna.jpg", True)
    simpan(normal_dari_tinggi(tinggi * 0.12, kuat_normal), nama + "_normal.png", False, kecil=True)


def bata(nama, seed):
    # bata berplester: susunan bata samar 8 x 16 per ubin + plester
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    baris = 16
    tinggi_bata = N / baris
    r = np.floor(yy / tinggi_bata)
    lebar_bata = N / 8
    xs = xx + (r % 2) * lebar_bata * 0.5
    fy = (yy % tinggi_bata) / tinggi_bata
    fx = (xs % lebar_bata) / lebar_bata
    nat = np.minimum(np.minimum(fy, 1 - fy) * tinggi_bata, np.minimum(fx, 1 - fx) * lebar_bata)
    nat = np.clip(1 - nat / 3.0, 0, 1)
    rng = np.random.default_rng(seed)
    acak = rng.uniform(-1, 1, (baris + 1, 10))
    var = acak[r.astype(int) % baris, (np.floor(xs / lebar_bata).astype(int)) % 8]
    halus = noise(seed + 1, 200, 200)
    besar = noise(seed + 2, 4, 4)
    t = smooth01(0.4 * besar + 0.35 * var + 0.15 * halus)
    warna = campur((160, 88, 54), (204, 128, 84), t)
    warna = warna * (1 - 0.35 * nat[..., None]) + np.array([0.62, 0.55, 0.48]) * 0.35 * nat[..., None]
    tinggi = 0.3 * halus - 1.0 * nat
    simpan(warna, nama + "_warna.jpg", True)
    simpan(normal_dari_tinggi(tinggi * 0.12, 3.0), nama + "_normal.png", False, kecil=True)


if __name__ == "__main__":
    print("Membuat tekstur ke", OUT)
    kayu_batang("kayu_bangunan", 11, (66, 32, 17), (128, 66, 36))
    kayu_batang("kayu_oranye", 21, (130, 52, 22), (196, 96, 50))
    kayu_batang("kayu_kisi", 31, (118, 64, 30), (192, 124, 66), mata_kayu=4)
    papan("papan_dinding", 41, 8, (70, 38, 22), (126, 72, 44), arah="baris", celah=4)
    papan("papan_lantai", 51, 10, (96, 62, 40), (156, 108, 72), arah="baris", celah=5)
    papan("kayu_pintu", 61, 5, (62, 40, 26), (114, 78, 52), arah="kolom", celah=5, paku=False)
    papan("soffit", 71, 32, (196, 168, 132), (232, 212, 182), arah="baris", celah=3,
          kuat_normal=3.0, variasi=0.08, paku=False)
    seng("seng_atap", 81)
    beton("beton", 91, (150, 138, 124), (196, 184, 168))
    bata("bata", 101)
    print("Selesai.")
