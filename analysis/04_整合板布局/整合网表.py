# -*- coding: utf-8 -*-
"""
由三块源板的焊盘网络（AD 读回）生成整合板的元件表与引脚网络表。
2026-11-13：移相器换成 11.12 新版（源数据在 源板读回_移相器11.12/）。
2026-12-16（strip-no-isolator 分支）：去掉隔离器接口 J2–J5；U3→U4 合并为 LNA_TO_PHASE，U5 输出并入 RF_OUT。40 个元件，20 个网络。
输出：整合网表.json  {parts: {ref: {...}}, pins: {ref: {pin: net}}, nets: {net: [ref.pin]}}
位号、网名映射与 布局预览.py 一致。
"""
import json, io, os, sys
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "源板读回_同门AD读回")
SRCDIR = {"filter": SRC, "amp": SRC, "phase": os.path.join(HERE, "源板读回_移相器11.12")}


def L(name):
    d = json.load(io.open(os.path.join(SRCDIR[name.split("_")[0]], name), encoding="utf-8"))
    r = d.get("result", d)
    return r.get("objects", r) if isinstance(r, dict) else r


REFMAP = {
    "filter": {"U1": "U1", "U2": "U2", "J1": "J1"},
    "lna": {"U1": "U3", "C3": "C1", "C6": "C2", "C9": "C3", "C12": "C4", "C15": "C5", "C18": "C6", "P1": "J8", "P2": "J9"},
    "pa": {"U1": "U5", "C3": "C7", "C6": "C8", "C9": "C9", "C12": "C10", "C15": "C11", "C18": "C12", "P1": "J10", "P2": "J11"},
    "phase": {"U2": "U4", "C1": "C13", "C2": "C14", "C3": "C15", "C4": "C16", "C7": "C17", "C8": "C18",
              "R1": "R1", "R2": "R2", "R3": "R3", "R4": "R4", "R5": "R5", "R6": "R6",
              "J5": "J7", "J6": "J12", "J9": "J13", "J7": "J14", "J8": "J15"},
}
SRCFILE = {"filter": "filter", "lna": "amp", "pa": "amp", "phase": "phase"}
NETMAP = {
    "filter": {"NetJ1_5": "RF_IN", "NetU1_3": "BPF_MID", "NetJ2_5": "BPF_TO_LNA", "GND": "GND"},
    "lna": {"RFIN": "BPF_TO_LNA", "RFOUT": "LNA_TO_PHASE", "VD": "LNA_VD", "VG": "LNA_VG", "GND": "GND"},
    "pa": {"RFIN": "PHASE_TO_PA", "RFOUT": "RF_OUT", "VD": "PA_VD", "VG": "PA_VG", "GND": "GND"},
    "phase": {"RF_IN": "LNA_TO_PHASE", "RF_OUT": "PHASE_TO_PA", "GND": "GND",
              "VCC_PS": "PS_VCC", "VEE_PS": "PS_VEE", "P3V3_IN": "PS_P3V3_IN", "N5V_IN": "PS_N5V_IN",
              "D5": "PS_D5", "D6": "PS_D6", "D5_IN": "PS_D5_IN", "D6_IN": "PS_D6_IN", "SER_OUT": "PS_SER_OUT"},
}
LIB = "Libraries/"
# 符号、封装、值（值以源板/华秋 BOM 为准）
PARTINFO = {
    "U1": ("HT-HFCW-6600+", "Filters.SchLib", "HT-HFCW-6600", "HT-HFCW-6600+"),
    "U2": ("HT-LFCN-1282+", "Filters.SchLib", "HT-LFCN-1282", "HT-LFCN-1282+"),
    "U3": ("QPA2609TR7", "QPA2609TR7.SchLib", "QPA2609TR7_QOR", "QPA2609TR7"),
    "U5": ("QPA2609TR7", "QPA2609TR7.SchLib", "QPA2609TR7_QOR", "QPA2609TR7"),
    "U4": ("MAPS-010166-TR0500", "MAPS-010166-TR0500.SchLib", "QFN50P400X400X100-25N-D", "MAPS-010166-TR0500"),
}
for r, v, fp in (("C1", "10nF", "CAP0402_EVB"), ("C2", "1uF", "CAP0603_EVB"), ("C3", "10uF", "CAP0805_EVB"),
                 ("C4", "10nF", "CAP0402_EVB"), ("C5", "1uF", "CAP0603_EVB"), ("C6", "10uF", "CAP0805_EVB"),
                 ("C7", "10nF", "CAP0402_EVB"), ("C8", "1uF", "CAP0603_EVB"), ("C9", "10uF", "CAP0805_EVB"),
                 ("C10", "10nF", "CAP0402_EVB"), ("C11", "1uF", "CAP0603_EVB"), ("C12", "10uF", "CAP0805_EVB"),
                 ("C13", "100nF", "1608[0603]"), ("C14", "100nF", "1608[0603]"),
                 ("C15", "1uF", "CAP 0603_1608"), ("C16", "1uF", "CAP 0603_1608"),
                 ("C17", "1uF", "CAP 0603_1608"), ("C18", "1uF", "CAP 0603_1608")):
    PARTINFO[r] = ("Cap", "Integrated_RF.SchLib", fp, v)
# 新版移相器：R1/R2 为 D5/D6 的 10 kΩ 下拉；R3/R4 为 SMA 输入到 D5/D6 的 0 Ω；R5/R6 为 +3.3 V/−5 V 输入的 0 Ω
for r in ("R1", "R2"):
    PARTINFO[r] = ("Res2", "Integrated_RF.SchLib", "RES 0603_1608", "10k")
for r in ("R3", "R4", "R5", "R6"):
    PARTINFO[r] = ("Res2", "Integrated_RF.SchLib", "RES 0603_1608", "0R")
for r in ("J1", "J6", "J14", "J15"):
    PARTINFO[r] = ("132134", "SMA_132134.SchLib", "SMA-TH_132134_PAD1.9", "Amphenol 132134")
for r, v in (("J8", "LNA_VD"), ("J9", "LNA_VG"), ("J10", "PA_VD"), ("J11", "PA_VG")):
    PARTINFO[r] = ("Header 2", "Integrated_RF.SchLib", "HDR1X2", v)
PARTINFO["J7"] = ("Header 10X2", "Integrated_RF.SchLib", "HDR2X10", "PHASE_CTRL")
PARTINFO["J12"] = ("SOLDER_WIRE_2", "Integrated_RF.SchLib", "SOLDER_IN_2P254_H100_D200", "+3.3V_IN")
PARTINFO["J13"] = ("SOLDER_WIRE_2", "Integrated_RF.SchLib", "SOLDER_IN_2P254_H100_D200", "-5V_IN")

pins = {}
for b, rm in REFMAP.items():
    for p in L(SRCFILE[b] + "_geom_pads.json"):
        c = p["Component"]
        if c not in rm:
            continue
        ref = rm[c]
        net = NETMAP[b].get(p["Net"], p["Net"]) if p["Net"] else ""
        pins.setdefault(ref, {})
        prev = pins[ref].get(p["Name"])
        if prev is not None and prev != net:
            print("警告：同名焊盘网络不一致", ref, p["Name"], prev, net)
        pins[ref][p["Name"]] = net

# 主链 SMA（J1 已由滤波器块给出）。条状支线版去掉隔离器接口 J2–J5，U5 输出直接到 J6
for ref, net in (("J6", "RF_OUT"),):
    pins[ref] = {"1": "GND", "2": "GND", "3": "GND", "4": "GND", "5": net}

nets = {}
for ref, pm in pins.items():
    for pin, net in pm.items():
        nets.setdefault(net or "(无网络)", []).append(f"{ref}.{pin}")

missing = sorted(set(PARTINFO) - set(pins)); extra = sorted(set(pins) - set(PARTINFO))
out = dict(parts={r: dict(lib_reference=s, library=LIB + l, footprint=f, value=v) for r, (s, l, f, v) in PARTINFO.items()},
           pins=pins, nets={k: sorted(v) for k, v in sorted(nets.items())})
json.dump(out, io.open(os.path.join(HERE, "整合网表.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("元件", len(PARTINFO), "有焊盘", len(pins), "缺", missing, "多", extra)
for k, v in sorted(nets.items()):
    print(f"{k:14s} {len(v):3d}  {' '.join(sorted(v)) if k != 'GND' else '(略)'}")
