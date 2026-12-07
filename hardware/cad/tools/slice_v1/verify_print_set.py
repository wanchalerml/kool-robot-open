"""ตรวจชุดไฟล์พิมพ์ก่อนพิมพ์จริง (KOOL 8 ธ.ค. 2569 · 03:43 "ตรวจความถูกต้องของไฟล์ซ้ำ ... ตรวจความเข้ากันได้ของทุกชิ้น")
1) ทุกชิ้นบนจาน = ชิ้นจาก STL ประกอบปัจจุบัน: ค่าคงที่รูปทรง (ปริมาตร · พื้นที่ · โมเมนต์ความเฉื่อย) ตรง + จับคู่จุดยอด (procrustes) แยกขวา/ซ้าย
2) ผิวไม่กลับด้าน (ปริมาตร > 0)
3) ครบจำนวน (×2 ชิ้นคู่ = ขวา 1 ซ้าย 1) · ไม่มีชิ้นเกิน
4) วัสดุในชื่อไฟล์จาน = วัสดุของชิ้น (pieces.json)
5) อยู่ในเตียง 256 · ก้นชิ้นที่ z 0 · ชิ้นห่างกัน ≥ 2 มม.
จานที่เติมแผ่นรอง (pad_steps) = รูปทรงชิ้นประกอบ + เนื้อเพิ่มเล็กน้อย (ตรวจชื่อ + ปริมาตร)
ใช้: SLICE_WORK=/tmp/slice_v1 python3 pieces.py && python3 verify_print_set.py <จาน.3mf ...> [--json ผล.json]
"""
import json
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import MultiPoint

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "..", "out"))
W = os.environ.get("SLICE_WORK", "/tmp/slice_v1")
BED = 256.0
FLIP = np.diag([1.0, -1.0, 1.0, 1.0])
MAT_TAG = {"PLA ขาว": "PLA-ขาว", "PLA ดำ": "PLA-ดำ", "PLA (จิ๊ก)": "PLA-ดำ", "PETG-CF": "PETG-CF", "TPU": "TPU", "PAHT-CF": "PAHT-CF"}
ALIAS = {"spine_collar_": "ปลอกแกน_", "shoulder_beam_R": "คานไหล่ขวา", "shoulder_beam_L": "คานไหล่ขวา",
         "neck_top": "คอบน", "neck_base": "ฐานคอ"}


def inv(m):
    ev = np.sort(np.abs(np.linalg.eigvalsh(m.moment_inertia)))
    return np.r_[abs(m.volume), m.area, ev ** 0.2]


def refs(P):
    """ชิ้นอ้างอิง: ก้อนเดี่ยว · ทั้งไฟล์ · ก้อน + ก้อนเล็ก (<1 ซม.³) หรือ + ช่องว่างภายใน ตามที่ make_plates รวมให้"""
    R = []
    for p in P:
        f = os.path.join(OUT, p["file"])
        if not os.path.exists(f):
            continue
        m = trimesh.load(f)
        bs = sorted(m.split(only_watertight=False), key=lambda b: -abs(b.volume)) if m.body_count > 1 else [m]
        small = [b for b in bs[1:] if 0 < b.volume < 1000]
        voids = [b for b in bs if b.volume < 0]
        for j, b in enumerate(bs):
            if b.volume < 0:
                continue
            R.append((p, j, b))
            for s in small:
                if s is not b:
                    R.append((p, j, trimesh.util.concatenate([b, s])))
            if voids:
                R.append((p, j, trimesh.util.concatenate([b] + voids)))
        if len(bs) > 1:
            R.append((p, -1, m))
    return R


def proc(a, b):
    """ระยะ RMS หลังจัดแนวด้วย procrustes (ลำดับจุดยอดเดียวกัน · ไม่สะท้อน)"""
    if len(a.vertices) != len(b.vertices):
        return None
    try:
        _, _, c = trimesh.registration.procrustes(a.vertices, b.vertices, reflection=False, scale=False, return_cost=True)
        return float(np.sqrt(c / len(a.vertices)))
    except Exception:
        return None


def main(files, js=None):
    P = json.load(open(os.path.join(W, "pieces.json")))
    R = refs(P)
    RI = np.array([inv(b) for _, _, b in R])
    rep, bad, used, rows = [], 0, {}, []
    for fn in files:
        nm = os.path.basename(fn)
        sc = trimesh.load(fn)
        objs = sc.dump() if isinstance(sc, trimesh.Scene) else [sc]
        if not isinstance(sc, trimesh.Scene):
            objs[0].metadata["name"] = os.path.splitext(nm)[0]
        lo = np.min([o.bounds[0] for o in objs], axis=0); hi = np.max([o.bounds[1] for o in objs], axis=0)
        ext = hi - lo
        okbed = ext[0] <= BED and ext[1] <= BED and ext[2] <= BED
        zf = max(o.bounds[0][2] - lo[2] for o in objs)
        hulls = [MultiPoint(o.vertices[:, :2]).convex_hull for o in objs]
        gap = min((hulls[i].distance(hulls[j]) for i in range(len(objs)) for j in range(i + 1, len(objs))), default=99.0)
        pb = okbed and zf < 0.05 and gap >= 2.0
        bad += not pb
        rep.append(f"\n■ {nm} · {len(objs)} ชิ้น · รอย {ext[0]:.0f}×{ext[1]:.0f} สูง {ext[2]:.0f} {'✅' if okbed else '❌ เกินเตียง'}"
                   f" · ก้นลอย {zf:.2f} {'✅' if zf < 0.05 else '❌'} · ห่างกัน {gap:.1f} {'✅' if gap >= 2 else '❌'}")
        for o in objs:
            name = o.metadata.get("name", "?")
            neg = o.volume < 0
            oo = o.copy()
            if neg:
                oo.invert()
            iv = inv(oo)
            rel = np.abs(RI - iv) / np.maximum(np.abs(iv), 1e-9)
            score = rel.max(axis=1)
            k = int(np.argmin(score))
            padded = False
            if score[k] > 2e-3:                                   # ไม่ตรงพอดี → แบบเติมแผ่นรอง: ชื่อชิ้นตรง + เนื้อเพิ่ม 0–8%
                key = name
                for a_, b_ in ALIAS.items():
                    key = key.replace(a_, b_)
                key = key.replace("_PETG-CF", "")
                cand = [i for i in range(len(R)) if key.split("_")[0] in R[i][0]["file"]
                        and all(t in R[i][0]["file"] for t in key.split("_")[:2]) and 0 <= iv[0] - RI[i][0] < 0.08 * RI[i][0]]
                if cand:
                    k = min(cand, key=lambda i: iv[0] - RI[i][0]); padded = True
            p, j, ref = R[k]
            side, d = "", None
            if not padded:
                d_r = proc(ref, oo)
                mref = ref.copy(); mref.apply_transform(FLIP)
                d_l = proc(mref, oo)
                if p["n"] == 2 and d_r is not None and d_l is not None:
                    side = "ขวา" if d_r < d_l else "ซ้าย"; d = min(d_r, d_l)
                elif p["n"] == 2:
                    side = "ซ้าย" if ("ซ้าย" in name or "_L" in name) else "ขวา"
                    d = d_r if side == "ขวา" else d_l
                else:
                    d = d_r
                okshape = score[k] < 2e-3 and (d is None or d < 0.05)
            else:
                side = "ซ้าย" if ("ซ้าย" in name or name.endswith("_L")) else ("ขวา" if p["n"] == 2 else "")
                okshape = True
            want = MAT_TAG.get(p["mat"], p["mat"])
            okmat = want in nm
            okside = p["n"] != 2 or side in name or (side == "ซ้าย" and name.endswith("_L")) or (side == "ขวา" and name.endswith("_R"))
            ok = okshape and okmat and okside and not neg
            bad += not ok
            used.setdefault((p["file"], j), []).append(side)
            short = p["file"].replace("show_v1_shell6_", "").replace("show_v1_", "").replace(".stl", "")
            rep.append(f"  {'✅' if ok else '❌'} {name} = {short}{'' if j <= 0 else f' (ก้อน {j + 1})'}{' ' + side if side else ''}"
                       f"{f' · จุดยอดต่าง {d:.3f} มม.' if d is not None else ''}{' · แผ่นรอง +%.1f ซม.³' % ((iv[0] - RI[k][0]) / 1000) if padded else ''}"
                       f"{' · ❌ ผิวกลับใน-นอก' if neg else ''}{'' if okmat else f' · ❌ วัสดุควรเป็น {want}'}{'' if okside else ' · ❌ ข้างไม่ตรงชื่อ'}"
                       f"{'' if okshape else f' · ❌ รูปทรงไม่ตรงแบบปัจจุบัน ({score[k]:.1e})'}")
            rows.append(dict(plate=nm, name=name, piece=p["file"], body=j, side=side, mat=p["mat"], ok=bool(ok), padded=padded,
                             vol_cm3=round(iv[0] / 1000, 2)))
    rep.append("\n■ ครบจำนวน (ชิ้นคู่ = ขวาเท่ากับซ้าย · ก้อนพิมพ์ = ก้อน ≥1 ซม.³ ของไฟล์แบบ)")
    SKIP = {"show_v1_shell6_ข้อมือ_ซีกบน.stl": 2}                  # วงผิวบางลอย 2 ก้อน ไม่พิมพ์ (make_plates SKIP_FRAG)
    byf = {}
    for (f, j), sides in used.items():
        byf.setdefault(f, []).extend([(j, s) for s in sides])
    for f, lst in sorted(byf.items()):
        p = next(q for q in P if q["file"] == f)
        if any(j == -1 for j, _ in lst):                    # ทั้งไฟล์อยู่ในชิ้นเดียว (ปลอกเติมแผ่นรอง)
            K = 1
        else:
            m = trimesh.load(os.path.join(OUT, f))
            K = len([b for b in m.split(only_watertight=False) if b.volume >= 1000]) - SKIP.get(f, 0) if m.body_count > 1 else 1
        need = p["n"] * K
        sides = [s for _, s in lst]
        okc = len(lst) == need and (p["n"] == 1 or sides.count("ขวา") == sides.count("ซ้าย"))
        bad += not okc
        rep.append(f"  {'✅' if okc else '❌'} {f.replace('show_v1_shell6_', '').replace('show_v1_', '')[:-4]}: ต้องการ {need} ({p['n']}×{K} ก้อน) · มี {len(lst)}"
                   + (f" (ขวา {sides.count('ขวา')} · ซ้าย {sides.count('ซ้าย')})" if p["n"] == 2 else ""))
    rep.append(f"  ชิ้นงานบนจาน {len(rows)} ชิ้น · จาก {len({r['piece'] for r in rows})} ไฟล์แบบ · {len(files)} จาน")
    rep.append(f"\nสรุป: {'✅ ผ่านทุกข้อ' if bad == 0 else f'❌ ไม่ผ่าน {bad} รายการ'}")
    print("\n".join(rep))
    if js:
        json.dump(rows, open(js, "w"), ensure_ascii=False, indent=1)
    return bad


if __name__ == "__main__":
    a = sys.argv[1:]
    js = None
    if "--json" in a:
        i = a.index("--json"); js = a[i + 1]; a = a[:i] + a[i + 2:]
    sys.exit(1 if main(a, js) else 0)
