"""ข้อมูลหน้า "KOOL V1 ลำดับพิมพ์" (artifact) + docs/show-v1/print-order-v20.md · KOOL 8 ธ.ค. 2569
อ่าน docs/show-v1/print-registry.json + ผล PrusaSlicer (ไฟล์ results: "<stl>|<prof>|<กรัม>|<เวลา>") → data.json
ใช้: python3 print_page_data.py <results.txt> <ปลายทาง data.json>
ไม่มีข้อมูลการซื้อ (ขึ้น open source ได้)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
DOC = os.path.join(ROOT, "docs", "show-v1")
KNOWN = {   # ผล Prusa ที่ได้ก่อนหน้า (จานเดียวกันทุกชิ้น · 7–8 ธ.ค.)
    "KOOL_V1_ส่วน05_เอว-สะโพก_PLA-ดำ-shell_จาน1_v20_2026-12-08": (77.72, "8h 55m"),
    "KOOL_V1_ส่วน05_เอว-สะโพก_PLA-ดำ-shell_จาน2_v20_2026-12-08": (225.14, "1d 3h 27m"),
    "KOOL_V1_ส่วน05_เอว-สะโพก_PLA-ดำ-shell_จาน3_v20_2026-12-08": (197.56, "21h 33m"),
}
SRC_ALIAS = {f"KOOL_V1_s02-03_plate{n}_PETG-CF": f"KOOL_V1_จาน{n}_PETG-CF_v20_2026-12-08" for n in (2, 3, 4, 5)}
SRC_ALIAS["TEST_คานทดสอบแขวน_PAHT-CF"] = "KOOL_V1_คานทดสอบแขวน_PAHT-CF_v20_2026-12-08"
NOTE = {
    12: "PAHT-CF อบแล้ว · โปรไฟล์ pahtcf_beam (ผนัง 6 · 60%) · ระบายอากาศ (ข้อ 6b) · พิมพ์เสร็จแขวน 70 กก. 24 ชม.",
    2: "PETG-CF · คอบนกลับหัว + ฐานคอตั้ง (หน้าฝืดอยู่บน)",
    3: "PETG-CF · ตรวจว่าท่อ Al ⌀40 มีแล้วก่อนพิมพ์",
    4: "วัด OD ท่อคาร์บอนก่อน · ชิ้นแตะเตียง 0 มม.² (ข้อมือซีกล่าง · ต้นแขนหน้า) → tree support",
    5: "จุดยึดเอวใหม่ v19 · ปลอกมือจับวางตั้ง",
    6: "ชิ้นใหญ่ · ต้องเข้ากับโมดูลแบต",
    7: "ชิ้นใหญ่สุด · ส่วนโค้งไหล่อกบนหลังเป็นชิ้นแยก (ติดกาว)",
    11: "รอวัดความหนาจอ JC3248W535C (ยังไม่มา)",
}


def hours(s):
    d = re.search(r"(\d+)d", s); h = re.search(r"(\d+)h", s); m = re.search(r"(\d+)m", s)
    return round((int(d.group(1)) if d else 0) * 24 + (int(h.group(1)) if h else 0) + (int(m.group(1)) if m else 0) / 60, 1)


def main(res, dst):
    R = json.load(open(os.path.join(DOC, "print-registry.json")))
    sl = dict((k, (g, t)) for k, (g, t) in KNOWN.items())
    if os.path.exists(res):
        for line in open(res, encoding="utf-8"):
            p = line.strip().split("|")
            if len(p) == 4 and p[2].strip():
                k = os.path.basename(p[0])[:-4]
                sl[SRC_ALIAS.get(k, k)] = (float(p[2]), p[3].strip())
    secs = {}
    for r in R:
        secs.setdefault(r["sec"], dict(order=r["order"], name=r["sec_name"], risk=r["risk"], gate=r["gate"]))
    plates = {}
    for r in R:
        if not r.get("plate_no"):
            continue
        p = plates.setdefault(r["plate"], dict(no=r["plate_no"], file=r["plate"], src=r["plate_src"], ids=[], mats=[], secs=[], prof=""))
        p["ids"].append(r["id"])
        if r["mat"] not in p["mats"]:
            p["mats"].append(r["mat"])
        if r["sec"] not in p["secs"]:
            p["secs"].append(r["sec"])
    for p in plates.values():
        k = os.path.splitext(p["src"])[0]
        g, t = sl.get(k, (None, None))
        p["g"] = round(g) if g else None
        p["h"] = hours(t) if t else None
        f = p["file"]
        p["prof"] = ("pahtcf_beam" if "PAHT" in f else "petgcf_joint" if "joint" in f else "petgcf_struct" if "PETG" in f
                     else "pla_black" if "PLA-ดำ" in f else "pla_shell")
        p["note"] = NOTE.get(p["secs"][0], "")
        hold = [r["status"] for r in R if r["plate"] == p["file"] and r["status"].startswith("รอ")]
        p["hold"] = hold[0] if hold else ""
    pl = sorted(plates.values(), key=lambda p: p["no"])
    imgs = [dict(f="overview.jpg", cap="ภาพรวม: ระบายสีตามส่วน (เทาเข้ม = พิมพ์แล้ว)")]
    for s in sorted(secs, key=lambda s: secs[s]["order"]):
        if any(r["sec"] == s and r.get("pos") for r in R):
            imgs.append(dict(f=f"sec{s:02d}.jpg", cap=f"ส่วน {s} {secs[s]['name']} — หมายเลขชิ้น (ซ้าย: มองหน้า · ขวา: มองหลัง)"))
    out = dict(pieces=[{k: r[k] for k in ("id", "sec", "name", "side", "mat", "plate", "status")} for r in R],
               sections={str(k): v for k, v in secs.items()}, plates=pl, images=imgs)
    json.dump(out, open(dst, "w"), ensure_ascii=False, indent=0)
    # markdown สำหรับ repo / open source
    md = ["# KOOL V1 — ลำดับพิมพ์ v20 (8 ธ.ค. 2569)", "",
          "เรียงจากชิ้นเสี่ยงน้อย → มาก · หมายเลข = ส่วน-ลำดับ + R/L (ข้างของหุ่น) · ภาพตำแหน่ง: `print-map/` · ทะเบียนเต็ม: `print-registry.csv`", "",
          "| ลำดับ | จาน | วัสดุ | ชิ้น | กรัม* | ชม.* |", "|---|---|---|---|---|---|"]
    for p in pl:
        md.append(f"| {p['no']} | {p['file']} | {' · '.join(p['mats'])} | {', '.join(p['ids'])} | {p['g'] or '–'} | {p['h'] or '–'} |")
    md += ["", "*PrusaSlicer ประมาณ (X2D จริงเร็วกว่า)", "", "## ส่วนที่ยังไม่มีจาน (รอของ/รอผลทดสอบ)", ""]
    for s in sorted(secs, key=lambda s: secs[s]["order"]):
        rs = [r for r in R if r["sec"] == s]
        if all(r["status"].startswith("รอ") for r in rs):
            md.append(f"- ส่วน {s} {secs[s]['name']} ({len(rs)} ชิ้น): {secs[s]['gate']}")
    open(os.path.join(DOC, "print-order-v20.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(len(pl), "จาน ·", sum(1 for p in pl if p["g"]), "มีกรัม")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
