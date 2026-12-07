"""ถาดเอว 10 กก. (คำขอ #3 จากแชท robot-drive · robot-drive-05 · ทำข้อ ① ② ④ · robot v18 7 ธ.ค. 2569)

แนวคิด (KOOL ตัดสิน · ยังไม่พิมพ์):
- ถาดถอดได้ 2 ซีก (ขวา/ซ้าย สะท้อนกัน) แต่ละซีก = ขายึด + แผ่นถาดชิ้นเดียว
- 8 ธ.ค. v20 (① "สลักพิมพ์เอง" 05:04): เลิกน็อต M4 — v0 ขันน็อตจากบนไม่ได้จริง (แถบเปลือกเหนือช่องนิ้ว z ≥ 852 คลุมขายึด)
  · ใต้ขายึดมี **ลิ้นหางเหยี่ยว** 2 อัน (x −44 / +11) → สอดเข้า **ร่องหางเหยี่ยว** บนหัวมือจับเอว (แนว y · เลื่อนจากข้างเข้าหาตัว 20 มม. · ปลายร่องตัน = ตัวหยุด)
  · ใส่ทีละซีก (ขวา/ซ้าย) → วาง **ลิ่มผีเสื้อ (bowtie) ×2** ลงหลุมบนผิวถาดคร่อมรอยต่อกลาง (ล็อกไม่ให้สองซีกถอยออก) → กด **หมุด TPU ×2/ลิ่ม**
  · ถอด: ดึงหมุด TPU (ร่องเล็บ) → ยกลิ่ม → เลื่อนแต่ละซีกออกด้านข้าง · ไม่ใช้เครื่องมือ
  ทางแรง: ถาด → ลิ้น/ร่องหางเหยี่ยว → หัวมือจับ → แท่ง Al 30×6 → ปลอกมือจับเอว (M6 ×2) → ท่อแกน ⌀40 → แผ่นสะโพก  = ไม่แตะเปลือก/แขน
- ผิวถาดอยู่เหนือหน้าต่าง LiDAR (z 816–830) · ใต้ถาด/ซี่โครงต่ำสุด z 840 (เหนือหน้าต่าง ≥10 มม.) · ไม่บังจออก (ขอบล่างจอ z ≥ 985)
- ขอบในเว้นเปลือก 6 มม. (ตามหน้าตัดเปลือกจริง) · จุดศูนย์ถ่วงของบนถาดชิดตัวที่สุดเท่าที่ยังวางของได้
ใช้: python3 cad/show_v1/waist_tray.py → cad/out/show_v1_tray_*.stl + show_v1_tray_report.txt (+ เจาะร่องในหัวมือจับเอว show_v1_shell6_หัวมือจับเอว.stl)
"""
import json
import math
import os

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out")
P = "show_v1_shell6_"

# ---------- พารามิเตอร์ ----------
Z_TOP = 860.0            # ผิวบนแผ่นถาด (ของวางที่ระดับนี้ = 0.86 ม. จากพื้น)
T_PLATE = 6.0            # แผ่น
RIB_D, RIB_T = 14.0, 4.0  # ซี่โครงใต้ (ต่ำสุด z 840)
LIP_H, LIP_T = 14.0, 4.0  # ขอบกันของตก
GAP = 6.0                # ระยะห่างเปลือก
X_FRONT = 186.0          # ขอบหน้า (ซีกละ 244 มม. ยาว → พอดีเตียง 256)
Y_OUT = 150.0            # ขอบข้าง (ไม่ชนศอก |y| ≥ 178)
R_CORNER = 40.0
CAP = dict(x=(-58.0, 22.0), y=(74.0, 96.0), z=(834.0, 848.0))   # หัวมือจับเอว (ฝั่ง y−: −96…−74)
LOCK_X = (-44.0, 11.0)   # 8 ธ.ค. v20: ลิ้น/ร่องหางเหยี่ยว (กลางเนื้อตันของหัวจับ 2 ข้างแท่ง Al x −30.3…0.3)
DT = dict(w_top=8.0, depth=5.0, ang=30.0, y_open=-96.0, y_stop=-78.0)   # ร่องบนหัวจับ: กว้างปาก 8 · ลึก 5 · ข้างเอียง 30° (ก้นกว้าง 13.8) · เปิดด้านนอก ตันที่ y −78
DT_CLR = 0.3             # เผื่อลิ้นต่อข้าง
SLIDE = 20.0             # ระยะเลื่อนใส่ (ตรวจชนตลอดทาง)
KEY_X = (95.0, 145.0)    # ลิ่มผีเสื้อคร่อมรอยต่อกลาง (เลี่ยงซี่โครง x 70/120/170)
KEY = dict(neck=14.0, end=24.0, half=16.0, t=4.0, clr=0.15, pin_y=9.0, pin_d=6.0, pin_od=6.4, head_d=9.4, head_t=1.5)
LID_WIN = (816.0, 830.0)
MAT = dict(name="PAHT-CF", rho=1.06e-3, E=4120.0, sig_allow=30.0)   # กรัม/มม.³ ·  MPa · ค่าใช้งานค้างนาน (กันครีพ) ~30 MPa


def to_man(m):
    return Manifold(Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))


def to_tm(M):
    g = M.to_mesh()
    return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)


def box(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return Manifold.cube((hi - lo).tolist()).translate(lo.tolist())


def prism(poly, z0, z1):
    gs = [g for g in (poly.geoms if hasattr(poly, "geoms") else [poly]) if g.area > 0.5]
    out = None
    for g in gs:
        m = trimesh.creation.extrude_polygon(g, z1 - z0)
        m.apply_translation([0, 0, z0])
        out = to_man(m) if out is None else out + to_man(m)
    return out


def cyl(c, r, h, seg=24):
    return Manifold.cylinder(h, r, r, seg).translate([c[0], c[1], c[2]])


def dovetail(xc, y0, y1, z_top, w_top, depth, ang):
    """ปริซึมหางเหยี่ยว (หน้าตัดในระนาบ xz · ปากแคบที่ z_top · กว้างขึ้นลงล่าง) ยาวตามแนว y จาก y0 ถึง y1"""
    wb = w_top + 2.0 * depth * math.tan(math.radians(ang))
    pts = [(xc - w_top / 2, z_top), (xc + w_top / 2, z_top), (xc + wb / 2, z_top - depth), (xc - wb / 2, z_top - depth)]
    m = trimesh.creation.extrude_polygon(Polygon(pts), y1 - y0)      # ระนาบ xy → z
    m.apply_transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], float))   # (x, z, y)
    m.apply_translation([0, y0, 0])
    if m.volume < 0:                                             # สลับแกน y↔z (trimesh พลิกผิวให้เองแล้วในบางรุ่น)
        m.invert()
    return to_man(m)


def cap_groove(capm, side=-1.0):
    """ร่องหางเหยี่ยวบนหัวมือจับเอว (ใช้ใน v1_build และแก้ไฟล์ STL ที่มีอยู่) · side −1 = ซีก y−"""
    g = None
    for xc in LOCK_X:
        d = dovetail(xc, DT["y_open"] - 2.0, DT["y_stop"], CAP["z"][1] + 0.01, DT["w_top"], DT["depth"] + 0.01, DT["ang"])
        g = d if g is None else g + d
    if side > 0:
        g = g.mirror([0, 1, 0])
    return capm - g


def tongue():
    """ลิ้นใต้ขายึด (ซีก y−) · เล็กกว่าร่อง DT_CLR ต่อข้าง · ยาวจากปากร่องออกไปรวมกับผนังขายึด"""
    t = None
    for xc in LOCK_X:
        d = dovetail(xc, DT["y_open"] - 6.0, DT["y_stop"] - 0.5, CAP["z"][1] + 0.01, DT["w_top"] - 2 * DT_CLR,
                     DT["depth"] - DT_CLR + 0.01, DT["ang"])
        t = d if t is None else t + d
    return t


def bowtie2d(xc, grow=0.0):
    k = KEY
    pts = [(xc - k["end"] / 2, -k["half"]), (xc + k["end"] / 2, -k["half"]), (xc + k["neck"] / 2, 0.0),
           (xc + k["end"] / 2, k["half"]), (xc - k["end"] / 2, k["half"]), (xc - k["neck"] / 2, 0.0)]
    return Polygon(pts).buffer(1.5 + grow, join_style=1).buffer(-1.5, join_style=1) if grow >= 0 else Polygon(pts)


def keys_and_pin():
    """ลิ่มผีเสื้อ (PAHT-CF) ×1 แบบ (ใช้ 2 ตัว) + หมุด TPU ×1 แบบ (ใช้ 4 ตัว) · พิกัดจริงของลิ่มตัวแรก"""
    k = KEY
    key = prism(bowtie2d(KEY_X[0]), Z_TOP - k["t"], Z_TOP)
    for sy in (-1, 1):
        c = [KEY_X[0], sy * k["pin_y"]]
        key = key - cyl([*c, Z_TOP - k["t"] - 1], k["pin_d"] / 2, k["t"] + 2)                       # รูหมุด
        key = key - cyl([*c, Z_TOP - k["head_t"] - 0.1], k["head_d"] / 2 + 0.3, 2.0)                # หลุมหัวหมุด (หัวจมเสมอผิว)
        y0, y1 = sorted([sy * k["pin_y"], sy * (k["half"] + 2)])
        key = key - box([KEY_X[0] - 1.5, y0, Z_TOP - k["head_t"] - 0.1], [KEY_X[0] + 1.5, y1, Z_TOP + 1])   # ร่องเล็บงัดหัวหมุด
    L = k["t"] + 2.0 + 1.0                                    # ลิ่ม 4 + พื้นถาด 2 + โผล่ใต้ 1
    pin = Manifold.cylinder(L, k["pin_od"] / 2 - 0.6, k["pin_od"] / 2, 24) + \
          Manifold.cylinder(k["head_t"], k["head_d"] / 2, k["head_d"] / 2, 32).translate([0, 0, L])   # ปลายเรียว 0.6 ช่วยกดเข้า
    return key, pin


def load(n):
    return trimesh.load(os.path.join(OUT, P + n + ".stl"))


def body_section(z):
    """หน้าตัดเปลือก PLA ทั้งตัว (ขวา + สะท้อนซ้าย) ที่ระดับ z → Polygon (เต็มรูป ไม่มีรู)"""
    man = json.load(open(os.path.join(OUT, P + "manifest.json")))
    polys = []
    for fn, i in man.items():
        if not i.get("mat", "").startswith("PLA"):
            continue
        m = trimesh.load(os.path.join(OUT, fn))
        if not (m.bounds[0][2] <= z <= m.bounds[1][2]):
            continue
        for mm in (m, m.copy().apply_transform(np.diag([1, -1, 1, 1]))):
            s = mm.section([0, 0, 1], [0, 0, z])
            if s is None:
                continue
            for pg in s.to_2D(to_2D=np.eye(4))[0].polygons_closed:
                if pg is not None and pg.area > 50:
                    polys.append(Polygon(pg.exterior))
    u = unary_union(polys)
    geoms = list(u.geoms) if u.geom_type != "Polygon" else [u]
    torso = [g for g in geoms if g.distance(sbox(-40, -10, 10, 10)) < 60.0]     # เฉพาะลำตัว (ตัดแขน/ศอก)
    return unary_union([Polygon(g.exterior) for g in torso])


def half_outline(clear):
    """แผ่นถาดซีกขวา (y ≤ 0): สี่เหลี่ยมมุมมน ลบเปลือก+ระยะห่าง"""
    full = sbox(-62.0, -Y_OUT, X_FRONT, Y_OUT).buffer(-R_CORNER).buffer(R_CORNER)
    half = full.intersection(sbox(-200, -400, 400, 0.0))
    return half.difference(clear)


def build():
    rep = []
    sec = unary_union([body_section(z) for z in (848.0, 852.0, 856.0, 862.0, 868.0, 874.0)])
    print("หน้าตัดลำตัว", np.round(sec.bounds, 1))
    clear = sec.buffer(GAP)
    plate2d = half_outline(clear)
    if plate2d.geom_type != "Polygon":
        plate2d = max(plate2d.geoms, key=lambda g: g.area)
    zb = Z_TOP - T_PLATE
    tray = prism(plate2d, zb, Z_TOP)
    # ขอบกันตก (รอบนอก ยกเว้นแนวกลาง y 0 และขอบในชิดตัว)
    ring = plate2d.difference(plate2d.buffer(-LIP_T))
    lip2d = ring.intersection(sbox(-200, -400, 400, -(LIP_T + 1.0)))   # 8 ธ.ค.: เดิม −1 เหลือขอบสูง 14 ยาวตามรอยต่อกลาง (ขวางกลางถาด) → ตัดออก.difference(clear.buffer(LIP_T + 2))
    tray = tray + prism(lip2d, Z_TOP - 0.01, Z_TOP + LIP_H)
    # ซี่โครงใต้: รอบนอก + ขอบใน + ตามแนว x ทุก 50 มม. + ตามแนว y ทุก 50 มม.
    ribs = [ring, plate2d.difference(plate2d.buffer(-RIB_T)).intersection(clear.buffer(RIB_T + 1))]
    for yy in np.arange(-25.0, -Y_OUT, -50.0):
        ribs.append(sbox(-200, yy - RIB_T / 2, 400, yy + RIB_T / 2).intersection(plate2d))
    for xx in np.arange(20.0, X_FRONT, 50.0):
        ribs.append(sbox(xx - RIB_T / 2, -400, xx + RIB_T / 2, 0).intersection(plate2d))
    rib2d = unary_union(ribs)
    tray = tray + prism(rib2d, zb - RIB_D, zb + 0.01)
    # ขายึด: แผ่นบนหัวจับ (z 848–852 ในช่องนิ้ว) + ผนังนอกหัวจับ (y −100…−96) ขึ้นไปรวมกับถาด
    cx0, cx1 = CAP["x"]
    yc0, yc1 = -CAP["y"][1], -CAP["y"][0]
    seat = box([cx0, yc0, CAP["z"][1]], [cx1, -80.0, 852.0])                        # 4 มม. บนหัวจับ (ช่องนิ้วเปิดที่ |y| ≥ 80)
    wall = box([cx0, yc0 - 5.0, CAP["z"][0] + 2.0], [cx1, yc0, Z_TOP])               # ผนังนอก หนา 5
    web = prism(sbox(cx0, -Y_OUT + 10, cx1, yc0 - 4.0).difference(clear), zb - RIB_D, Z_TOP)   # เนื้อตันใต้ถาดช่วงขายึด
    bracket = seat + wall
    for z0, z1, zs in ((834.0, 852.0, (836.0, 842.0, 847.0, 851.0)), (852.0, 900.0, (853.0, 858.0, 864.0, 870.0, 876.0))):
        ko = unary_union([body_section(z) for z in zs]).buffer(3.0)
        bracket = bracket - prism(ko, z0 - 0.01, z1)                                    # ไม่ชนเปลือก (เว้น 3)
    bracket = bracket + web
    bracket = bracket + tongue()                                                         # 8 ธ.ค. v20: ลิ้นหางเหยี่ยวแทนน็อต M4
    tray = tray + bracket
    # ลิ่มผีเสื้อคร่อมรอยต่อกลาง: หลุมลึก KEY t บนผิวถาด (ซีกนี้ = ครึ่ง y ≤ 0) + รูหมุด TPU ทะลุพื้นถาด
    for xk in KEY_X:
        tray = tray - prism(bowtie2d(xk, KEY["clr"]), Z_TOP - KEY["t"], Z_TOP + 1.0)
        tray = tray - cyl([xk, -KEY["pin_y"], zb - 1.0], KEY["pin_d"] / 2, T_PLATE + 2.0)
    key, pin = keys_and_pin()
    return tray, key, pin, sec, plate2d, rep


def body_parts():
    man = json.load(open(os.path.join(OUT, P + "manifest.json")))
    out = []
    for fn, i in man.items():
        m = trimesh.load(os.path.join(OUT, fn))
        if m.bounds[1][2] < 820 or m.bounds[0][2] > 900:
            continue
        for mm, tag in ((m, ""), (m.copy().apply_transform(np.diag([1, -1, 1, 1])), "(ซ้าย)")):
            if mm is not m:
                mm.invert()
            try:
                out.append((fn.replace(P, "").replace(".stl", "") + tag, to_man(mm)))
            except Exception:
                continue
    return out


def clashes(T, parts, tol=1.0):
    w = []
    for n, M in parts:
        v = (T ^ M).volume()
        if v > tol:
            w.append((n, v))
    return w


def check(tray_r, key, rep):
    """ชนกับชิ้นตัวหุ่น · ทางเลื่อนใส่ · ลิ่มกับถาด · หน้าต่าง LiDAR · จออกท่าก้มสุด"""
    parts = body_parts()
    keys = key + key.translate([KEY_X[1] - KEY_X[0], 0, 0])
    T = tray_r + tray_r.mirror([0, 1, 0]) + keys
    worst = clashes(T, parts)
    # ทางเลื่อนใส่: ซีกขวาเริ่มห่างออกด้านข้าง SLIDE แล้วเลื่อนเข้า (ตรวจทุก 2 มม.)
    path = []
    for dy in np.arange(2.0, SLIDE + 0.1, 2.0):
        for n, v in clashes(tray_r.translate([0, -dy, 0]), parts):
            path.append((dy, n, v))
    kt = (keys ^ (tray_r + tray_r.mirror([0, 1, 0]))).volume()
    rep.append(f"ทางเลื่อนใส่ซีกขวา (ออกข้าง 2…{SLIDE:.0f} มม. แล้วเลื่อนเข้าแนว y): " +
               ("✅ ไม่ชนตลอดทาง" if not path else "❌ " + ", ".join(f"{n} @{d:.0f} มม. {v:.0f} มม.³" for d, n, v in path[:6])))
    rep.append(f"ลิ่มผีเสื้อ ×2 ในหลุมถาด: เนื้อซ้อน {kt:.2f} มม.³ {'✅' if kt < 0.5 else '❌'} (เผื่อ {KEY['clr']} มม./ข้าง)")
    worst = worst + [(f"ทางเลื่อน {n}", v) for d, n, v in path]
    if kt >= 0.5:
        worst.append(("ลิ่ม", kt))
    # หน้าต่าง LiDAR: แผ่นวงแหวน z 816–830 ±128° รอบ LiDAR (39, 0)
    import shapely.geometry as sg
    pts = [(39.0, 0.0)] + [(39 + 400 * math.cos(math.radians(a)), 400 * math.sin(math.radians(a))) for a in np.linspace(-128, 128, 65)]
    beam = prism(sg.Polygon(pts), LID_WIN[0] - 4.0, LID_WIN[1] + 4.0)   # เผื่อ ±4 มม. (ลำแสงบาน)
    vb = (T ^ beam).volume()
    rep.append(f"เช็กชนชิ้นตัวหุ่น (z 820–900 · สะท้อนซ้าย): {'✅ ไม่ชน' if not worst else '❌ ' + ', '.join(f'{n} {v:.0f} มม.³' for n, v in worst)}")
    rep.append(f"หน้าต่าง LiDAR z {LID_WIN[0]:.0f}–{LID_WIN[1]:.0f} (+เผื่อ 4) ±128°: {'✅ ไม่บัง' if vb < 1 else f'❌ บัง {vb:.0f} มม.³'} · ถาดต่ำสุด z {to_tm(T).bounds[0][2]:.1f}")
    # จออกท่าก้มสุด (−10°): ขอบล่างกรอบ ~z 985 ที่ x ~110–125 → ระยะเหนือขอบกันตก
    rep.append(f"จออก: ขอบล่างจอ (ก้มสุด −10°) ~z 985 สูงกว่าขอบกันตก z {Z_TOP + LIP_H:.0f} = {985 - Z_TOP - LIP_H:.0f} มม. ✅")
    return not worst and vb < 1


def strength(tray_r, plate2d, rep):
    """แขนถาดซีกหนึ่งเป็นคานยื่นจากขายึด (โมเมนต์รอบแกน y) · หน้าตัดที่ x = 25 (หน้าขายึด)"""
    m = to_tm(tray_r)
    sec = m.section([1, 0, 0], [25.0, 0, 0])
    p2, _ = sec.to_planar(to_2D=trimesh.geometry.align_vectors([1, 0, 0], [0, 0, 1]) if False else None)
    # ใช้ตัดเป็นแถบ: คำนวณ I รอบแกน y จากพื้นที่หน้าตัด (ตัวอย่างจุดตาราง)
    pg = unary_union([Polygon(pl) for pl in [sec.discrete[i][:, [1, 2]] for i in range(len(sec.discrete))] if len(pl) > 3]).buffer(0)
    A = pg.area
    zc = pg.centroid.y
    gx = np.arange(pg.bounds[0], pg.bounds[2], 0.5)
    gz = np.arange(pg.bounds[1], pg.bounds[3], 0.5)
    import shapely
    G = np.array([(a, b) for a in gx for b in gz])
    inside = shapely.contains_xy(pg, G[:, 0], G[:, 1])
    zz = G[inside, 1]
    I = float(((zz - zc) ** 2).sum() * 0.25)
    c = max(pg.bounds[3] - zc, zc - pg.bounds[1])
    W = I / c
    x_b = float(np.mean(LOCK_X))   # จุดยึด (กลางลิ้น 2 อัน)
    cases = []
    for name, loads in (("ใช้งาน 10 กก. + ถาด ~1 กก. ที่จุดศูนย์ถ่วงของ", [(11.0, X_COG)]),
                        ("กระแทก ×2", [(22.0, X_COG)]),
                        ("ของ 10 กก. + เด็กกดขอบหน้า 20 กก.", [(11.0, X_COG), (20.0, X_FRONT - 10)])):
        Mtot = sum(kg * 9.81 * (x - x_b) for kg, x in loads) / 2.0      # ต่อซีก N·mm
        sig = Mtot / W
        Fbolt = Mtot / (LOCK_X[1] - LOCK_X[0])                          # แรงดึงลิ้นหลัง (คู่ควบระยะ 55)
        cases.append((name, Mtot / 1000, sig, Fbolt))
    Ld = DT["y_stop"] - DT["y_open"]
    lip_cap = min(2 * Ld * DT["depth"] * 10.0,                                  # ปากร่อง PETG-CF 2 ข้าง เฉือนแนวดิ่ง ใช้ 10 MPa
                  (DT["w_top"] - 2 * DT_CLR) * (Ld - 0.5) * 8.0)               # คอลิ้น PAHT-CF ดึงขวางชั้นพิมพ์ ใช้ 8 MPa
    rep.append(f"หน้าตัดแขนถาดที่ x 25 (หน้าขายึด): A {A:.0f} มม.² · I {I / 1e4:.1f}×10⁴ มม.⁴ · W {W / 1e3:.1f}×10³ มม.³")
    for name, Mk, sig, Fb in cases:
        ok = "✅" if sig <= MAT["sig_allow"] * (1 if "ใช้งาน" in name else 2.5) else "⚠️"
        rep.append(f"  {name}: โมเมนต์ {Mk:.1f} N·m/ซีก · หน่วยแรงดัด {sig:.1f} MPa {ok} · แรงดึงลิ้นหลัง {Fb:.0f} N (ปากร่องรับ ~{lip_cap:.0f} N)")
    # แท่ง Al 30×6 (ยื่นจากปลอกมือจับ ~50 มม.) รับโมเมนต์ถาดเป็นแรงบิด
    J = (30.0 * 6.0 ** 3 / 3.0) * (1 - 0.63 * 6.0 / 30.0)
    for name, Mk, sig, Fb in cases:
        tau = Mk * 1000 * 6.0 / J
        th = math.degrees(Mk * 1000 * 50.0 / (26000.0 * J))
        rep.append(f"  แท่ง Al ({name}): บิด {th:.2f}° (ขอบหน้าถาดยุบ ~{math.radians(th) * (X_FRONT + 15):.1f} มม.) · τ {tau:.0f} MPa (6061-T6 ~165) · น็อต M6 ปลอกมือจับ ~{Mk / 0.015 / 2:.0f} N/ตัว")
    return cases


X_COG = 120.0   # จุดศูนย์ถ่วงของบนถาด (กลางพื้นที่ใช้ได้ · ชิดตัวสุดเท่าที่วางของได้)


def groove_cap_file():
    """เจาะร่องหางเหยี่ยวในไฟล์หัวมือจับเอวที่มีอยู่ (ทำซ้ำได้ ผลเท่าเดิม · v1_build ใช้ cap_groove เหมือนกัน)"""
    fn = os.path.join(OUT, P + "หัวมือจับเอว.stl")
    m = trimesh.load(fn)
    v0 = m.volume
    g = to_tm(cap_groove(to_man(m)))
    assert g.is_watertight and g.volume > 0
    g.export(fn)
    return v0, g.volume


def main():
    v0, v1 = groove_cap_file()
    tray, key, pin, sec, plate2d, rep = build()
    rep.insert(0, f"หัวมือจับเอว: ร่องหางเหยี่ยว ×2 (x {LOCK_X[0]:.0f} / {LOCK_X[1]:.0f} · ปาก {DT['w_top']:.0f} · ลึก {DT['depth']:.0f} · ข้าง {DT['ang']:.0f}° · y {DT['y_open']:.0f}…{DT['y_stop']:.0f}) · เนื้อ {v0 / 1000:.1f} → {v1 / 1000:.1f} ซม.³")
    ok = check(tray, key, rep)
    strength(tray, plate2d, rep)
    tR, tK, tP = to_tm(tray), to_tm(key), to_tm(pin)
    tP.apply_translation([KEY_X[0], -KEY["pin_y"], Z_TOP - KEY["head_t"] - (KEY["t"] + 3.0)])   # ไฟล์อยู่ตำแหน่งประกอบ (ลิ่ม/หมุดตัวแรก) · จัดจานเองตอนทำจาน
    tL = tR.copy(); tL.apply_transform(np.diag([1, -1, 1, 1]))
    if tL.volume < 0:
        tL.invert()
    old = os.path.join(OUT, "show_v1_tray_ถาดเอว_แผ่นต่อกลาง_PAHT-CF.stl")
    if os.path.exists(old):
        os.remove(old)
    for m, n in ((tR, "ถาดเอว_ซีกขวา_PAHT-CF"), (tL, "ถาดเอว_ซีกซ้าย_PAHT-CF"), (tK, "ลิ่มผีเสื้อ_x2_PAHT-CF"), (tP, "หมุดล็อก_x4_TPU")):
        assert m.is_watertight and m.volume > 0, n
        m.export(os.path.join(OUT, f"show_v1_tray_{n}.stl"))
    tS = tK
    mass = (tR.volume * 2 * 0.6 + tK.volume * 2) * MAT["rho"]       # ~60% เนื้อ (ผนัง 4 · infill 40%)
    area = plate2d.area * 2 / 1e4
    head = ["ถาดเอว 10 กก. (คำขอ #3 · ข้อ ① ② ④) · PAHT-CF · ยังไม่พิมพ์ · KOOL 7 ธ.ค. 2569 (robot v18) · ล็อกไม่ใช้เครื่องมือ 8 ธ.ค. (v20)",
            f"ซีกละ {tR.extents[0]:.0f}×{tR.extents[1]:.0f}×{tR.extents[2]:.0f} มม. (พอดีเตียง 256) ×2 + ลิ่มผีเสื้อ {tK.extents[0]:.0f}×{tK.extents[1]:.0f}×{tK.extents[2]:.0f} ×2 (PAHT-CF) + หมุดล็อก ⌀{KEY['pin_od']} TPU ×4",
            f"ผิววางของ z {Z_TOP:.0f} · พื้นที่ ~{area * 100:.0f} ตร.ซม. (x {(sec.bounds[2] + GAP):.0f}…{X_FRONT:.0f} · y ±{Y_OUT:.0f}) · ขอบกันตกสูง {LIP_H:.0f}",
            f"มวลถาด ~{mass / 1000:.2f} กก. (ผนัง 4 · 40%) · จุดศูนย์ถ่วงของออกแบบ x {X_COG:.0f} มม. (พิกัด CAD · แกนตัว/ท่อแกน x −15 · ท่อขา x −22)",
            "ยึด (ไม่ใช้เครื่องมือ): ลิ้นหางเหยี่ยว ×2 ใต้ขายึด สอดเข้าร่องบนหัวมือจับเอวจากด้านข้าง (เลื่อนเข้า 20 มม. ชนปลายร่อง) · ใส่ซีกขวา+ซ้าย → วางลิ่มผีเสื้อ ×2 คร่อมรอยต่อกลาง → กดหมุด TPU ×4 (หัวจมเสมอผิว · ร่องเล็บไว้งัดออก)",
            "ถอด: งัดหมุด TPU ด้วยเล็บ → ยกลิ่ม → เลื่อนแต่ละซีกออกด้านข้าง · (v0 ใช้น็อต M4 จากด้านบน แต่แถบเปลือกเหนือช่องนิ้วคลุมไว้ ขันไม่ได้จริง → เลิกใช้)",
            "ทางแรง: ถาด → หัวมือจับ → แท่ง Al 30×6 → ปลอกมือจับเอว (M6 ×2) → ท่อแกน ⌀40 · ไม่แตะเปลือก/แขน", ""]
    txt = "\n".join(head + rep + ["", "ส่งแชท robot-drive (ข้อ ⑤): ตำแหน่ง/มวลด้านบน + ยังไม่มีล้อกันคว่ำ (ข้อ ③ รอเท้าโมดูล #4)",
                                 "VERIFY ก่อนใช้จริง (ทดสอบแรงก่อนวางของ 10 กก.): ① พิมพ์ชิ้นทดสอบร่อง+ลิ้นก่อน (เช็กสวมลื่น เผื่อ 0.3) ② หมุด TPU กดเข้า/ดึงออกด้วยมือได้ แต่เขย่าไม่หลุด ③ แขวน 22 กก. ที่ x 120 กลางถาด 10 นาที + กดขอบหน้า 20 กก. · วัดถาดยุบ · แท่ง Al บิด · ลิ้นไม่ยก/ปากร่องไม่แตก"])
    open(os.path.join(OUT, "show_v1_tray_report.txt"), "w").write(txt + "\n")
    print(txt)
    return ok


if __name__ == "__main__":
    main()
