# -*- coding: utf-8 -*-
"""
按 放置参数.json 与符号引脚数据生成原理图连线：
- 射频网络：引脚之间直连导线（同一水平线）；
- GND：引脚向外引 100~200 mil 短线，接 GND 电源符号；
- 其他网络：引脚向外引 200 mil 短线，端点放网络标签；
- 无网络的引脚：不连线，端点放 No ERC 标记。
引脚端点 = 根部 + 长度×方向（已用 AD 读回的 198 个端点核对）。
输出 连线参数.json：wires / power / labels，以及 计算端点.json 供核对。
"""
import json, io, os, sys, math
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
NET = json.load(io.open(os.path.join(HERE, "..", "整合网表.json"), encoding="utf-8"))
PL = json.load(io.open(os.path.join(HERE, "放置参数.json"), encoding="utf-8"))

# 符号引脚：designator -> (root_x, root_y, orientation, length)；来自 lib_get_pin_list / lib_get_component_details
SYM = {
    "132134": {"1": (-100, 300, 3, 200), "2": (100, 300, 3, 200), "3": (100, -300, 1, 200), "4": (-100, -300, 1, 200), "5": (300, 0, 2, 200)},
    "HT-HFCW-6600+": {"1": (200, 0, 2, 200), "2": (200, -100, 2, 200), "4": (200, -200, 2, 200), "5": (200, -300, 2, 200), "6": (200, -400, 2, 200), "3": (1300, 0, 0, 200)},
    "HT-LFCN-1282+": {"1": (200, 0, 2, 200), "2": (200, -100, 2, 200), "4": (200, -200, 2, 200), "3": (1300, 0, 0, 200)},
    "QPA2609TR7": {**{str(i + 1): (300, -100 * i, 2, 300) for i in range(8)},
                   **{str(9 + i): (2100, -800 + 100 * i, 0, 300) for i in range(9)}},
    "MAPS-010166-TR0500": {"1": (200, 0, 2, 200), "2": (200, -100, 2, 200), "3": (200, -200, 2, 200), "4": (200, -300, 2, 200),
                           "5": (200, -400, 2, 200), "6": (200, -500, 2, 200),
                           **{str(7 + i): (400 + 100 * i, -1000, 3, 200) for i in range(6)},
                           "18": (1200, 0, 0, 200), "17": (1200, -100, 0, 200), "16": (1200, -200, 0, 200), "15": (1200, -300, 0, 200),
                           "14": (1200, -400, 0, 200), "13": (1200, -500, 0, 200),
                           "25": (400, 800, 1, 200), "24": (500, 800, 1, 200), "23": (600, 800, 1, 200), "22": (700, 800, 1, 200),
                           "21": (800, 800, 1, 200), "20": (900, 800, 1, 200), "19": (1000, 800, 1, 200)},
    "Cap": {"1": (0, -100, 2, 100), "2": (100, -100, 0, 100)},
    "Res2": {"2": (200, -100, 0, 100), "1": (0, -100, 2, 100)},
    "Header 2": {"1": (0, -100, 2, 200), "2": (0, -200, 2, 200)},
    "Header 10X2": {str(n): ((0 if n % 2 else 400), -100 * ((n + 1) // 2), (2 if n % 2 else 0), 200) for n in range(1, 21)},
    "TestPoint": {"1": (0, 0, 3, 100)},
    "SOLDER_WIRE_2": {"1": (0, 100, 2, 100), "2": (0, 0, 2, 100)},
}
DIR = {0: (1, 0), 1: (0, 1), 2: (-1, 0), 3: (0, -1)}
INWARD = {"132134"}       # 该符号引脚画向内侧，向外引线方向取反
RF = {"RF_IN", "BPF_MID", "BPF_TO_LNA", "PHASE_TO_PA", "RF_OUT"}
# 条状支线版：LNA_TO_PHASE（U3.10 → U4.5）跨行，不画长导线，两端各引 200 mil 短线放网络标签（走下面的通用分支）


def rot(x, y, r):
    a = math.radians(r)
    return (round(x * math.cos(a) - y * math.sin(a)), round(x * math.sin(a) + y * math.cos(a)))


ends = {}
for p in PL:
    s = SYM[p["lib_reference"]]
    for pin, (rx, ry, o, ln) in s.items():
        dx, dy = DIR[o]
        ex, ey = rot(rx + ln * dx, ry + ln * dy, p["rotation"])
        ox, oy = rot(dx, dy, p["rotation"])
        if p["lib_reference"] in INWARD:
            ox, oy = -ox, -oy
        ends[(p["designator"], pin)] = (p["x"] + ex, p["y"] + ey, ox, oy, p["lib_reference"])

wires, power, labels, noerc = [], [], [], []
done = set()
# 射频网络：两端直连（同一 y）
for net in RF:
    mem = NET["nets"][net]
    assert len(mem) == 2, (net, mem)
    (a, b) = [tuple(m.split(".")) for m in mem]
    xa, ya = ends[a][:2]; xb, yb = ends[b][:2]
    if ya == yb:
        wires.append(dict(x1=xa, y1=ya, x2=xb, y2=yb))
    else:   # 折一次：先水平到中点，再竖直，再水平
        xm = (xa + xb) // 2 // 100 * 100
        wires += [dict(x1=xa, y1=ya, x2=xm, y2=ya), dict(x1=xm, y1=ya, x2=xm, y2=yb), dict(x1=xm, y1=yb, x2=xb, y2=yb)]
    done |= {a, b}

PORT_ORI = {(1, 0): 0, (0, 1): 1, (-1, 0): 2, (0, -1): 3}
for ref, pm in NET["pins"].items():
    for pin, net in pm.items():
        k = (ref, pin)
        if k in done:
            continue
        x, y, ox, oy, sym = ends[k]
        if not net:
            # 悬空引脚（11.12 版移相器 J7 排针上原 D1–D4/MODE 等 7 脚）：不连线，端点放 No ERC
            noerc.append(dict(x=x, y=y)); continue
        if sym == "132134" and net == "GND":
            # 与滤波器板相同：从内侧端点竖直外引 500，再横向外引 200
            cx = next(p["x"] for p in PL if p["designator"] == ref); cy = next(p["y"] for p in PL if p["designator"] == ref)
            sy = 1 if y > cy else -1; sx = 1 if x > cx else -1
            y2 = cy + sy * 500; x2 = x + sx * 200
            wires += [dict(x1=x, y1=y, x2=x, y2=y2), dict(x1=x, y1=y2, x2=x2, y2=y2)]
            power.append(dict(text="GND", x=x2, y=y2, ori=3))
            continue
        L = 200 if net != "GND" else 100
        if (ref, pin) == ("U4", "5"):
            L = 1200   # LNA_TO_PHASE 在 U4 输入端的标签放到原 ISO1_RETURN 标签处（x=2300），避免文字压住 U4 引脚
        x2, y2 = x + ox * L, y + oy * L
        wires.append(dict(x1=x, y1=y, x2=x2, y2=y2))
        if net == "GND":
            power.append(dict(text="GND", x=x2, y=y2, ori=PORT_ORI[(ox, oy)]))
        else:
            labels.append(dict(text=net, x=x2, y=y2, ori=(1 if oy != 0 else 0)))

json.dump(dict(wires=wires, power=power, labels=labels, noerc=noerc), io.open(os.path.join(HERE, "连线参数.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=0)
json.dump({f"{r}.{p}": v[:2] for (r, p), v in ends.items()}, io.open(os.path.join(HERE, "计算端点.json"), "w", encoding="utf-8"), indent=0)
print("导线", len(wires), "GND 符号", len(power), "标签", len(labels), "No ERC", len(noerc))
# 端点重合检查：两个不同网络的连接点不能落在同一坐标
pt = {}
for w in wires:
    for q in ((w["x1"], w["y1"]), (w["x2"], w["y2"])):
        pt.setdefault(q, 0)
endpos = {}
for (r, p), v in ends.items():
    endpos.setdefault(v[:2], []).append(f"{r}.{p}")
dup = {k: v for k, v in endpos.items() if len(v) > 1}
print("引脚端点重合：", dup or "无")
