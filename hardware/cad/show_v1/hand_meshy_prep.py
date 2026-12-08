"""มือ 5 นิ้วจาก Meshy (8 ธ.ค. 2569 · กฎ 04:51: ชิ้นภายนอกให้ Meshy ออกแบบ) → มือขวาพิมพ์ได้ 2 ชิ้น

ที่มา: Meshy (Chrome Desktop) ภาพ Nano Banana 2 จากภาพต้นแบบ final_render_v1 + ครอปมือ → Image to 3D Meshy 7.5 (848k เหลี่ยม)
ไฟล์ : Downloads\\Meshy_AI_Product_render_of_ONE_right_robot_hand_20261208_generate.glb (ไม่ลง git)

แบบ (KOOL · ส่วนต่อภายในออกแบบเอง):
 - จัดมือ: นิ้วตามแกนข้อมือ aW · ฝ่ามือหัน +y (หาต้นขา) · โป้งไปหน้า +x · สเกลให้ปลายนิ้วเท่ามือเดิม (~t 180) · ปลอกข้อมือ Meshy ตรงแกน
 - ชิ้น ① "มือขวา_ปลอกข้อมือ" = ปลอกข้อมือ Meshy ตัน (t 9.6…22): M3 ×3 (r 20 · มุมเดิม) ขันจากด้านล่างลง heat-set ในซีกล่างข้อมือ (หัวจมในรูเคาน์เตอร์)
   · หลุมหัวน็อต M8 กลาง (t 9…16 เหมือนเดิม) · รูสาย ⌀6 (r 9.5 ทิศ e2W) · หลุมรับเดือย ⌀28.2 ลึก 5.8 ด้านล่าง
 - ชิ้น ② "มือขวา" = ตัวมือ Meshy (t ≥ 22) ตัน (พิมพ์ infill) + เดือย ⌀27.6 สูง 5.5 เข้าหลุมปลอก · ยึดด้วย M3 แนวรัศมี ×2 จากผิวนอกปลอก (ด้านหลังมือ)
   ลง heat-set ในเดือย · ช่องสาย ⌀7 จากรูสายเดือย → ปุ่มกดพูด PDPA ฝ่ามือ (รู ⌀12.5 + โพรงหลัง ⌀22 ลึก 25)
   (แก้ปัญหาแบบเดิม: มือเปลือกปิด → ขัน M3 ×3 จากในมือไม่ได้จริง)
 - ถอด: คลาย M3 แนวรัศมี ×2 → ดึงตัวมือ → คลาย M3 ×3 ใต้ปลอก → ถึงหัว M8 (ตั้งแรงข้อมือ)
ใช้: python3 cad/show_v1/hand_meshy_prep.py [path.glb] → cad/out/show_v1_shell6_มือขวา*.stl + show_v1_hand_meshy_report.txt
"""
import json
import math
import os
import sys

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import v1_ai as A        # noqa: E402
import v1_frame as F     # noqa: E402

OUT = os.path.join(HERE, "..", "out")
P = "show_v1_shell6_"
GLB = os.path.expanduser("/mnt/user-data/uploads/Downloads/Meshy_AI_Product_render_of_ONE_right_robot_hand_20261208_generate.glb")

T_CAP0, T_CAP1 = 9.6, 13.0          # ระนาบฝาบนมือ (เหมือน v1_build)
T_SPLIT = 22.0                      # รอยแยกปลอกข้อมือ / ตัวมือ
TIP_T = 180.0                       # ปลายนิ้วกลาง (มือเดิม 178)
SPIG_R, SPIG_H, CLR = 13.8, 5.5, 0.3
M3_R, M3_CB_R, M3_CB_T = 1.7, 3.0, 15.0     # รู M3 · เคาน์เตอร์ ⌀6 จาก t 22 ถึง t 15 (น็อต M3×12)
INS_R, INS_L = 2.0, 6.0             # heat-set M3 (OD4) ในเดือย
RAD_T = T_SPLIT - SPIG_H / 2        # ระดับน็อตแนวรัศมี
RAD_ANG = (140.0, 220.0)            # มุมน็อตแนวรัศมี (องศา รอบแกน จาก −n ฝ่ามือ = หลังมือ ±40)
BTN_R, BTN_CAV_R, BTN_DEPTH = 6.25, 11.0, 25.0
PALM_T = 58.0                       # ปุ่มกลางฝ่ามือ (ระยะตามแกนข้อมือ)
R_CUFF = 26.5                       # 8 ธ.ค. 12:43 ข้อมือเรียบ: ปลอกเติมเป็นวงกลม r 26.5 (= ผิวปลายแขนล่าง · wrist_smooth.py) ขอบล่างลบมุม 1×45°


def to_man(t):
    return Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))


def tm(M):
    g = M.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=False)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def frame():
    cW, aW = A.KNOBS["ข้อมือ"][0].astype(float), unit(A.KNOBS["ข้อมือ"][1])
    n = unit(np.array([0, 1.0, 0]) - aW * aW[1])                  # ฝ่ามือ → ต้นขา (+y)
    th = unit(np.cross(n, aW))                                       # โป้ง
    if th[0] < 0:
        th = -th
    return cW, aW, n, th


def load_meshy(path, cW, aW, n, th, rep):
    s = trimesh.load(path)
    m = s.to_geometry() if hasattr(s, "to_geometry") else s
    v = np.asarray(m.vertices, float)
    y0, y1 = v[:, 1].min(), v[:, 1].max()
    fr = (v[:, 1] - y0) / (y1 - y0)
    cuff = fr < 0.06
    cx, cz = v[cuff, 0].mean(), v[cuff, 2].mean()
    # ตรวจทิศ (Meshy: นิ้ว +y · ฝ่ามือ +z · โป้ง +x) → โลก (aW, n, th)
    band = (fr > 0.3) & (fr < 0.65)
    assert v[band, 0].max() > -v[band, 0].min() - 0.05, "โป้งไม่อยู่ฝั่ง +x"
    assert v[fr > 0.9, 2].mean() > v[(fr > 0.15) & (fr < 0.35), 2].mean(), "ฝ่ามือไม่ใช่ +z"
    s_ = (TIP_T - T_CAP0 + 1.0) / (y1 - y0)       # ปลายข้อมือ Meshy ยื่นเลยระนาบ 1 มม. แล้วตัดให้เรียบ (ก้นปลอก Meshy ไม่เรียบ ~0.1)
    B_m = np.c_[[0, 1, 0], [0, 0, 1], [1, 0, 0]].astype(float)      # คอลัมน์: นิ้ว ฝ่า โป้ง
    B_w = np.c_[aW, n, th]
    R = B_w @ B_m.T
    mirror = np.linalg.det(R) < 0
    loc = (v - [cx, y0, cz]) * s_
    w = loc @ R.T + cW + aW * (T_CAP0 - 1.0)
    t = trimesh.Trimesh(w, m.faces, process=True)
    if t.volume < 0:
        t.invert()
    M = to_man(t)
    M = M.simplify(0.05)
    rep.append(f"Meshy {len(m.faces):,} เหลี่ยม → สเกล ×{s_:.1f} (ยาว {y1-y0:.3f} → {TIP_T-T_CAP0+1:.0f} มม. · ตัดเรียบที่ t {T_CAP0}) · ลดเหลือ {M.num_tri():,} เหลี่ยม (ผิด ≤0.05 มม.) · {'สะท้อน (เป็นมือซ้าย)' if mirror else 'มือขวาตรง ไม่ต้องสะท้อน'}")
    return M


def build(H, cW, aW, n, th, rep):
    e1, e2 = F.perp(aW)
    cyl = lambda c, r, t0, t1, seg=48: A.cyl_t(c, aW, r, t0, t1, seg=seg)
    above = A.halfspace(cW + aW * T_CAP0, -aW)                       # เก็บ t ≥ 9.6 (ทิศ −aW คือฝั่งข้อมือ: halfspace เก็บ (x−p)·n ≤ 0)
    H = H ^ above
    cuff = H ^ A.halfspace(cW + aW * T_SPLIT, aW)
    body = H ^ A.halfspace(cW + aW * T_SPLIT, -aW)
    import wrist_smooth as WS
    e1_, e2_ = F.perp(aW)
    cuff = cuff + WS.revolve(WS.rounded_ring(0.0, R_CUFF, T_CAP0, T_SPLIT, rr=1.0, n=1, lo=False, hi=False), cW, aW, unit(e1_), unit(e2_))
    rep.append(f"ปลอกข้อมือเติมวงกลม r {R_CUFF} (ข้อมือเรียบต่อแขนล่าง)")
    # ---- ปลอกข้อมือ ----
    for k in range(3):
        q = cW + (math.cos(k * 2.094) * e1 + math.sin(k * 2.094) * e2) * 20.0
        cuff = cuff - cyl(q, M3_R, T_CAP0 - 1, T_SPLIT + 1, 24) - cyl(q, M3_CB_R, M3_CB_T, T_SPLIT + 1, 24)
    cuff = cuff - cyl(cW, 9.0, 9.0, 16.0)                                        # หลุมหัว M8 (เดิม)
    cab = cW + e2 * 9.5
    cuff = cuff - cyl(cab, 3.0, 0.0, T_SPLIT + 1, 20)                             # รูสาย
    cuff = cuff - cyl(cW, SPIG_R + CLR, T_SPLIT - SPIG_H - CLR, T_SPLIT + 1, 96)  # หลุมรับเดือย
    # ---- ตัวมือ + เดือย ----
    spig = cyl(cW, SPIG_R, T_SPLIT - SPIG_H, T_SPLIT + 0.5, 96)
    body = body + spig
    # น็อตแนวรัศมี (ฝั่งหลังมือ = −n)
    rad_pts = []
    for ang in RAD_ANG:
        a = math.radians(ang)
        d = unit(-n * math.cos(a - math.pi) + th * math.sin(a - math.pi))
        d = unit(d - aW * (d @ aW))
        p0 = cW + aW * RAD_T
        hole = Manifold.cylinder(40.0, M3_R, M3_R, 20).translate([0, 0, SPIG_R - 1.0])
        ins = Manifold.cylinder(INS_L + 0.5, INS_R, INS_R, 20).translate([0, 0, SPIG_R - INS_L])
        csk = Manifold.cylinder(4.0, 3.0, 3.0 + 4.0, 24).translate([0, 0, 0])
        Rm = trimesh.geometry.align_vectors([0, 0, 1], d)
        def place(M_, Rm=Rm, p0=p0):
            return M_.transform(np.c_[Rm[:3, :3], p0][:3])
        # หาระยะผิวนอกปลอกตามแนว d (ยิงรังสี)
        ct = tm(cuff)
        loc, _, _ = ct.ray.intersects_location([p0 + d * 60], [-d])
        r_out = 60 - min(np.linalg.norm(l - (p0 + d * 60)) for l in loc) if len(loc) else 26.0
        cuff = cuff - place(hole) - place(csk.translate([0, 0, r_out - 3.0]))
        body = body - place(ins)
        rad_pts.append((ang, round(r_out, 1)))
    # ช่องสาย + ปุ่มกดพูดฝ่ามือ
    bt = tm(body)
    sec = bt.section(aW, cW + aW * PALM_T)
    p2, T2 = sec.to_2D()
    big = max(p2.polygons_full, key=lambda q: q.area)
    c2 = np.array(big.centroid.coords[0])
    c0 = (T2 @ np.r_[c2, 0, 1])[:3]
    hits = {}
    for sgn in (1, -1):
        loc, _, _ = bt.ray.intersects_location([c0], [sgn * n])
        hits[sgn] = loc[np.argmin(np.linalg.norm(loc - c0, axis=1))]
    PALM = hits[1]
    thick = float(np.linalg.norm(hits[1] - hits[-1]))
    global BTN_DEPTH   # รูหน้าแผง ⌀12.5 ทะลุผนังฝ่ามือ + โพรงหลังปุ่ม
    BTN_DEPTH = min(BTN_DEPTH, thick - 8.0)
    btn = Manifold.cylinder(BTN_DEPTH + 6.0, BTN_R, BTN_R, 40).translate([0, 0, -BTN_DEPTH]) + \
        Manifold.cylinder(BTN_DEPTH - 3.0, BTN_CAV_R, BTN_CAV_R, 40).translate([0, 0, -BTN_DEPTH])
    Rb = trimesh.geometry.align_vectors([0, 0, 1], n)
    body = body - btn.transform(np.c_[Rb[:3, :3], PALM][:3])
    s_ = cab + aW * (T_SPLIT - SPIG_H - 1.0)
    e_ = PALM - n * (BTN_DEPTH - 8.0)
    dd = e_ - s_
    ch = Manifold.cylinder(float(np.linalg.norm(dd)) + 4.0, 3.5, 3.5, 24).translate([0, 0, -2.0])
    Rc = trimesh.geometry.align_vectors([0, 0, 1], unit(dd))
    body = body - ch.transform(np.c_[Rc[:3, :3], s_][:3])
    rep.append(f"ปลอกข้อมือ t {T_CAP0}…{T_SPLIT} · M3 ×3 r20 เคาน์เตอร์ ⌀6 ถึง t {M3_CB_T} (น็อต M3×12) · หลุม M8 · รูสาย ⌀6 · หลุมเดือย ⌀{2*(SPIG_R+CLR):.1f} ลึก {SPIG_H+CLR}")
    rep.append(f"ตัวมือ t ≥ {T_SPLIT} ตัน (พิมพ์ infill) + เดือย ⌀{2*SPIG_R:.1f}×{SPIG_H} · M3 แนวรัศมี ×2 (หลังมือ) หัวจมผิวปลอก r " + ", ".join(f"{r}" for _, r in rad_pts) + f" → heat-set M3 ในเดือย (น็อต M3×{int(round(max(r for _, r in rad_pts) - SPIG_R + INS_L - 2, -0))} หัวจม)")
    rep.append(f"ปุ่มกดพูดฝ่ามือ (+y) ที่ {np.round(PALM,0).tolist()} (ฝ่ามือหนา {thick:.0f}) · รู ⌀{2*BTN_R} + โพรง ⌀{2*BTN_CAV_R} ลึก {BTN_DEPTH:.0f} (ผนังหลังมือเหลือ ≥ 8) · ช่องสาย ⌀7 จากเดือยถึงโพรงปุ่ม ยาว {np.linalg.norm(dd):.0f}")
    return cuff, body


def checks(cuff, body, rep):
    man = json.load(open(os.path.join(OUT, P + "manifest.json")))
    near = []
    hb = tm(cuff + body).bounds
    for fn in man:
        if "มือขวา" in fn:
            continue
        m = trimesh.load(os.path.join(OUT, fn))
        if np.any(m.bounds[0] > hb[1] + 5) or np.any(m.bounds[1] < hb[0] - 5):
            continue
        try:
            v = ((cuff + body) ^ to_man(m)).volume()
        except Exception:
            continue
        if v > 1.0:
            near.append((fn.replace(P, "").replace(".stl", ""), v))
    rep.append("เช็กชนกับชิ้นตัวหุ่น (ท่ายืน): " + ("✅ ไม่ชน" if not near else "❌ " + ", ".join(f"{k} {v:.0f} มม.³" for k, v in near)))
    return not near


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else GLB
    rep = ["มือขวา 5 นิ้ว จาก Meshy · KOOL 8 ธ.ค. 2569 (robot v19) · ยังไม่พิมพ์"]
    cW, aW, n, th = frame()
    H = load_meshy(path, cW, aW, n, th, rep)
    cuff, body = build(H, cW, aW, n, th, rep)
    ok = checks(cuff, body, rep)
    out = {"มือขวา_ปลอกข้อมือ": cuff, "มือขวา": body}
    for k, M in out.items():
        t = tm(M)
        rep.append(f"{k}: {t.volume/1000:.1f} ซม.³ · ขนาด {np.round(t.extents,0).tolist()} · ปิดสนิท {'✅' if t.is_watertight else '❌'} · ก้อน {len(M.decompose())}")
        assert t.is_watertight and t.volume > 0, k
        import wrist_smooth as WS
        tol, _ = WS.save(M, os.path.join(OUT, P + k + ".stl"))     # โหลดกลับแล้วต้องปิดสนิท (float32)
        rep.append(f"  เขียน {k}: simplify {tol}")
    man_p = os.path.join(OUT, P + "manifest.json")
    man = json.load(open(man_p))
    ent = man.get(P + "มือขวา.stl", {"color": "dark", "mirror": True, "mat": "PLA ดำ"})
    if P + "มือขวา_ปลอกข้อมือ.stl" not in man:
        new = {}
        for k, v in man.items():
            new[k] = v
            if k == P + "มือขวา.stl":
                new[P + "มือขวา_ปลอกข้อมือ.stl"] = dict(ent)
        man = new
    json.dump(man, open(man_p, "w"), ensure_ascii=False, indent=1)
    rep.append("ชิ้นซ้าย = สะท้อน (manifest mirror) · สี/วัสดุ PLA ดำ เหมือนเดิม · ไม่ใช้ v1_hand5 (นิ้วชั่วคราว) แล้ว")
    open(os.path.join(OUT, "show_v1_hand_meshy_report.txt"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))
    return ok


if __name__ == "__main__":
    main()
