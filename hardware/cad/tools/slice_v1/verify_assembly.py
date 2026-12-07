"""เช็กความเข้ากันได้ทั้งตัวจากไฟล์จริงใน cad/out (KOOL 8 ธ.ค. 2569 · ไม่ใช่ผลในหน่วยความจำของ v1_build)
ทุกชิ้นใน manifest (ขวา + กลาง + ซ้ายที่สะท้อน) + หัว/คอ (เลื่อน x −15) + กล่องจออก + เท้า + ถาดเอว → ทุกคู่ที่กรอบชนกัน
เกณฑ์: ทับ > 50 มม.³ = ❌ · 1–50 มม.³ = ผิวสัมผัส (รายการเทียบกับที่ยอมรับแล้วใน shell6_report)
ใช้: python3 verify_assembly.py"""
import json, os, sys
import numpy as np, trimesh
from manifold3d import Manifold, Mesh
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "out"))
SX = -15.0
FLIP = np.diag([1.0, -1.0, 1.0, 1.0])
man = json.load(open(f"{OUT}/show_v1_shell6_manifest.json"))
M = {}
for f, i in man.items():
    m = trimesh.load(f"{OUT}/{f}"); k = f[15:-4]
    M[k] = m
    if i.get("mirror"):
        M[k + "(ซ้าย)"] = m.copy().apply_transform(FLIP)
for f in sorted(os.listdir(OUT)):
    if not f.endswith(".stl"):
        continue
    if f.startswith(("show_v1_head4_เปลือก", "show_v1_head4_หน้ากาก", "show_v1_frame_upper_คอบน", "show_v1_frame_upper_ฐานคอ")):
        m = trimesh.load(f"{OUT}/{f}"); m.apply_translation([SX, 0, 0]); M["หัว/คอ:" + f[8:-4]] = m
    elif f.startswith("show_v1_chest_tilt_"):
        M["จอ8:" + f[19:-4]] = trimesh.load(f"{OUT}/{f}")
    elif f.startswith("show_v1_foot1_") and not any(k in f for k in ("สปริง", "ล้อ", "TEST")):
        M["เท้า:" + f[14:-4]] = trimesh.load(f"{OUT}/{f}")
    elif f.startswith("show_v1_tray_"):
        M["ถาดเอว:" + f[13:-4]] = trimesh.load(f"{OUT}/{f}")
to = lambda t: Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
MF = {k: to(m) for k, m in M.items()}
skip = {("ซื้อ_LiDAR_ตัวแทน", "แท่น_LiDAR"), ("ซื้อ_XVF3800_ตัวแทน", "ซื้อ_XVF3800_หัวUSB-C90องศา_ตัวแทน")}
ext = lambda k: k.split(":")[0] in ("หัว/คอ", "จอ8", "เท้า", "ถาดเอว")
names = list(M); bad, fine, n = [], [], 0
for i, a in enumerate(names):
    ba = M[a].bounds
    for b in names[i + 1:]:
        bb = M[b].bounds
        if np.any(ba[1] < bb[0] - 0.5) or np.any(ba[0] > bb[1] + 0.5):
            continue
        if ext(a) and ext(b) and a.split(":")[0] == b.split(":")[0]:
            continue                                    # ภายในชุดเดียวกัน (หัว/เท้า) ตรวจในสคริปต์ของมันเอง
        if (a, b) in skip or (b, a) in skip or (a.replace("(ซ้าย)", ""), b.replace("(ซ้าย)", "")) in skip:
            continue
        n += 1
        v = (MF[a] ^ MF[b]).volume()
        if v > 50:
            bad.append((a, b, v))
        elif v > 1:
            fine.append((a, b, v))
print(f"ชิ้นในการตรวจ {len(M)} (รวมฝั่งซ้าย) · คู่ที่ตรวจ {n}")
print(f"ทับกัน > 50 มม.³: {'✅ ไม่มี' if not bad else len(bad)}")
for a, b, v in sorted(bad, key=lambda q: -q[2]):
    print(f"  ❌ {a} ↔ {b}: {v / 1000:.2f} ซม.³")
print(f"ผิวสัมผัส 1–50 มม.³: {len(fine)} คู่")
for a, b, v in sorted(fine, key=lambda q: -q[2]):
    print(f"  · {a} ↔ {b}: {v:.1f} มม.³")
sys.exit(1 if bad else 0)
