"""จานพิมพ์ส่วนที่เหลือ (เปลือก Meshy · robot v18 7 ธ.ค. 2569 หลัง "#เปลือกโอเค")
ส่วน 1 (ปลอกนำเจาะ) · 4 แขน · 5 เอว/สะโพก/มือจับ · 6 ขา · 7 อก · 11 หัว
ไม่ทำ (รอของจริง/MEASURE): 8 โมดูลแบต · 9 ถาดอุปกรณ์ · 10 กล่องจออก · 12–13 เท้า (รอผลแขวนคาน) · ฝาหน้า PC (รอ visor_coupon)

ขั้น: ① ชิ้น → ทิศวาง (ผิวคว่ำน้อย + หน้าสัมผัสเตียง ≥300 มม.² + ผิวคว่ำลอย 0.05–2 มม. น้อย) ② ชิ้นคู่ = สะท้อน y
      ③ แยกกลุ่มตามเส้น+profile → จัดลงจาน 256 (ขอบ 5 · ช่องห่าง 8) ④ 3MF + รายงาน
ใช้: SLICE_WORK=/tmp/slice_v1 python3 pieces.py && python3 make_plates.py [ส่วน ...]
"""
import json
import os
import sys

import numpy as np
import rectpack
import trimesh
from shapely.geometry import MultiPoint

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "out")
W = os.environ.get("SLICE_WORK", "/tmp/slice_v1")
VER = os.environ.get("PLATE_VER", "v19_2026-12-07")          # ชุดใหม่ = โฟลเดอร์ใหม่ + เวอร์ชันในชื่อ (7 ธ.ค. 21:12) · v18 = ส่วน 1/4/6/7/11
DST = os.path.join(OUT, "print_v1", VER.split("_")[0])
BED, EDGE, GAP = 256.0, 5.0, 8.0
CONTACT_MIN = 300.0

SECTIONS = {
    1: ("จิ๊ก", ("show_v1_pelvis_ปลอกนำเจาะ",)),
    4: ("แขน", ("ต้นแขน", "แขนล่าง", "มือขวา", "ไหล่_", "ศอก_", "ข้อมือ_", "ปลอกต้นแขน", "ปลอกแขนล่าง")),
    5: ("เอว-สะโพก", ("เอว_", "สะโพก_", "ปลอกมือจับ", "หัวมือจับ")),   # v19 7 ธ.ค.: จุดยึดเอวใหม่ (แถบบน → ปลอกมือจับเอว · แถบล่าง → ปลอก z786)
    6: ("ขา", ("ต้นขา", "หน้าแข้ง", "ปุ่มสะโพก", "ปุ่มเข่า", "ปลอกต้นขา", "ปลอกปุ่มเข่า", "ปลอกปุ่มสะโพก")),
    7: ("อก", ("อกบน_", "อกล่าง_")),
    11: ("หัว", ("show_v1_head4_เปลือกขาว", "show_v1_head4_หน้ากากใน")),
}
MAT_TAG = {"PLA ขาว": "PLA-ขาว", "PLA ดำ": "PLA-ดำ", "PLA (จิ๊ก)": "PLA-ดำ", "PETG-CF": "PETG-CF", "TPU": "TPU", "PAHT-CF": "PAHT-CF"}


def to_m(t):
    from manifold3d import Manifold, Mesh
    return Manifold(Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))


def short(f):
    return f.replace("show_v1_shell6_", "").replace("show_v1_", "").replace(".stl", "")


def section_of(f):
    k = short(f)
    for s, (_, pats) in SECTIONS.items():
        if any(k.startswith(p.replace("show_v1_", "")) or f.startswith(p) for p in pats):
            return s
    return None


def cands(m):
    Ts = [trimesh.geometry.align_vectors(ax, [0, 0, -1]) for ax in np.vstack([np.eye(3), -np.eye(3)])]
    try:                                                         # หน้าเรียบใหญ่สุด (รอยตัดแบ่งชิ้น) ลงเตียง
        order = np.argsort(-m.facets_area)[:8]
        Ts += [trimesh.geometry.align_vectors(m.facets_normal[i], [0, 0, -1]) for i in order]
    except Exception:
        pass
    try:
        tf, _ = trimesh.poses.compute_stable_poses(m, n_samples=1, threshold=0.0)
        Ts += list(tf[:12])
    except Exception:
        pass
    return Ts


def metrics(r):
    n, c, a = r.face_normals, r.triangles_center, r.area_faces
    bed = a[(n[:, 2] < -0.95) & (c[:, 2] < 0.05)].sum()
    over = a[(n[:, 2] < -0.707) & (c[:, 2] > 0.4)].sum()
    flo = a[(n[:, 2] < -0.7) & (c[:, 2] > 0.05) & (c[:, 2] <= 2.0)].sum()
    return bed, over, flo


def flat_rot(r):
    """หมุนรอบ z ให้กรอบรอยฉายเล็กสุด → วางมุมเตียง"""
    hull = MultiPoint(r.convex_hull.vertices[:, :2]).minimum_rotated_rectangle
    xy = np.array(hull.exterior.coords)[:2]
    ang = np.arctan2(xy[1, 1] - xy[0, 1], xy[1, 0] - xy[0, 0])
    r.apply_transform(trimesh.transformations.rotation_matrix(-ang, [0, 0, 1]))
    r.apply_translation(-r.bounds[0])
    if r.extents[0] < r.extents[1]:
        r.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1])); r.apply_translation(-r.bounds[0])
    return r


# 8 ธ.ค. ข้อมือเรียบ: แขนล่างไม่ต้องแบ่ง 2 ท่อนแล้ว → เปลือกขาวแขนลงจานเดียวได้ แต่แยก ต้นแขน / แขนล่าง เป็น 2 จานเหมือนเดิม
# (งานสั้นลง เสียแล้วเสียน้อย · เลขจาน 01–27 คงเดิม ไม่ต้องเปลี่ยนชื่อไฟล์ที่ส่งให้ แล้ว)
SPLIT_BY = {(4, "PLA-ขาว"): lambda label: 0 if label.startswith("ต้นแขน") else 1}
SKIP_FRAG = {"ข้อมือ_ซีกบน"}   # v20 8 ธ.ค.: วงผิวบาง 2 ก้อนลอยในถ้วยข้อมือ ห่างชิ้นหลัก ~1 มม. ไม่ยึดกับอะไร (ภาพ /tmp/frag) → ไม่พิมพ์
def _wrist_down():
    import importlib, sys as _s
    _s.path.insert(0, os.path.join(HERE, "..", "..", "show_v1"))
    A_ = importlib.import_module("v1_ai")
    a = np.asarray(A_.KNOBS["ข้อมือ"][1], float)
    return -a / np.linalg.norm(a)


FACE_DOWN = {"มือขวา_ปลอกข้อมือ": _wrist_down}   # 8 ธ.ค.: ฝาบนปลอกข้อมือ (หน้าเรียบชนข้อมือ) ลงเตียง · ผิวนอก = ทิศ −aW
UPRIGHT = ("ปลอกมือจับ",)   # v19: วางตั้งตามท่าประกอบ (ก้นวง + ครีบแขนเอวลงเตียง · ชั้นพิมพ์ตามแนวแขน = แขนแข็ง) แทนนอนบนหน้าผ่า


def orient(b, upright=False, down=None):
    best = None
    if down is not None:
        Tdn = trimesh.geometry.align_vectors(np.asarray(down, float), [0, 0, -1.0])
    for T in ([np.eye(4)] if upright else ([Tdn] if down is not None else cands(b))):
        r = b.copy(); r.apply_transform(T); r.apply_translation(-r.bounds[0])
        if r.extents[2] > BED - 2:
            continue
        r = flat_rot(r)
        if max(r.extents[:2]) > BED - 2 * EDGE or min(r.extents[:2]) > BED - 2 * EDGE:
            continue
        bed, over, flo = metrics(r)
        s = over + 0.5 * r.extents[2] + 20.0 * flo + (5000.0 if bed < CONTACT_MIN else 0.0)
        if best is None or s < best[0]:
            best = (s, r, bed, over, flo)
    return best


def main():
    want = [int(a) for a in sys.argv[1:]] or sorted(SECTIONS)
    P = json.load(open(os.path.join(W, "pieces.json")))
    os.makedirs(DST, exist_ok=True)
    groups, rep = {}, [f"จานพิมพ์ส่วนที่เหลือ {VER} (เปลือก Meshy) · ทิศวางอัตโนมัติ: ผิวคว่ำน้อย + หน้าสัมผัสเตียง ≥300 มม.² · ชิ้นคู่ = สะท้อน · ยังไม่ทดสอบพิมพ์", ""]
    for p in P:
        s = section_of(p["file"])
        if s not in want:
            continue
        m = trimesh.load(os.path.join(OUT, p["file"]))
        bodies = sorted(m.split(only_watertight=False), key=lambda b: -abs(b.volume)) if m.body_count > 1 else [m]
        main_v = abs(bodies[0].volume)
        keep, merge = [], []
        voids, touch = [], []                                    # v20 8 ธ.ค.: ผิวช่องว่างภายใน (ปริมาตรลบ) + ก้อนที่แตะชิ้นอื่น → รวมเข้าชิ้นนั้น ไม่แยกพิมพ์
        for b in bodies:
            v = abs(b.volume)
            if b is not bodies[0] and b.volume < 0:
                voids.append(b); continue
            if b is bodies[0] or v > 5000 or v > 0.5 * main_v:
                keep.append(b); continue
            near = [(trimesh.proximity.closest_point(k, b.vertices[::max(1, len(b.vertices) // 400)])[1].min(), i) for i, k in enumerate(keep)]
            if near and min(near)[0] < 0.05:                     # แตะชิ้นที่เก็บไว้ (หน้าสัมผัสร่วม เช่น ครึ่งหูปลอก) → รวมพิมพ์เป็นชิ้นเดียว
                touch.append((min(near)[1], b))
                rep.append(f"   🔗 {short(p['file'])}: ก้อน {v / 1000:.2f} ซม.³ แตะชิ้น {min(near)[1] + 1} → รวมพิมพ์ด้วยกัน")
                continue
            if short(p["file"]) in SKIP_FRAG and v < 5000:
                rep.append(f"   ✂️ {short(p['file'])}: แผ่นผิวบางลอยในถ้วย {v / 1000:.2f} ซม.³ (ไม่แตะชิ้นใด) → ไม่พิมพ์ (v20 ตรวจภาพแล้ว)")
                continue
            if v >= 1000.0:                                      # ชิ้นแยก ≥1 ซม.³ (อาจเป็นฮับ/แหวน) → พิมพ์แยก + แจ้งตรวจ
                keep.append(b)
                rep.append(f"   🔎 {short(p['file'])}: ชิ้นแยกไม่ติดชิ้นหลัก {v / 1000:.2f} ซม.³ ที่ {np.round(b.bounds[0]).astype(int).tolist()}–{np.round(b.bounds[1]).astype(int).tolist()} → พิมพ์แยก (ตรวจว่าใช้ทำอะไร)")
                continue
            try:
                ov = (to_m(b) ^ to_m(bodies[0])).volume()
            except Exception:
                ov = 0.0
            if ov > 0.01 * v:
                merge.append(b)                                  # ซ้อนชิ้นหลัก (เช่น ฮับ) → พิมพ์รวม
            else:
                rep.append(f"   ✂️ {short(p['file'])}: เศษลอยไม่ติดชิ้นหลัก {v / 1000:.2f} ซม.³ ที่ {np.round(b.bounds[0]).astype(int).tolist()}–{np.round(b.bounds[1]).astype(int).tolist()} → ไม่พิมพ์ (ตรวจในภาพ)")
        if merge:
            keep[0] = trimesh.util.concatenate([keep[0]] + merge)
        for i, b in touch:
            keep[i] = trimesh.util.concatenate([keep[i], b])
        for b in voids:                                          # ช่องว่างภายใน → ใส่คืนในชิ้นที่ครอบมัน
            i = next((i for i, k in enumerate(keep) if k.contains([b.vertices[0]])[0]), 0) if all(k.is_watertight for k in keep) else 0
            keep[i] = trimesh.util.concatenate([keep[i], b])
            rep.append(f"   🕳️ {short(p['file'])}: ช่องว่างภายใน {abs(b.volume) / 1000:.2f} ซม.³ → อยู่ในชิ้นเดิม (ไม่แยกพิมพ์)")
        bodies = keep
        for j, b in enumerate(bodies):
            fd = FACE_DOWN.get(short(p["file"]))
            dn = fd() if fd else None
            if dn is not None and "ซ้าย" in str(p.get("side", "")) + str(p.get("name", "")):
                dn = dn * np.array([1, -1, 1])
            o = orient(b, upright=short(p["file"]).startswith(UPRIGHT), down=dn)
            nm = short(p["file"]) + (f"_{j + 1}" if len(bodies) > 1 else "")
            if o is None:
                rep.append(f"❌ วางไม่ลงเตียง: {nm} {b.extents.round(0).tolist()}"); continue
            _, r, bed, over, flo = o
            copies = [(r, nm.replace("ขวา", "") + ("_ขวา" if p["n"] == 2 else ""))]
            if p["n"] == 2:
                l = r.copy(); l.apply_transform(np.diag([1, -1, 1, 1])); l.apply_translation(-l.bounds[0])   # v20: trimesh กลับลำดับหน้าให้เองตอนสะท้อน (เดิม invert ซ้ำ = ผิวกลับใน-นอก)
                copies.append((l, nm.replace("ขวา", "") + "_ซ้าย"))
            key = (s, MAT_TAG.get(p["mat"], p["mat"]), p["prof"])
            for mm, label in copies:
                if mm.volume < 0:
                    mm.invert()
                assert mm.volume > 0, label
                mm.metadata["name"] = label
                groups.setdefault(key, []).append((mm, label, bed, over, flo))
    summary = []
    for (s, mat, prof), items_all in sorted(groups.items()):
      sp = SPLIT_BY.get((s, mat))
      subs = [[it for it in items_all if sp(it[1]) == g] for g in sorted({sp(it[1]) for it in items_all})] if sp else [items_all]
      nb = 0
      for items in subs:
        pk = rectpack.newPacker(rotation=True, pack_algo=rectpack.MaxRectsBssf, sort_algo=rectpack.SORT_AREA)
        for i, (mm, *_rest) in enumerate(items):
            pk.add_rect(mm.extents[0] + GAP, mm.extents[1] + GAP, rid=i)
        for _ in range(len(items)):
            pk.add_bin(BED - 2 * EDGE + GAP, BED - 2 * EDGE + GAP)
        pk.pack()
        for abin in pk:
            if len(abin) == 0:
                continue
            bi = nb; nb += 1
            sc = trimesh.Scene()
            names = []
            for rect in abin:
                mm = items[rect.rid][0].copy()
                if (rect.width > rect.height) != (mm.extents[0] + GAP > mm.extents[1] + GAP) and abs(rect.width - rect.height) > 1e-6:
                    mm.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1])); mm.apply_translation(-mm.bounds[0])
                mm.apply_translation([EDGE + rect.x, EDGE + rect.y, 0.0])
                assert mm.bounds[1][0] <= BED - EDGE + 0.5 and mm.bounds[1][1] <= BED - EDGE + 0.5, (items[rect.rid][1], mm.bounds)
                lab = items[rect.rid][1]
                sc.add_geometry(mm, geom_name=lab, node_name=lab)
                names.append(lab)
            pt = prof.split("_")[-1]
            fn = f"KOOL_V1_ส่วน{s:02d}_{SECTIONS[s][0]}_{mat}-{pt}_จาน{bi + 1}_{VER}.3mf"
            sc.export(os.path.join(DST, fn))
            summary.append(dict(file=fn, section=s, mat=mat, prof=prof, n=len(names), names=names))
            rep.append(f"{fn} · {prof} · {len(names)} ชิ้น: {', '.join(names)}")
        for mm, label, bed, over, flo in items:
            if flo > 20 or bed < CONTACT_MIN:
                rep.append(f"   ⚠️ {label}: หน้าสัมผัสเตียง {bed:.0f} มม.² · ผิวคว่ำลอย 0.05–2 มม. {flo:.0f} มม.² → ดูใน Studio (tree support / brim)")
    json.dump(summary, open(os.path.join(DST, "plates.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(DST, "report.txt"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    main()
