"""ทะเบียนชิ้นงานพิมพ์ KOOL V1 — หมายเลขชิ้น · ส่วน · วัสดุ · ลำดับพิมพ์ · สถานะ · จาน (KOOL 8 ธ.ค. 2569 · 03:46)
หมายเลข = <ส่วน 2 หลัก>-<ลำดับ 2 หลัก><R|L> (R ขวา · L ซ้าย · ไม่มี = ชิ้นกลาง) · 1 หมายเลข = 1 ชิ้นที่พิมพ์ออกมาจริง
ลำดับส่วน = เสี่ยงน้อย → มาก (docs/show-v1/2026-11-27-print-order.md) · ส่วนที่ยังไม่มีจาน = รอของ/รอผลทดสอบ
อ่าน: /tmp/verify20.json (verify_print_set.py --json) + pieces.json → เขียน docs/show-v1/print-registry.{json,csv}
ไม่มีข้อมูลการซื้อ (ขึ้น open source ได้)
"""
import csv
import json
import os
import sys

import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "cad", "out")
DOC = os.path.join(ROOT, "docs", "show-v1")
W = os.environ.get("SLICE_WORK", "/tmp/slice_v1")
VER = os.environ.get("PLATE_VER", "v20_2026-12-08")
SX = -15.0

# ลำดับพิมพ์ (ส่วน) · ชื่อ · ความเสี่ยง/สิ่งที่ต้องมีก่อน
SECT = {
    0: ("ชิ้นทดสอบ clearance", "ต่ำ", "พิมพ์แล้ว 27 พ.ย."),
    1: ("จิ๊กเจาะ", "ต่ำ", "พิมพ์แล้ว (จิ๊กแผ่นสะโพก 27 พ.ย. · ปลอกนำเจาะ 4 ชิ้น 7 ธ.ค.)"),
    12: ("ชิ้นทดสอบวัสดุ", "ต่ำ (ชิ้นทดสอบ)", "คานแขวน 70 กก. 24 ชม. ต้องผ่านก่อนพิมพ์เท้า/แผ่นสะโพก · visor_coupon ทดสอบ PC ก่อนพิมพ์ฝาหน้า"),
    2: ("คอ", "ต่ำ", "ไม่ต้องวัดของ · ชิ้นเล็ก"),
    3: ("ปลอกแกน + คานไหล่", "ต่ำ–กลาง", "สวมท่อ Al ⌀40 (ตรวจว่ามีท่อแล้ว) · z982 พิมพ์แล้ว"),
    4: ("แขน", "กลาง", "วัด OD ท่อคาร์บอนก่อน · ชิ้นหน้าสัมผัสเตียง 0 ต้อง tree support · ฝาต้นแขนหลังเป็นชิ้นแยก (ติดกาว)"),
    5: ("เอว/สะโพก + มือจับเอว", "กลาง", "จุดยึดเอวใหม่ v19 · ยึดกับแผ่นสะโพก"),
    6: ("ขา", "กลาง", "ชิ้นใหญ่ · ต้องเข้ากับโมดูลแบต"),
    7: ("อก", "กลาง–สูง", "ชิ้นใหญ่สุด · ต้องเข้ากับจอ/ไมค์/ลำโพง · ส่วนโค้งไหล่อกบนเป็นชิ้นแยก (ติดกาว)"),
    11: ("หัว", "กลาง–สูง", "วัดความหนาจอ JC3248W535C ก่อน (ยังไม่มา) · ฝาหน้า PC รอผล visor_coupon"),
    8: ("โมดูลแบต", "สูง", "รอเซลล์ 21700 จริง → พิมพ์ 1 โมดูลทดลองก่อน"),
    9: ("ถาดอุปกรณ์ + ลำโพง", "สูง", "รอบอร์ดจริงมาวัด (DC-DC/แอมป์/E-stop)"),
    10: ("กล่องจออก 8\"", "สูง", "รอจอ · ต้องทำจานใหม่"),
    13: ("เท้า + ถาด ZLAC + ปลั๊ก + แผ่นสะโพก", "สูงสุด", "รอผลคานแขวน 9 ธ.ค. · วัดเพลา/สาย ZLLG45 · รับน้ำหนักทั้งตัว"),
    14: ("ถาดเอว (อุปกรณ์เสริม)", "สูง", "รอล้อกันคว่ำ ③ + เท้าโมดูล #4"),
}
ORDER = [0, 1, 12, 2, 3, 4, 5, 6, 7, 11, 8, 9, 10, 13, 14]
PLATED = {12, 2, 3, 4, 5, 6, 7, 11}
# ชิ้นที่มีจานแล้วแต่ยังไม่ควรพิมพ์ (ไฟล์ → เหตุผล)
HOLD = {"show_v1_shell6_มือขวา.stl": "รอ: แบบมือ 5 นิ้วจาก Meshy (กฎ 8 ธ.ค.: ชิ้นภายนอกให้ Meshy ออกแบบ · ตอนนี้เป็นนิ้วชั่วคราวที่ KOOL ทำ)"}

# s02-03 (ปลอกแกน/คอ) → ชื่อไฟล์จานในชุด v20
S0203 = {f"KOOL_V1_s02-03_plate{n}_PETG-CF.3mf": f"KOOL_V1_จาน{n}_PETG-CF_{VER}.3mf" for n in (2, 3, 4, 5)}


def sect_of(f, name=""):
    k = f.replace("show_v1_shell6_", "").replace("show_v1_", "")
    if "TEST" in f:
        return 12
    if k.startswith(("frame_upper_คอบน", "frame_upper_ฐานคอ")):
        return 2
    if k.startswith(("ปลอกแกน_", "คานไหล่")):
        return 3
    if k.startswith(("ต้นแขน", "แขนล่าง", "มือขวา", "ไหล่_", "ศอก_", "ข้อมือ_", "ปลอกต้นแขน", "ปลอกแขนล่าง")):
        return 4
    if k.startswith(("เอว_", "สะโพก_", "ปลอกมือจับ", "หัวมือจับ")):
        return 5
    if k.startswith(("ต้นขา", "หน้าแข้ง", "ปุ่มสะโพก", "ปุ่มเข่า", "ปลอกต้นขา", "ปลอกปุ่มเข่า", "ปลอกปุ่มสะโพก")):
        return 6
    if k.startswith(("อกบน_", "อกล่าง_")):
        return 7
    if k.startswith("head4_"):
        return 11
    if k.startswith(("โมดูลแบต", "แหวนแบต", "ถาด_BMS")):
        return 8
    if k.startswith(("ถาด_", "ถ้วยลำโพง", "ปะเก็นลำโพง")):
        return 9
    if k.startswith("chest_tilt_"):
        return 10
    if k.startswith(("foot1_", "ถาดZLAC", "ปลั๊ก", "แผ่นสะโพก")):
        return 13
    if k.startswith("tray_"):
        return 14
    if k.startswith("pelvis_ปลอกนำเจาะ"):
        return 1
    return None


def centroid(f, body, side):
    m = trimesh.load(os.path.join(OUT, f))
    if body >= 0 and m.body_count > 1:
        bs = sorted(m.split(only_watertight=False), key=lambda b: -abs(b.volume))
        m = bs[min(body, len(bs) - 1)]
    c = np.array(m.bounds.mean(axis=0))
    if f.startswith(("show_v1_head4_", "show_v1_frame_upper_")):
        c[0] += SX
    if side == "L":
        c[1] = -c[1]
    return [round(float(x), 1) for x in c]


def main():
    P = json.load(open(os.path.join(W, "pieces.json")))
    V = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/verify20.json"))
    rows = []
    # พิมพ์แล้ว (ไม่อยู่ในชุดจานใหม่)
    rows.append(dict(sec=0, name="แผ่นทดสอบ clearance", file="", side="", mat="PLA ดำ", plate="(พิมพ์แล้ว)", status="พิมพ์แล้ว", body=-1))
    rows.append(dict(sec=1, name="จิ๊กเจาะแผ่นสะโพก", file="", side="", mat="PLA ดำ", plate="(พิมพ์แล้ว)", status="พิมพ์แล้ว", body=-1))
    for p in P:
        if p["file"].startswith("show_v1_pelvis_ปลอกนำเจาะ"):
            rows.append(dict(sec=1, name=p["file"][15:-4], file=p["file"], side="", mat="PLA ดำ", plate="(พิมพ์แล้ว)", status="พิมพ์แล้ว", body=-1))
    rows.append(dict(sec=3, name="ปลอกแกน_z982", file="show_v1_shell6_ปลอกแกน_z982.stl", side="", mat="PETG-CF", plate="(พิมพ์แล้ว จาน 1)", status="พิมพ์แล้ว", body=-1))
    # บนจาน (ตรวจแล้ว)
    for r in V:
        plate = S0203.get(r["plate"], r["plate"])
        side = {"ขวา": "R", "ซ้าย": "L"}.get(r["side"], "")
        rows.append(dict(sec=sect_of(r["piece"]), name=r["name"].replace("_ขวา", "").replace("_ซ้าย", "").replace("spine_collar_", "ปลอกแกน_")
                         .replace("shoulder_beam_R", "คานไหล่").replace("shoulder_beam_L", "คานไหล่")
                         .replace("neck_base", "ฐานคอ").replace("neck_upper_head_frame", "คอบน_โครงหัว"),
                         file=r["piece"], side=side, mat=r["mat"].replace("PLA (จิ๊ก)", "PLA ดำ"), plate=plate,
                         status=HOLD.get(r["piece"], "พร้อมพิมพ์ (ตรวจแล้ว)"), body=r["body"], vol=r["vol_cm3"]))
    rows.append(dict(sec=12, name="คานทดสอบแขวน", file="show_v1_foot1_TEST_คานทดสอบแขวน_PAHT-CF.stl", side="", mat="PAHT-CF",
                     plate=f"KOOL_V1_คานทดสอบแขวน_PAHT-CF_{VER}.stl", status="พร้อมพิมพ์ (ตรวจแล้ว)", body=-1))
    rows.append(dict(sec=12, name="visor_coupon (ทดสอบ PC)", file="", side="", mat="PC Clear Black", plate="(ไฟล์เดิม 00_ชิ้นทดสอบ/visor_coupon.3mf)",
                     status="พร้อมพิมพ์", body=-1))
    # ยังไม่มีจาน
    have = {r["file"] for r in rows}
    for p in P:
        f = p["file"]
        if f in have or "TEST" in f:
            continue
        s = sect_of(f)
        if s is None:
            continue
        nm = f.replace("show_v1_shell6_", "").replace("show_v1_", "")[:-4].replace("ขวา", "")
        sides = ["R", "L"] if p["n"] == 2 else [""]
        for sd in sides:
            rows.append(dict(sec=s, name=nm, file=f, side=sd, mat=p["mat"], plate="(ยังไม่ทำจาน)", status="รอ: " + SECT[s][2], body=-1))
    for f in sorted(os.listdir(OUT)):
        if f.startswith("show_v1_tray_") and f.endswith(".stl"):
            rows.append(dict(sec=14, name=f[13:-4], file=f, side="", mat="TPU" if "TPU" in f else "PAHT-CF", plate="(ยังไม่ทำจาน)", status="รอ: " + SECT[14][2], body=-1))
    # เลขชิ้น
    out = []
    for s in ORDER:
        rs = [r for r in rows if r["sec"] == s]
        keyname = {}
        for r in sorted(rs, key=lambda r: (r["status"] != "พิมพ์แล้ว", "visor" in r["name"], r["name"], r["side"])):
            k = (r["name"], r.get("body", -1) if r["file"] else r["name"])
            if k not in keyname:
                keyname[k] = len(keyname) + 1
            r["id"] = f"{s:02d}-{keyname[k]:02d}{r['side']}"
            r["order"] = ORDER.index(s)
            r["sec_name"], r["risk"], r["gate"] = SECT[s]
            r["pos"] = centroid(r["file"], r.get("body", -1), r["side"]) if r["file"] and os.path.exists(os.path.join(OUT, r["file"])) and "TEST" not in r["file"] and "pelvis_" not in r["file"] else None
            out.append(r)
    # ลำดับจาน = ลำดับส่วน (เสี่ยงน้อย → มาก) แล้วตามชื่อจาน · ใส่เลขนำหน้าชื่อไฟล์จาน → โฟลเดอร์เรียงตามลำดับพิมพ์
    seq = {}
    for r in out:
        pl = r["plate"]
        if pl.startswith("(") or pl in seq:
            continue
        seq[pl] = None
    plates = sorted(seq, key=lambda pl: (min(ORDER.index(r["sec"]) for r in out if r["plate"] == pl), "TEST" not in pl and "คานทดสอบ" not in pl, pl))
    for i, pl in enumerate(plates):
        seq[pl] = f"{i + 1:02d}_{pl}"
    for r in out:
        r["plate_src"] = r["plate"]
        r["plate"] = seq.get(r["plate"], r["plate"])
        r["plate_no"] = int(r["plate"][:2]) if r["plate"][:2].isdigit() else None
    os.makedirs(DOC, exist_ok=True)
    json.dump(out, open(os.path.join(DOC, "print-registry.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(DOC, "print-registry.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["ลำดับส่วน", "หมายเลข", "ส่วน", "ชิ้น", "ข้าง", "วัสดุ", "จาน/ไฟล์", "สถานะ", "ความเสี่ยง", "ต้องมีก่อน"])
        for r in out:
            w.writerow([r["order"], r["id"], r["sec_name"], r["name"], {"R": "ขวา", "L": "ซ้าย"}.get(r["side"], "-"), r["mat"], r["plate"],
                        r["status"], r["risk"], r["gate"]])
    from collections import Counter
    print(len(out), "ชิ้น ·", Counter(r["status"].split(":")[0] for r in out))


if __name__ == "__main__":
    main()
