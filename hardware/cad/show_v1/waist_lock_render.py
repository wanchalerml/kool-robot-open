"""ภาพกลไกล็อกถาดเอว (8 ธ.ค. v20 · ไม่ใช้เครื่องมือ): ร่องหางเหยี่ยวบนหัวมือจับ · ลิ้นใต้ขายึด · ลิ่มผีเสื้อ + หมุด TPU
ใช้: xvfb-run -a python3 cad/show_v1/waist_lock_render.py → docs/show-v1/2026-12-08-waist-tray-lock.png
"""
import os

import numpy as np
import pyvista as pv
import trimesh
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
DOC = os.path.join(HERE, "..", "..", "docs", "show-v1")
FONT = "/usr/share/fonts/opentype/tlwg/Loma.otf"


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).ravel()
    return pv.PolyData(np.asarray(m.vertices), f)


def L(n):
    return trimesh.load(os.path.join(OUT, n))


cap = L("show_v1_shell6_หัวมือจับเอว.stl")
bar = trimesh.creation.box(extents=[30, 68, 6]); bar.apply_translation([-15, -62, 845])
trayR = L("show_v1_tray_ถาดเอว_ซีกขวา_PAHT-CF.stl")
trayL = L("show_v1_tray_ถาดเอว_ซีกซ้าย_PAHT-CF.stl")
key = L("show_v1_tray_ลิ่มผีเสื้อ_x2_PAHT-CF.stl")
pin = L("show_v1_tray_หมุดล็อก_x4_TPU.stl")

shots = []
# ① มุมเฉียงล่าง: ถาดขวาเลื่อนออกด้านข้าง 20 มม. + ยกตัด (เห็นลิ้นใต้ขายึด และร่องบนหัวจับ)
p = pv.Plotter(off_screen=True, window_size=(1100, 820)); p.set_background("white")
p.add_mesh(pvm(cap), color="#3b3b3b", smooth_shading=False)
p.add_mesh(pvm(bar), color="#b8bcc2")
t = trayR.copy(); t.apply_translation([0, -20, 0])
clip = trimesh.intersections.slice_mesh_plane(t, [0, 1, 0], [0, -150, 0], cap=True)
clip = trimesh.intersections.slice_mesh_plane(clip, [-1, 0, 0], [40, 0, 0], cap=True)
p.add_mesh(pvm(clip), color="#e07b39", opacity=1.0)
p.camera_position = [(-20, -250, 760), (-18, -100, 846), (0, 0, 1)]
p.camera.zoom(1.25)
shots.append((p.screenshot(return_img=True), "1) สอดลิ้น (ส้ม) เข้าร่องหางเหยี่ยวบนหัวมือจับ (ดำ) จากด้านข้าง แล้วเลื่อนเข้า 20 มม. ชนปลายร่อง"))
p.close()
# ② ด้านบน: รอยต่อกลาง ลิ่มผีเสื้อ ×2 + หมุด TPU ×4
p = pv.Plotter(off_screen=True, window_size=(1100, 820)); p.set_background("white")
for tt in (trayR, trayL):
    p.add_mesh(pvm(tt), color="#e07b39")
for dx in (0.0, 50.0):
    k = key.copy(); k.apply_translation([dx, 0, 0]); p.add_mesh(pvm(k), color="#2a6fb0")
    for sy in (1, -1):
        q = pin.copy()
        if sy > 0:
            q.apply_translation([0, 18, 0])
        q.apply_translation([dx, 0, 0]); p.add_mesh(pvm(q), color="#3cb371")
p.camera_position = [(240, -120, 1010), (120, 0, 858), (0, 0, 1)]
p.camera.zoom(1.6)
shots.append((p.screenshot(return_img=True), "2) วางลิ่มผีเสื้อ (ฟ้า) คร่อมรอยต่อกลาง แล้วกดหมุด TPU (เขียว) ×2/ลิ่ม · ถอด = งัดหมุดด้วยเล็บ"))
p.close()

W = sum(s[0].shape[1] for s in shots); H = shots[0][0].shape[0] + 70
img = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(img)
f = ImageFont.truetype(FONT, 22)
x = 0
for im, cap_t in shots:
    img.paste(Image.fromarray(im), (x, 0)); d.text((x + 20, im.shape[0] + 20), cap_t, fill="black", font=f); x += im.shape[1]
os.makedirs(DOC, exist_ok=True)
fn = os.path.join(DOC, "2026-12-08-waist-tray-lock.png")
img.save(fn)
print(fn)
