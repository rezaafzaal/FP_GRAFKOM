"""Render Cycles untuk folder render/.
   blender --background --python scripts/render_cycles.py [-- 08 11]   (atau python3 dengan modul bpy)
Tiap pekerjaan = (scene, kamera, nama file). Setelan sama dengan render sebelumnya: 1280x720, 32 sampel + denoise."""
import bpy, os, sys, time
try:
    SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    SCRIPT_DIR = os.getcwd()
PROYEK = os.path.dirname(SCRIPT_DIR) if os.path.basename(SCRIPT_DIR) == "scripts" else SCRIPT_DIR
bpy.ops.wm.open_mainfile(filepath=os.path.join(PROYEK, "kampung_kaki_seribu.blend"))
KERJA = [
    ("Eksterior_Siang", "Kam_Kampung", "01_kampung_siang"),
    ("Eksterior_Sore", "Kam_Kampung", "02_kampung_sore"),
    ("Eksterior_Malam", "Kam_Kampung", "03_kampung_malam"),
] + [("Interior_Api", f"Kam_Dalam_{k}", n) for k, n in (
    (1, "04_rumah1_perapian_keluarga"), (2, "05_rumah2_ngimsi_ngimdi"), (3, "06_rumah3_gantung_noken"),
    (4, "07_rumah4_lumbung"), (5, "08_rumah5_ruang_adat_tifa"), (6, "09_rumah6_para_para_dapur_sagu"))] + [
    ("Eksterior_Malam", "Kam_Unggun", "10_api_unggun_malam"),
    ("Interior_Api", "Kam_Ewer", "11_pakaian_adat_ewer"),
]
if "--" in sys.argv:                      # blender --background --python scripts/render_cycles.py -- 08 10
    pilih = set(sys.argv[sys.argv.index("--") + 1:])
elif sys.argv[0].endswith(".py"):          # python3 scripts/render_cycles.py 08 10 (bpy sebagai modul)
    pilih = set(sys.argv[1:])
else:
    pilih = set()                         # tanpa argumen: render semua
os.makedirs(os.path.join(PROYEK, "render"), exist_ok=True)
for scene, kam, nama in KERJA:
    if pilih and nama not in pilih and nama[:2] not in pilih:
        continue
    s = bpy.data.scenes[scene]
    s.camera = bpy.data.objects[kam]
    r = s.render
    r.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 32
    s.cycles.use_denoising = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    r.image_settings.file_format = "JPEG"
    r.image_settings.quality = 90
    r.filepath = os.path.join(PROYEK, "render", nama + ".jpg")
    t = time.time()
    bpy.ops.render.render(write_still=True, scene=s.name)
    print(f"[OK] {nama}.jpg  ({scene} / {kam})  {time.time() - t:.0f} s", flush=True)
