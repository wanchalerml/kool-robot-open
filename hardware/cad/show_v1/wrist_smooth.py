"""ข้อมือเรียบแบบภาพ Meshy (8 ธ.ค. 2569 12:43 : "ข้อมือให้เรียบเหมือนในรูปจาก meshy")

ปัญหาเดิม: ปุ่มข้อมือ (ซีกบน/ซีกล่าง) ใช้ผิวตัว Meshy เดิม +1.5 ในวง r 52 → แหวนหนาผิวย่น r 41–52
และปลายแขนล่าง (หน้า/หลัง) บานออก r 40–55 ห่อปุ่ม · ปลอกข้อมือมือใหม่ r ~22–27 → ดูเป็นก้อนใหญ่ที่ข้อมือ

แบบใหม่ (หมุนรอบแกนข้อมือ aW ได้ทุกชิ้น · ทุกชิ้นร่วมแกน):
 - แขนล่าง (ขาว): ผิวเดิมถึง t = T0 แล้วต่อด้วยผิวลอฟต์ (Hermite: ค่า+ความชันเดิมที่ T0 → วงกลม R_SKIN ความชัน 0 ที่ t −9.6)
   ผนัง 2.4 · แบ่งหน้า/หลังด้วยระนาบเดิม (ผ่านแกนท่อแขนล่าง · normal perp(df)[0])
 - ปุ่มข้อมือ (เทา): แกนฮับเดิม r ≤ 26 (รูน็อต M8 · รูสาย · ร่องวงแหวนสาย · ซ็อกเก็ตท่อ · heat-set มือ) เก็บไว้ทั้งหมด
   + แหวนนอกตัน r 25.8…R_BAND ลบมุม 1×45° (พิมพ์คว่ำได้) (ยื่นจากผิวขาว/ปลอก 1.5 เท่ากับปุ่มอื่น)
 - ปลอกข้อมือมือ (ดำ): เติมเป็นวงกลม R_SKIN ใน hand_meshy_prep.py (R_CUFF) → ต่อเนื่องกับแขนล่าง
รันหลัง hand_meshy_prep.py · ถ้าไฟล์เรียบแล้ว (เช่นคืนจาก git) สคริปต์ข้ามเอง
ใช้: python3 cad/show_v1/wrist_smooth.py → เขียนทับ show_v1_shell6_{แขนล่างขวา_หน้า,แขนล่างขวา_หลัง,ข้อมือ_ซีกบน,ข้อมือ_ซีกล่าง}.stl
"""
import math
import os
import sys

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, Mesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import v1_ai as A        # noqa: E402
import v1_frame as F     # noqa: E402

OUT = os.path.join(HERE, "..", "out")
P = "show_v1_shell6_"

R_SKIN = 26.5          # ผิวขาวปลายแขนล่าง = ผิวปลอกข้อมือมือ
R_BAND = 28.0          # แถบปุ่มเทา (ยื่น 1.5)
R_CORE = 26.0          # ฮับเดิม (เก็บทุกอย่างใน r นี้)
WALL = 2.5             # ผนังขาว (ผิวลอฟต์ · แนวรัศมี)
T0 = -50.0             # เริ่มลอฟต์ (ผิวแขนเดิมก่อนหน้านี้)
T_END = -9.6           # ปลายแขนขาว (ร่อง 0.6 จากปุ่ม)
KT0, KT1, PAD = -9.0, 9.0, 1.0
NA = 360               # จำนวนมุมรอบแกน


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
    e1, e2 = F.perp(aW)
    return cW, aW, unit(e1), unit(e2)


def place(M, cW, aW, e1, e2):
    """พิกัดท้องถิ่น (x=e1, y=e2, z=t ตามแกน) → โลก"""
    R = np.column_stack([e1, e2, aW])
    return M.transform(np.column_stack([R, cW]).astype(float).tolist())


def revolve(profile_rt, cW, aW, e1, e2, seg=180):
    """profile_rt: [(r, t), …] รูปปิดในระนาบ (r ≥ 0) → ตัวหมุนรอบแกนข้อมือ"""
    cs = CrossSection([np.asarray(profile_rt, float).tolist()])
    M = Manifold.revolve(cs, seg)          # หมุนรอบแกน y ของรูป → แกน z
    return place(M, cW, aW, e1, e2)


def rounded_ring(r_in, r_out, t0, t1, rr=1.0, n=6, lo=True, hi=True):
    """หน้าตัดแหวน r_in…r_out · t0…t1 · มุมนอกมน rr (lo = มุม t0 · hi = มุม t1)"""
    pts = [(r_in, t0)]
    for (cr, ct, a0, on) in ((r_out - rr, t0 + rr, -90.0, lo), (r_out - rr, t1 - rr, 0.0, hi)):
        if not on:
            pts.append((r_out, t0 if a0 < 0 else t1))
            continue
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cr + rr * math.cos(a), ct + rr * math.sin(a)))
    pts.append((r_in, t1))
    return pts


def save(M, path):
    """เขียน STL · ตรวจโหลดกลับ: ปิดสนิทดีที่สุด · ถ้าไม่ได้ (STL float32 รวมจุดตำแหน่งเดียวกันที่ Manifold แยกไว้ →
    ขอบเส้นบางไม่ใช่ 2 หน้า เหมือน ศอก_ซีกนอก / แหวนแบต เดิม · slicer ซ่อมเอง) ยอมเมื่อเศษเล็ก: ขอบเสีย ≤ 400 · ปริมาตรตรง"""
    import collections
    for tol in (0.0, 0.002, 0.01):
        N = M.simplify(tol) if tol else M
        tm(N).export(path)
        r = trimesh.load(path)
        if r.is_watertight and len(r.split(only_watertight=False)) == 1:
            return f"{tol} · โหลดกลับปิดสนิท ✅", abs(N.volume() - M.volume())
    tm(M).export(path)
    r = trimesh.load(path)
    e = np.sort(r.edges, axis=1)
    nb = sum(1 for v in collections.Counter(map(tuple, e)).values() if v != 2)
    dv = abs(abs(r.volume) - M.volume())
    if nb <= 400 and dv < 5.0:
        return f"0 · โหลดกลับมีขอบเส้นบาง {nb} เส้น (ปริมาตรต่าง {dv:.2f} มม.³ · slicer ซ่อมเอง เหมือนชิ้นเดิมบางชิ้น) ⚠️", 0.0
    raise RuntimeError(f"เขียน {os.path.basename(path)} แล้วผิวเสีย {nb} ขอบ")


def clean(M, vmin=50.0):
    """เก็บเฉพาะก้อน ≥ vmin มม.³ (ตัดเศษผิวบางลอย/เศษบูลีน) → (ชิ้น, ปริมาตรที่ตัด)"""
    parts = M.decompose()
    keep = [p for p in parts if p.volume() >= vmin]
    out = keep[0]
    for p in keep[1:]:
        out = out + p
    return out, sum(p.volume() for p in parts if p.volume() < vmin)


def ray_radius(mesh, cW, aW, e1, e2, t, angs):
    o = []
    for x in angs:
        d = math.cos(x) * e1 + math.sin(x) * e2
        p = cW + aW * t + d * 150.0
        loc, _, _ = mesh.ray.intersects_location([p], [-d])
        o.append(150.0 - np.min(np.linalg.norm(loc - p, axis=1)) if len(loc) else np.nan)
    return np.array(o)


def loft_solid(rho0, m0, r_end, t0, t1, cW, aW, e1, e2, dt=1.0, ext=0.0):
    """ตัวตันลอฟต์: ρ(θ,t) Hermite (ρ0, m0) → (r_end, 0) · ext = ยื่นปลายทั้งสองด้าน (รัศมีคงที่) ให้ตารางวงตรงกับตัวนอก"""
    L = t1 - t0
    ts = np.linspace(t0, t1, int(round(L / dt)) + 1)
    if ext:
        ts = np.r_[t0 - ext, ts, t1 + ext]
    angs = np.linspace(0, 2 * np.pi, len(rho0), endpoint=False)
    V = []
    for t in ts:
        s = min(max((t - t0) / L, 0.0), 1.0)
        h00, h10, h01 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s, -2 * s**3 + 3 * s**2
        rho = h00 * rho0 + h10 * L * m0 + h01 * r_end
        for a, r in zip(angs, rho):
            V.append(cW + aW * t + (math.cos(a) * e1 + math.sin(a) * e2) * r)
    na, nt = len(angs), len(ts)
    Fc = []
    for i in range(nt - 1):
        for j in range(na):
            a, b = i * na + j, i * na + (j + 1) % na
            c, d = a + na, b + na
            Fc += [[a, b, d], [a, d, c]]
    V.append(cW + aW * ts[0]); V.append(cW + aW * ts[-1])
    c0, c1 = len(V) - 2, len(V) - 1
    for j in range(na):
        Fc.append([c0, (j + 1) % na, j])
        Fc.append([c1, (nt - 1) * na + j, (nt - 1) * na + (j + 1) % na])
    m = trimesh.Trimesh(np.array(V), np.array(Fc), process=False)
    if m.volume < 0:
        m.invert()
    return to_man(m)


def loft_skin(rho0, m0, r_end, wall, t0, t1, cW, aW, e1, e2, dt=1.0, pre=None):
    """ผิวท่อลอฟต์ปิดสนิท (นอก ρ · ใน ρ−wall · ปลายวงแหวน) สร้างตรง ไม่ใช้บูลีน → ไม่มีเหลี่ยมเส้นบาง
    pre = (t_pre, ρ_pre): วงแรกก่อน t0 (ซ่อนในผนังเดิม → เชื่อมเป็นชิ้นเดียว)"""
    L = t1 - t0
    ts = np.linspace(t0, t1, int(round(L / dt)) + 1)
    if pre is not None:
        ts = np.r_[pre[0], ts]
    na = len(rho0)
    angs = np.linspace(0, 2 * np.pi, na, endpoint=False)
    U = np.c_[np.cos(angs), np.sin(angs)]
    V = []
    for rw in (0.0, wall):
        for t in ts:
            s = (t - t0) / L
            h00, h10, h01 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s, -2 * s**3 + 3 * s**2
            rho = (pre[1] if (pre is not None and t < t0) else h00 * rho0 + h10 * L * m0 + h01 * r_end) - rw
            V.append(cW + aW * t + (U[:, :1] * e1 + U[:, 1:] * e2) * rho[:, None])
    V = np.vstack(V)
    nt = len(ts)
    o = lambda i, j: i * na + j % na
    n = lambda i, j: nt * na + i * na + j % na
    Fc = []
    for i in range(nt - 1):
        for j in range(na):
            Fc += [[o(i, j), o(i, j + 1), o(i + 1, j + 1)], [o(i, j), o(i + 1, j + 1), o(i + 1, j)]]
            Fc += [[n(i, j), n(i + 1, j + 1), n(i, j + 1)], [n(i, j), n(i + 1, j), n(i + 1, j + 1)]]
    for j in range(na):
        a, b = 0, nt - 1
        Fc += [[o(a, j), n(a, j), n(a, j + 1)], [o(a, j), n(a, j + 1), o(a, j + 1)]]
        Fc += [[o(b, j), o(b, j + 1), n(b, j + 1)], [o(b, j), n(b, j + 1), n(b, j)]]
    m = trimesh.Trimesh(V, np.array(Fc), process=False)
    if m.volume < 0:
        m.invert()
    assert m.is_watertight, "ผิวลอฟต์ไม่ปิด"
    return to_man(m)


def main():
    cW, aW, e1, e2 = frame()
    rep = ["ข้อมือเรียบแบบ Meshy (wrist_smooth.py · 8 ธ.ค. 2569)"]
    ld = lambda k: trimesh.load(os.path.join(OUT, P + k + ".stl"))
    names = ["แขนล่างขวา_หน้า", "แขนล่างขวา_หลัง", "ข้อมือ_ซีกบน", "ข้อมือ_ซีกล่าง"]
    old = {k: ld(k) for k in names}
    for k in names:
        rep.append(f"  เดิม {k}: {old[k].volume / 1000:.1f} cm³")
    # ทำแล้ว? (ไฟล์จาก git หลังรอบแรก) → ข้าม ไม่ให้จำนวนเหลี่ยมพอกขึ้นทุกรอบ
    def rmax(m, t0, t1):
        v = np.asarray(m.vertices) - cW
        t = v @ aW
        sel = (t > t0) & (t < t1)
        return float(np.linalg.norm(v[sel] - np.outer(t[sel], aW), axis=1).max())
    done = rmax(old["ข้อมือ_ซีกบน"], -8.0, -1.0) <= R_BAND + 0.05 and \
        max(rmax(old[k], -11.5, -9.0) for k in names[:2]) <= R_SKIN + 0.05
    if done:
        print("ข้อมือเรียบอยู่แล้ว (รอบก่อน) → ข้าม")
        return

    # ---------------- แขนล่าง ----------------
    arm = trimesh.util.concatenate([old["แขนล่างขวา_หน้า"], old["แขนล่างขวา_หลัง"]])
    angs = np.linspace(0, 2 * np.pi, NA, endpoint=False)
    rhoa = ray_radius(arm, cW, aW, e1, e2, T0 - 0.5, angs)       # วัดในเขตผิวเดิม (t < T0) → รันซ้ำได้ผลเดิม
    rhob = ray_radius(arm, cW, aW, e1, e2, T0 - 4.5, angs)
    assert not np.isnan(rhoa).any() and not np.isnan(rhob).any(), "ยิงรังสีไม่โดนผิวแขน"
    m0 = (rhoa - rhob) / 4.0
    rho0 = rhoa + 0.5 * m0
    from scipy.ndimage import gaussian_filter1d       # ผิว Meshy เดิมขรุขระ ~0.2 → เกลี่ยตามมุม กันลายเส้นบนผิวลอฟต์
    m0 = gaussian_filter1d(m0, 6.0, mode="wrap")      # 6° (NA 360) · ρ0 ไม่เกลี่ย (ให้ตรงผิวเดิมที่รอยต่อ)
    rep.append(f"  ผิวแขนที่ t {T0}: r {rho0.min():.1f}…{rho0.max():.1f} → วงกลม r {R_SKIN} ที่ t {T_END}")
    skin = loft_skin(rho0, m0, R_SKIN, WALL, T0, T_END, cW, aW, e1, e2, pre=(T0 - 0.5, rhoa - 0.15))
    keep = A.halfspace(cW + aW * T0, aW)                 # t ≤ T0 (วงแรกของลอฟต์ซ่อนในผนังเดิม t T0−0.5…T0 → เชื่อมเป็นชิ้นเดียว)
    (u0, u1), (f0, f1) = F.arm_axes()
    df = unit(f1 - f0)
    tf0, tf1 = f0 + df * 4.0, f1 - df * 6.0
    cS = (tf0 + tf1) / 2
    nS = unit(F.perp(unit(tf1 - tf0))[0])
    sides = {"แขนล่างขวา_หน้า": A.halfspace(cS, -nS), "แขนล่างขวา_หลัง": A.halfspace(cS, nS)}
    new = {}
    for k, H in sides.items():
        oc = np.asarray(old[k].centroid)
        assert ((oc - cS) @ nS > 0) == (k.endswith("หน้า")), f"ด้านแบ่ง {k} ไม่ตรงของเดิม"
        new[k] = (to_man(old[k]) ^ keep) + (skin ^ H)

    # ---------------- ปุ่มข้อมือ ----------------
    # แกนตัด + แหวน หมุนจากรูปเดียวกัน (มุมเดียวกัน · r เท่ากัน) → ผิวบรรจบตรงจุด ไม่มีเหลี่ยมเส้นบาง (เดิมรวมแล้ว STL ไม่ปิด)
    core = revolve([(0.0, -200.0), (R_CORE, -200.0), (R_CORE, 200.0), (0.0, 200.0)], cW, aW, e1, e2)
    # ลบมุม 1×45° เฉพาะขอบนอก (ฝั่งแขน/ฝั่งปลอก) · ขอบที่รอยแยก = หน้าวางเตียง → เหลี่ยม (ไม่มีผิวคว่ำติดเตียง)
    bands = {"ข้อมือ_ซีกบน": (KT0, -PAD / 2, True, False), "ข้อมือ_ซีกล่าง": (PAD / 2, KT1, False, True)}
    for k, (t0, t1, lo, hi) in bands.items():
        # ร่น 0.02 จากระนาบหน้าเดิม (t ±9 · ±0.5) → ไม่มีหน้าร่วมระนาบ (รวมแล้วเกิดเหลี่ยมเส้นบาง STL ไม่ปิด)
        ring = revolve(rounded_ring(R_CORE, R_BAND, t0 + 0.02, t1 - 0.02, rr=1.0, n=1, lo=lo, hi=hi), cW, aW, e1, e2)
        om = max(to_man(old[k]).decompose(), key=lambda q: q.volume())    # ทิ้งแผ่นผิวบางลอยในถ้วย (SKIP_FRAG เดิม) ก่อนตัด
        new[k] = (om ^ core) + ring
        rep.append(f"  {k}: ฮับเดิม r ≤ {R_CORE} + แหวนเรียบ r {R_BAND} t {t0}…{t1} ลบมุม 1×45° ขอบนอก")

    # ---------------- ตรวจ ----------------
    ok = True
    for k in names:
        new[k], cut = clean(new[k])
        if cut > 0.01:
            rep.append(f"  {k}: ตัดเศษลอย/บูลีน {cut:.1f} มม.³")
        ok &= len(new[k].decompose()) == 1
    for k in names:
        m = tm(new[k])
        wt = m.is_watertight
        ok &= wt and m.volume > 0
        rep.append(f"  ใหม่ {k}: {m.volume / 1000:.1f} cm³ · ผิวปิด {'✅' if wt else '❌'} · {len(m.faces)} เหลี่ยม")
    # ชนกันเอง (เทาซีกบน/ล่าง vs แขน · ร่อง ≥ 0.5)
    pairs = [("แขนล่างขวา_หน้า", "ข้อมือ_ซีกบน"), ("แขนล่างขวา_หลัง", "ข้อมือ_ซีกบน"), ("ข้อมือ_ซีกบน", "ข้อมือ_ซีกล่าง"),
             ("แขนล่างขวา_หน้า", "แขนล่างขวา_หลัง")]
    for a, b in pairs:
        v = (new[a] ^ new[b]).volume()
        ok &= v < 1.0
        rep.append(f"  ชน {a} × {b}: {v:.2f} mm³ {'✅' if v < 1.0 else '❌'}")
    for k in ("มือขวา_ปลอกข้อมือ", "มือขวา"):
        pth = os.path.join(OUT, P + k + ".stl")
        if os.path.exists(pth):
            h = to_man(trimesh.load(pth))
            for kk in ("ข้อมือ_ซีกล่าง", "ข้อมือ_ซีกบน"):
                v = (h ^ new[kk]).volume()
                ok &= v < 1.0
                rep.append(f"  ชน {k} × {kk}: {v:.2f} mm³ {'✅' if v < 1.0 else '❌'}")
    rep.append("ผล: " + ("✅ ผ่าน" if ok else "❌ ไม่ผ่าน (ไม่เขียนไฟล์)"))
    if not ok:
        print("\n".join(rep))
        sys.exit(1)
    for k in names:
        tol, dv = save(new[k], os.path.join(OUT, P + k + ".stl"))
        rep.append(f"  เขียน {k}: simplify {tol} (ปริมาตรเปลี่ยน {dv:.2f} มม.³)")
    print("\n".join(rep))
    with open(os.path.join(OUT, "show_v1_wrist_smooth_report.txt"), "w") as f:
        f.write("\n".join(rep) + "\n")


if __name__ == "__main__":
    main()
