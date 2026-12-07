"""ทำจาน PETG-CF ส่วน 2–3 ใหม่จากชิ้นประกอบปัจจุบัน (เปลือก Meshy · robot v18 7 ธ.ค. 2569 หลัง "#เปลือกโอเค")

ทิศวางของแต่ละชิ้น = ทิศเดิมที่ตรวจแล้ว (จาน 2baf1b6: วางแบน/ตั้งบนฐาน หน้าสัมผัสเตียง ≥300 มม.²)
 → หาการหมุนจากชิ้นประกอบเดิม (2baf1b6) ไปจานเดิมด้วย procrustes แล้วใช้การหมุนเดียวกันกับชิ้นประกอบใหม่
 → วางลงเตียง (z ต่ำสุด = 0) · จัดเรียงแบบชั้น (ช่องห่าง ≥10 มม. · เตียง 256×256 ขอบ 5) · ตรวจหน้าสัมผัสเตียง
ไม่ทำ: จาน 1 (ปลอก z982 พิมพ์แล้ว) · ชิ้นคอ: ทิศวางเลือกใหม่ (NECK)
ใช้: python3 cad/tools/slice_v1/replate.py <โฟลเดอร์ไฟล์เดิมจาก 2baf1b6>  แล้ว  python3 cad/tools/slice_v1/pad_steps.py 2 3 4
"""
import math
import os
import sys

import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "out")
PV = os.path.join(OUT, "print_v1")
OLD = sys.argv[1] if len(sys.argv) > 1 else "/tmp/oldasm"
BED, EDGE, GAP = 256.0, 5.0, 10.0

# จาน → [(ชื่อในจาน, ไฟล์ประกอบใหม่, ไฟล์ประกอบเดิม, สะท้อนซ้าย)]
PLATES = {
    # 7 ธ.ค. v19: ปลอก z818 เลิกใช้ (จุดยึดเอวย้ายไปปลอกมือจับเอว + ปลอก z786) · ปลอก z786 มีแขน/ครีบเอวล่าง → ใหญ่ขึ้น + พิมพ์ตั้ง → อยู่จาน 4 ชิ้นเดียว · คานไหล่ย้ายมาจาน 2
    2: [("spine_collar_z728", "ปลอกแกน_z728", "z728", False), ("spine_collar_z1140", "ปลอกแกน_z1140", "z1140", False),
        ("shoulder_beam_R", "คานไหล่ขวา", "beam", False), ("shoulder_beam_L", "คานไหล่ขวา", "beam", True)],
    3: [("spine_collar_z1000", "ปลอกแกน_z1000", "z1000", False)],
    4: [("spine_collar_z786", "ปลอกแกน_z786", "z786", False)],
}
OLDPLATE = {"shoulder_beam_R": 4, "shoulder_beam_L": 4}       # ทิศวางเดิมของคานไหล่อยู่ในจาน 4 ของ 2baf1b6
UPRIGHT = {"spine_collar_z786"}                                # v19: วางตั้งตามท่าประกอบ (ก้นวง z 779 + ครีบแขนเอวล่าง ลงเตียง) · เดิมคว่ำ = แขนเอวล่างจะอยู่ใต้เตียง
FLIP = np.diag([1.0, -1.0, 1.0, 1.0])
# ชิ้นคอ (คอเทา ก. 7 ธ.ค. 20:26): ทิศวางเลือกใหม่ (หน้าฝืดคอต้องเป็นผิวบน → ฐานคอตั้ง · คอบนกลับหัว)
NECK = {5: [("neck_upper_head_frame", "show_v1_frame_upper_คอบน_โครงหัว", "flip"), ("neck_base", "show_v1_frame_upper_ฐานคอ", "up")]}   # จาน 5 = ชิ้นคอทั้ง 2 · จาน 3 = z1000 อย่างเดียว


def bed_contact(m):
    n, c = m.face_normals, m.triangles_center
    sel = (n[:, 2] < -0.95) & (c[:, 2] < 0.05)
    return float(m.area_faces[sel].sum())


def footprint(m):
    from shapely.geometry import MultiPoint
    return MultiPoint(m.vertices[:, :2]).convex_hull


def fit_layout(parts, tries=40):
    """คงตำแหน่งเดิม · ดันชิ้นเข้าในเตียง (ขอบ ≥ EDGE) และแยกชิ้นที่ห่างกัน < GAP (วัดรอยฉายนูน = เผื่อปลอดภัย)"""
    for _ in range(tries):
        moved = False
        for m in parts:
            lo, hi = m.bounds[0], m.bounds[1]
            d = np.zeros(3)
            for ax in (0, 1):
                if lo[ax] < EDGE: d[ax] = EDGE - lo[ax]
                elif hi[ax] > BED - EDGE: d[ax] = (BED - EDGE) - hi[ax]
            if np.any(d):
                m.apply_translation(d); moved = True
        for i in range(len(parts)):
            for j in range(i + 1, len(parts)):
                a, b = footprint(parts[i]), footprint(parts[j])
                if a.distance(b) < GAP:
                    v = np.array(b.centroid.coords[0]) - np.array(a.centroid.coords[0])
                    v = v / (np.linalg.norm(v) + 1e-9) * 2.0
                    parts[j].apply_translation([v[0], v[1], 0.0]); parts[i].apply_translation([-v[0], -v[1], 0.0]); moved = True
        if not moved:
            return True
    return False


def pack(items):
    """จัดเรียงแบบชั้น (เรียงตามความลึก y มาก→น้อย) · คืนตำแหน่ง (x0, y0) หรือ None ถ้าไม่พอ"""
    order = sorted(range(len(items)), key=lambda i: -items[i].extents[1])
    pos, x, y, row_h = {}, EDGE, EDGE, 0.0
    for i in order:
        w, d = items[i].extents[:2]
        if x + w > BED - EDGE:
            x, y, row_h = EDGE, y + row_h + GAP, 0.0
        if y + d > BED - EDGE or x + w > BED - EDGE:
            return None
        pos[i] = (x, y); x += w + GAP; row_h = max(row_h, d)
    return [pos[i] for i in range(len(items))]


def pack_rot(parts):
    """rectpack (หมุน 90° ได้) · หมุนชิ้นที่ต้องหมุนจริง · คืนตำแหน่งมุมล่างซ้าย"""
    import rectpack
    pk = rectpack.newPacker(rotation=True)
    for i, m in enumerate(parts):
        w, d = m.extents[:2]
        pk.add_rect(int(math.ceil(w)) + int(GAP), int(math.ceil(d)) + int(GAP), rid=i)
    pk.add_bin(int(BED - 2 * EDGE + GAP), int(BED - 2 * EDGE + GAP))
    pk.pack()
    rs = pk.rect_list()
    if len(rs) < len(parts):
        return None
    pos = [None] * len(parts)
    for _, x, y, w, h, i in rs:
        m = parts[i]
        if (w - int(GAP) != int(math.ceil(m.extents[0]))) and abs(m.extents[0] - m.extents[1]) > 1:
            m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1]))
            m.apply_translation([-m.bounds[0][0], -m.bounds[0][1], 0.0])
        pos[i] = (EDGE + x, EDGE + y)
    return pos


def main():
    rep = ["จาน PETG-CF ส่วน 2–3 ใหม่ (เปลือก Meshy · v18 7 ธ.ค. · v19: ไม่มี z818 · z786 ตั้ง จานเดียว · คานไหล่ → จาน 2) · ปลอกแกน/คานไหล่ทิศวางเดิม · ชิ้นคอทิศใหม่ · ไม่รวม z982 (พิมพ์แล้ว)", ""]
    for pl in sorted(set(PLATES) | set(NECK)):
        spec = PLATES.get(pl, [])
        old = {}
        for q in sorted({OLDPLATE.get(nm, pl) for nm, *_ in spec}):
            old.update({g.metadata.get("name"): g for g in trimesh.load(os.path.join(OLD, f"p{q}.3mf")).dump()})
        parts, extra = [], []
        for name, fn, how in NECK.get(pl, []):
            m = trimesh.load(os.path.join(OUT, fn + ".stl"))
            if how == "flip":
                m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
            m.apply_translation(-m.bounds[0]); m.metadata["name"] = name
            extra.append(m)
        for name, new_fn, old_fn, mir in spec:
            A0 = trimesh.load(os.path.join(OLD, f"{old_fn}.stl"))
            A1 = trimesh.load(os.path.join(OUT, f"show_v1_shell6_{new_fn}.stl"))
            if mir:
                A0.apply_transform(FLIP); A1.apply_transform(FLIP)
            if name in UPRIGHT:
                m = A1.copy()
            else:
                T, _, cost = trimesh.registration.procrustes(A0.vertices, old[name].vertices, reflection=False, scale=False, return_cost=True)
                assert cost < 1e-4, (pl, name, cost)
                m = A1.copy(); m.apply_transform(T)
            m.apply_translation([0.0, 0.0, -m.bounds[0][2]])
            m.metadata["name"] = name
            parts.append(m)
        if parts and not fit_layout(parts):
            for m in parts:
                m.apply_translation([-m.bounds[0][0], -m.bounds[0][1], 0.0])
            pos = pack(parts)
            if pos is None:                                    # v19: ลองหมุนชิ้น 90° รอบแกน z (ทิศวางบนเตียงเดิม) แล้วจัดใหม่
                pos = pack_rot(parts)
            assert pos is not None, f"จาน {pl}: ไม่พอที่"
            for m, (x, y) in zip(parts, pos):
                m.apply_translation([x, y, 0.0])
        for m in extra:                                         # ชิ้นคอ: หาที่ว่างบนจาน (ห่างชิ้นอื่น ≥ GAP)
            ok = False
            for yy in np.arange(EDGE, BED - EDGE - m.extents[1] + 0.1, 4.0):
                for xx in np.arange(EDGE, BED - EDGE - m.extents[0] + 0.1, 4.0):
                    q = m.copy(); q.apply_translation([xx - q.bounds[0][0], yy - q.bounds[0][1], 0.0])
                    if all(footprint(q).distance(footprint(o)) >= GAP for o in parts):
                        m.apply_translation([xx - m.bounds[0][0], yy - m.bounds[0][1], 0.0]); ok = True
                        break
                if ok:
                    break
            assert ok, f"จาน {pl}: วางชิ้นคอไม่ได้"
            m.metadata["name"] = m.metadata.get("name")
            parts.append(m)
        sc = trimesh.Scene()
        for m in parts:
            assert m.is_watertight, m.metadata["name"]
            sc.add_geometry(m, geom_name=m.metadata["name"], node_name=m.metadata["name"])
            e = m.extents
            rep.append(f"จาน {pl} · {m.metadata['name']}: {e[0]:.0f}×{e[1]:.0f}×{e[2]:.1f} มม. · หน้าสัมผัสเตียง {bed_contact(m):.0f} มม.² · {m.volume / 1000:.1f} ซม.³ (~{m.volume * 1.25e-3 * 0.6:.0f} ก. ที่ ~60%)")
        fn = os.path.join(PV, f"KOOL_V1_s02-03_plate{pl}_PETG-CF.3mf")
        sc.export(fn)
    rep.append("ชิ้นคอ (แบบ ก. 7 ธ.ค. 20:26 · ปลอกคอ ⌀86): ฐานคอตั้ง (หน้าฝืดอยู่บน) · คอบน+โครงหัวกลับหัว (หน้าฝืดอยู่บน) · ใช้ tree support")
    open(os.path.join(PV, "replate_report.txt"), "w").write("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    main()
