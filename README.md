# Kampung Kaki Seribu

Rekonstruksi 3D kampung rumah adat **Kaki Seribu (Mod Aki Aksa)** suku Arfak, Papua Barat.
Final Project mata kuliah Grafika Komputer.

![Kampung siang](render/01_kampung_siang.jpg)

## Tentang proyek

Proyek ini memodelkan sebuah kampung Arfak berisi enam rumah panggung Kaki Seribu yang
melingkari halaman dengan api unggun di tengahnya. Ada dua hasil:

1. **Viewer web interaktif** ([index.html](index.html)): dibuat dengan three.js. Model kampung
   bisa dijelajahi langsung di browser.
2. **Scene Blender** ([kampung_kaki_seribu.blend](kampung_kaki_seribu.blend)): enam rumah
   lengkap dengan interior, tekstur PBR, pencahayaan siang/sore/malam, kamera, dan render
   Cycles di folder [render/](render/).

Isi kampung:

- **Enam rumah**, masing-masing dengan interior berbeda:
  1. Perapian keluarga
  2. Ngimsi & ngimdi (ruang perempuan dan laki-laki)
  3. Tempat gantung noken
  4. Lumbung hasil kebun
  5. Ruang adat & tifa, dengan pakaian adat Ewer
  6. Para-para & dapur sagu
- **Halaman**: api unggun yang menyala saat malam, enam warga di sekelilingnya, tungku
  bakar batu, kebun ubi, pisang, sagu, hutan, dan bukit.

### Fitur viewer

- Pilih rumah 1–6, lihat dari luar atau dalam, dan klik komponen arsitektur (atap, dinding,
  kaki, tangga, dan lainnya) untuk melihat keterangannya.
- Waktu siang, sore, dan malam, atau geser jam. Api unggun menyala dan warga muncul setelah senja.
- Buka pintu, buka atap, tur kamera, serta atur rotasi, skala, dan eksposur.
- **Mode Jalan** (first-person): WASD untuk berjalan, mouse untuk menoleh, Shift untuk lari,
  Spasi untuk lompat, E untuk membuka pintu, Esc untuk keluar.

Daftar kontrol lengkap ada di [BACA_SAYA.txt](BACA_SAYA.txt).

## Menjalankan di lokal

Viewer memuat file `.glb` sehingga **harus dibuka lewat server lokal**. Membuka `index.html`
dengan klik dua kali tidak akan berhasil karena browser memblokir pemuatan file dari `file://`.

Semua library (three.js r160 dan three-mesh-bvh) sudah ada di folder [lib/](lib/), jadi tidak
perlu `npm install` maupun koneksi internet.

### Prasyarat

- Python 3 (hanya untuk server lokal)
- Browser modern (Chrome, Edge, atau Firefox)

### Cara 1: Windows (paling mudah)

Klik dua kali [jalankan.bat](jalankan.bat). Skrip ini menjalankan server di port 8020 lalu
membuka browser ke `http://localhost:8020/index.html`. Untuk berhenti, tutup jendela
"Server Kampung Kaki Seribu".

### Cara 2: Manual (semua OS)

Dari folder proyek:

```bash
python -m http.server 8020
```

Pakai `python3` di macOS/Linux, atau `py` di Windows bila `python` tidak dikenali.
Lalu buka <http://localhost:8020/index.html>.

Server statis lain juga bisa dipakai, misalnya `npx serve` atau ekstensi Live Server di VS Code.

> Model kampung berukuran sekitar 13 MB, jadi pemuatan pertama bisa memerlukan beberapa detik.

### Membuka di Blender

Buka [kampung_kaki_seribu.blend](kampung_kaki_seribu.blend) dengan **Blender 5.3 atau lebih baru**.

- Pilih scene di kanan atas: `Eksterior_Siang`, `Eksterior_Sore`, `Eksterior_Malam`, atau `Interior_Api`.
- Klik salah satu kamera (`Kam_Kampung`, `Kam_Dalam_1` … `Kam_Dalam_6`, `Kam_Unggun`, `Kam_Ewer`,
  `Kam_Atas`), lalu tekan Ctrl + Numpad 0.
- Tekan F12 untuk render Cycles.

## Membangun ulang aset (opsional)

File `.blend` dan `.glb` sudah jadi, jadi langkah ini hanya diperlukan bila ingin membuat ulang
aset dari skrip. Jalankan dari folder proyek, dengan `blender` sudah ada di PATH:

```bash
blender --background --python scripts/buat_tekstur.py          # tekstur PBR rumah
blender --background --python scripts/buat_tekstur_papua.py    # tikar, noken, perisai, ukiran, tanah
blender --background --python scripts/gabung_kampung.py        # rakit kampung -> .blend + .glb
blender --background --python scripts/render_cycles.py         # render ulang folder render/
```

- `gabung_kampung.py` membaca `sumber/rumah_kaki_seribu_final.blend` dan **menimpa**
  `kampung_kaki_seribu.blend`, `kampung_kaki_seribu.glb`, serta `warga_malam.glb`.
  Jangan menjalankannya setelah mengedit `.blend` secara manual karena perubahan itu akan hilang.
- `render_cycles.py` bisa merender sebagian saja, misalnya `... render_cycles.py -- 08 11`.

## Struktur folder

```
fp_kampung/
├── index.html                  viewer three.js
├── jalankan.bat                server lokal + buka browser (Windows)
├── kampung_kaki_seribu.glb     model kampung untuk viewer
├── warga_malam.glb             warga di api unggun (tampil saat malam)
├── kampung_kaki_seribu.blend   scene Blender lengkap
├── lib/                        three.js r160, three-mesh-bvh
├── textures/                   tekstur PBR (warna + normal map)
├── render/                     hasil render Cycles
├── scripts/                    skrip Blender: tekstur, perakitan, warga, render
└── sumber/                     model satu rumah, dasar perakitan kampung
```

## Galeri

| Sore | Malam | Api unggun |
|---|---|---|
| ![](render/02_kampung_sore.jpg) | ![](render/03_kampung_malam.jpg) | ![](render/10_api_unggun_malam.jpg) |
| ![](render/04_rumah1_perapian_keluarga.jpg) | ![](render/08_rumah5_ruang_adat_tifa.jpg) | ![](render/11_pakaian_adat_ewer.jpg) |

## Kredit

- **Bagian rumah** (atap, dinding, lantai, kaki, tangga, pagar): tim FP (folder `fp_v1`)
- **Kisi dinding, lingkungan kampung, interior, kamera, viewer**: Reza Afzaal Faizullah Taqy (5025241051)
- **Pencahayaan** (`lighting_dinding.py`): Muhammad Hilbran Akmal Abrar (5025241052)
- **Budaya**: pembagian ruang ngimsi/ngimdi, perapian, noken, tifa, dan pakaian adat Ewer
  mengacu pada foto referensi kelompok. Tekstur, isi interior, manekin, dan warga dibuat
  secara prosedural, bukan hasil pemindaian benda asli.
