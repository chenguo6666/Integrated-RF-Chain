# -*- coding: utf-8 -*-
"""
把 布局几何.json（mm）转成 AD 施工数据（mil）：元件放置、走线、过孔、铜区、阻焊开窗、安装孔、房间、铺铜挖空。
2026-11-13：移相器块换成 11.12 新版（源数据 源板读回_移相器11.12/）。
2026-12-16（strip-no-isolator 分支）：条状支线版，单行布局，移相器块转 180°，去掉 J2–J5。
输出到 构建数据/ 目录，每类一个 json，供 MCP 批量调用。
"""
import json, io, os, sys, math
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "构建数据"); os.makedirs(OUT, exist_ok=True)
SRC = os.path.join(HERE, "源板读回_同门AD读回")
# 源板铜区快照（同门 AD 读回的 *_live_board.json，原在其整合包 03_整合过程记录/temp/02_verification/，已拷入本目录）
SNAP = SRC
SRC_PHASE = os.path.join(HERE, "源板读回_移相器11.12")
G = json.load(io.open(os.path.join(HERE, "布局几何.json"), encoding="utf-8"))
N = json.load(io.open(os.path.join(HERE, "整合网表.json"), encoding="utf-8"))
MIL = 0.0254
# 库的绝对路径按本脚本位置推算（AD 桥接要求绝对路径）：<仓库>/analysis/04_整合板布局 → <仓库>/Altium/Integrated_PCB
LIB = os.path.normpath(os.path.join(HERE, "..", "..", "Altium", "Integrated_PCB", "Libraries", "Integrated_RF.PcbLib"))
UID = {"J1": "SCLNJVWN", "U1": "OJRNGKRZ", "U2": "NUPMVUTL", "U3": "WYZUVSNG", "J2": "WWCCTYYC", "C1": "CTGRLFNS",
       "C2": "LNJNRXVQ", "C3": "DTSEPOMB", "J9": "DHVBXRBH", "C4": "LIDRCODC", "C5": "BMASDFPG", "C6": "RTKGZSGS",
       "J8": "EOMLMSTG", "J3": "UIBZNKUA", "U4": "BPEBALVC", "U5": "TPGISSKM", "J4": "VRGUDRLK", "C7": "WMNZWLRQ",
       "C8": "MLCUDZVA", "C9": "EZNRKFAP", "J11": "TRPMIOTT", "C10": "QTRCIZGM", "C11": "PYMUYUSL", "C12": "PAOATWFK",
       "J10": "QIZODYNZ", "J5": "BSAZIKGO", "J6": "NCAWGVDA", "J7": "QWELGMKR", "R2": "GGNPDVKY", "R3": "JNNFYRHN",
       "R4": "JINUSDPF", "R5": "LVWWRJHG", "R1": "XAZLDRAU", "R6": "JPQLNJOT", "J14": "MWPZHVIK",
       "J15": "RFDYMIGG", "J12": "ASDFGHFE", "C17": "SGFTRVVD", "C15": "SMAAEXSM", "C13": "YAGANZLZ",
       "J13": "XDYPEDDD", "C18": "VSEXLJML", "C16": "SJTKJENO", "C14": "AGDDLEDG"}
# 11.12 版移相器去掉了 R7、R10、R11、TP1–TP3；R1–R6 沿用原 UniqueId（用途按新版重新分配）
m = lambda v: round(v / MIL, 4)          # mm → mil
B = G["blocks"]


def place(b, xm, ym):
    """源板 mil 坐标 → 整合板 mm"""
    ox, oy = B[b]["origin"]; tx, ty = B[b]["target"]
    x, y = (xm - ox) * MIL, (ym - oy) * MIL
    if B[b]["rot"] == 180:
        x, y = -x, -y
    return tx + x, ty + y


# 1) 元件（Comment 与原理图一致）
PORTNAME = {"J1": "RF_IN", "J6": "RF_OUT",
            "J14": "PS_D5_COAX", "J15": "PS_D6_COAX"}
pl = []
for c in G["comps"]:
    ref = c["ref"]; p = N["parts"][ref]
    assert p["footprint"] == c["pattern"] or (c["pattern"] == "SMA-TH_132134" and p["footprint"] == "SMA-TH_132134_PAD1.9"), (ref, c["pattern"], p["footprint"])
    pl.append(dict(footprint=p["footprint"], library_path=LIB, x=m(c["x"]), y=m(c["y"]), rotation=c["rot"] % 360,
                   layer="TopLayer", designator=ref, comment=("132134 " + PORTNAME[ref]) if ref in PORTNAME else p["value"], unique_id=UID[ref],
                   pad_nets={k: v for k, v in N["pins"][ref].items() if v}))
assert len(pl) == 40, len(pl)
json.dump(pl, io.open(os.path.join(OUT, "01_元件.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# 2) 走线（源板块内 + 块间线），mil
tr = [dict(x1=m(t["x1"]), y1=m(t["y1"]), x2=m(t["x2"]), y2=m(t["y2"]), width=round(t["w"] / MIL, 4),
           layer=t["layer"], net_name=t["net"], block=t["block"]) for t in G["tracks"]]
json.dump(tr, io.open(os.path.join(OUT, "02_走线.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# 3) 过孔
vi = [dict(x=m(v["x"]), y=m(v["y"]), size=19.685, hole_size=9.8425, net=v.get("net", "GND"), kind=v["kind"], block=v["block"]) for v in G["vias"]]
json.dump(vi, io.open(os.path.join(OUT, "03_过孔.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# 4) 铜区（源板自由铜区，GND）
def snap_regions(name):
    s = json.load(io.open(os.path.join(SNAP, name + "_live_board.json"), encoding="utf-8"))["snapshot"]
    return [r for r in s["pours"] if r["kind"] == "copper" and r["layer"] == "TopLayer"]

regions = []
for b, src in (("filter", "filter"), ("lna", "amp"), ("pa", "amp")):
    for r in snap_regions(src):
        xs = [p[0] for p in r["outline"]]; ys = [p[1] for p in r["outline"]]
        if src == "filter" and (max(ys) - min(ys) < 1.0):
            continue   # 滤波器板上沿间隙边的两条亚 mil 细条（0.09/0.53 mil），属铺铜边界残留，不搬
        pts = [place(b, x, y) for x, y in r["outline"]]
        regions.append(dict(layer="TopLayer", net="GND", block=b, points=[[m(x), m(y)] for x, y in pts]))
# 移相器新版：顶层 GND 自由铜区为 3 条矩形（屏蔽孔行下的铜条），取 AD 读回的外包框
PB = json.load(io.open(os.path.join(SRC_PHASE, "phase_regions_bounds.json"), encoding="utf-8"))["objects"]
for r in PB:
    if r["Layer"] == "TopLayer" and r["Kind"] == "copper" and r["Net"] == "GND":
        x0, y0, x1, y1 = (float(r[k]) for k in ("BoundsLeft", "BoundsBottom", "BoundsRight", "BoundsTop"))
        pts = [place("phase", x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        regions.append(dict(layer="TopLayer", net="GND", block="phase", points=[[m(x), m(y)] for x, y in pts]))
json.dump(regions, io.open(os.path.join(OUT, "04_铜区.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# 5) 阻焊开窗（顶层），矩形 mm
W, H = G["board_mm"]
ROWS = sorted({round(b[2], 4) for b in G["gap_bands"]})
assert len(ROWS) == 1, ROWS
ROW = ROWS[0]   # 条状版只有一条射频轴
XU1 = B["filter"]["target"][0]; XU3 = B["lna"]["target"][0]; XU5 = B["pa"]["target"][0]; XU4 = B["phase"]["target"][0]
XL = 6.0; XR = max(b[1] for b in G["gap_bands"])   # J6 中心
HB = 71.6929 * MIL          # 开窗半宽 = 0.221 + 1.6 mm（与滤波器板、移相器板一致）
op = []
def rect(x0, x1, yc, h0, h1=None, tag=""):
    h1 = h0 if h1 is None else h1
    op.append(dict(tag=tag, x1=m(min(x0, x1)), y1=m(yc - h0), x2=m(max(x0, x1)), y2=m(yc + h1)))
# 滤波器板原开窗（源 mil 矩形 → 整合板），截到块边界 U1+8.5 mm
FILTER_OPEN = [(196.8504, 164.5276, 468.5039, 307.9134), (468.5039, 226.378, 555.1181, 250.0),
               (555.1181, 164.5276, 629.9213, 307.9134), (629.9213, 216.5354, 803.1496, 255.9055),
               (803.1496, 164.5276, 984.252, 307.9134)]
fx_lim = min(XU1 + 8.5, XU3 - 5.0)   # 不进入 QPA 核心区（QPA 区射频线按 v4.2 盖绿油）
for x0, y0, x1, y1 in FILTER_OPEN:
    (ax, ay), (bx, by) = place("filter", x0, y0), place("filter", x1, y1)
    bx = min(bx, fx_lim)
    if bx > ax:
        op.append(dict(tag="滤波器板", x1=m(ax), y1=m(ay), x2=m(bx), y2=m(by)))
if XU3 - 5.0 > fx_lim:
    rect(fx_lim, XU3 - 5.0, ROW, HB, tag="块间")
# 移相器板开窗（11.12 新版）：芯片两侧为渐变形（取自新版 GTS 多边形中 |x| ≤ 4.3 mm 的一段），
# 外侧接全宽矩形（半宽 1.821 mm）；左侧截到 U3 核心区外，右侧截到 U5 核心区外（条状版，移相器块转 180°）
GTS = json.load(io.open(os.path.join(SRC_PHASE, "phase_顶层开窗_GTS.json"), encoding="utf-8"))["polygons"]
PHO = B["phase"]["origin"]
PH_POLYS = []   # (方向, 渐变段顶点 mm)
for poly in GTS:
    # GTS 多边形首尾重合；|x| ≤ 4.3 mm 的顶点在原顺序中连续：外侧下角 (±4.3, −1.071) → 芯片侧 → 外侧上角 (±4.3, 2.571)
    seq = [p for p in poly[:-1] if abs((p[0] - PHO[0]) * MIL) <= 4.3 + 1e-6]
    pts = [place("phase", x, y) for x, y in seq]
    side = 1 if pts[0][0] > XU4 else -1   # 按放到整合板后的位置判左右（块可能转 180°）
    PH_POLYS.append((side, pts))
for side, pts in PH_POLYS:
    ys = [y for x, y in pts]; y0, y1 = min(ys), max(ys)
    xclip = XU5 - 5.0 if side > 0 else XU3 + 5.0
    op.append(dict(tag="移相器板", points=[[m(x), m(y)] for x, y in pts + [(xclip, y1), (xclip, y0)]]))
rect(XU5 + 5.0, XR, ROW, HB, tag="块间")
json.dump(op, io.open(os.path.join(OUT, "05_顶层开窗.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# 6) 底层开窗：QPA 芯片核心区（v4.2 底面整面露铜，这里只开芯片 ±5 × ±4 mm）
bop = [dict(tag=n, x1=m(cx - 5), y1=m(cy - 4), x2=m(cx + 5), y2=m(cy + 4)) for n, (cx, cy) in zip(("U3", "U5"), G["qpa_core"])]
json.dump(bop, io.open(os.path.join(OUT, "06_底层开窗.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# 7) 安装孔（独立焊盘，GND）
mh = [dict(name=n, x=m(x), y=m(y)) for n, x, y in G["mh"]]
json.dump(mh, io.open(os.path.join(OUT, "07_安装孔.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# 8) QPA 核心区房间（1 mm 间隙规则用），mil 整数
rooms = [dict(name="QPA_U3_CORE" if i == 0 else "QPA_U5_CORE", comp="U3" if i == 0 else "U5",
              x1=round(m(cx - 5.0)), y1=round(m(cy - 4.0)), x2=round(m(cx + 5.0)), y2=round(m(cy + 4.0)))
         for i, (cx, cy) in enumerate(G["qpa_core"])]
# 移相器芯片两侧渐变段房间：段内射频线到铺铜按 0.254 mm（源板规则 RF_to_GND_Pour），形状由挖空决定
PC = G.get("phase_core", 6.2)
rooms.append(dict(name="PHASE_U4_CORE", comp="U4", x1=round(m(XU4 - PC - 0.05)), y1=round(m(ROW - 1.0)),
                  x2=round(m(XU4 + PC + 0.05)), y2=round(m(ROW + 1.0))))
# 移相器整块房间：块内线宽规则按源板（最细 0.19 mm）
bx0, by0 = place("phase", 7452.5979, 1141.2987); bx1, by1 = place("phase", 9027.4021, 2428.78)
rooms.append(dict(name="PHASE_BLOCK", comp="U4", x1=round(m(min(bx0, bx1))), y1=round(m(min(by0, by1))),
                  x2=round(m(max(bx0, bx1))), y2=round(m(max(by0, by1)))))
json.dump(rooms, io.open(os.path.join(OUT, "08_房间.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

# 9) 顶层铺铜挖空（移相器新版）：渐变段多边形延伸到 ±(PC+0.1) mm 的全宽矩形；芯片下方 21–24 脚处的小矩形挖空
cut = []
for side, pts in PH_POLYS:
    ys = [y for x, y in pts]; y0, y1 = min(ys), max(ys)
    xe = XU4 + side * (PC + 0.1)
    cut.append(dict(tag="渐变间隙", points=[[m(x), m(y)] for x, y in pts + [(xe, y1), (xe, y0)]]))
for r in PB:
    if r["Layer"] == "TopLayer" and r["Kind"] == "cutout" and float(r["BoundsRight"]) - float(r["BoundsLeft"]) < 200:
        (ax, ay), (bx, by) = place("phase", float(r["BoundsLeft"]), float(r["BoundsBottom"])), place("phase", float(r["BoundsRight"]), float(r["BoundsTop"]))
        ax, bx = min(ax, bx), max(ax, bx); ay, by = min(ay, by), max(ay, by)
        cut.append(dict(tag="芯片下方", points=[[m(ax), m(ay)], [m(bx), m(ay)], [m(bx), m(by)], [m(ax), m(by)]]))
json.dump(cut, io.open(os.path.join(OUT, "09_挖空.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)

import collections
print("元件", len(pl), "走线", len(tr), collections.Counter(t["layer"] for t in tr), "过孔", len(vi),
      collections.Counter(v["kind"] for v in vi), "铜区", len(regions), "顶开窗", len(op), "底开窗", len(bop), "安装孔", len(mh), "挖空", len(cut))
print("房间", rooms)
