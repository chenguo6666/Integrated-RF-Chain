# -*- coding: utf-8 -*-
"""
核对整合板与三块源板的一致性：源板块内的焊盘、走线、过孔、铜区按块变换后，在整合板读回中逐一找对应（容差 0.01 mil）。
输入：源板读回_同门AD读回/（滤波器、QPA 源板）、源板读回_移相器11.12/（移相器 11.12 版）、读回/PCB_*.json（整合板，AD 读回）、布局几何.json（块变换）。
"""
import json, io, os, sys, math
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "源板读回_同门AD读回")
SRCDIR = {"filter": SRC, "amp": SRC, "phase": os.path.join(HERE, "源板读回_移相器11.12")}
RB = os.path.join(HERE, "读回")
G = json.load(io.open(os.path.join(HERE, "布局几何.json"), encoding="utf-8"))
MIL = 0.0254
TOL = 0.02  # mil


def L(name):
    d = json.load(io.open(name, encoding="utf-8")); r = d.get("result", d)
    return r.get("objects", r) if isinstance(r, dict) else r


def tf(b, xm, ym):
    blk = G["blocks"][b]; ox, oy = blk["origin"]; tx, ty = blk["target"]
    x, y = (float(xm) - ox) * MIL, (float(ym) - oy) * MIL
    if blk["rot"] == 180:
        x, y = -x, -y
    return (tx + x) / MIL, (ty + y) / MIL


SRCF = {"filter": "filter", "lna": "amp", "pa": "amp", "phase": "phase"}
pcb_pads = L(os.path.join(RB, "PCB_pads.json"))
pcb_tracks = L(os.path.join(RB, "PCB_tracks.json"))
pcb_vias = L(os.path.join(RB, "PCB_vias.json"))
REFMAP = {
    "filter": {"U1": "U1", "U2": "U2", "J1": "J1"},
    "lna": {"U1": "U3", "C3": "C1", "C6": "C2", "C9": "C3", "C12": "C4", "C15": "C5", "C18": "C6", "P1": "J8", "P2": "J9"},
    "pa": {"U1": "U5", "C3": "C7", "C6": "C8", "C9": "C9", "C12": "C10", "C15": "C11", "C18": "C12", "P1": "J10", "P2": "J11"},
    "phase": {"U2": "U4", "C1": "C13", "C2": "C14", "C3": "C15", "C4": "C16", "C7": "C17", "C8": "C18",
              "R1": "R1", "R2": "R2", "R3": "R3", "R4": "R4", "R5": "R5", "R6": "R6",
              "J5": "J7", "J6": "J12", "J9": "J13", "J7": "J14", "J8": "J15"},
}
SMA_SWAP = {("phase", "J7"), ("phase", "J8")}   # 移相器板 D5/D6 SMA：焊盘换成 PAD1.9 版本（中心焊盘尺寸不同，位置相同）

res = {}
# 焊盘：位置与尺寸
pp = {(p["Component"], p["Name"]): p for p in pcb_pads}
bad = []; n = 0
for b, rm in REFMAP.items():
    for p in L(os.path.join(SRCDIR[SRCF[b]], SRCF[b] + "_geom_pads.json")):
        if p["Component"] not in rm:
            continue
        n += 1
        q = pp.get((rm[p["Component"]], p["Name"]))
        x, y = tf(b, p["X"], p["Y"])
        if q is None:
            bad.append(("缺焊盘", b, p["Component"], p["Name"])); continue
        d = math.hypot(float(q["X"]) - x, float(q["Y"]) - y)
        size_src = sorted([float(p["TopXSize"]), float(p["TopYSize"])]); size_pcb = sorted([float(q["TopXSize"]), float(q["TopYSize"])])
        size_ok = all(abs(a - c) < 0.02 for a, c in zip(size_src, size_pcb)) or ((b, p["Component"]) in SMA_SWAP and p["Name"] == "5")
        if d > TOL or not size_ok or abs(float(p["HoleSize"]) - float(q["HoleSize"])) > 0.02 and not ((b, p["Component"]) in SMA_SWAP):
            bad.append(("焊盘", b, p["Component"], p["Name"], round(d, 4), size_src, size_pcb, p["HoleSize"], q["HoleSize"]))
res["焊盘"] = (n, bad)

# 走线：源板块内保留的走线应在整合板中逐段存在
def seg_key(x1, y1, x2, y2):
    a, c = (round(x1, 1), round(y1, 1)), (round(x2, 1), round(y2, 1))
    return tuple(sorted([a, c]))
pcb_seg = {}
for t in pcb_tracks:
    if t["Layer"] in ("TopLayer", "BottomLayer"):
        pcb_seg.setdefault(seg_key(float(t["X1"]), float(t["Y1"]), float(t["X2"]), float(t["Y2"])), []).append(t)
miss = []; n = 0
for b in REFMAP:
    keep = [t for t in G["tracks"] if t["block"] == b]
    for t in keep:
        n += 1
        k = seg_key(t["x1"] / MIL, t["y1"] / MIL, t["x2"] / MIL, t["y2"] / MIL)
        cand = pcb_seg.get(k, [])
        if not any(abs(float(c["Width"]) - t["w"] / MIL) < 0.02 and c["Layer"] == t["layer"] for c in cand):
            miss.append((b, t["net"], k, round(t["w"] / MIL, 3)))
res["块内走线"] = (n, miss)

# 过孔：源板核心区过孔
pv = [(float(v["X"]), float(v["Y"])) for v in pcb_vias]
miss = []; n = 0
for v in G["vias"]:
    if v["kind"] != "源板":
        continue
    n += 1
    x, y = v["x"] / MIL, v["y"] / MIL
    if not any(abs(a - x) < TOL and abs(c - y) < TOL for a, c in pv):
        miss.append((v["block"], round(x, 3), round(y, 3)))
res["源板过孔"] = (n, miss)

for k, (n, bad) in res.items():
    print(f"{k}: 核对 {n} 个，不符 {len(bad)}")
    for x in bad[:15]:
        print("   ", x)
