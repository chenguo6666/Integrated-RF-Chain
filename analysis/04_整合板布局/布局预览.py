# -*- coding: utf-8 -*-
"""
整合板布局预览（离线计算，不改 AD）。

做法：三块测试板的几何（AD 读回，见 源板读回_同门AD读回/ 与 源板读回_移相器11.12/）按块平移/旋转到整合板坐标；
块间用统一标准线（0.442 mm，两侧地间隙 1.6 mm，屏蔽孔两排 ±2.18 mm、间距 0.55 mm）连接；
空地补 1.5 mm 网格缝合孔。最后做跨块间距、SMA 工具空间检查，并出图。
2026-11-13：移相器块换成同门 11.12 新版（只留 D5/D6 两位控制；芯片两侧地间隙改为渐变）。

单位 mm，整合板原点在左下角。源板数据单位 mil。
"""
import json, io, math, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "源板读回_同门AD读回")
SRC_PHASE = os.path.join(HERE, "源板读回_移相器11.12")   # 移相器 11.12 新版（本机 AD 读回）
SRCDIR = {"filter": SRC, "amp": SRC, "phase": SRC_PHASE}
PHASE_CORE = 6.2   # 移相器芯片两侧 ±6.2 mm：源板渐变地间隙段（±4.3 mm 渐变到全宽，再留 1.9 mm 余量，使段外连线的 1.6 mm 间距圆角不切进渐变区）；
                   # 段内用源板挖空形状和源板过孔，不加屏蔽孔
MIL = 0.0254

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

# ---------------- 布局参数 ----------------
P = dict(
    XL=6.0,        # 左侧 SMA（J1/J4/J5）中心 x
    EDGE=6.0,      # 右侧 SMA 中心到右板边
    ROW3=6.0,      # J5→J6 线 y
    D23=28.5,      # 第 2 行与第 3 行间距（受移相器块 D5/D6 SMA 限制）
    D12=24.5,      # 第 1 行与第 2 行间距（受两只 QPA 偏置列限制）
    U1_FROM_J1=8.0,   # 与滤波器测试板相同
    U3_FROM_U1=13.0,  # 滤波器块与 QPA 块紧挨
    U5_FROM_J4=8.8,   # 与 QPA 测试板 SMA→芯片 相同
    U4_FROM_U5=21.8,
    J3_FROM_U4=17.4,  # 与移相器测试板接头位置相同
    TOP_MARGIN=1.9,
)
if len(sys.argv) > 1:
    P.update(json.loads(sys.argv[1]))

XL = P["XL"]
ROW3 = P["ROW3"]; ROW2 = ROW3 + P["D23"]; ROW1 = ROW2 + P["D12"]
XU1 = XL + P["U1_FROM_J1"]; XU3 = XU1 + P["U3_FROM_U1"]
XU5 = XL + P["U5_FROM_J4"]; XU4 = XU5 + P["U4_FROM_U5"]
XR = XU4 + P["J3_FROM_U4"]
W = XR + P["EDGE"]
H = ROW1 + 18.15 + P["TOP_MARGIN"]
# AD 板框接口只收整数 mil：取 2362 × 3112 mil
W = 2362 * 0.0254; H = 3112 * 0.0254

RF_W = 0.442; GAP = 1.6; FENCE_OFF = 2.18; FENCE_PITCH = 0.55
VIA_HOLE = 0.25; VIA_PAD = 0.5


def L(name):
    d = json.load(io.open(os.path.join(SRCDIR[name.split("_")[0]], name), encoding="utf-8"))
    r = d.get("result", d)
    return r.get("objects", r) if isinstance(r, dict) else r


# ---------------- 块定义 ----------------
# origin: 源板上的参考点（mil）；target: 整合板上的位置（mm）；rot: 旋转角
BLOCKS = {
    "filter": dict(src="filter", origin=(511.811, 236.2205), target=(XU1, ROW1), rot=0,
                   refmap={"U1": "U1", "U2": "U2", "J1": "J1"}),
    "lna": dict(src="amp", origin=(5000, 5000), target=(XU3, ROW1), rot=0,
                refmap={"U1": "U3", "C3": "C1", "C6": "C2", "C9": "C3", "C12": "C4", "C15": "C5", "C18": "C6",
                        "P1": "J8", "P2": "J9"}),
    "pa": dict(src="amp", origin=(5000, 5000), target=(XU5, ROW2), rot=180,
               refmap={"U1": "U5", "C3": "C7", "C6": "C8", "C9": "C9", "C12": "C10", "C15": "C11", "C18": "C12",
                       "P1": "J10", "P2": "J11"}),
    "phase": dict(src="phase", origin=(8240, 2170.4724), target=(XU4, ROW2 - 0.75), rot=0,
                  refmap={"U2": "U4", "C1": "C13", "C2": "C14", "C3": "C15", "C4": "C16", "C7": "C17", "C8": "C18",
                          "R1": "R1", "R2": "R2", "R3": "R3", "R4": "R4", "R5": "R5", "R6": "R6",
                          "J5": "J7", "J6": "J12", "J9": "J13", "J7": "J14", "J8": "J15"}),
}


def rel(b, xm, ym):
    ox, oy = BLOCKS[b]["origin"]
    return (float(xm) - ox) * MIL, (float(ym) - oy) * MIL


def place(b, x, y):
    blk = BLOCKS[b]; tx, ty = blk["target"]
    if blk["rot"] == 180:
        x, y = -x, -y
    return tx + x, ty + y


def keep_component(b, comp):
    """块里保留哪些源元件（接头只保留属于本块接口的）。"""
    if b == "filter":
        return comp in ("U1", "U2", "J1")       # J2 及其后的线由块间连线代替
    if b in ("lna", "pa"):
        return comp not in ("J1", "J2")          # 两个测试 SMA 不搬
    if b == "phase":
        return comp not in ("J1", "J2")          # 两个板边射频接头不搬
    return True


def keep_track(b, t, x1, y1, x2, y2):
    net = t["Net"]
    if b == "filter":
        return net != "NetJ2_5"
    if b in ("lna", "pa"):
        # 宽射频线（±2.25→±8.8）由块间连线代替，只留芯片前 0.25 mm 细段
        if net in ("RFIN", "RFOUT") and abs(float(t["Width"]) * MIL - RF_W) < 0.01:
            return False
        return True
    if b == "phase":
        if net in ("RF_IN", "RF_OUT") and abs(float(t["Width"]) * MIL - RF_W) < 0.01:
            return False
        return True
    return True


def keep_via(b, x, y):
    """源板过孔只保留"核心区"，其余区域在整合板上重新打。"""
    if b == "filter":
        return -13.0 <= x <= 8.5
    if b in ("lna", "pa"):
        chip = abs(x) <= 5.0 and abs(y) <= 4.0
        column = -1.5 <= x <= 10.0 and 4.0 < abs(y) <= 19.7
        return chip or column
    if b == "phase":
        if abs(x) > 15.5 and y > -2.5:
            return False   # 板边接头区
        return -20 <= x <= 20 and -26.2 <= y <= 6.5
    return True


NETMAP = {  # 源网名 → 整合板网名
    "filter": {"NetJ1_5": "RF_IN", "NetU1_3": "BPF_MID", "NetJ2_5": "BPF_TO_LNA", "GND": "GND"},
    "lna": {"RFIN": "BPF_TO_LNA", "RFOUT": "ISO1_SEND", "VD": "LNA_VD", "VG": "LNA_VG", "GND": "GND"},
    "pa": {"RFIN": "PHASE_TO_PA", "RFOUT": "ISO2_SEND", "VD": "PA_VD", "VG": "PA_VG", "GND": "GND"},
    "phase": {"RF_IN": "ISO1_RETURN", "RF_OUT": "PHASE_TO_PA", "GND": "GND",
              "VCC_PS": "PS_VCC", "VEE_PS": "PS_VEE", "P3V3_IN": "PS_P3V3_IN", "N5V_IN": "PS_N5V_IN",
              "D5": "PS_D5", "D6": "PS_D6", "D5_IN": "PS_D5_IN", "D6_IN": "PS_D6_IN", "SER_OUT": "PS_SER_OUT"},
}

pads, tracks, vias, comps = [], [], [], []
for b, blk in BLOCKS.items():
    s = blk["src"]
    for c in L(s + "_geom_components.json"):
        if not keep_component(b, c["Designator"]):
            continue
        x, y = place(b, *rel(b, c["X"], c["Y"]))
        comps.append(dict(block=b, src=c["Designator"], ref=blk["refmap"].get(c["Designator"], "?" + c["Designator"]),
                          x=x, y=y, rot=(float(c["Rotation"]) + blk["rot"]) % 360, pattern=c["Pattern"]))
    for p in L(s + "_geom_pads.json"):
        if not p["Component"] or not keep_component(b, p["Component"]):
            continue
        x, y = place(b, *rel(b, p["X"], p["Y"]))
        sx, sy = float(p["TopXSize"]) * MIL, float(p["TopYSize"]) * MIL
        prot = float(p.get("Rotation") or 0)
        if int(round(prot)) % 180 == 90:
            sx, sy = sy, sx
        pads.append(dict(block=b, comp=blk["refmap"].get(p["Component"], p["Component"]), name=p["Name"],
                         net=NETMAP[b].get(p["Net"], p["Net"]), x=x, y=y, sx=sx, sy=sy,
                         hole=float(p["HoleSize"]) * MIL, layer=p["Layer"]))
    for t in L(s + "_geom_tracks.json"):
        if t["Layer"] not in ("TopLayer", "BottomLayer"):
            continue
        x1, y1 = rel(b, t["X1"], t["Y1"]); x2, y2 = rel(b, t["X2"], t["Y2"])
        if not keep_track(b, t, x1, y1, x2, y2):
            continue
        X1, Y1 = place(b, x1, y1); X2, Y2 = place(b, x2, y2)
        tracks.append(dict(block=b, net=NETMAP[b].get(t["Net"], t["Net"]), layer=t["Layer"],
                           x1=X1, y1=Y1, x2=X2, y2=Y2, w=float(t["Width"]) * MIL))
    for v in L(s + "_geom_vias.json"):
        x, y = rel(b, v["X"], v["Y"])
        if keep_via(b, x, y):
            X, Y = place(b, x, y)
            vias.append(dict(block=b, x=X, y=Y, kind="源板", net=NETMAP[b].get(v["Net"], v["Net"])))

# ---------------- 主链 SMA 与块间连线 ----------------
SMA_DEF = [("J1", XL, ROW1, "RF_IN"), ("J2", XR, ROW1, "ISO1_SEND"),
           ("J3", XR, ROW2, "ISO1_RETURN"), ("J4", XL, ROW2, "ISO2_SEND"),
           ("J5", XL, ROW3, "RF_OUT"), ("J6", XR, ROW3, "RF_OUT")]
for ref, x, y, net in SMA_DEF:
    if ref == "J1":
        continue  # J1 随滤波器块搬入，几何与测试板相同
    comps.append(dict(block="sma", src="", ref=ref, x=x, y=y, rot=0, pattern="SMA-TH_132134_PAD1.9"))
    pads.append(dict(block="sma", comp=ref, name="5", net=net, x=x, y=y, sx=1.9, sy=1.9, hole=1.5, layer="MultiLayer"))
    for i, (dx, dy) in enumerate([(-2.54, 2.54), (2.54, 2.54), (2.54, -2.54), (-2.54, -2.54)]):
        pads.append(dict(block="sma", comp=ref, name=str(i + 1), net="GND", x=x + dx, y=y + dy, sx=2.5, sy=2.5,
                         hole=1.7, layer="MultiLayer"))

# 源板过孔压到其他块焊盘（SMA 支脚）或净距不足 0.1 mm 的，删去。
# 11-07 版是建板后人工删的 4 个；11-13 起由脚本判定（新版移相器为 5 个：J3 支脚旁 2 个、J6 支脚处 3 个）
def _pad_r(p):
    return math.hypot(p["sx"], p["sy"]) / 2 if p["sx"] != p["sy"] else p["sx"] / 2
DROPPED_SRC_VIAS = [v for v in vias if v["kind"] == "源板" and any(
    p["block"] != v["block"] and math.hypot(p["x"] - v["x"], p["y"] - v["y"]) - _pad_r(p) - VIA_PAD / 2 < 0.1 for p in pads)]
vias = [v for v in vias if v not in DROPPED_SRC_VIAS]

# 块间连线：(网名, x 起, x 止, y)；QPA 芯片 ±5 mm 内为测试板核心区（1 mm 地间隙）
RF_LINKS = [
    ("BPF_TO_LNA", XU1 + 6.815, XU3 - 2.25, ROW1),
    ("ISO1_SEND", XU3 + 2.25, XR, ROW1),
    ("ISO1_RETURN", XU4 + 2.675, XR, ROW2),
    ("PHASE_TO_PA", XU5 + 2.25, XU4 - 2.675, ROW2),
    ("ISO2_SEND", XL, XU5 - 2.25, ROW2),
    ("RF_OUT", XL, XR, ROW3),
]
QPA_CORE = [(XU3, ROW1), (XU5, ROW2)]   # QPA 芯片 ±5 mm 核心区：块间线在此断开，便于按房间设 1 mm 间隙规则
# 移相器芯片 ±PHASE_CORE 处同样断开：段内按房间设 0.254 mm 铺铜间距，地间隙形状由源板挖空决定
CUT_PTS = [(cx + d, cy) for cx, cy in QPA_CORE for d in (-5.0, 5.0)] + [(XU4 + d, ROW2) for d in (-PHASE_CORE, PHASE_CORE)]
for net, xa, xb, y in RF_LINKS:
    cuts = sorted({xa, xb} | {cx for cx, cy in CUT_PTS if abs(cy - y) < 1e-6 and min(xa, xb) < cx < max(xa, xb)})
    for a, b in zip(cuts[:-1], cuts[1:]):
        tracks.append(dict(block="link", net=net, layer="TopLayer", x1=a, y1=y, x2=b, y2=y, w=RF_W))

# 地间隙带（顶层地铜在此挖开）
GAP_BANDS = []   # (x0, x1, y, 半宽)
def add_band(x0, x1, y, gap):
    GAP_BANDS.append((min(x0, x1), max(x0, x1), y, RF_W / 2 + gap))
# 第 1 行：滤波器段（测试板 1.6 mm）、QPA 核心 ±5（1 mm）、其余 1.6
add_band(XL, XU3 - 5.0, ROW1, GAP); add_band(XU3 - 5.0, XU3 + 5.0, ROW1, 1.0); add_band(XU3 + 5.0, XR, ROW1, GAP)
add_band(XL, XU5 - 5.0, ROW2, GAP); add_band(XU5 - 5.0, XU5 + 5.0, ROW2, 1.0); add_band(XU5 + 5.0, XU4 - PHASE_CORE, ROW2, GAP)
# 移相器芯片 ±PHASE_CORE：源板渐变段（半宽由 0.82 渐变到 1.821 mm），按最大半宽记入，但半宽略加 1 µm 以免在此补屏蔽孔
GAP_BANDS.append((XU4 - PHASE_CORE, XU4 + PHASE_CORE, ROW2, RF_W / 2 + GAP + 0.001))
add_band(XU4 + PHASE_CORE, XR, ROW2, GAP)
add_band(XL, XR, ROW3, GAP)
# 移相器源板过孔压进块间连线的 1.6 mm 地间隙（含开窗）的删去：这些是新版移相器板两端板边接头收窄处的过孔，
# 整合板上那里是标准连线，它们或只连底层（天线孔），或与开窗形成阻焊细条。共 10 个（11-13 DRC 发现）
DROPPED_GAP_VIAS = [v for v in vias if v["kind"] == "源板" and v["block"] == "phase" and abs(v["x"] - XU4) > PHASE_CORE
                    and abs(v["y"] - ROW2) - VIA_PAD / 2 < RF_W / 2 + GAP]
vias = [v for v in vias if v not in DROPPED_GAP_VIAS]
DROPPED_SRC_VIAS += DROPPED_GAP_VIAS


def in_band(x, y, extra=0.0):
    for x0, x1, yy, hw in GAP_BANDS:
        if x0 - extra <= x <= x1 + extra and abs(y - yy) <= hw + extra:
            return True
    return False


# ---------------- 几何工具 ----------------
def seg_pt(x, y, t):
    ax, ay, bx, by = t["x1"], t["y1"], t["x2"], t["y2"]
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L2))
    return math.hypot(x - ax - u * dx, y - ay - u * dy)


def pad_r(p):
    return math.hypot(p["sx"], p["sy"]) / 2 if p["sx"] != p["sy"] else p["sx"] / 2


def pad_pt(p, x, y):
    """点到焊盘边缘距离（圆焊盘按圆，其余按轴对齐矩形）。"""
    if p["sx"] == p["sy"] and p["hole"] > 0:
        return math.hypot(x - p["x"], y - p["y"]) - p["sx"] / 2
    dx = max(abs(x - p["x"]) - p["sx"] / 2, 0); dy = max(abs(y - p["y"]) - p["sy"] / 2, 0)
    return math.hypot(dx, dy)


def pad_seg(p, t, n=60):
    return min(pad_pt(p, t["x1"] + (t["x2"] - t["x1"]) * k / n, t["y1"] + (t["y2"] - t["y1"]) * k / n) for k in range(n + 1))


def clear_pt(x, y, r_need, skip_gnd=True, layers=("TopLayer", "BottomLayer")):
    """点到所有非地铜的最小净距 ≥ r_need 时返回 True。"""
    for p in pads:
        if skip_gnd and p["net"] == "GND":
            # 地焊盘也不能压：用较小净距
            if math.hypot(x - p["x"], y - p["y"]) < pad_r(p) + 0.35:
                return False
            continue
        if math.hypot(x - p["x"], y - p["y"]) < pad_r(p) + r_need:
            return False
    for t in tracks:
        if t["net"] == "GND" or t["layer"] not in layers:
            continue
        if seg_pt(x, y, t) < t["w"] / 2 + r_need:
            return False
    return True


# ---------------- 屏蔽孔与缝合孔 ----------------
def too_close_via(x, y, d=0.8):
    return any(math.hypot(x - v["x"], y - v["y"]) < d for v in vias)

new_fence = 0
for x0, x1, y, hw in GAP_BANDS:
    if abs(hw - (RF_W / 2 + GAP)) > 1e-6:
        continue  # QPA 核心区用测试板原孔
    n = int((x1 - x0) / FENCE_PITCH)
    for i in range(n + 1):
        x = x0 + i * FENCE_PITCH
        for yy in (y + FENCE_OFF, y - FENCE_OFF):
            if not (0.6 < x < W - 0.6):
                continue
            if too_close_via(x, yy, 0.5):
                continue
            if not clear_pt(x, yy, 0.35):
                continue
            vias.append(dict(block="link", x=x, y=yy, kind="屏蔽孔")); new_fence += 1

MH = [("MH1", 3.0, 22.0), ("MH2", W - 3.0, 18.0), ("MH3", 3.0, H - 3.0), ("MH4", W - 3.0, H - 3.0)]
new_stitch = 0
gx = 0.9
while gx < W - 0.6:
    gy = 0.9
    while gy < H - 0.6:
        if not in_band(gx, gy, 0.45) and not too_close_via(gx, gy, 1.0) and clear_pt(gx, gy, 0.45)                 and all(math.hypot(gx - mx, gy - my) > 2.2 + 0.25 + 0.4 for _, mx, my in MH):
            vias.append(dict(block="grid", x=gx, y=gy, kind="缝合孔")); new_stitch += 1
        gy += 1.5
    gx += 1.5
# 11-07 建板后人工删去的 7 个网格缝合孔（6 个只连一侧的天线孔，1 个离 J8 偏置焊盘太近），在此同样去掉，使施工数据与板一致
MANUAL_DROP = [(0.9, 57.9), (0.9, 59.4), (2.4, 57.9), (2.4, 59.4), (3.9, 59.4), (33.9, 77.4), (54.9, 57.9)]
_n0 = len(vias)
vias = [v for v in vias if not (v["kind"] == "缝合孔" and any(abs(v["x"] - a) < 1e-6 and abs(v["y"] - b) < 1e-6 for a, b in MANUAL_DROP))]
new_stitch -= _n0 - len(vias)


# ---------------- 检查 ----------------
report = []
def comp_pads(ref):
    return [p for p in pads if p["comp"] == ref]

# 1) 跨块非地铜净距
items = []
for p in pads:
    items.append(("pad", p["block"], p["comp"] + "." + p["name"], p["net"], p))
for t in tracks:
    items.append(("trk", t["block"], t["net"], t["net"], t))
worst = []
for i in range(len(items)):
    for j in range(i + 1, len(items)):
        a, b = items[i], items[j]
        if a[1] == b[1] or a[3] == b[3]:
            continue
        A, B = a[4], b[4]
        if a[0] == "pad" and b[0] == "pad":
            if A["layer"] not in ("MultiLayer",) and B["layer"] not in ("MultiLayer",) and A["layer"] != B["layer"]:
                continue
            d = math.hypot(A["x"] - B["x"], A["y"] - B["y"]) - pad_r(A) - pad_r(B)
        elif a[0] == "pad" or b[0] == "pad":
            p, t = (A, B) if a[0] == "pad" else (B, A)
            if p["layer"] != "MultiLayer" and p["layer"] != t["layer"]:
                continue
            d = pad_seg(p, t) - t["w"] / 2
        else:
            if A["layer"] != B["layer"]:
                continue
            d = min(seg_pt(A["x1"], A["y1"], B), seg_pt(A["x2"], A["y2"], B),
                    seg_pt(B["x1"], B["y1"], A), seg_pt(B["x2"], B["y2"], A)) - A["w"] / 2 - B["w"] / 2
        worst.append((d, a[2], a[1], b[2], b[1]))
worst.sort()
report.append("跨块异网铜最小净距（mm，按焊盘外接圆粗估，前 6）：")
for d, an, ab, bn, bb in worst[:6]:
    report.append(f"  {d:6.2f}  {ab}:{an}  ↔  {bb}:{bn}")

# 2) SMA 工具空间：中心 r=5 mm 圆内不许有其他元件焊盘
TOOL_R = 5.0
smas = [c for c in comps if c["pattern"].startswith("SMA")]
report.append("SMA 工具空间（r=5 mm 圆内的其他元件焊盘；距中心最近者）：")
for s in smas:
    near = [(math.hypot(p["x"] - s["x"], p["y"] - s["y"]) - pad_r(p), p["comp"] + "." + p["name"])
            for p in pads if p["comp"] != s["ref"]]
    near.sort()
    flag = "  ⚠" if near[0][0] < TOOL_R else ""
    report.append(f"  {s['ref']:4s} ({s['x']:.2f},{s['y']:.2f})  最近 {near[0][1]} 边缘 {near[0][0]:.2f} mm{flag}")

# 3) 安装孔
report.append("安装孔（Ø2.2 孔 / Ø4.4 地环）到最近非地铜：")
for n, x, y in MH:
    dmin = min([math.hypot(x - p["x"], y - p["y"]) - pad_r(p) for p in pads if p["net"] != "GND"] +
               [seg_pt(x, y, t) - t["w"] / 2 for t in tracks if t["net"] != "GND"]) - 2.2
    dg = min(math.hypot(x - p["x"], y - p["y"]) - pad_r(p) for p in pads) - 2.2
    report.append(f"  {n} ({x:.1f},{y:.1f})  非地铜净距 {dmin:.2f}，任意焊盘净距 {dg:.2f}")

# 4) 板外
out = [c["ref"] for c in comps if not (0 < c["x"] < W and 0 < c["y"] < H)]
outp = [p["comp"] for p in pads if not (pad_r(p) < p["x"] < W - pad_r(p) and pad_r(p) < p["y"] < H - pad_r(p))]
report.append(f"超出板框的元件: {out or '无'}；焊盘: {sorted(set(outp)) or '无'}")

# 5) 射频线长度
report.append("主链射频线（块间标准线）长度：")
tot = 0
for net, xa, xb, y in RF_LINKS:
    report.append(f"  {net:12s} {abs(xb - xa):6.2f} mm"); tot += abs(xb - xa)
report.append(f"  合计 {tot:.1f} mm（另：J1→U1 8.0 mm 与滤波器测试板相同）")

summary = dict(params=P, board_mm=[round(W, 3), round(H, 3)], rows=dict(ROW1=ROW1, ROW2=ROW2, ROW3=ROW3),
               chips=dict(U1=[XU1, ROW1], U3=[XU3, ROW1], U5=[XU5, ROW2], U4=[XU4, ROW2 - 0.75]),
               via_counts=dict(源板=sum(v["kind"] == "源板" for v in vias), 屏蔽孔=new_fence, 缝合孔=new_stitch),
               components=[dict(ref=c["ref"], block=c["block"], src=c["src"], x=round(c["x"], 4), y=round(c["y"], 4),
                                rot=c["rot"], pattern=c["pattern"]) for c in sorted(comps, key=lambda c: c["ref"])],
               mounting_holes=MH, rf_links=RF_LINKS)
json.dump(summary, io.open(os.path.join(HERE, "布局坐标.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(dict(comps=comps, pads=pads, tracks=tracks, vias=vias, gap_bands=GAP_BANDS, mh=MH,
               blocks={k: dict(origin=v["origin"], target=v["target"], rot=v["rot"]) for k, v in BLOCKS.items()},
               qpa_core=QPA_CORE, phase_core=PHASE_CORE, board_mm=[W, H]),
          io.open(os.path.join(HERE, "布局几何.json"), "w", encoding="utf-8"), ensure_ascii=False)

print(f"板框 {W:.2f} × {H:.2f} mm；行 y = {ROW1:.2f} / {ROW2:.2f} / {ROW3:.2f}")
print(f"芯片 U1 {XU1:.2f}  U3 {XU3:.2f}  U5 {XU5:.2f}  U4 {XU4:.2f}；右侧 SMA x = {XR:.2f}")
print("过孔：", summary["via_counts"])
print("删去的源板过孔（压 SMA 支脚，或压进连线地间隙）：", [(v["block"], round(v["x"], 3), round(v["y"], 3)) for v in DROPPED_SRC_VIAS])
print("\n".join(report))

# ---------------- 出图 ----------------
NET_COLOR = {"GND": "#3f7f5f"}
def ncol(net):
    if net in ("GND",):
        return "#4e9a73"
    if net in ("RF_IN", "BPF_MID", "BPF_TO_LNA", "ISO1_SEND", "ISO1_RETURN", "PHASE_TO_PA", "ISO2_SEND", "RF_OUT"):
        return "#e0b040"
    return "#7cc4f0"

fig, ax = plt.subplots(figsize=(W / 6.2, H / 6.2), dpi=130)
ax.add_patch(Rectangle((0, 0), W, H, fc="#2f6656", ec="#111", lw=1.5, zorder=0))
for x0, x1, y, hw in GAP_BANDS:
    ax.add_patch(Rectangle((x0, y - hw), x1 - x0, 2 * hw, fc="#173a33", ec="none", zorder=1))
# 工具空间
for s in smas:
    ax.add_patch(Circle((s["x"], s["y"]), TOOL_R, fc="none", ec="#ffffff", ls=(0, (3, 3)), lw=0.6, alpha=0.6, zorder=6))
for t in tracks:
    bottom = t["layer"] == "BottomLayer"
    ax.plot([t["x1"], t["x2"]], [t["y1"], t["y2"]], color=("#c88ef0" if bottom else ncol(t["net"])),
            lw=max(t["w"] * 72 / 6.2 * 1.0, 0.6), solid_capstyle="round", zorder=3 if bottom else 4,
            ls=(0, (2, 1)) if bottom else "-")
for v in vias:
    ax.add_patch(Circle((v["x"], v["y"]), VIA_PAD / 2, fc="#9fc9b5", ec="none", zorder=2))
    ax.add_patch(Circle((v["x"], v["y"]), VIA_HOLE / 2, fc="#16302a", ec="none", zorder=2))
for p in pads:
    c = ncol(p["net"])
    if p["sx"] == p["sy"] and p["hole"] > 0:
        ax.add_patch(Circle((p["x"], p["y"]), p["sx"] / 2, fc=c, ec="#111", lw=0.3, zorder=5))
        ax.add_patch(Circle((p["x"], p["y"]), p["hole"] / 2, fc="#111", zorder=5))
    else:
        ax.add_patch(Rectangle((p["x"] - p["sx"] / 2, p["y"] - p["sy"] / 2), p["sx"], p["sy"], fc=c, ec="#111", lw=0.3, zorder=5))
for n, x, y in MH:
    ax.add_patch(Circle((x, y), 2.2, fc="#9fc9b5", ec="#111", lw=0.4, zorder=5))
    ax.add_patch(Circle((x, y), 1.1, fc="#0c1a17", zorder=5))
    ax.text(x, y - 3.0, n, color="w", fontsize=5, ha="center", zorder=8)

LABEL = {
    "J1": ("J1 RF_IN", -1, 4.6), "J2": ("J2 ISO1_SEND", 1, 4.6), "J3": ("J3 ISO1_RETURN", 1, 4.6),
    "J4": ("J4 ISO2_SEND", -1, 4.6), "J5": ("J5 ISO2_RETURN", -1, 4.6), "J6": ("J6 RF_OUT", 1, 4.6),
    "U1": ("U1 高通", 0, 2.6), "U2": ("U2 低通", 0, 2.6), "U3": ("U3 QPA2609\nLNA1", 0, -4.8),
    "U5": ("U5 QPA2609\nPA位置", 0, 4.0), "U4": ("U4 MAPS-010166", 0, 3.6),
    "J7": ("J7 移相控制 2×10", 0, -2.8), "J8": ("J8 LNA_VD", 0, 1.6), "J9": ("J9 LNA_VG", 0, -2.0),
    "J10": ("J10 PA_VD", 0, -2.0), "J11": ("J11 PA_VG", 0, 1.6), "J12": ("J12 +3.3V", 0, 2.0),
    "J13": ("J13 −5V", 0, 2.0), "J14": ("J14 D5 同轴", 0, -4.6), "J15": ("J15 D6 同轴", 0, -4.6),
}
for c in comps:
    if c["ref"] in LABEL:
        txt, side, dy = LABEL[c["ref"]]
        dx = {-1: 0.0, 0: 0.0, 1: 0.0}[side]
        ha = "center"
        if c["ref"] in ("J7", "J8", "J9", "J10", "J11", "J12", "J13"):
            pp = comp_pads(c["ref"]); cx = sum(p["x"] for p in pp) / len(pp)
        else:
            cx = c["x"]
        cy = c["y"] + dy
        if c["ref"] == "J7":   # 排针中心下方空处
            cy = min(p["y"] for p in comp_pads("J7")) - 1.9
        ax.text(cx + dx, cy, txt, color="#fff6d0", fontsize=5.2, ha=ha, va="center", zorder=9,
                bbox=dict(fc="#00000055", ec="none", pad=0.6))
ax.text(W / 2, ROW3 - 3.4, "J5 → J6  板内 50 Ω 直通", color="#e0b040", fontsize=5.5, ha="center", zorder=9)

ax.set_xlim(-1, W + 1); ax.set_ylim(-1, H + 1); ax.set_aspect("equal")
ax.set_xlabel("X / mm"); ax.set_ylabel("Y / mm")
ax.set_xticks(range(0, int(W) + 1, 10)); ax.set_yticks(range(0, int(H) + 1, 10))
ax.tick_params(labelsize=6)
ax.set_title(f"整合板布局预览（未建板）{W:.1f} × {H:.1f} mm\n"
             "金=射频  蓝=偏置/控制  绿=地  紫虚线=底层走线  深色带=顶层地间隙  白虚圈=SMA 工具空间 r5",
             fontsize=7)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "布局预览.png"))
print("图：", os.path.join(HERE, "布局预览.png"))
